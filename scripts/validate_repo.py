#!/usr/bin/env python3
"""Validate Zach-Skills repository layout, metadata, exposure, hygiene, and skill tests."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
TOP_KEY_RE = re.compile(r"^([A-Za-z0-9_-]+):(.*)$")
BLOCK_SCALAR_RE = re.compile(r"^[>|][+-]?(?:\s+#.*)?$")
YAML_INLINE_COMMENT_RE = re.compile(r"[ \t]+#")
YAML_NULL_LITERALS = frozenset({"null", "~"})
YAML_BOOL_LITERALS = frozenset({"true", "false"})
YAML_NUMBER_RE = re.compile(
    r"^(?:"
    r"[-+]?(?:0|[1-9][0-9]*)"
    r"|0o[0-7]+"
    r"|0x[0-9a-fA-F]+"
    r"|[-+]?(?:\.[0-9]+|[0-9]+(?:\.[0-9]*)?)(?:[eE][-+]?[0-9]+)?"
    r"|[-+]?\.(?:inf|Inf|INF)"
    r"|\.(?:nan|NaN|NAN)"
    r")$"
)
SKILLS_HEADING_RE = re.compile(r"^##\s+Skills\s*$")
SECTION_END_HEADING_RE = re.compile(r"^#{1,2}\s+")
FENCE_OPEN_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
TABLE_DELIM_RE = re.compile(r"^\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?\s*$")
CODE_OR_LINK_RE = re.compile(r"(`+).*?\1|\[([^\]]+)\]\(([^)\s]+)\)")
SKILL_LINK_TARGET_RE = re.compile(r"^skills/([^/\s]+)/([^/\s]+)/SKILL\.md$")
PRIVACY_PATH_RE = re.compile(
    r"file:///(?:Users|home)/[A-Za-z0-9._-]+(?:/|$|[\s`'\".,;:\)\]\}>])"
    r"|(?<![A-Za-z0-9_./-])/(?:Users|home)/[A-Za-z0-9._-]+(?:/|$|[\s`'\".,;:\)\]\}>])"
    r"|[A-Za-z]:(?:\\+|/)Users(?:\\+|/)[A-Za-z0-9._-]+(?:\\+|/|$|[\s`'\".,;:\)\]\}>])"
)
YAML_RESERVED_LEADING_CHARS = frozenset({"`", "@", "&", "*", "!", "%", ","})
EXPOSURE_DIRS = (".agents/skills", ".claude/skills")
IGNORED_DIR_ENTRIES = frozenset({".DS_Store", "__pycache__"})
IGNORED_EXPOSURE_ENTRIES = frozenset({".DS_Store", ".gitkeep"})
PRIVACY_SKIP_DIRS = frozenset(
    {".git", "__pycache__", "node_modules", "out", "tmp"}
)
PRIVACY_SKIP_FILES = frozenset({".git", ".DS_Store", ".env"})
PRIVACY_SKIP_RELPATHS = frozenset({".claude/settings.local.json"})
PRIVACY_SKIP_SUFFIXES = (".pyc", ".pyo")

_NON_STRING = object()


@dataclass(frozen=True)
class ValidationResult:
    """Result summary returned by validate_repo."""

    errors: list[str]
    skill_count: int
    skill_test_suites: int


def _parse_double_quoted(raw: str) -> str | None:
    """Parse a YAML single-line double-quoted string; return None if invalid."""
    chars: list[str] = []
    idx = 1
    length = len(raw)
    escapes = {
        '"': '"',
        "\\": "\\",
        "n": "\n",
        "r": "\r",
        "t": "\t",
        "/": "/",
    }
    while idx < length:
        ch = raw[idx]
        if ch == "\\":
            idx += 1
            if idx >= length:
                return None
            esc = raw[idx]
            chars.append(escapes.get(esc, esc))
            idx += 1
            continue
        if ch == '"':
            rest_after = raw[idx + 1 :]
            if rest_after.strip() and not (
                rest_after[0] in (" ", "\t") and rest_after.lstrip(" \t").startswith("#")
            ):
                return None
            return "".join(chars)
        chars.append(ch)
        idx += 1
    return None


def _parse_single_quoted(raw: str) -> str | None:
    """Parse a YAML single-line single-quoted string; return None if invalid."""
    chars: list[str] = []
    idx = 1
    length = len(raw)
    while idx < length:
        ch = raw[idx]
        if ch == "'":
            if idx + 1 < length and raw[idx + 1] == "'":
                chars.append("'")
                idx += 2
                continue
            rest_after = raw[idx + 1 :]
            if rest_after.strip() and not (
                rest_after[0] in (" ", "\t") and rest_after.lstrip(" \t").startswith("#")
            ):
                return None
            return "".join(chars)
        chars.append(ch)
        idx += 1
    return None


def _strip_unquoted_comment(raw: str) -> str:
    """Strip an unquoted YAML comment (leading '#' or whitespace followed by '#')."""
    if raw.startswith("#"):
        return ""
    comment = YAML_INLINE_COMMENT_RE.search(raw)
    if comment:
        return raw[: comment.start()].rstrip()
    return raw


def _yaml_non_string_kind(value: str) -> str | None:
    """Return non-string YAML 1.2 Core Schema kind if unquoted value is not a string."""
    lowered = value.lower()
    if lowered in YAML_NULL_LITERALS:
        return "null"
    if lowered in YAML_BOOL_LITERALS:
        return "boolean"
    if YAML_NUMBER_RE.match(value):
        return "number"
    return None


def _fold_block_lines(lines: list[str], indicator: str) -> str:
    """Combine stripped block-scalar lines according to literal (|) or folded (>) style."""
    if indicator == "|":
        return "\n".join(lines).strip()

    paragraphs: list[str] = []
    current: list[str] = []
    for line in lines:
        if line == "":
            if current:
                paragraphs.append(" ".join(current))
                current = []
        else:
            current.append(line)
    if current:
        paragraphs.append(" ".join(current))
    return "\n".join(paragraphs).strip()


def parse_frontmatter(text: str, rel_path: str) -> tuple[dict[str, object], list[str]]:
    """Parse top-level YAML frontmatter keys from a SKILL.md document."""
    errors: list[str] = []
    lines = text.splitlines()
    if not lines or lines[0].rstrip() != "---":
        return {}, [f"{rel_path}: frontmatter must start with '---' on line 1"]

    closing_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].rstrip() == "---":
            closing_idx = idx
            break
    if closing_idx is None:
        return {}, [f"{rel_path}: missing closing '---' frontmatter delimiter"]

    fm_lines = lines[1:closing_idx]
    fields: dict[str, object] = {}
    idx = 0

    while idx < len(fm_lines):
        line = fm_lines[idx]
        lineno = idx + 2
        if not line.strip() or line.lstrip().startswith("#"):
            idx += 1
            continue

        if line[0] in (" ", "\t"):
            errors.append(f"{rel_path}:{lineno}: unexpected indentation in frontmatter")
            idx += 1
            continue

        match = TOP_KEY_RE.match(line)
        if not match:
            errors.append(f"{rel_path}:{lineno}: invalid frontmatter line '{line}'")
            idx += 1
            continue

        key, rest = match.group(1), match.group(2)
        if rest and rest[0] not in (" ", "\t"):
            errors.append(
                f"{rel_path}:{lineno}: missing whitespace after ':' for key '{key}'"
            )
            idx += 1
            continue

        if key in fields:
            errors.append(f"{rel_path}:{lineno}: duplicate frontmatter key '{key}'")

        raw_value = rest.strip()

        if BLOCK_SCALAR_RE.match(raw_value):
            indicator = raw_value[0]
            idx += 1
            block_raw: list[tuple[int, str]] = []
            while idx < len(fm_lines):
                sub = fm_lines[idx]
                if not sub.strip():
                    block_raw.append((idx + 2, ""))
                    idx += 1
                    continue
                if sub[0] in (" ", "\t"):
                    block_raw.append((idx + 2, sub))
                    idx += 1
                    continue
                break

            non_blank = [(ln, s) for ln, s in block_raw if s != ""]
            if not non_blank:
                fields[key] = ""
                continue

            first_ln, first_line = non_blank[0]
            if first_line.startswith("\t"):
                errors.append(
                    f"{rel_path}:{first_ln}: tab indentation is not allowed in YAML block scalar for '{key}'"
                )
                fields[key] = _NON_STRING
                continue

            base_indent = len(first_line) - len(first_line.lstrip(" "))
            stripped_lines: list[str] = []
            bad_indent = False
            for ln, sub in block_raw:
                if sub == "":
                    stripped_lines.append("")
                    continue
                if sub.startswith("\t"):
                    errors.append(
                        f"{rel_path}:{ln}: tab indentation is not allowed in YAML block scalar for '{key}'"
                    )
                    bad_indent = True
                    continue
                indent = len(sub) - len(sub.lstrip(" "))
                if indent < base_indent:
                    errors.append(
                        f"{rel_path}:{ln}: inconsistent indentation in YAML block scalar for '{key}'"
                    )
                    bad_indent = True
                    continue
                stripped_lines.append(sub[base_indent:])

            fields[key] = (
                _NON_STRING
                if bad_indent
                else _fold_block_lines(stripped_lines, indicator)
            )
            continue

        if raw_value == "" or raw_value.startswith("#"):
            idx += 1
            has_children = False
            while idx < len(fm_lines):
                sub = fm_lines[idx]
                if not sub.strip():
                    idx += 1
                    continue
                if sub[0] in (" ", "\t"):
                    has_children = True
                    idx += 1
                    continue
                break
            fields[key] = _NON_STRING if has_children else ""
            continue

        if raw_value.startswith('"'):
            parsed = _parse_double_quoted(raw_value)
            if parsed is None:
                errors.append(
                    f"{rel_path}:{lineno}: invalid double-quoted value for '{key}'"
                )
                fields[key] = _NON_STRING
            else:
                fields[key] = parsed
            idx += 1
            continue

        if raw_value.startswith("'"):
            parsed = _parse_single_quoted(raw_value)
            if parsed is None:
                errors.append(
                    f"{rel_path}:{lineno}: invalid single-quoted value for '{key}'"
                )
                fields[key] = _NON_STRING
            else:
                fields[key] = parsed
            idx += 1
            continue

        cleaned = _strip_unquoted_comment(raw_value)
        if not cleaned:
            fields[key] = ""
            idx += 1
            continue

        if key in ("name", "description"):
            non_str_kind = _yaml_non_string_kind(cleaned)
            if non_str_kind is not None:
                errors.append(
                    f"{rel_path}:{lineno}: '{key}' must be a non-empty string, "
                    f"not YAML {non_str_kind} ({cleaned!r})"
                )
                fields[key] = _NON_STRING
                idx += 1
                continue

        if key == "description" and (
            ": " in cleaned or ":\t" in cleaned or cleaned.endswith(":")
        ):
            errors.append(
                f"{rel_path}:{lineno}: unquoted single-line description contains ': ' "
                f"(quote the string or use a YAML block scalar)"
            )
            fields[key] = _NON_STRING
            idx += 1
            continue

        if key in ("name", "description") and cleaned[0] in YAML_RESERVED_LEADING_CHARS:
            errors.append(
                f"{rel_path}:{lineno}: unquoted '{key}' starts with reserved YAML indicator {cleaned[0]!r}"
            )
            fields[key] = _NON_STRING
            idx += 1
            continue

        if key in ("name", "description") and cleaned[0] in ("[", "{"):
            errors.append(
                f"{rel_path}:{lineno}: '{key}' must be a scalar string, not a YAML collection"
            )
            fields[key] = _NON_STRING
            idx += 1
            continue

        fields[key] = cleaned
        idx += 1

    return fields, errors


def _validate_skills_layout_and_frontmatter(
    root: Path, errors: list[str]
) -> dict[tuple[str, str], Path]:
    """Validate skills/ directory layout and SKILL.md frontmatter; return active skills."""
    skills_dir = root / "skills"
    active_skills: dict[tuple[str, str], Path] = {}

    if not skills_dir.is_dir():
        errors.append("skills/ directory is missing")
        return active_skills

    # Check empty directories and SKILL.md depth across skills/
    for dirpath_str, dirnames, filenames in os.walk(skills_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIR_ENTRIES)
        current_dir = Path(dirpath_str)
        meaningful_files = [f for f in filenames if f not in IGNORED_DIR_ENTRIES]

        if current_dir != skills_dir and not dirnames and not meaningful_files:
            rel_dir = current_dir.relative_to(root).as_posix()
            errors.append(f"{rel_dir}/: empty directory under skills/")

        if "SKILL.md" in filenames:
            skill_md = current_dir / "SKILL.md"
            rel_from_skills = skill_md.relative_to(skills_dir)
            parts = rel_from_skills.parts
            if len(parts) != 3:
                errors.append(
                    f"skills/{rel_from_skills.as_posix()}: SKILL.md must be at exact depth "
                    "skills/<domain>/<skill-name>/SKILL.md"
                )
            else:
                domain, skill_name, _ = parts
                active_skills[(domain, skill_name)] = skill_md

    # Check every skills/<domain>/<skill-name>/ directory contains SKILL.md
    for domain_entry in sorted(skills_dir.iterdir(), key=lambda p: p.name):
        if domain_entry.name in IGNORED_DIR_ENTRIES or not domain_entry.is_dir():
            continue
        for skill_entry in sorted(domain_entry.iterdir(), key=lambda p: p.name):
            if skill_entry.name in IGNORED_DIR_ENTRIES or not skill_entry.is_dir():
                continue
            if not (skill_entry / "SKILL.md").is_file():
                rel_skill = skill_entry.relative_to(root).as_posix()
                errors.append(f"{rel_skill}/: missing required SKILL.md")

    # Detect duplicate skill names across domains (flat symlinks require unique names)
    seen_names: dict[str, str] = {}
    for domain, skill_name in sorted(active_skills):
        if skill_name in seen_names:
            errors.append(
                f"duplicate skill name '{skill_name}' in domains "
                f"'{seen_names[skill_name]}' and '{domain}'"
            )
        else:
            seen_names[skill_name] = domain

    # Validate frontmatter of every active SKILL.md
    for (domain, skill_name), skill_md in sorted(active_skills.items()):
        rel_path = f"skills/{domain}/{skill_name}/SKILL.md"
        try:
            content = skill_md.read_text(encoding="utf-8")
        except OSError as exc:
            errors.append(f"{rel_path}: failed to read file: {exc}")
            continue

        fields, fm_errors = parse_frontmatter(content, rel_path)
        errors.extend(fm_errors)
        if not fields and fm_errors:
            continue

        raw_name = fields.get("name")
        if raw_name is None:
            errors.append(f"{rel_path}: frontmatter missing required 'name' field")
        elif raw_name is _NON_STRING:
            errors.append(f"{rel_path}: frontmatter 'name' must be a non-empty string")
        else:
            assert isinstance(raw_name, str)
            if not raw_name:
                errors.append(f"{rel_path}: frontmatter 'name' must be non-empty")
            else:
                if not NAME_RE.match(raw_name):
                    errors.append(
                        f"{rel_path}: frontmatter 'name' ({raw_name!r}) must match "
                        "^[a-z0-9]+(-[a-z0-9]+)*$"
                    )
                if raw_name != skill_name:
                    errors.append(
                        f"{rel_path}: frontmatter 'name' ({raw_name!r}) does not match "
                        f"directory name ({skill_name!r})"
                    )

        raw_desc = fields.get("description")
        if raw_desc is None:
            errors.append(
                f"{rel_path}: frontmatter missing required 'description' field"
            )
        elif raw_desc is _NON_STRING:
            # Specific syntax error already recorded by parse_frontmatter unless nested block
            if not any("description" in err for err in fm_errors):
                errors.append(
                    f"{rel_path}: frontmatter 'description' must be a non-empty string"
                )
        else:
            assert isinstance(raw_desc, str)
            if not raw_desc.strip():
                errors.append(
                    f"{rel_path}: frontmatter 'description' must be non-empty"
                )

    return active_skills


def _extract_skills_section(readme_text: str) -> list[str] | None:
    """Return lines inside the top-level '## Skills' section, excluding fenced code blocks."""
    fence_char: str | None = None
    fence_len = 0
    in_skills = False
    collected: list[str] = []

    for line in readme_text.splitlines():
        if fence_char is not None:
            stripped = line.strip()
            if (
                len(stripped) >= fence_len
                and set(stripped) == {fence_char}
            ):
                fence_char = None
                fence_len = 0
            continue

        fence_match = FENCE_OPEN_RE.match(line)
        if fence_match:
            marker, info = fence_match.group(1), fence_match.group(2)
            # CommonMark forbids backticks in a backtick fence info string.
            if marker[0] != "`" or "`" not in info:
                fence_char = marker[0]
                fence_len = len(marker)
                continue

        if not in_skills:
            if SKILLS_HEADING_RE.match(line):
                in_skills = True
            continue
        if SECTION_END_HEADING_RE.match(line):
            break
        collected.append(line)

    return collected if in_skills else None


def _split_table_cells(line: str) -> list[str]:
    """Split a GFM pipe table row into cells, stripping optional outer pipes."""
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|") and not stripped.endswith("\\|"):
        stripped = stripped[:-1]
    return re.split(r"(?<!\\)\|", stripped)


def _iter_table_body_rows(lines: list[str]) -> list[str]:
    """Extract body rows from well-formed GFM pipe tables in lines."""
    body_rows: list[str] = []
    idx = 0
    total = len(lines)

    while idx + 1 < total:
        header = lines[idx]
        delim = lines[idx + 1]
        if (
            "|" in header
            and "|" in delim
            and TABLE_DELIM_RE.match(delim)
            and len(_split_table_cells(header)) == len(_split_table_cells(delim))
        ):
            idx += 2
            while idx < total:
                row = lines[idx]
                if not row.strip() or row.lstrip().startswith("#") or "|" not in row:
                    break
                body_rows.append(row)
                idx += 1
            continue
        idx += 1

    return body_rows


def _validate_readme_inventory(
    root: Path, active_skills: dict[tuple[str, str], Path], errors: list[str]
) -> None:
    """Verify bidirectional sync between active skills and the README.md Skills tables."""
    readme_path = root / "README.md"
    if not readme_path.is_file():
        errors.append("README.md is missing")
        return

    readme_text = readme_path.read_text(encoding="utf-8")
    section_lines = _extract_skills_section(readme_text)
    if section_lines is None:
        errors.append("README.md missing '## Skills' section")
        return

    readme_refs: set[tuple[str, str]] = set()
    for line in _iter_table_body_rows(section_lines):
        for match in CODE_OR_LINK_RE.finditer(line):
            if match.group(1) is not None:
                continue
            raw_target = match.group(3).strip("<>")
            normalized = raw_target[2:] if raw_target.startswith("./") else raw_target
            if "<" in normalized or ">" in normalized:
                continue
            if normalized.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_match = SKILL_LINK_TARGET_RE.fullmatch(normalized)
            if target_match:
                readme_refs.add((target_match.group(1), target_match.group(2)))
            elif normalized.startswith("skills/") or "SKILL.md" in normalized:
                errors.append(
                    f"README.md Skills table has invalid skill link target '{raw_target}'"
                )

    active_keys = set(active_skills.keys())

    for domain, name in sorted(active_keys - readme_refs):
        errors.append(f"README.md missing entry for skills/{domain}/{name}/SKILL.md")

    for domain, name in sorted(readme_refs - active_keys):
        errors.append(
            f"README.md references non-existent skill skills/{domain}/{name}/SKILL.md"
        )


def _validate_exposure_symlinks(
    root: Path, active_skills: dict[tuple[str, str], Path], errors: list[str]
) -> None:
    """Verify bidirectional flat symlinks under .agents/skills and .claude/skills."""
    active_by_name: dict[str, str] = {}
    for domain, name in sorted(active_skills):
        active_by_name.setdefault(name, domain)

    for exp_rel in EXPOSURE_DIRS:
        exp_dir = root / exp_rel
        if not exp_dir.is_dir():
            errors.append(f"{exp_rel}/ directory is missing")
            continue

        for name, domain in sorted(active_by_name.items()):
            link_path = exp_dir / name
            expected_target = f"../../skills/{domain}/{name}"
            if not link_path.is_symlink():
                if link_path.exists():
                    errors.append(
                        f"{exp_rel}/{name}: expected symlink to '{expected_target}', "
                        "found non-symlink entry"
                    )
                else:
                    errors.append(
                        f"{exp_rel}/{name}: missing symlink (expected '{expected_target}')"
                    )
            else:
                actual = os.readlink(link_path)
                if actual != expected_target:
                    errors.append(
                        f"{exp_rel}/{name}: points to '{actual}', expected '{expected_target}'"
                    )

        for entry in sorted(exp_dir.iterdir(), key=lambda p: p.name):
            if entry.name in IGNORED_EXPOSURE_ENTRIES:
                continue
            if not entry.is_symlink():
                if entry.name not in active_by_name:
                    errors.append(
                        f"{exp_rel}/{entry.name}: non-symlink entry is not allowed"
                    )
                continue
            if entry.name not in active_by_name:
                actual = os.readlink(entry)
                errors.append(
                    f"{exp_rel}/{entry.name}: orphan symlink (points to '{actual}')"
                )


def _git_committable_files(root: Path) -> list[Path] | None:
    """Return tracked and non-ignored untracked files via git, or None if not a usable git repo."""
    if not (root / ".git").exists():
        return None
    try:
        proc = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=str(root),
            capture_output=True,
            check=False,
        )
    except OSError:
        return None
    if proc.returncode != 0:
        return None

    files: list[Path] = []
    seen: set[Path] = set()
    for raw_rel in proc.stdout.split(b"\x00"):
        if not raw_rel:
            continue
        candidate = root / raw_rel.decode("utf-8", errors="surrogateescape")
        if candidate in seen or candidate.is_symlink() or not candidate.is_file():
            continue
        seen.add(candidate)
        files.append(candidate)
    return sorted(files)


def _is_fallback_ignored_file(rel_posix: str, fname: str) -> bool:
    """Return True for local/ignored files skipped when git ls-files is unavailable."""
    if fname in PRIVACY_SKIP_FILES or fname.endswith(PRIVACY_SKIP_SUFFIXES):
        return True
    if fname.startswith(".env.") and fname != ".env.example":
        return True
    if rel_posix in PRIVACY_SKIP_RELPATHS:
        return True
    return False


def _iter_privacy_scan_files(root: Path) -> list[Path]:
    """Return sorted list of committable files subject to hardcoded user-path scanning."""
    git_files = _git_committable_files(root)
    if git_files is not None:
        return git_files

    files: list[Path] = []
    for dirpath_str, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in PRIVACY_SKIP_DIRS)
        current_dir = Path(dirpath_str)
        for fname in sorted(filenames):
            candidate = current_dir / fname
            if candidate.is_symlink():
                continue
            rel_posix = candidate.relative_to(root).as_posix()
            if _is_fallback_ignored_file(rel_posix, fname):
                continue
            files.append(candidate)

    return files


def _validate_privacy_paths(root: Path, errors: list[str]) -> None:
    """Fail if public documentation, templates, or skills contain machine user paths."""
    for file_path in _iter_privacy_scan_files(root):
        try:
            raw = file_path.read_bytes()
        except OSError as exc:
            rel = file_path.relative_to(root).as_posix()
            errors.append(f"{rel}: failed to read file during privacy scan: {exc}")
            continue
        if b"\x00" in raw:
            continue

        rel = file_path.relative_to(root).as_posix()
        text = raw.decode("utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), start=1):
            match = PRIVACY_PATH_RE.search(line)
            if match:
                errors.append(
                    f"{rel}:{lineno}: hardcoded machine user path '{match.group(0)}'"
                )


def _run_skill_tests(
    root: Path, active_skills: dict[tuple[str, str], Path], errors: list[str]
) -> int:
    """Run optional unittest suites under skills/<domain>/<name>/tests/."""
    suites_run = 0
    for domain, name in sorted(active_skills):
        tests_dir = root / "skills" / domain / name / "tests"
        if not tests_dir.is_dir():
            continue
        if not any(tests_dir.rglob("test_*.py")):
            continue
        suites_run += 1
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "unittest",
                "discover",
                "-s",
                str(tests_dir),
                "-p",
                "test_*.py",
            ],
            cwd=str(root),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0 or "Ran 0 tests" in (proc.stderr or ""):
            rel_tests = f"skills/{domain}/{name}/tests"
            detail = (proc.stderr or proc.stdout).strip()
            errors.append(f"{rel_tests}: unit tests failed\n{detail}")
    return suites_run


def validate_repo(root: Path) -> ValidationResult:
    """Run all repository integrity checks against root."""
    resolved_root = root.resolve()
    errors: list[str] = []

    active_skills = _validate_skills_layout_and_frontmatter(resolved_root, errors)
    _validate_readme_inventory(resolved_root, active_skills, errors)
    _validate_exposure_symlinks(resolved_root, active_skills, errors)
    _validate_privacy_paths(resolved_root, errors)
    suites_run = _run_skill_tests(resolved_root, active_skills, errors)

    return ValidationResult(
        errors=errors,
        skill_count=len(active_skills),
        skill_test_suites=suites_run,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate skill layout, frontmatter, README inventory, symlinks, and hygiene."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root to validate (defaults to parent of scripts/).",
    )
    args = parser.parse_args(argv)

    result = validate_repo(args.root)
    if result.errors:
        print(
            f"validate_repo: FAILED ({len(result.errors)} error(s)):",
            file=sys.stderr,
        )
        for err in result.errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"validate_repo: OK ({result.skill_count} active skill(s), "
        f"{result.skill_test_suites} per-skill test suite(s) checked)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
