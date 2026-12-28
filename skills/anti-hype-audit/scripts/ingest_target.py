#!/usr/bin/env python3
"""
Deterministic ingestion script for anti-hype-audit (v2.1).
Safely fetches/extracts a GitHub repo, archive (.zip/.skill/.tar.gz), or local directory
into an isolated workspace and emits inventory.json.
Zero third-party dependencies (Python 3.8+ stdlib only).
"""

from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

# Unified ignore list shared with static_scan.py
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

MAX_ARCHIVE_FILES = 50_000
MAX_ARCHIVE_BYTES = 500 * 1024 * 1024  # 500 MB hard streamed write cap
MAX_ARCHIVE_RATIO = 100  # Reject extreme compression bombs (e.g. spoofed headers / BZIP2/LZMA bombs)
COPY_CHUNK_SIZE = 64 * 1024

CODE_EXTS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".cjs",
    ".go", ".rs", ".java", ".kt", ".c", ".cpp", ".cc", ".h", ".hpp",
    ".cs", ".rb", ".php", ".swift", ".scala", ".lua", ".sh", ".bash",
    ".zsh", ".ps1", ".bat", ".cmd", ".sql", ".r", ".dart", ".ex", ".exs",
    ".vue", ".svelte", ".css", ".scss", ".less", ".html", ".htm",
}

