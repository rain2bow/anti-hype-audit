#!/usr/bin/env python3
"""
Deterministic discovery script for skill-cli-scout.
Finds recently created or updated high-signal Agent Skills and CLI tools
from configurable sources (default: GitHub; optional: Hacker News Algolia).
Supports incremental deduplication via --seen JSON and/or anti-hype-audit's
local SQLite store (--audit-db).
Zero third-party dependencies (Python 3.8+ standard library only).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

try:
    import sqlite3
except ModuleNotFoundError:
    sqlite3 = None  # type: ignore[assignment]

USER_AGENT = "skill-cli-scout/1.1 (+https://github.com/rain2bow/anti-hype-audit)"

# Patterns used to filter out curated link-lists / tutorials / boilerplate dumps
NOISE_NAME_RE = re.compile(
    r"(^awesome[-_]|[-_]awesome$|^curated[-_]|[-_]resources$|[-_]roadmap$|[-_]interview|"
    r"[-_]cheatsheet|[-_]bookmarks|[-_]collection$|^learn[-_])",
    re.IGNORECASE,
)
NOISE_DESC_RE = re.compile(
    r"\b(a curated list of|curated list|awesome list|collection of links|learning resources|"
    r"interview questions|study guide|roadmap to become)\b",
    re.IGNORECASE,
)

SKILL_SIGNAL_RE = re.compile(
    r"\b(agent[- ]?skill|claude[- ]?code[- ]?skill|codex[- ]?skill|skill\.md|skills?\s+for\s+(claude|codex|cursor|agents?)|"
    r"agent\s+skills?|claude[- ]?plugin|cursor[- ]?rules?)\b",
    re.IGNORECASE,
)
CLI_SIGNAL_RE = re.compile(
    r"\b(cli|command[- ]?line|terminal|tui|shell\s+tool|mcp\s+server|coding\s+agent|harness|"
    r"developer\s+tool|devtool|formatter|linter|analyzer|inspector)\b",
    re.IGNORECASE,
)

SKILL_TOPICS = {
    "agent-skills", "agent-skill", "claude-skills", "claude-skill",
    "claude-code-skills", "claude-code-plugin", "claude-code", "codex-skills",
    "codex", "cursor-rules", "skills", "ai-skills",
}
CLI_TOPICS = {
    "cli", "command-line", "command-line-tool", "terminal", "tui",
    "developer-tools", "devtools", "mcp", "mcp-server", "coding-agent",
    "ai-agent", "shell",
}

GITHUB_URL_RE = re.compile(r"https?://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)")


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except Exception:
                pass


def http_get_json(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: int = 25,
    retry_ratelimit: bool = True,
) -> tuple[Any, dict[str, str]]:
    req_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    for attempt in range(2):
        req = urllib.request.Request(url, headers=req_headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                return json.loads(raw), resp_headers
        except urllib.error.HTTPError as exc:
            resp_headers = {k.lower(): v for k, v in exc.headers.items()}
            if (
                retry_ratelimit
                and attempt == 0
                and exc.code in (403, 429)
                and resp_headers.get("x-ratelimit-remaining") == "0"
            ):
                reset_ts = int(resp_headers.get("x-ratelimit-reset") or 0)
                wait_s = max(2, min(65, reset_ts - int(time.time()) + 2)) if reset_ts else 15
                time.sleep(wait_s)
                continue
            body = exc.read().decode("utf-8", errors="replace")[:300]
            raise RuntimeError(f"HTTP {exc.code} for {url}: {body}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Network error for {url}: {exc.reason}") from exc
    raise RuntimeError(f"Failed to fetch {url} after rate-limit retry")


def build_github_queries(
    scope: str,
    min_stars: int,
    since_date: str,
    time_field: str,
    keywords: list[str],
    topics: list[str],
) -> list[tuple[str, str]]:
    """Build valid GitHub Search API queries (no parenthesized qualifier groups) within 10 req/min budget."""
    date_qual = "created" if time_field == "created" else "pushed"
    base_parts = [f"stars:>={min_stars}", f"{date_qual}:>={since_date}", "archived:false", "fork:false"]
    if topics:
        for t in topics:
            base_parts.append(f"topic:{t.strip()}")
    extra_kw = " ".join(k.strip() for k in keywords if k.strip())
    base = " ".join(base_parts)

    queries: list[tuple[str, str]] = []

    if scope == "both":
        # Interleave Skill and CLI queries so both categories succeed even under tight shared-IP rate limits
        q_skill_1 = f"topic:agent-skills {base}"
        q_cli_1 = f"topic:cli {base}"
        q_skill_2 = f"claude skill in:name,description {base}"
        q_cli_2 = f"cli in:name,description {base}"
        if extra_kw:
            q_skill_1 = f"{extra_kw} {q_skill_1}"
            q_cli_1 = f"{extra_kw} {q_cli_1}"
            q_skill_2 = f"{extra_kw} {q_skill_2}"
            q_cli_2 = f"{extra_kw} {q_cli_2}"
        queries.extend([
            ("skill_topic", q_skill_1),
            ("cli_topic", q_cli_1),
            ("skill_desc", q_skill_2),
            ("cli_desc", q_cli_2),
        ])
    elif scope == "skills":
        q_skill_1 = f"topic:agent-skills {base}"
        q_skill_2 = f"claude skill in:name,description {base}"
        q_skill_3 = f"SKILL.md in:readme {base}"
        if extra_kw:
            q_skill_1 = f"{extra_kw} {q_skill_1}"
            q_skill_2 = f"{extra_kw} {q_skill_2}"
            q_skill_3 = f"{extra_kw} {q_skill_3}"
        queries.extend([
            ("skill_topic", q_skill_1),
            ("skill_desc", q_skill_2),
            ("skill_readme", q_skill_3),
        ])
    elif scope == "cli":
        q_cli_1 = f"topic:cli {base}"
        q_cli_2 = f"cli in:name,description {base}"
        q_cli_3 = f"tui OR terminal in:name,description {base}"
        if extra_kw:
            q_cli_1 = f"{extra_kw} {q_cli_1}"
            q_cli_2 = f"{extra_kw} {q_cli_2}"
            q_cli_3 = f"{extra_kw} {q_cli_3}"
        queries.extend([
            ("cli_topic", q_cli_1),
            ("cli_desc", q_cli_2),
            ("cli_terminal", q_cli_3),
        ])

    return queries


def classify_repo(name: str, description: str, topics: list[str], matched_buckets: set[str]) -> str:
    topic_set = {t.lower() for t in topics}
    text = f"{name} {description}"
    is_skill = bool(topic_set & SKILL_TOPICS) or bool(SKILL_SIGNAL_RE.search(text)) or (
        "skill_topic" in matched_buckets or "skill_desc" in matched_buckets
    )
    is_cli = bool(topic_set & CLI_TOPICS) or bool(CLI_SIGNAL_RE.search(text)) or (
        "cli_topic" in matched_buckets or "cli_desc" in matched_buckets
    )

    if is_skill and is_cli:
        return "hybrid"
    if is_skill:
        return "skill"
    if is_cli:
        return "cli"
    return "other"


def is_noise_repo(name: str, description: str, exclude_awesome: bool) -> tuple[bool, str]:
    if not exclude_awesome:
        return False, ""
    if NOISE_NAME_RE.search(name):
        return True, "awesome/curated list repo name"
    if NOISE_DESC_RE.search(description):
        return True, "curated list / resource collection description"
    return False, ""


def compute_star_velocity(stars: int, created_at: str, today: dt.date) -> float:
    try:
        created_date = dt.date.fromisoformat(created_at[:10])
        age_days = max(1, (today - created_date).days)
        return round(stars / age_days, 1)
    except Exception:
        return 0.0


def search_github(
    scope: str,
    min_stars: int,
    since_date: str,
    time_field: str,
    keywords: list[str],
    topics: list[str],
    per_query: int,
    exclude_awesome: bool,
    today: dt.date,
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]], list[str]]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    queries = build_github_queries(scope, min_stars, since_date, time_field, keywords, topics)
    repos: dict[str, dict[str, Any]] = {}
    query_log: list[dict[str, Any]] = []
    warnings: list[str] = []

    for idx, (bucket, q) in enumerate(queries):
        if idx > 0:
            time.sleep(0.5 if token else 1.2)
        params = urllib.parse.urlencode({
            "q": q,
            "sort": "stars",
            "order": "desc",
            "per_page": min(100, max(10, per_query)),
        })
        url = f"https://api.github.com/search/repositories?{params}"
        try:
            data, resp_headers = http_get_json(url, headers=headers)
        except Exception as exc:
            warnings.append(f"GitHub query '{bucket}' failed: {exc}")
            query_log.append({"source": "github", "bucket": bucket, "query": q, "status": "error", "error": str(exc)})
            continue

        items = data.get("items") or []
        remaining = resp_headers.get("x-ratelimit-remaining", "?")
        query_log.append({
            "source": "github",
            "bucket": bucket,
            "query": q,
            "status": "ok",
            "total_count": data.get("total_count", len(items)),
            "returned": len(items),
            "ratelimit_remaining": remaining,
        })

        for item in items:
            full_name = item.get("full_name") or ""
            if not full_name:
                continue
            name = item.get("name") or ""
            desc = (item.get("description") or "").strip()
            noisy, _ = is_noise_repo(name, desc, exclude_awesome)
            if noisy:
                continue

            key = full_name.lower()
            if key not in repos:
                lic = (item.get("license") or {}).get("spdx_id") or "NONE"
                stars = int(item.get("stargazers_count") or 0)
                created_at = item.get("created_at") or ""
                pushed_at = item.get("pushed_at") or ""
                repos[key] = {
                    "full_name": full_name,
                    "url": item.get("html_url") or f"https://github.com/{full_name}",
                    "description": desc,
                    "stars": stars,
                    "forks": int(item.get("forks_count") or 0),
                    "open_issues": int(item.get("open_issues_count") or 0),
                    "language": item.get("language") or "Unknown",
                    "license": lic,
                    "topics": item.get("topics") or [],
                    "created_at": created_at[:10],
                    "pushed_at": pushed_at[:10],
                    "star_velocity_per_day": compute_star_velocity(stars, created_at, today),
                    "sources": ["github"],
                    "matched_buckets": {bucket},
                }
            else:
                repos[key]["matched_buckets"].add(bucket)

    return repos, query_log, warnings


def search_hackernews(
    scope: str,
    since_ts: int,
    keywords: list[str],
    per_query: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    """Optional zero-key Hacker News Algolia discovery for Show HN / trending GitHub links."""
    hn_terms = []
    if scope in ("both", "skills"):
        hn_terms.append("claude skill OR agent skill OR SKILL.md")
    if scope in ("both", "cli"):
        hn_terms.append("Show HN cli OR terminal tool OR coding agent")
    if keywords:
        hn_terms = [f"{' '.join(keywords)} {t}" for t in hn_terms]

    hits_out: list[dict[str, Any]] = []
    query_log: list[dict[str, Any]] = []
    warnings: list[str] = []

    for idx, q in enumerate(hn_terms):
        params = urllib.parse.urlencode({
            "query": q,
            "tags": "story",
            "numericFilters": f"created_at_i>{since_ts},points>=50",
            "hitsPerPage": min(50, max(10, per_query)),
        })
        url = f"https://hn.algolia.com/api/v1/search?{params}"
        try:
            data, _ = http_get_json(url)
        except Exception as exc:
            warnings.append(f"HN query #{idx + 1} failed: {exc}")
            query_log.append({"source": "hn", "query": q, "status": "error", "error": str(exc)})
            continue

        hits = data.get("hits") or []
        query_log.append({"source": "hn", "query": q, "status": "ok", "returned": len(hits)})
        for h in hits:
            story_url = h.get("url") or ""
            m = GITHUB_URL_RE.match(story_url)
            if not m:
                continue
            repo_seg = m.group(2)
            if repo_seg.endswith(".git"):
                repo_seg = repo_seg[:-4]
            full_name = f"{m.group(1)}/{repo_seg}"
            hits_out.append({
                "full_name": full_name,
                "hn_title": h.get("title") or "",
                "hn_points": int(h.get("points") or 0),
                "hn_comments": int(h.get("num_comments") or 0),
                "hn_url": f"https://news.ycombinator.com/item?id={h.get('objectID')}",
            })

    return hits_out, query_log, warnings


def enrich_github_repo(full_name: str, headers: dict[str, str], today: dt.date) -> dict[str, Any] | None:
    url = f"https://api.github.com/repos/{full_name}"
    try:
        item, _ = http_get_json(url, headers=headers)
    except Exception:
        return None
    if item.get("archived") or item.get("fork"):
        return None
    lic = (item.get("license") or {}).get("spdx_id") or "NONE"
    stars = int(item.get("stargazers_count") or 0)
    created_at = item.get("created_at") or ""
    pushed_at = item.get("pushed_at") or ""
    return {
        "full_name": item.get("full_name") or full_name,
        "url": item.get("html_url") or f"https://github.com/{full_name}",
        "description": (item.get("description") or "").strip(),
        "stars": stars,
        "forks": int(item.get("forks_count") or 0),
        "open_issues": int(item.get("open_issues_count") or 0),
        "language": item.get("language") or "Unknown",
        "license": lic,
        "topics": item.get("topics") or [],
        "created_at": created_at[:10],
        "pushed_at": pushed_at[:10],
        "star_velocity_per_day": compute_star_velocity(stars, created_at, today),
        "sources": ["hn"],
        "matched_buckets": {"hn_github"},
    }


def load_config(path: str | None) -> dict[str, Any]:
    if not path:
        return {}
    p = Path(path).expanduser().resolve()
    data = json.loads(p.read_text(encoding="utf-8-sig"))
    return data if isinstance(data, dict) else {}


def load_seen(path: str | None) -> set[str]:
    if not path:
        return set()
    p = Path(path).expanduser().resolve()
    if not p.exists():
        return set()
    data = json.loads(p.read_text(encoding="utf-8-sig"))
    if isinstance(data, list):
        return {str(x).lower() for x in data}
    if isinstance(data, dict) and isinstance(data.get("seen"), list):
        return {str(x).lower() for x in data["seen"]}
    return set()


def load_audited_from_db(db_path: str | None) -> tuple[set[str], str | None]:
    """Read already-audited GitHub owner/repo keys from anti-hype-audit's SQLite DB."""
    if not db_path:
        return set(), None
    p = Path(db_path).expanduser().resolve()
    if not p.exists():
        return set(), None
    if sqlite3 is None:
        return set(), "sqlite3 unavailable in this Python interpreter; skipped --audit-db dedupe."
    found: set[str] = set()
    try:
        conn = sqlite3.connect(str(p), timeout=5.0)
        try:
            rows = conn.execute("SELECT DISTINCT target_key FROM audits WHERE target_key LIKE 'github:%'").fetchall()
            for (tkey,) in rows:
                slug = str(tkey)[len("github:"):]
                # Strip optional @branch and :subpath suffix for repo-level dedupe
                slug = slug.split("@", 1)[0].split(":", 1)[0].lower()
                if slug:
                    found.add(slug)
        finally:
            conn.close()
    except Exception as exc:
        return set(), f"Failed reading --audit-db '{p}': {exc}"
    return found, None


