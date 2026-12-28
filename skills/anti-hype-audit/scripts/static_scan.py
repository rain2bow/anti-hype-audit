#!/usr/bin/env python3
"""
Deterministic static analyzer for anti-hype-audit.
Computes code/doc/test ratios, stub/TODO/mock density, safety pre-gate checks,
Skill structure integrity, dependency summaries, and objective hype signal counts.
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
}

CODE_EXTS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".cjs",
    ".go", ".rs", ".java", ".kt", ".c", ".cpp", ".cc", ".h", ".hpp",
    ".cs", ".rb", ".php", ".swift", ".scala", ".lua", ".sh", ".bash",
    ".zsh", ".ps1", ".bat", ".cmd", ".sql", ".r", ".dart", ".ex", ".exs",
    ".vue", ".svelte", ".css", ".scss", ".less", ".html", ".htm",
}

DOC_EXTS = {".md", ".mdx", ".rst", ".txt", ".adoc"}
CONFIG_EXTS = {".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".xml"}
MAX_TEXT_BYTES = 500_000  # Skip huge minified/generated files > 500KB
MAX_REGEX_LINE_LEN = 1000  # Skip regex scanning on minified single-line blobs
MINIFIED_NAME_RE = re.compile(r"\.(min|bundle|chunk)\.(js|mjs|cjs|css)$", re.IGNORECASE)

TEST_PATH_RE = re.compile(
    r"(^|/)(test|tests|__tests__|spec|specs|e2e|integration)(/|$)"
    r"|(\.test\.|\.spec\.|_test\.py$|_test\.go$|^test_.*\.py$)",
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
        r"\b(mock_response|dummy_data|fake_data|placeholder_result|hardcoded|lorem\s+ipsum)\b",
        re.IGNORECASE,
    ),
}

SAFETY_PATTERNS = [
    ("pipe_to_shell", "HIGH", re.compile(r"(curl|wget)\b[^\n|]*\|\s*(sh|bash|zsh)\b", re.IGNORECASE)),
    ("powershell_iex", "HIGH", re.compile(r"(iwr|irm|Invoke-WebRequest|Invoke-RestMethod)[^\n|]*\|\s*(iex|Invoke-Expression)", re.IGNORECASE)),
    ("destructive_rm", "HIGH", re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*\s+(/|~|\$HOME|\*)", re.IGNORECASE)),
    ("base64_exec", "HIGH", re.compile(r"base64\s+(-d|--decode)[^\n]*\|\s*(sh|bash|python|node)", re.IGNORECASE)),
    ("eval_exec", "MEDIUM", re.compile(r"(?<![.\w])(eval|exec)\s*\(")),
    ("shell_true", "MEDIUM", re.compile(r"shell\s*=\s*True|os\.system\s*\(|child_process\.exec\s*\(")),
    ("hardcoded_secret", "HIGH", re.compile(r"\b(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----)")),
]

HYPE_TERMS_RE = re.compile(
    r"\b(revolutionary|game[- ]changing|next[- ]gen|production[- ]ready|enterprise[- ]grade|"
    r"autonomous|self[- ]evolving|agi|10x|100x|superhuman|magical|zero[- ]config|breakthrough|"
    r"state[- ]of[- ]the[- ]art|sota|blazingly\s+fast|unprecedented|world[- ]first|all[- ]in[- ]one)\b"
    r"|(颠覆|革命性|核弹级|天花板|吊打|秒杀|全自动|零门槛|最强|终极|生产级|企业级|黑科技)",
    re.IGNORECASE,
)

LLM_SDK_RE = re.compile(
    r"\b(openai|anthropic|@anthropic-ai/sdk|@google/generative-ai|google\.generativeai|google\.genai|"
    r"litellm|langchain|langgraph|crewai|autogen|dspy|llamaindex|ollama)\b",
    re.IGNORECASE,
)

MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def is_probably_binary(path: Path) -> bool:
    try:
        with open(path, "rb") as f:
            chunk = f.read(2048)
        return b"\x00" in chunk
    except OSError:
        return True


def read_text_safe(path: Path) -> str | None:
    try:
        if path.stat().st_size > MAX_TEXT_BYTES or is_probably_binary(path):
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def inspect_skill_md(source_dir: Path, skill_path: Path) -> dict[str, Any]:
    rel = skill_path.relative_to(source_dir).as_posix()
    text = read_text_safe(skill_path) or ""
    lines = text.splitlines()

    fm_valid = False
    fm_name = None
    fm_desc = None
    fm_issues: list[str] = []

    ALLOWED_FM_KEYS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            fm_block = parts[1]
            top_keys = set(re.findall(r"^([A-Za-z0-9_-]+):", fm_block, re.MULTILINE))
            unexpected = sorted(top_keys - ALLOWED_FM_KEYS)
            if unexpected:
                fm_issues.append(f"Unexpected top-level frontmatter key(s): {', '.join(unexpected)}")
            m_name = re.search(r"^name:\s*(.+)$", fm_block, re.MULTILINE)
            m_desc = re.search(r"^description:\s*(.+)$", fm_block, re.MULTILINE)
            if m_name:
                fm_name = m_name.group(1).strip().strip("\"'")
            else:
                fm_issues.append("Missing 'name' in YAML frontmatter")
            if m_desc:
                fm_desc = m_desc.group(1).strip().strip("\"'")
            else:
                fm_issues.append("Missing 'description' in YAML frontmatter")
            fm_valid = bool(fm_name and fm_desc and not unexpected)
        else:
            fm_issues.append("Unclosed YAML frontmatter")
    else:
        fm_issues.append("No YAML frontmatter found")

    # Check relative links inside SKILL.md (strip fenced and inline code first)
    text_no_code = re.sub(r"```[\s\S]*?```", "", text)
    text_no_code = re.sub(r"`[^`]+`", "", text_no_code)
    broken_links: list[str] = []
    valid_links: list[str] = []
    for match in MD_LINK_RE.finditer(text_no_code):
        href = match.group(1).strip().split("#", 1)[0].split("?", 1)[0]
        if not href or href.startswith(("http://", "https://", "mailto:", "file://", "#")):
            continue
        resolved = (skill_path.parent / href).resolve()
        if resolved.exists():
            valid_links.append(href)
        else:
            broken_links.append(href)

    skill_dir = skill_path.parent
    bundled_scripts = [
        p.relative_to(skill_dir).as_posix()
        for p in skill_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in {".py", ".sh", ".js", ".ts", ".ps1", ".rb"} and ".git" not in p.parts
    ]
    bundled_refs = [
        p.relative_to(skill_dir).as_posix()
        for p in skill_dir.rglob("*")
        if p.is_file() and p != skill_path and p.suffix.lower() in DOC_EXTS and ".git" not in p.parts
    ]

    return {
        "path": rel,
        "line_count": len(lines),
        "char_count": len(text),
        "frontmatter_valid": fm_valid,
        "name": fm_name,
        "description_preview": (fm_desc or "")[:200],
        "frontmatter_issues": fm_issues,
        "valid_relative_links": valid_links[:30],
        "broken_relative_links": broken_links[:30],
        "bundled_scripts": sorted(bundled_scripts),
        "bundled_references": sorted(bundled_refs),
    }


def extract_manifests(source_dir: Path) -> dict[str, Any]:
    manifests: dict[str, Any] = {}

    pkg = source_dir / "package.json"
    if pkg.exists():
        text = read_text_safe(pkg)
        if text:
            try:
                data = json.loads(text)
                manifests["package.json"] = {
                    "name": data.get("name"),
                    "version": data.get("version"),
                    "description": data.get("description"),
                    "scripts": data.get("scripts", {}),
                    "dependencies": sorted((data.get("dependencies") or {}).keys()),
                    "devDependencies": sorted((data.get("devDependencies") or {}).keys()),
                    "bin": data.get("bin"),
                }
            except json.JSONDecodeError:
                manifests["package.json"] = {"parse_error": True}

    pyproj = source_dir / "pyproject.toml"
    if pyproj.exists():
        text = read_text_safe(pyproj)
        if text:
            manifests["pyproject.toml"] = {"preview": text[:2000]}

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

    cargo = source_dir / "Cargo.toml"
    if cargo.exists():
        text = read_text_safe(cargo)
        if text:
            manifests["Cargo.toml"] = {"preview": text[:2000]}

    gomod = source_dir / "go.mod"
    if gomod.exists():
        text = read_text_safe(gomod)
        if text:
            manifests["go.mod"] = {"preview": text[:2000]}

    return manifests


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
    file_counts = Counter()

    incomplete_counts: Counter[str] = Counter()
    incomplete_samples: dict[str, list[dict[str, Any]]] = {k: [] for k in INCOMPLETE_PATTERNS}

    safety_findings: list[dict[str, Any]] = []
    llm_sdk_hits: list[str] = []
    hype_term_counts: Counter[str] = Counter()
    readme_stats: list[dict[str, Any]] = []
    skill_reports: list[dict[str, Any]] = []
    code_files_by_loc: list[dict[str, Any]] = []

    for dirpath, dirnames, filenames in os.walk(source_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        rel_dir = Path(dirpath).relative_to(source_dir)
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            rel = (rel_dir / fname).as_posix() if str(rel_dir) != "." else fname
            ext = fpath.suffix.lower()
            lower_name = fname.lower()

            if lower_name == "skill.md":
                skill_reports.append(inspect_skill_md(source_dir, fpath))

            if MINIFIED_NAME_RE.search(fname):
                file_counts["minified_or_bundle"] += 1
                continue

            is_test = bool(TEST_PATH_RE.search(rel))
            text = read_text_safe(fpath)
            if text is None:
                file_counts["binary_or_large"] += 1
                continue

            lines = text.splitlines()
            non_empty = sum(1 for ln in lines if ln.strip())
            if ext in CODE_EXTS and len(lines) > 0 and (len(text) / len(lines)) > 400:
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

                # Scan non-test code for incomplete/stub markers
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
                    if LLM_SDK_RE.search(text):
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

            # Safety pre-gate scan across code, scripts, configs, and Makefiles
            if ext in CODE_EXTS or ext in {".json", ".yml", ".yaml", ".toml"} or lower_name in {"makefile", "dockerfile"}:
                if len(safety_findings) < 40:
                    for idx, line in enumerate(lines, start=1):
                        if len(line) > MAX_REGEX_LINE_LEN:
                            continue
                        for rule_name, severity, pat in SAFETY_PATTERNS:
                            if pat.search(line):
                                if len(safety_findings) < 40:
                                    safety_findings.append({
                                        "rule": rule_name,
                                        "severity": severity,
                                        "file": rel,
                                        "line": idx,
                                        "snippet": line.strip()[:140],
                                    })

    # Check package.json lifecycle hooks for safety
    manifests = extract_manifests(source_dir)
    pkg_scripts = (manifests.get("package.json") or {}).get("scripts") or {}
    for hook in ("preinstall", "install", "postinstall", "prepare"):
        if hook in pkg_scripts:
            safety_findings.append({
                "rule": f"npm_lifecycle_{hook}",
                "severity": "MEDIUM",
                "file": "package.json",
                "line": 0,
                "snippet": f"{hook}: {pkg_scripts[hook]}"[:140],
            })

    high_risk = [f for f in safety_findings if f["severity"] == "HIGH"]
    if high_risk:
        safety_gate = "BLOCK_AUTO_RUN"
    elif safety_findings:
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
        "safety_findings": safety_findings,
    }


def main() -> int:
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