DOC_EXTS = {".md", ".mdx", ".rst", ".txt", ".adoc"}
CONFIG_EXTS = {".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".env", ".xml", ".lock"}

KEY_FILENAMES = {
    "readme.md", "readme", "readme.txt", "readme.rst",
    "skill.md", "claude.md", "agents.md", "gemini.md",
    "package.json", "pyproject.toml", "setup.py", "setup.cfg", "requirements.txt",
    "cargo.toml", "go.mod", "gemfile", "pom.xml", "build.gradle",
    "makefile", "dockerfile", "docker-compose.yml", "docker-compose.yaml",
    "license", "license.md", "license.txt", "changelog.md",
    "citation.cff",
}

RESEARCH_HINT_RE = re.compile(
    r"(^|/)(benchmark|benchmarks|eval|evals|ckpt|checkpoints|experiments|datasets|paper|arxiv)(/|$)",
    re.IGNORECASE,
)


def _configure_utf8_stdio() -> None:
    """Prevent UnicodeEncodeError on Windows cp1252/gbk consoles when printing JSON."""
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _is_within(base_real: str, target_real: str, *, allow_equal: bool = False) -> bool:
    """Cross-platform path containment check using os.path.commonpath."""
    try:
        common = os.path.commonpath([base_real, target_real])
    except ValueError:
        # Different Windows drives
        return False
    if common != base_real:
        return False
    if not allow_equal and target_real == base_real:
        return False
    return True


def parse_github_url(raw: str) -> dict[str, Any] | None:
    """Parse GitHub repo URL, supporting SSH, HTTPS, and /tree/<branch>[/<subpath>]."""
    raw = raw.strip()
    if raw.startswith("git@github.com:"):
        path_part = raw.split("git@github.com:", 1)[1].strip("/")
        if path_part.endswith(".git"):
            path_part = path_part[:-4]
        parts = [p for p in path_part.split("/") if p]
        if len(parts) >= 2:
            owner, repo = parts[0], parts[1]
            return {
                "owner": owner,
                "repo": repo,
                "clone_url": f"git@github.com:{owner}/{repo}.git",
                "web_url": f"https://github.com/{owner}/{repo}",
                "branch": None,
                "subpath": None,
            }
        return None

    if not (raw.startswith("http://") or raw.startswith("https://")):
        return None

    parsed = urlparse(raw)
    if parsed.netloc.lower() not in {"github.com", "www.github.com"}:
        return None

    parts = [p for p in parsed.path.strip("/").split("/") if p]
    if len(parts) < 2:
        return None

    owner = parts[0]
    repo = parts[1][:-4] if parts[1].endswith(".git") else parts[1]
    branch = None
    subpath = None

    if len(parts) >= 4 and parts[2] in {"tree", "blob"}:
        branch = parts[3]
        if len(parts) > 4:
            subpath = "/".join(parts[4:])

    return {
        "owner": owner,
        "repo": repo,
        "clone_url": f"https://github.com/{owner}/{repo}.git",
        "web_url": f"https://github.com/{owner}/{repo}",
        "branch": branch,
        "subpath": subpath,
    }


def _rmtree_force(path: Path) -> None:
    """Remove directory tree safely on Windows even when read-only files (.git/pack) exist."""
    if not path.exists():
        return

    def _clear_ro_and_retry(func: Any, p: str, _exc: Any) -> None:
        try:
            os.chmod(p, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
            func(p)
        except OSError:
            pass

    params = inspect.signature(shutil.rmtree).parameters
    if "onexc" in params:
        shutil.rmtree(path, onexc=_clear_ro_and_retry)
    else:
        shutil.rmtree(path, onerror=_clear_ro_and_retry)


def _file_sha256_short(path: Path, length: int = 16) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(COPY_CHUNK_SIZE)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()[:length]


def _copy_bounded(
    src: Any,
    dst: Any,
    remaining_bytes: int,
    *,
    archive_size: int | None = None,
    already_streamed: int = 0,
    kind: str = "archive",
) -> int:
    """Stream-copy bytes while strictly enforcing hard byte and decompression-ratio limits."""
    written = 0
    while True:
        to_read = min(COPY_CHUNK_SIZE, remaining_bytes - written + 1)
        if to_read <= 0:
            raise ValueError(f"Uncompressed size exceeds {MAX_ARCHIVE_BYTES} bytes limit.")
        chunk = src.read(to_read)
        if not chunk:
            break
        written += len(chunk)
        if written > remaining_bytes:
            raise ValueError(f"Uncompressed size exceeds {MAX_ARCHIVE_BYTES} bytes limit.")
        total_out = already_streamed + written
        if archive_size and total_out > 10 * 1024 * 1024 and (total_out / archive_size) > MAX_ARCHIVE_RATIO:
            raise ValueError(f"Blocked suspected {kind} bomb (expansion ratio > {MAX_ARCHIVE_RATIO}x).")
        dst.write(chunk)
    return written


def _safe_extract_zip(archive_path: Path, dest_dir: Path) -> list[str]:
    warnings: list[str] = []
    dest_real = os.path.realpath(dest_dir)
    archive_size = max(1, archive_path.stat().st_size)
    streamed_bytes = 0

    with zipfile.ZipFile(archive_path, "r") as zf:
        infos = zf.infolist()
        if len(infos) > MAX_ARCHIVE_FILES:
            raise ValueError(f"Archive has {len(infos)} entries, exceeding limit {MAX_ARCHIVE_FILES}.")

        declared_total = 0
        for info in infos:
            declared_total += max(0, info.file_size)
            if declared_total > MAX_ARCHIVE_BYTES:
                raise ValueError(f"Uncompressed size exceeds {MAX_ARCHIVE_BYTES} bytes limit.")

            # Guard against BZIP2/LZMA spoofed-header decompression bombs (CPython buffers full block)
            if not info.is_dir() and info.compress_type in (zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA):
                raise ValueError(
                    f"Blocked unsupported BZIP2/LZMA zip entry '{info.filename}' (unsafe decompression memory amplification)."
                )

            # Detect symlinks inside zip (Unix mode 0o120000 in upper 16 bits)
            mode = (info.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                warnings.append(f"Skipped symlink entry: {info.filename}")
                continue

            if not info.filename or info.filename.startswith(("/", "\\")):
                raise ValueError(f"Blocked Zip Slip absolute path: {info.filename}")

            normalized = info.filename.replace("\\", "/")
            if re.match(r"^[A-Za-z]:", normalized):
                raise ValueError(f"Blocked Zip Slip drive-letter path: {info.filename}")
            target = os.path.realpath(os.path.join(dest_real, normalized))
            if not _is_within(dest_real, target, allow_equal=info.is_dir()):
                raise ValueError(f"Blocked Zip Slip path traversal: {info.filename}")

            if info.is_dir():
                os.makedirs(target, exist_ok=True)
            else:
                os.makedirs(os.path.dirname(target), exist_ok=True)
                remaining = MAX_ARCHIVE_BYTES - streamed_bytes
                with zf.open(info, "r") as src, open(target, "wb") as dst:
                    written = _copy_bounded(
                        src, dst, remaining, archive_size=archive_size, already_streamed=streamed_bytes, kind="zip"
                    )
                streamed_bytes += written
                if streamed_bytes > MAX_ARCHIVE_BYTES:
                    raise ValueError(f"Uncompressed size exceeds {MAX_ARCHIVE_BYTES} bytes limit.")

    return warnings


def _safe_extract_tar(archive_path: Path, dest_dir: Path) -> list[str]:
    warnings: list[str] = []
    dest_real = os.path.realpath(dest_dir)
    archive_size = max(1, archive_path.stat().st_size)
    streamed_bytes = 0
    file_count = 0

    with tarfile.open(archive_path, "r:*") as tf:
        # Stream members iteratively instead of tf.getmembers() to avoid header-flood RAM exhaustion
        while True:
            member = tf.next()
            if member is None:
                break
            file_count += 1
            if file_count > MAX_ARCHIVE_FILES:
                raise ValueError(f"Archive exceeds {MAX_ARCHIVE_FILES} entries limit.")

            if member.issym() or member.islnk():
                warnings.append(f"Skipped link entry: {member.name}")
                continue
            if not (member.isdir() or member.isfile()):
                warnings.append(f"Skipped special tar entry: {member.name}")
                continue

            if member.size > MAX_ARCHIVE_BYTES or (streamed_bytes + max(0, member.size)) > MAX_ARCHIVE_BYTES:
                raise ValueError(f"Uncompressed size exceeds {MAX_ARCHIVE_BYTES} bytes limit.")

            normalized = member.name.replace("\\", "/")
            if normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
                raise ValueError(f"Blocked Tar Slip absolute/drive path: {member.name}")

            target = os.path.realpath(os.path.join(dest_real, normalized))
            if not _is_within(dest_real, target, allow_equal=member.isdir()):
                raise ValueError(f"Blocked Tar Slip path traversal: {member.name}")

            if member.isdir():
                os.makedirs(target, exist_ok=True)
            elif member.isfile():
                os.makedirs(os.path.dirname(target), exist_ok=True)
                f = tf.extractfile(member)
                if f is not None:
                    remaining = MAX_ARCHIVE_BYTES - streamed_bytes
                    with f, open(target, "wb") as dst:
                        written = _copy_bounded(
                            f, dst, remaining, archive_size=archive_size, already_streamed=streamed_bytes, kind="tar"
                        )
                    streamed_bytes += written

    return warnings


def _unwrap_single_root(root: Path) -> Path:
    entries = [p for p in root.iterdir() if p.name != "__MACOSX"]
    if len(entries) == 1 and entries[0].is_dir():
        return entries[0]
    return root


def _run_git(args: list[str], cwd: Path | None = None, timeout: int = 300) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
    )


def collect_git_meta(repo_dir: Path) -> dict[str, Any]:
    if not (repo_dir / ".git").exists():
        return {}
    meta: dict[str, Any] = {}
    try:
        branch_res = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], cwd=repo_dir)
        if branch_res.returncode == 0:
            meta["branch"] = branch_res.stdout.strip()

        sha_res = _run_git(["rev-parse", "HEAD"], cwd=repo_dir)
        if sha_res.returncode == 0:
            meta["commit_sha"] = sha_res.stdout.strip()

        log_res = _run_git(
            ["log", "-n", "15", "--date=iso-strict", "--format=%H|%ad|%an|%s"],
            cwd=repo_dir,
        )
        if log_res.returncode == 0:
            commits = []
            authors: Counter[str] = Counter()
            for line in log_res.stdout.splitlines():
                parts = line.split("|", 3)
                if len(parts) == 4:
                    commits.append({
                        "sha": parts[0][:10],
                        "date": parts[1],
                        "author": parts[2],
                        "subject": parts[3],
                    })
                    authors[parts[2]] += 1
            meta["recent_commits"] = commits
            meta["sampled_commit_count"] = len(commits)
            meta["sampled_authors"] = dict(authors)
            if commits:
                meta["latest_commit_date"] = commits[0]["date"]

        count_res = _run_git(["rev-list", "--count", "HEAD"], cwd=repo_dir)
        if count_res.returncode == 0 and count_res.stdout.strip().isdigit():
            meta["local_commit_count"] = int(count_res.stdout.strip())

        shallow_res = _run_git(["rev-parse", "--is-shallow-repository"], cwd=repo_dir)
        if shallow_res.returncode == 0:
            meta["is_shallow"] = shallow_res.stdout.strip() == "true"
    except FileNotFoundError:
        meta["warning"] = "git executable not found; skipped git metadata collection"
    except Exception as exc:
        meta["warning"] = f"git metadata collection error: {exc}"

    return meta