def save_seen(path: str | None, seen: set[str]) -> None:
    if not path:
        return
    p = Path(path).expanduser().resolve()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"updated_at": dt.date.today().isoformat(), "seen": sorted(seen)}, indent=2), encoding="utf-8")


def main() -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Discover recently created/updated high-signal Agent Skills and CLI tools."
    )
    parser.add_argument("--config", help="Optional JSON config file (CLI flags override config values)")
    parser.add_argument("--sources", help="Comma-separated sources: github,hn (default: github)")
    parser.add_argument("--min-stars", type=int, help="Minimum GitHub stars (default: 500)")
    parser.add_argument("--days", type=int, help="Lookback window in days (default: 90, i.e., ~3 months)")
    parser.add_argument("--since", help="Explicit ISO start date YYYY-MM-DD (overrides --days)")
    parser.add_argument(
        "--time-field",
        choices=["created", "updated", "pushed"],
        help="Filter by repo creation time ('created') or last update ('updated'/'pushed') (default: created)",
    )
    parser.add_argument(
        "--scope",
        choices=["both", "skills", "cli"],
        help="Coverage: 'both' (skills + cli), 'skills' only, or 'cli' only (default: both)",
    )
    parser.add_argument("--keywords", help="Optional comma-separated extra keywords")
    parser.add_argument("--topics", help="Optional comma-separated required GitHub topics")
    parser.add_argument("--limit", type=int, help="Max candidates to return (default: 20)")
    parser.add_argument("--per-query", type=int, help="Max raw results per API query (default: 30)")
    parser.add_argument("--include-awesome", action="store_true", help="Do not filter out awesome/curated list repos")
    parser.add_argument("--seen", help="Optional JSON path to skip already-seen repos (and optionally record new ones)")
    parser.add_argument("--mark-seen", action="store_true", help="Write returned repos into --seen file")
    parser.add_argument("--audit-db", help="Optional path to anti-hype-audit SQLite DB to skip already-audited repos")
    parser.add_argument("--out", help="Optional output path for structured JSON results")
    args = parser.parse_args()

    cfg = load_config(args.config)

    raw_sources = args.sources or cfg.get("sources") or "github"
    sources = (
        [s.strip().lower() for s in raw_sources.split(",") if s.strip()]
        if isinstance(raw_sources, str)
        else [str(s).strip().lower() for s in raw_sources]
    )
    min_stars = args.min_stars if args.min_stars is not None else int(cfg.get("min_stars", 500))
    days = args.days if args.days is not None else int(cfg.get("days", 90))
    time_field = args.time_field or str(cfg.get("time_field", "created")).lower()
    if time_field == "updated":
        time_field = "pushed"
    scope = args.scope or str(cfg.get("scope", "both")).lower()
    limit = args.limit if args.limit is not None else int(cfg.get("limit", 20))
    per_query = args.per_query if args.per_query is not None else int(cfg.get("per_query", 30))
    exclude_awesome = not args.include_awesome and bool(cfg.get("exclude_awesome", True))

    raw_kw = args.keywords if args.keywords is not None else cfg.get("keywords", [])
    keywords = (
        [k.strip() for k in raw_kw.split(",") if k.strip()]
        if isinstance(raw_kw, str)
        else [str(k).strip() for k in raw_kw if str(k).strip()]
    )
    raw_topics = args.topics if args.topics is not None else cfg.get("topics", [])
    topics = (
        [t.strip() for t in raw_topics.split(",") if t.strip()]
        if isinstance(raw_topics, str)
        else [str(t).strip() for t in raw_topics if str(t).strip()]
    )

    today = dt.date.today()
    if args.since:
        since_date = args.since.strip()
        since_dt = dt.datetime.fromisoformat(since_date)
    elif cfg.get("since"):
        since_date = str(cfg["since"]).strip()
        since_dt = dt.datetime.fromisoformat(since_date)
    else:
        since_date = (today - dt.timedelta(days=max(1, days))).isoformat()
        since_dt = dt.datetime.combine(today - dt.timedelta(days=max(1, days)), dt.time.min)
    since_ts = int(since_dt.timestamp())

    seen_set = load_seen(args.seen)
    audited_set, db_warn = load_audited_from_db(args.audit_db)
    skip_set = seen_set | audited_set

    repos: dict[str, dict[str, Any]] = {}
    query_log: list[dict[str, Any]] = []
    warnings: list[str] = []
    if db_warn:
        warnings.append(db_warn)

    if "github" in sources:
        gh_repos, gh_log, gh_warn = search_github(
            scope=scope,
            min_stars=min_stars,
            since_date=since_date,
            time_field=time_field,
            keywords=keywords,
            topics=topics,
            per_query=per_query,
            exclude_awesome=exclude_awesome,
            today=today,
        )
        repos.update(gh_repos)
        query_log.extend(gh_log)
        warnings.extend(gh_warn)

    if "hn" in sources:
        hn_hits, hn_log, hn_warn = search_hackernews(
            scope=scope,
            since_ts=since_ts,
            keywords=keywords,
            per_query=per_query,
        )
        query_log.extend(hn_log)
        warnings.extend(hn_warn)
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
        gh_headers = {"Accept": "application/vnd.github+json"}
        if token:
            gh_headers["Authorization"] = f"Bearer {token}"

        enriched = 0
        for hit in hn_hits:
            key = hit["full_name"].lower()
            if key in repos:
                if "hn" not in repos[key]["sources"]:
                    repos[key]["sources"].append("hn")
                repos[key]["hn_points"] = max(repos[key].get("hn_points", 0), hit["hn_points"])
                repos[key]["hn_url"] = hit["hn_url"]
            elif enriched < 10:
                enriched += 1
                info = enrich_github_repo(hit["full_name"], gh_headers, today)
                if not info:
                    continue
                date_check = info["created_at"] if time_field == "created" else info["pushed_at"]
                if info["stars"] >= min_stars and date_check >= since_date:
                    noisy, _ = is_noise_repo(info["full_name"].split("/")[-1], info["description"], exclude_awesome)
                    if not noisy:
                        info["hn_points"] = hit["hn_points"]
                        info["hn_url"] = hit["hn_url"]
                        repos[key] = info

    # Finalize classification, scope filtering, and dedupe against --seen / --audit-db
    candidates: list[dict[str, Any]] = []
    skipped_seen = 0
    for key, r in repos.items():
        if key in skip_set:
            skipped_seen += 1
            continue
        category = classify_repo(r["full_name"], r["description"], r["topics"], r["matched_buckets"])
        if scope == "skills" and category not in ("skill", "hybrid"):
            continue
        if scope == "cli" and category not in ("cli", "hybrid"):
            continue
        item = dict(r)
        item["category"] = category
        item["matched_buckets"] = sorted(r["matched_buckets"])
        item["discovery_score"] = round(
            item["stars"] + item["star_velocity_per_day"] * 15 + item.get("hn_points", 0) * 3,
            1,
        )
        candidates.append(item)

    candidates.sort(key=lambda x: (x["stars"], x["star_velocity_per_day"]), reverse=True)
    selected = candidates[: max(1, limit)]

    if args.mark_seen and args.seen:
        for c in selected:
            seen_set.add(c["full_name"].lower())
        save_seen(args.seen, seen_set)

    payload = {
        "status": "ok" if (selected or not warnings) else "partial_or_error",
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "config": {
            "sources": sources,
            "min_stars": min_stars,
            "days": days,
            "since": since_date,
            "time_field": time_field,
            "scope": scope,
            "keywords": keywords,
            "topics": topics,
            "exclude_awesome": exclude_awesome,
            "limit": limit,
            "audit_db": args.audit_db,
        },
        "stats": {
            "raw_unique_repos": len(repos),
            "skipped_seen": skipped_seen,
            "after_scope_filter": len(candidates),
            "returned": len(selected),
            "by_category": {
                cat: sum(1 for c in selected if c["category"] == cat)
                for cat in ("skill", "hybrid", "cli", "other")
                if any(c["category"] == cat for c in selected)
            },
        },
        "warnings": warnings,
        "queries": query_log,
        "candidates": selected,
    }

    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.out:
        out_path = Path(args.out).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
