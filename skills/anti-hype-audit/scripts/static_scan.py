#!/usr/bin/env python3
"""
Deterministic static analyzer for anti-hype-audit (v2.1).
Computes code/doc/test ratios, stub/TODO/mock density, non-truncating safety pre-gate checks
(including SKILL.md and .env/.key files), multiline-aware YAML frontmatter validation,
and manifest summaries. Zero third-party dependencies (Python 3.8+ stdlib only).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

# Unified ignore list aligned with ingest_target.py
SKIP_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".next",
    ".nuxt",
    "dist",
    "build",
    "target",
    "vendor",
    "third_party",
    ".tox",
    ".idea",
    ".vscode",
}

CODE_EXTS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".cjs",
    ".go", ".rs", ".java", ".kt", ".c", ".cpp", ".cc", ".h", ".hpp",
    ".cs", ".rb", ".php", ".swift", ".scala", ".lua", ".sh", ".bash",
    ".zsh", ".ps1", ".bat", ".cmd", ".sql", ".r", ".dart", ".ex", ".exs",
    ".vue", ".svelte", ".css", ".scss", ".less", ".html", ".htm",
}

DOC_EXTS = {".md", ".mdx", ".rst", ".txt", ".adoc"}
CONFIG_EXTS = {".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".env", ".xml", ".lock"}
SECRET_SENSITIVE_EXTS = {".env", ".ini", ".cfg", ".pem", ".key", ".properties"}

MAX_TEXT_BYTES = 500_000
MAX_REGEX_LINE_LEN = 1000
MAX_SAFETY_HIGH = 50
MAX_SAFETY_MEDIUM = 40
MINIFIED_NAME_RE = re.compile(r"\.(min|bundle|chunk)\.(js|mjs|cjs|css)$", re.IGNORECASE)

# Matches both root and nested pytest files (e.g. pkg/test_app.py) as well as tests/ dirs
TEST_PATH_RE = re.compile(
    r"(^|/)(test|tests|__tests__|spec|specs|e2e)(/|$)"
    r"|(\.test\.|\.spec\.|_test\.py$|_test\.go$|(^|/)test_[^/]*\.py$)",
    re.IGNORECASE,
)

INCOMPLETE_PATTERNS = {
    "todo_fixme": re.compile(r"\b(TODO|FIXME|XXX|HACK|WIP)\b"),
    "not_implemented": re.compile(
        r"NotImplementedError|not\s+implemented|unimplemented!\(|todo!\(|throw\s+new\s+Error\([^)]*not\s+impl",
        re.IGNORECASE,
    ),
    "stub_pass": re.compile(r"^\s*(pass|\.\.\.)\s*(#.*)?$"),
    "mock_placeholder": re.compile(
        r"\b(mock_response|dummy_data|fake_data|placeholder_result|lorem\s+ipsum)\b",
        re.IGNORECASE,
    ),
}

# HIGH-risk rules are never dropped behind MEDIUM hits and are also scanned in SKILL.md and .env/.key files
HIGH_SAFETY_PATTERNS = [
    ("pipe_to_shell", re.compile(r"(curl|wget)\b[^\n|]{0,300}\|\s*(sh|bash|zsh)\b", re.IGNORECASE)),
    ("powershell_iex", re.compile(r"(iwr|irm|Invoke-WebRequest|Invoke-RestMethod)[^\n|]{0,300}\|\s*(iex|Invoke-Expression)", re.IGNORECASE)),
    ("destructive_rm", re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*\s+(/|~|\$HOME|\*)", re.IGNORECASE)),
    ("base64_exec", re.compile(r"base64\s+(-d|--decode)[^\n|]{0,200}\|\s*(sh|bash|python|node)", re.IGNORECASE)),
    (
        "hardcoded_secret",
        re.compile(
            r"(?:\b(?:sk-(?:proj-|ant-[a-z0-9]+-)?[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}"
            r"|AKIA[0-9A-Z]{16})|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)"
        ),
    ),
]

MEDIUM_SAFETY_PATTERNS = [
    ("eval_exec", re.compile(r"(?<![.\w])(eval|exec)\s*\(")),
    ("shell_true", re.compile(r"shell\s*=\s*True|os\.system\s*\(|child_process\.exec\s*\(")),
]

HYPE_TERMS_RE = re.compile(
    r"\b(revolutionary|game[- ]changing|next[- ]gen|production[- ]ready|enterprise[- ]grade|"
    r"autonomous|self[- ]evolving|agi|10x|100x|superhuman|magical|zero[- ]config|breakthrough|"
    r"state[- ]of[- ]the[- ]art|sota|blazingly\s+fast|unprecedented|world[- ]first|all[- ]in[- ]one)\b"
    r"|(颠覆|革命性|核弹级|天花板|吊打|秒杀|全自动|零门槛|最强|终极|生产级|企业级|黑科技)",
    re.IGNORECASE,
)

# Match actual import/require statements rather than arbitrary string occurrences
LLM_IMPORT_RE = re.compile(
    r"(?:^\s*(?:from|import)\s+|require\(\s*['\"]|from\s+['\"])"
    r"(openai|anthropic|@anthropic-ai/sdk|@google/generative-ai|google\.generativeai|google\.genai|"
    r"google\s+import\s+genai|litellm|langchain(?:_[a-z0-9]+)?|langgraph|crewai|autogen|dspy|llama_?index|ollama)\b",
    re.IGNORECASE | re.MULTILINE,
)

MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")

# Core Agent Skills spec keys + recognized runtime extension keys (warnings, not hard invalid)
CORE_FM_KEYS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
EXTENSION_FM_KEYS = {"argument-hint", "disable-model-invocation", "user-invocable", "model", "context", "agent"}


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _is_within(base_real: str, target_real: str) -> bool:
    try:
        return os.path.commonpath([base_real, target_real]) == base_real
    except ValueError:
        return False


def is_probably_binary(path: Path) -> bool:
    try:
        with open(path, "rb") as f:
            chunk = f.read(2048)
        return b"\x00" in chunk
    except OSError:
        return True


def read_text_safe(path: Path, max_bytes: int = MAX_TEXT_BYTES, source_real: str | None = None) -> str | None:
    try:
        if path.is_symlink():
            return None
        if source_real is not None and not _is_within(source_real, os.path.realpath(path)):
            return None
        if path.stat().st_size > max_bytes or is_probably_binary(path):
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def parse_yaml_frontmatter(text: str) -> tuple[dict[str, str] | None, list[str]]:
    """
    Lightweight stdlib YAML frontmatter parser supporting UTF-8 BOM,
    quoted scalars, and multiline folded/literal blocks (>, >-, |, |-),
    while rejecting broken YAML constructs (tabs, unclosed quotes, unquoted ': ', stray lines).
    """
    issues: list[str] = []
    if text.startswith("\ufeff"):
        text = text[1:]

    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, [*issues, "No YAML frontmatter found"]

    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return None, [*issues, "Unclosed YAML frontmatter"]

    fm_lines = lines[1:end_idx]
    parsed: dict[str, str] = {}
    i = 0
    while i < len(fm_lines):
        raw = fm_lines[i]
        if not raw.strip() or raw.lstrip().startswith("#"):
            i += 1
            continue
        if raw.startswith("\t"):
            issues.append(f"Line {i + 2}: Tab indentation is invalid in YAML frontmatter")
            i += 1
            continue
        # Only parse top-level keys (column 0)
        m = re.match(r"^([A-Za-z0-9_-]+):[ \t]*(.*)$", raw)
        if not m:
            issues.append(f"Line {i + 2}: Invalid YAML frontmatter syntax: {raw.strip()[:60]}")
            i += 1
            continue
        key = m.group(1)
        val_part = m.group(2)

        # Strip trailing unquoted comment
        is_quoted = False
        if val_part.startswith(('"', "'")):
            quote_char = val_part[0]
            # Strip trailing comment after closing quote
            val_stripped = re.sub(r"\s+#.*$", "", val_part).strip()
            if len(val_stripped) < 2 or not val_stripped.endswith(quote_char):
                issues.append(f"Line {i + 2}: Unclosed quoted scalar for key '{key}'")
                parsed[key] = val_stripped.lstrip(quote_char)
                i += 1
                continue
            val_part = val_stripped[1:-1]
            is_quoted = True
        elif val_part:
            val_part = re.sub(r"\s+#.*$", "", val_part).strip()

        if not is_quoted and val_part in (">", ">-", ">+", "|", "|-", "|+"):
            # Collect indented multiline scalar block
            block_lines: list[str] = []
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i]
                if nxt.strip() == "":
                    block_lines.append("")
                    i += 1
                elif nxt.startswith("\t"):
                    issues.append(f"Line {i + 2}: Tab indentation is invalid in YAML block for '{key}'")
                    block_lines.append(nxt.strip())
                    i += 1
                elif nxt.startswith(" "):
                    block_lines.append(nxt.strip())
                    i += 1
                else:
                    break
            joiner = " " if val_part.startswith(">") else "\n"
            parsed[key] = joiner.join(ln for ln in block_lines if ln).strip()
            continue

        if not is_quoted and val_part == "":
            # Nested mapping/list or empty value: collect indented block as raw text if present
            nested: list[str] = []
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i]
                if nxt.strip() == "":
                    i += 1
                elif nxt.startswith("\t"):
                    issues.append(f"Line {i + 2}: Tab indentation is invalid in YAML block for '{key}'")
                    nested.append(nxt.strip())
                    i += 1
                elif nxt.startswith(" "):
                    nested.append(nxt.strip())
                    i += 1
                else:
                    break
            parsed[key] = "\n".join(nested).strip()
            continue

        if not is_quoted and ": " in val_part:
            issues.append(f"Line {i + 2}: Unquoted ': ' inside YAML scalar for key '{key}'")

        parsed[key] = val_part.strip()
        i += 1

    return parsed, issues


def _walk_skill_files(skill_dir: Path, skill_path: Path) -> tuple[list[str], list[str]]:
    bundled_scripts: list[str] = []
    bundled_refs: list[str] = []
    for dirpath, dirnames, filenames in os.walk(skill_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in sorted(filenames):
            fp = Path(dirpath) / fname
            if fp == skill_path:
                continue
            rel = fp.relative_to(skill_dir).as_posix()
            ext = fp.suffix.lower()
            if ext in {".py", ".sh", ".js", ".ts", ".ps1", ".rb"}:
                bundled_scripts.append(rel)
            elif ext in DOC_EXTS:
                bundled_refs.append(rel)
    return sorted(bundled_scripts), sorted(bundled_refs)


def inspect_skill_md(source_dir: Path, skill_path: Path) -> dict[str, Any]:
    rel = skill_path.relative_to(source_dir).as_posix()
    source_real = os.path.realpath(source_dir)
    text = read_text_safe(skill_path, source_real=source_real) or ""
    lines = text.splitlines()

    fm_dict, fm_issues = parse_yaml_frontmatter(text)
    fm_warnings: list[str] = []
    if text.startswith("\ufeff"):
        fm_warnings.append("File starts with UTF-8 BOM (handled, consider saving as plain UTF-8)")
    fm_name = None
    fm_desc = None
    fm_valid = False

    if fm_dict is not None:
        top_keys = set(fm_dict.keys())
        unknown_strict = sorted(top_keys - CORE_FM_KEYS - EXTENSION_FM_KEYS)
        ext_used = sorted(top_keys & EXTENSION_FM_KEYS)
        if ext_used:
            fm_warnings.append(f"Runtime-extension frontmatter key(s): {', '.join(ext_used)}")
        if unknown_strict:
            fm_issues.append(f"Unexpected top-level frontmatter key(s): {', '.join(unknown_strict)}")

        fm_name = fm_dict.get("name") or None
        fm_desc = fm_dict.get("description") or None
        if not fm_name:
            fm_issues.append("Missing or empty 'name' in YAML frontmatter")
        if not fm_desc:
            fm_issues.append("Missing or empty 'description' in YAML frontmatter")
        fm_valid = bool(fm_name and fm_desc and not unknown_strict and not fm_issues)

    # Check relative links inside SKILL.md (strip fenced and inline code first)
    text_no_code = re.sub(r"```[\s\S]*?```", "", text)
    text_no_code = re.sub(r"`[^`]+`", "", text_no_code)
    broken_links: list[str] = []
    valid_links: list[str] = []
    for match in MD_LINK_RE.finditer(text_no_code):
        raw_target = match.group(1).strip()
        # Strip optional markdown link title: path/to/file.md "Title"
        href = re.split(r'\s+["\']', raw_target, maxsplit=1)[0].strip()
        href = href.strip("<>").split("#", 1)[0].split("?", 1)[0]
        if not href or href.startswith(("http://", "https://", "mailto:", "file://", "#")):
            continue
        resolved_real = os.path.realpath(os.path.join(os.path.dirname(str(skill_path)), href))
        if _is_within(source_real, resolved_real) and os.path.exists(resolved_real):
            valid_links.append(href)
        else:
            broken_links.append(href)

    bundled_scripts, bundled_refs = _walk_skill_files(skill_path.parent, skill_path)

    return {
        "path": rel,
        "line_count": len(lines),
        "char_count": len(text),
        "frontmatter_valid": fm_valid,
        "name": fm_name,
        "description_preview": (fm_desc or "")[:200],
        "frontmatter_issues": fm_issues,
        "frontmatter_warnings": fm_warnings,
        "valid_relative_links": valid_links[:30],
        "broken_relative_links": broken_links[:30],
        "bundled_scripts": bundled_scripts,
        "bundled_references": bundled_refs,
    }


def extract_manifests(source_dir: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Extract root manifests and check nested package.json lifecycle hooks (up to depth 3)."""
    manifests: dict[str, Any] = {}
    lifecycle_findings: list[dict[str, Any]] = []

    def _parse_pkg(pkg_path: Path, rel_label: str) -> dict[str, Any]:
        text = read_text_safe(pkg_path)
        if not text:
            return {"unreadable": True}
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return {"parse_error": True}
        if not isinstance(data, dict):
            return {"parse_error": True, "type": type(data).__name__}

        raw_scripts = data.get("scripts")
        scripts = raw_scripts if isinstance(raw_scripts, dict) else {}
        raw_deps = data.get("dependencies")
        deps = sorted(raw_deps.keys()) if isinstance(raw_deps, dict) else []
        raw_dev = data.get("devDependencies")
        dev_deps = sorted(raw_dev.keys()) if isinstance(raw_dev, dict) else []

        for hook in ("preinstall", "install", "postinstall", "prepare"):
            if hook in scripts:
                lifecycle_findings.append({
                    "rule": f"npm_lifecycle_{hook}",
                    "severity": "MEDIUM",
                    "file": rel_label,
                    "line": 0,
                    "snippet": f"{hook}: {scripts[hook]}"[:140],
                })
        return {
            "name": data.get("name"),
            "version": data.get("version"),
            "description": data.get("description"),
            "scripts": scripts,
            "dependencies": deps,
            "devDependencies": dev_deps,
            "bin": data.get("bin"),
        }

    pkg = source_dir / "package.json"
    if pkg.exists():
        manifests["package.json"] = _parse_pkg(pkg, "package.json")

    # Scan nested package.json up to depth 3 for monorepo visibility (capped at 20)
    nested_pkgs: list[str] = []
    for dirpath, dirnames, filenames in os.walk(source_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        rel_dir = Path(dirpath).relative_to(source_dir)
        depth = 0 if str(rel_dir) == "." else len(rel_dir.parts)
        if depth > 3:
            dirnames[:] = []
            continue
        if depth >= 1 and "package.json" in filenames:
            rel_label = (rel_dir / "package.json").as_posix()
            nested_pkgs.append(rel_label)
            if len(nested_pkgs) <= 20:
                _parse_pkg(Path(dirpath) / "package.json", rel_label)
    if nested_pkgs:
        manifests["nested_package_jsons"] = {"count": len(nested_pkgs), "sample": nested_pkgs[:20]}

    for fname in ("pyproject.toml", "setup.py", "Cargo.toml", "go.mod"):
        fpath = source_dir / fname
        if fpath.exists():
            text = read_text_safe(fpath)
            if text:
                manifests[fname] = {"preview": text[:2000]}

    req = source_dir / "requirements.txt"
    if req.exists():
        text = read_text_safe(req)
        if text:
            deps = [
                line.strip()
                for line in text.splitlines()
                if line.strip() and not line.strip().startswith("#")
            ]
            manifests["requirements.txt"] = deps[:100]

    return manifests, lifecycle_findings


def scan_source(source_dir: Path) -> dict[str, Any]:
    line_stats = {
        "code_total": 0,
        "code_non_empty": 0,
        "test_total": 0,
        "test_non_empty": 0,
        "doc_total": 0,
        "doc_non_empty": 0,
        "config_total": 0,
    }
    file_counts: Counter[str] = Counter()

    incomplete_counts: Counter[str] = Counter()
    incomplete_samples: dict[str, list[dict[str, Any]]] = {k: [] for k in INCOMPLETE_PATTERNS}

    high_safety_findings: list[dict[str, Any]] = []
    medium_safety_findings: list[dict[str, Any]] = []
    safety_truncated = False

    llm_sdk_hits: list[str] = []
    hype_term_counts: Counter[str] = Counter()
    readme_stats: list[dict[str, Any]] = []
    skill_reports: list[dict[str, Any]] = []
    code_files_by_loc: list[dict[str, Any]] = []

    source_real = os.path.realpath(source_dir)
    for dirpath, dirnames, filenames in os.walk(source_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        rel_dir = Path(dirpath).relative_to(source_dir)
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            rel = (rel_dir / fname).as_posix() if str(rel_dir) != "." else fname
            ext = fpath.suffix.lower()
            lower_name = fname.lower()

            if fpath.is_symlink():
                file_counts["skipped_symlink"] += 1
                continue

            if lower_name == "skill.md":
                skill_reports.append(inspect_skill_md(source_dir, fpath))

            is_minified_name = bool(MINIFIED_NAME_RE.search(fname))
            is_test = bool(TEST_PATH_RE.search(rel))
            text = read_text_safe(fpath, source_real=source_real)
            if text is None:
                file_counts["binary_or_large"] += 1
                continue

            lines = text.splitlines()
            non_empty = sum(1 for ln in lines if ln.strip())
            is_minified_content = ext in CODE_EXTS and len(lines) > 0 and (len(text) / len(lines)) > 400

            # Always run HIGH safety checks on code, configs, SKILL.md, skill references/*.md,
            # Makefile/Dockerfile*, .npmrc, and .env*/secret-sensitive files
            should_high_scan = (
                ext in CODE_EXTS
                or ext in {".json", ".yml", ".yaml", ".toml"}
                or ext in SECRET_SENSITIVE_EXTS
                or lower_name in {"makefile", "skill.md", ".npmrc"}
                or lower_name.startswith((".env", "dockerfile"))
                or (ext == ".md" and "/references/" in f"/{rel.lower()}")
            )
            if should_high_scan:
                for idx, line in enumerate(lines, start=1):
                    # Bound per-line window to prevent ReDoS while still scanning long lines' leading segments
                    scan_slice = line if len(line) <= 2000 else line[:2000]
                    for rule_name, pat in HIGH_SAFETY_PATTERNS:
                        if pat.search(scan_slice):
                            if len(high_safety_findings) < MAX_SAFETY_HIGH:
                                high_safety_findings.append({
                                    "rule": rule_name,
                                    "severity": "HIGH",
                                    "file": rel,
                                    "line": idx,
                                    "snippet": scan_slice.strip()[:140],
                                })
                            else:
                                safety_truncated = True

            if is_minified_name or is_minified_content:
                file_counts["minified_or_bundle"] += 1
                continue

            if ext in CODE_EXTS:
                if is_test:
                    file_counts["test_code"] += 1
                    line_stats["test_total"] += len(lines)
                    line_stats["test_non_empty"] += non_empty
                else:
                    file_counts["prod_code"] += 1
                    line_stats["code_total"] += len(lines)
                    line_stats["code_non_empty"] += non_empty
                    code_files_by_loc.append({"path": rel, "lines": len(lines), "non_empty": non_empty})

                if not is_test:
                    for idx, line in enumerate(lines, start=1):
                        if len(line) > MAX_REGEX_LINE_LEN:
                            continue
                        for key, pat in INCOMPLETE_PATTERNS.items():
                            if pat.search(line):
                                incomplete_counts[key] += 1
                                if len(incomplete_samples[key]) < 15:
                                    incomplete_samples[key].append({
                                        "file": rel,
                                        "line": idx,
                                        "snippet": line.strip()[:140],
                                    })
                    if LLM_IMPORT_RE.search(text):
                        llm_sdk_hits.append(rel)

            elif ext in DOC_EXTS:
                file_counts["docs"] += 1
                line_stats["doc_total"] += len(lines)
                line_stats["doc_non_empty"] += non_empty

                if lower_name.startswith("readme") or lower_name == "skill.md":
                    matches = HYPE_TERMS_RE.findall(text)
                    flat_terms = [m[0] or m[1] for m in matches if (m[0] or m[1])]
                    for t in flat_terms:
                        hype_term_counts[t.lower()] += 1
                    badges = len(re.findall(r"img\.shields\.io|badge\.svg|!\[[^\]]*badge", text, re.IGNORECASE))
                    images = len(re.findall(r"!\[[^\]]*\]\([^)]+\)|<img\b", text, re.IGNORECASE))
                    readme_stats.append({
                        "file": rel,
                        "lines": len(lines),
                        "chars": len(text),
                        "badges": badges,
                        "images": images,
                        "hype_term_hits": len(flat_terms),
                    })

            elif ext in CONFIG_EXTS:
                file_counts["config"] += 1
                line_stats["config_total"] += len(lines)
            else:
                file_counts["other_text"] += 1

            # MEDIUM safety checks (code & build files only; never block HIGH findings)
            if ext in CODE_EXTS or lower_name in {"makefile", "dockerfile"}:
                for idx, line in enumerate(lines, start=1):
                    if len(line) > MAX_REGEX_LINE_LEN:
                        continue
                    for rule_name, pat in MEDIUM_SAFETY_PATTERNS:
                        if pat.search(line):
                            if len(medium_safety_findings) < MAX_SAFETY_MEDIUM:
                                medium_safety_findings.append({
                                    "rule": rule_name,
                                    "severity": "MEDIUM",
                                    "file": rel,
                                    "line": idx,
                                    "snippet": line.strip()[:140],
                                })
                            else:
                                safety_truncated = True

    manifests, lifecycle_findings = extract_manifests(source_dir)
    medium_safety_findings.extend(lifecycle_findings[:20])
    safety_findings = [*high_safety_findings, *medium_safety_findings]

    if high_safety_findings:
        safety_gate = "BLOCK_AUTO_RUN"
    elif medium_safety_findings:
        safety_gate = "CAUTION"
    else:
        safety_gate = "PASS"

    prod_loc = line_stats["code_non_empty"]
    doc_loc = line_stats["doc_non_empty"]
    test_loc = line_stats["test_non_empty"]

    ratios = {
        "doc_to_prod_code_ratio": round(doc_loc / prod_loc, 2) if prod_loc > 0 else (None if doc_loc == 0 else "inf"),
        "test_to_prod_code_ratio": round(test_loc / prod_loc, 2) if prod_loc > 0 else 0.0,
    }

    top_code_files = sorted(code_files_by_loc, key=lambda x: x["non_empty"], reverse=True)[:20]

    return {
        "source_dir": str(source_dir),
        "file_counts": dict(file_counts),
        "line_stats": line_stats,
        "ratios": ratios,
        "top_code_files_by_loc": top_code_files,
        "readme_and_skill_docs": readme_stats,
        "hype_term_signals_top15": dict(hype_term_counts.most_common(15)),
        "llm_sdk_referencing_files": sorted(set(llm_sdk_hits))[:25],
        "incompleteness_counts": dict(incomplete_counts),
        "incompleteness_samples": {k: v for k, v in incomplete_samples.items() if v},
        "skill_validation": skill_reports,
        "manifests": manifests,
        "safety_gate": safety_gate,
        "safety_counts": {
            "high": len(high_safety_findings),
            "medium": len(medium_safety_findings),
            "truncated": safety_truncated,
        },
        "safety_findings": safety_findings,
    }


def main() -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Static code & anti-hype pre-scan.")
    parser.add_argument("--source", required=True, help="Path to source directory to scan")
    parser.add_argument("--out", help="Optional path to write JSON report")
    args = parser.parse_args()

    source_dir = Path(args.source).resolve()
    if not source_dir.exists() or not source_dir.is_dir():
        print(json.dumps({"status": "error", "error": f"Invalid source directory: {source_dir}"}), file=sys.stderr)
        return 1

    report = scan_source(source_dir)
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        out_path = Path(args.out).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload, encoding="utf-8")
    print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