def build_tree(root: Path, max_depth: int = 3, max_entries: int = 200) -> list[str]:
    lines: list[str] = []
    count = 0

    def walk(current: Path, depth: int) -> None:
        nonlocal count
        if depth > max_depth or count >= max_entries:
            return
        try:
            entries = sorted(current.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except OSError:
            return
        for entry in entries:
            if entry.name in SKIP_DIRS:
                continue
            if count >= max_entries:
                lines.append("... (tree truncated)")
                return
            rel = entry.relative_to(root).as_posix()
            suffix = "/" if entry.is_dir() else ""
            lines.append(f"{'  ' * (depth - 1)}{rel}{suffix}")
            count += 1
            if entry.is_dir():
                walk(entry, depth + 1)

    walk(root, 1)
    return lines


def inspect_directory(source_dir: Path) -> dict[str, Any]:
    ext_counts: Counter[str] = Counter()
    ext_bytes: Counter[str] = Counter()
    all_files: list[tuple[str, int]] = []
    key_files: list[str] = []
    skill_md_files: list[str] = []
    workflow_files: list[str] = []

    code_files = 0
    doc_files = 0
    config_files = 0
    total_bytes = 0
    research_hits = 0

    for dirpath, dirnames, filenames in os.walk(source_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        rel_dir = Path(dirpath).relative_to(source_dir)
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            rel_path = (rel_dir / fname).as_posix() if str(rel_dir) != "." else fname
            try:
                size = fpath.stat().st_size
            except OSError:
                size = 0
            total_bytes += size
            all_files.append((rel_path, size))

            ext = fpath.suffix.lower() or "<no_ext>"
            ext_counts[ext] += 1
            ext_bytes[ext] += size

            if ext in CODE_EXTS:
                code_files += 1
            elif ext in DOC_EXTS:
                doc_files += 1
            elif ext in CONFIG_EXTS:
                config_files += 1

            lower_name = fname.lower()
            if lower_name in KEY_FILENAMES and len(rel_path.split("/")) <= 3:
                key_files.append(rel_path)
            if lower_name == "skill.md":
                skill_md_files.append(rel_path)
            if rel_path.startswith(".github/workflows/"):
                workflow_files.append(rel_path)
            if lower_name == "citation.cff" or RESEARCH_HINT_RE.search(rel_path):
                research_hits += 1

    largest_files = [
        {"path": p, "bytes": s}
        for p, s in sorted(all_files, key=lambda x: x[1], reverse=True)[:20]
    ]

    # Infer v2 archetype (4 broad archetypes aligned with SKILL.md & hype-patterns.md)
    signals: list[str] = []
    has_skill = len(skill_md_files) > 0
    has_manifest = any(
        Path(k).name.lower() in {"package.json", "pyproject.toml", "setup.py", "cargo.toml", "go.mod", "pom.xml"}
        for k in key_files
    )
    has_citation = any(Path(k).name.lower() == "citation.cff" for k in key_files)

    if has_skill:
        signals.append(f"Found SKILL.md ({len(skill_md_files)})")
    if has_manifest:
        signals.append("Found package/build manifest")
    if has_citation or research_hits >= 3:
        signals.append(f"Research/eval indicators (citation={has_citation}, hits={research_hits})")
    signals.append(f"code_files={code_files}, doc_files={doc_files}, config_files={config_files}")

    if has_skill and not has_manifest and code_files <= 10:
        archetype = "agent_skill"
    elif (has_citation or research_hits >= 5) and code_files > 5:
        archetype = "research_framework"
    elif has_skill and (has_manifest or code_files > 10):
        archetype = "agent_skill"
        signals.append("Secondary archetype candidate: tool_or_app")
    elif code_files <= 5 and not has_manifest:
        archetype = "wrapper_or_demo"
    else:
        archetype = "tool_or_app"

    return {
        "inferred_archetype": archetype,
        "archetype_signals": signals,
        "total_files": len(all_files),
        "total_bytes": total_bytes,
        "file_type_counts": {
            "code": code_files,
            "docs": doc_files,
            "config": config_files,
            "other": max(0, len(all_files) - code_files - doc_files - config_files),
        },
        "extensions_top15": dict(ext_counts.most_common(15)),
        "extension_bytes_top10": dict(ext_bytes.most_common(10)),
        "key_files": sorted(set(key_files)),
        "skill_md_files": sorted(skill_md_files),
        "workflow_files": sorted(workflow_files),
        "largest_files": largest_files,
        "directory_tree": build_tree(source_dir),
    }


def sanitize_slug(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", text.strip()).strip("-")
    return slug[:80] or "target"


def main() -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Ingest a GitHub repo, archive, or local dir for anti-hype auditing.")
    parser.add_argument("--target", required=True, help="GitHub URL, local archive (.zip/.skill/.tar.gz), or local directory")
    parser.add_argument("--out", help="Output working directory (defaults to a fresh temp dir)")
    parser.add_argument("--ref", help="Optional git branch/tag override")
    parser.add_argument("--depth", type=int, default=1, help="Git shallow clone depth (default: 1 for fast ingestion)")
    parser.add_argument("--timeout", type=int, default=300, help="Git clone timeout in seconds (default: 300)")
    parser.add_argument("--copy-local", action="store_true", help="Copy local directory into working dir instead of referencing in-place")
    args = parser.parse_args()

    target = args.target.strip()
    gh = parse_github_url(target)

    if args.out:
        work_dir = Path(args.out).resolve()
        work_dir.mkdir(parents=True, exist_ok=True)
    else:
        slug = sanitize_slug(f"{gh['owner']}-{gh['repo']}" if gh else Path(target).stem)
        work_dir = Path(tempfile.mkdtemp(prefix=f"anti-hype-{slug}-")).resolve()

    result: dict[str, Any] = {
        "status": "ok",
        "target_raw": target,
        "work_dir": str(work_dir),
        "warnings": [],
    }

    try:
        if gh:
            result["source_type"] = "github"
            result["github"] = gh
            branch = args.ref or gh["branch"]
            tkey = f"github:{gh['owner'].lower()}/{gh['repo'].lower()}"
            if branch:
                tkey += f"@{branch}"
            if gh.get("subpath"):
                tkey += f":{gh['subpath'].strip('/')}"
            result["target_key"] = tkey
            clone_dir = work_dir / "repo"
            _rmtree_force(clone_dir)

            cmd = ["clone", "--depth", str(max(1, args.depth)), "--single-branch"]
            if os.name == "nt":
                cmd = ["-c", "core.longpaths=true", *cmd]
            if branch:
                cmd.extend(["--branch", branch])
            cmd.extend([gh["clone_url"], str(clone_dir)])

            proc = _run_git(cmd, timeout=args.timeout)
            used_fallback_default = False
            if proc.returncode != 0 and branch:
                result["warnings"].append(f"Branch clone '{branch}' failed ({proc.stderr.strip()}); retrying default branch.")
                _rmtree_force(clone_dir)
                fallback_cmd = ["clone", "--depth", str(max(1, args.depth)), "--single-branch", gh["clone_url"], str(clone_dir)]
                if os.name == "nt":
                    fallback_cmd = ["-c", "core.longpaths=true", *fallback_cmd]
                proc = _run_git(fallback_cmd, timeout=args.timeout)
                used_fallback_default = True

            if proc.returncode != 0:
                result["status"] = "error"
                result["error"] = f"git clone failed: {proc.stderr.strip() or proc.stdout.strip()}"
                result["hint"] = "If blocked by sandbox network restriction, retry with network access enabled or provide a local zip."
                out_json = work_dir / "inventory.json"
                out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
                print(json.dumps(result, ensure_ascii=False, indent=2))
                return 2

            source_dir = clone_dir
            if gh.get("subpath") and not used_fallback_default:
                clone_real = os.path.realpath(clone_dir)
                cand_real = os.path.realpath(os.path.join(clone_real, gh["subpath"]))
                if not _is_within(clone_real, cand_real, allow_equal=True):
                    raise ValueError(f"Blocked GitHub subpath traversal: {gh['subpath']}")
                candidate = Path(cand_real)
                if candidate.exists():
                    source_dir = candidate if candidate.is_dir() else candidate.parent
                else:
                    result["warnings"].append(f"Subpath '{gh['subpath']}' not found in cloned repo; auditing repo root.")
            elif gh.get("subpath") and used_fallback_default:
                result["warnings"].append(
                    f"Skipped subpath '{gh['subpath']}' because branch '{branch}' fell back to default branch."
                )

            result["git_meta"] = collect_git_meta(clone_dir)
            result["source_dir"] = str(source_dir)
            result["repo_root"] = str(clone_dir)

        elif target.startswith(("http://", "https://", "git@")):
            raise ValueError(
                f"Unsupported remote URL host: {target}. Currently supported remote host: github.com (or pass a local clone/archive)."
            )

        else:
            local_path = Path(target).expanduser().resolve()
            if not local_path.exists():
                raise FileNotFoundError(f"Target path does not exist: {local_path}")

            if local_path.is_file():
                extract_dir = work_dir / "extracted"
                _rmtree_force(extract_dir)
                extract_dir.mkdir(parents=True, exist_ok=True)

                lname = local_path.name.lower()
                try:
                    if lname.endswith((".zip", ".skill")):
                        result["source_type"] = "archive_zip"
                        result["warnings"].extend(_safe_extract_zip(local_path, extract_dir))
                    elif lname.endswith((".tar.gz", ".tgz", ".tar", ".tar.bz2", ".tar.xz")):
                        result["source_type"] = "archive_tar"
                        result["warnings"].extend(_safe_extract_tar(local_path, extract_dir))
                    else:
                        raise ValueError(
                            f"Unsupported file format: {local_path.name}. "
                            "Supported: .zip, .skill, .tar.gz, .tgz, .tar, .tar.bz2, .tar.xz"
                        )
                except Exception:
                    _rmtree_force(extract_dir)
                    raise

                source_dir = _unwrap_single_root(extract_dir)
                result["source_dir"] = str(source_dir)
                result["target_key"] = f"archive:{sanitize_slug(local_path.stem).lower()}"
                result["content_sha256"] = _file_sha256_short(local_path)
                result["git_meta"] = collect_git_meta(source_dir)

            elif local_path.is_dir():
                result["source_type"] = "local_dir"
                if args.copy_local:
                    copy_dir = work_dir / "source"
                    _rmtree_force(copy_dir)
                    shutil.copytree(
                        local_path,
                        copy_dir,
                        symlinks=True,
                        ignore=lambda _d, names: [n for n in names if n in SKIP_DIRS],
                    )
                    source_dir = copy_dir
                else:
                    source_dir = local_path
                result["source_dir"] = str(source_dir)
                result["target_key"] = f"local:{sanitize_slug(local_path.name).lower()}"
                result["git_meta"] = collect_git_meta(local_path)
            else:
                raise ValueError(f"Unsupported target: {target}")

        result["inventory"] = inspect_directory(Path(result["source_dir"]))

    except Exception as exc:
        result["status"] = "error"
        result["error"] = str(exc)
        out_json = work_dir / "inventory.json"
        out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1

    out_json = work_dir / "inventory.json"
    out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
