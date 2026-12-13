"""Unit tests for scripts/validate_repo.py."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import validate_repo  # noqa: E402


def _create_skill_repo(
    root: Path,
    skills: dict[tuple[str, str], str],
    *,
    readme_extra: str = "",
    include_readme_entries: bool = True,
    create_symlinks: bool = True,
) -> None:
    """Create a minimal skill repository fixture under root."""
    (root / "skills").mkdir(parents=True, exist_ok=True)
    (root / ".agents" / "skills").mkdir(parents=True, exist_ok=True)
    (root / ".claude" / "skills").mkdir(parents=True, exist_ok=True)
    (root / "templates").mkdir(parents=True, exist_ok=True)

    readme_lines = [
        "# Test Skills",
        "",
        "Placeholder path: `skills/<domain>/<skill-name>/SKILL.md`.",
        "",
        "## Skills",
        "",
        "| Skill | Purpose |",
        "| ----- | ------- |",
    ]

    for (domain, name), content in sorted(skills.items()):
        skill_dir = root / "skills" / domain / name
        skill_dir.mkdir(parents=True, exist_ok=True)
        (skill_dir / "SKILL.md").write_text(content, encoding="utf-8")

        if include_readme_entries:
            readme_lines.append(
                f"| [`{name}`](skills/{domain}/{name}/SKILL.md) | Example skill |"
            )
        if create_symlinks:
            target = f"../../skills/{domain}/{name}"
            os.symlink(target, root / ".agents" / "skills" / name)
            os.symlink(target, root / ".claude" / "skills" / name)

    if readme_extra:
        readme_lines.append(readme_extra)

    (root / "README.md").write_text("\n".join(readme_lines) + "\n", encoding="utf-8")
    (root / "AGENTS.md").write_text("READ @README.md\n", encoding="utf-8")


class ValidateRepoTests(unittest.TestCase):
    def test_valid_single_line_and_block_scalar_descriptions(self) -> None:
        skills = {
            ("content", "plain-skill"): (
                "---\n"
                "name: plain-skill\n"
                "description: Build 1:1 product demos with deterministic rendering.\n"
                "---\n\n# Plain Skill\n"
            ),
            ("content", "quoted-double"): (
                "---\n"
                'name: "quoted-double"\n'
                'description: "Scope: build, test, and verify outputs."\n'
                "---\n\n# Quoted Double\n"
            ),
            ("content", "quoted-single"): (
                "---\n"
                "name: 'quoted-single'\n"
                "description: 'Scope: author''s guide to safe releases.'\n"
                "---\n\n# Quoted Single\n"
            ),
            ("content", "inline-comment"): (
                "---\n"
                "name: inline-comment # display name\n"
                "description: Build C# helpers # trailing comment: ok\n"
                "metadata: # extra\n"
                "  category: content\n"
                "---\n\n# Inline Comment\n"
            ),
            ("automation", "folded-strip"): (
                "---\n"
                "name: folded-strip\n"
                "description: >-\n"
                "  Step 1: gather context.\n"
                "  Step 2: verify output cleanly.\n"
                "---\n\n# Folded Strip\n"
            ),
            ("automation", "folded-default"): (
                "---\n"
                "name: folded-default\n"
                "description: >\n"
                "  Automate checks: layout, metadata, and links.\n"
                "---\n\n# Folded Default\n"
            ),
            ("research", "literal-default"): (
                "---\n"
                "name: literal-default\n"
                "description: |\n"
                "  Line one: collect notes.\n"
                "  Line two: summarize evidence.\n"
                "---\n\n# Literal Default\n"
            ),
            ("research", "literal-strip"): (
                "---\n"
                "name: literal-strip\n"
                "description: |-\n"
                "  Strict literal: keep line breaks.\n"
                "metadata:\n"
                "  category: research\n"
                "---\n\n# Literal Strip\n"
            ),
        }

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(root, skills)
            result = validate_repo.validate_repo(root)
            self.assertEqual(result.errors, [])
            self.assertEqual(result.skill_count, len(skills))

    def test_missing_readme_entry(self) -> None:
        skills = {
            ("content", "demo-skill"): (
                "---\nname: demo-skill\ndescription: Demo skill description.\n---\n"
            )
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(root, skills, include_readme_entries=False)
            result = validate_repo.validate_repo(root)
            self.assertTrue(
                any("README.md missing entry for skills/content/demo-skill/SKILL.md" in e for e in result.errors),
                result.errors,
            )

    def test_stale_readme_entry(self) -> None:
        skills = {
            ("content", "demo-skill"): (
                "---\nname: demo-skill\ndescription: Demo skill description.\n---\n"
            )
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(
                root,
                skills,
                readme_extra="| [`old-skill`](skills/automation/old-skill/SKILL.md) | Removed |",
            )
            result = validate_repo.validate_repo(root)
            self.assertTrue(
                any("skills/automation/old-skill/SKILL.md" in e for e in result.errors),
                result.errors,
            )

    def test_missing_and_wrong_symlinks_and_stray_entry(self) -> None:
        skills = {
            ("content", "demo-skill"): (
                "---\nname: demo-skill\ndescription: Demo skill description.\n---\n"
            )
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(root, skills, create_symlinks=False)
            os.symlink(
                "../../skills/wrong/demo-skill",
                root / ".agents" / "skills" / "demo-skill",
            )
            (root / ".claude" / "skills" / "stray.txt").write_text("oops\n", encoding="utf-8")

            result = validate_repo.validate_repo(root)
            self.assertTrue(
                any(".agents/skills/demo-skill: points to '../../skills/wrong/demo-skill'" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any(".claude/skills/demo-skill: missing symlink" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any(".claude/skills/stray.txt: non-symlink entry is not allowed" in e for e in result.errors),
                result.errors,
            )

    def test_orphan_symlink(self) -> None:
        skills = {
            ("content", "demo-skill"): (
                "---\nname: demo-skill\ndescription: Demo skill description.\n---\n"
            )
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(root, skills)
            os.symlink(
                "../../skills/automation/removed-skill",
                root / ".agents" / "skills" / "removed-skill",
            )
            result = validate_repo.validate_repo(root)
            self.assertTrue(
                any(".agents/skills/removed-skill: orphan symlink" in e for e in result.errors),
                result.errors,
            )

    def test_empty_dirs_and_missing_skill_md_and_bad_depth(self) -> None:
        skills = {
            ("content", "demo-skill"): (
                "---\nname: demo-skill\ndescription: Demo skill description.\n---\n"
            )
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(root, skills)
            (root / "skills" / "automation").mkdir()
            (root / "skills" / "content" / "demo-skill" / "references").mkdir()
            (root / "skills" / "content" / "broken-skill" / "scripts").mkdir(parents=True)
            (root / "skills" / "content" / "SKILL.md").write_text(
                "---\nname: content\ndescription: Wrong depth.\n---\n",
                encoding="utf-8",
            )

            result = validate_repo.validate_repo(root)
            self.assertTrue(
                any("skills/automation/: empty directory" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("skills/content/demo-skill/references/: empty directory" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("skills/content/broken-skill/: missing required SKILL.md" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("skills/content/SKILL.md: SKILL.md must be at exact depth" in e for e in result.errors),
                result.errors,
            )

    def test_invalid_and_mismatched_frontmatter_name(self) -> None:
        skills = {
            ("content", "Bad_Name"): (
                "---\nname: Bad_Name\ndescription: Invalid name format.\n---\n"
            ),
            ("content", "actual-dir"): (
                "---\nname: other-name\ndescription: Mismatched name.\n---\n"
            ),
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(root, skills)
            result = validate_repo.validate_repo(root)
            self.assertTrue(
                any("must match ^[a-z0-9]+(-[a-z0-9]+)*$" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("does not match directory name" in e for e in result.errors),
                result.errors,
            )

    def test_missing_or_empty_description_and_missing_delimiters(self) -> None:
        skills = {
            ("content", "no-desc"): "---\nname: no-desc\n---\n",
            ("content", "empty-desc"): '---\nname: empty-desc\ndescription: ""\n---\n',
            ("content", "no-frontmatter"): "# Missing frontmatter\n",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(root, skills)
            result = validate_repo.validate_repo(root)
            self.assertTrue(
                any("no-desc/SKILL.md: frontmatter missing required 'description'" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("empty-desc/SKILL.md: frontmatter 'description' must be non-empty" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("no-frontmatter/SKILL.md: frontmatter must start with '---'" in e for e in result.errors),
                result.errors,
            )

    def test_yaml_non_string_and_comment_only_values_are_rejected(self) -> None:
        skills = {
            ("content", "null-desc"): "---\nname: null-desc\ndescription: null\n---\n",
            ("content", "tilde-desc"): "---\nname: tilde-desc\ndescription: ~\n---\n",
            ("content", "bool-desc"): "---\nname: bool-desc\ndescription: false\n---\n",
            ("content", "int-desc"): "---\nname: int-desc\ndescription: 42\n---\n",
            ("content", "quoted-int"): '---\nname: quoted-int\ndescription: "42"\n---\n',
            ("content", "quoted-bool"): '---\nname: quoted-bool\ndescription: "false"\n---\n',
            ("content", "comment-desc"): "---\nname: comment-desc\ndescription: # TODO\n---\n",
            ("content", "dq-nospace"): '---\nname: dq-nospace\ndescription: "hello"#bad\n---\n',
            ("content", "sq-nospace"): "---\nname: sq-nospace\ndescription: 'hello'#bad\n---\n",
            ("content", "backtick-desc"): "---\nname: backtick-desc\ndescription: `demo` builds\n---\n",
            ("content", "colon-tab"): "---\nname: colon-tab\ndescription: Scope:\tbad\n---\n",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(root, skills)
            result = validate_repo.validate_repo(root)
            self.assertTrue(
                any("null-desc/SKILL.md:3: 'description' must be a non-empty string, not YAML null" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("tilde-desc/SKILL.md:3: 'description' must be a non-empty string, not YAML null" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("bool-desc/SKILL.md:3: 'description' must be a non-empty string, not YAML boolean" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("int-desc/SKILL.md:3: 'description' must be a non-empty string, not YAML number" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("comment-desc/SKILL.md: frontmatter 'description' must be non-empty" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("dq-nospace/SKILL.md:3: invalid double-quoted value" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("sq-nospace/SKILL.md:3: invalid single-quoted value" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("backtick-desc/SKILL.md:3: unquoted 'description' starts with reserved YAML indicator" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("colon-tab/SKILL.md:3: unquoted single-line description contains" in e for e in result.errors),
                result.errors,
            )
            self.assertFalse(
                any("quoted-int/SKILL.md" in e or "quoted-bool/SKILL.md" in e for e in result.errors),
                result.errors,
            )

    def test_readme_table_boundaries_fences_and_link_validation(self) -> None:
        skills = {
            ("content", "demo-skill"): (
                "---\nname: demo-skill\ndescription: Demo skill description.\n---\n"
            )
        }
        link = "[`demo-skill`](skills/content/demo-skill/SKILL.md)"
        table = f"| Skill | Purpose |\n| --- | --- |\n| {link} | Demo |\n"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(root, skills, include_readme_entries=False)

            # Valid GFM tables without outer pipes or with short 1-dash delimiters must pass
            for good_readme in [
                f"# Test\n\n## Skills\n\nSkill | Purpose\n--- | ---\n{link} | Demo\n",
                f"# Test\n\n## Skills\n\n| Skill | Purpose |\n| - | - |\n| {link} | Demo |\n",
                f"# Test\n\n## Skills\n\n| Skill | Purpose |\n| :- | -: |\n| {link} | Demo |\n",
            ]:
                (root / "README.md").write_text(good_readme, encoding="utf-8")
                self.assertEqual(validate_repo.validate_repo(root).errors, [], good_readme)

            # Path outside ## Skills (under ## Example or # Appendix) must fail
            plain_link = "[demo-skill](skills/content/demo-skill/SKILL.md)"
            for bad_readme in [
                f"# Test\n\n## Skills\n\n## Example\n\n{table}",
                f"# Test\n\n## Skills\n\n# Appendix\n\n{table}",
                f"# Test\n\n## Skills\n\n| {link} |\n",
                f"# Test\n\n## Skills\n\n| Row 1 | A |\n| Row 2 | B |\n| {link} | Demo |\n",
                f"# Test\n\n## Skills\n\n| Skill | Purpose |\n| --- | --- |\n| `{plain_link}` | Demo |\n",
                f"# Test\n\n## Skills\n\n| Skill | Purpose |\n| --- | --- |\n| `` {link} `` | Demo |\n",
                f"# Test\n\n## Skills\n\n````md\n```\n{table}```\n````\n",
            ]:
                (root / "README.md").write_text(bad_readme, encoding="utf-8")
                res = validate_repo.validate_repo(root)
                self.assertTrue(
                    any("README.md missing entry for skills/content/demo-skill/SKILL.md" in e for e in res.errors),
                    (bad_readme, res.errors),
                )

            (root / "README.md").write_text(
                "# Test\n\n## Skills\n\n| Skill | Purpose |\n| --- | --- |\n"
                "| [`demo-skill`](skills/content/demo-skill/SKILL.md.old) | Bad suffix |\n",
                encoding="utf-8",
            )
            suffix_res = validate_repo.validate_repo(root)
            self.assertTrue(
                any("invalid skill link target 'skills/content/demo-skill/SKILL.md.old'" in e for e in suffix_res.errors),
                suffix_res.errors,
            )
            self.assertTrue(
                any("README.md missing entry for skills/content/demo-skill/SKILL.md" in e for e in suffix_res.errors),
                suffix_res.errors,
            )

            (root / "README.md").write_text("# Test without skills heading\n", encoding="utf-8")
            missing_sec = validate_repo.validate_repo(root)
            self.assertTrue(
                any("README.md missing '## Skills' section" in e for e in missing_sec.errors),
                missing_sec.errors,
            )

    def test_unquoted_colon_space_in_description_is_rejected(self) -> None:
        skills = {
            ("content", "bad-colon"): (
                "---\n"
                "name: bad-colon\n"
                "description: Scope: breaks strict YAML parsers.\n"
                "---\n"
            )
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(root, skills)
            result = validate_repo.validate_repo(root)
            self.assertTrue(
                any("unquoted single-line description contains ': '" in e for e in result.errors),
                result.errors,
            )

    def test_hardcoded_user_paths_are_rejected_with_file_and_line(self) -> None:
        skills = {
            ("content", "demo-skill"): (
                "---\nname: demo-skill\ndescription: Demo skill description.\n---\n\n"
                f"Avoid {'/' + 'Users/alice/projects'}\n"
            )
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(root, skills)
            (root / "AGENTS.md").write_text(
                f"Line 1\nSee {'/' + 'home/bob/work'}\n", encoding="utf-8"
            )
            (root / "templates" / "SKILL.template.md").write_text(
                "C:\\" + "Users\\carol\\notes\n", encoding="utf-8"
            )
            (root / "scripts").mkdir(exist_ok=True)
            (root / "scripts" / "example.py").write_text(
                f'output = "{"/" + "home/example/output"}"\n', encoding="utf-8"
            )
            (root / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
            (root / ".github" / "workflows" / "ci.yml").write_text(
                f"run: echo {'/' + 'Users/ci/cache'}\n", encoding="utf-8"
            )
            (root / ".claude" / "settings.json").write_text(
                f'{{"output": "{"/" + "home/example/video"}"}}\n', encoding="utf-8"
            )
            (root / ".claude" / "settings.local.json").write_text(
                f'{{"output": "{"/" + "home/local/ignored"}"}}\n', encoding="utf-8"
            )
            (root / ".env").write_text(
                f"OUTPUT={'/' + 'home/local/env'}\n", encoding="utf-8"
            )
            (root / ".git").write_text(
                f"gitdir: {'/' + 'home/example/repo/.git/worktrees/demo'}\n",
                encoding="utf-8",
            )
            (root / "skills" / "content" / "demo-skill" / "notes.md").write_text(
                f"URL ok: https://example.com/home/dashboard/\n"
                f"Trailing path bad: {'/' + 'Users/dave'}\n"
                f"File URL bad: [doc](file://{'/' + 'Users/eve/proj/a.md'})\n"
                f"Env path bad: export PATH=/usr/bin:{'/' + 'Users/frank/bin'}\n"
                f"Win fwd bad: C:{'/' + 'Users/grace/notes'}\n",
                encoding="utf-8",
            )

            result = validate_repo.validate_repo(root)
            self.assertTrue(
                any("skills/content/demo-skill/SKILL.md:6: hardcoded machine user path" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("AGENTS.md:2: hardcoded machine user path" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("templates/SKILL.template.md:1: hardcoded machine user path" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("scripts/example.py:1: hardcoded machine user path" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any(".github/workflows/ci.yml:1: hardcoded machine user path" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any(".claude/settings.json:1: hardcoded machine user path" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("skills/content/demo-skill/notes.md:2: hardcoded machine user path" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("skills/content/demo-skill/notes.md:3: hardcoded machine user path" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("skills/content/demo-skill/notes.md:4: hardcoded machine user path" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("skills/content/demo-skill/notes.md:5: hardcoded machine user path" in e for e in result.errors),
                result.errors,
            )
            self.assertFalse(
                any("skills/content/demo-skill/notes.md:1:" in e for e in result.errors),
                result.errors,
            )
            self.assertFalse(
                any(".env:" in e or ".git:" in e or "settings.local.json:" in e for e in result.errors),
                result.errors,
            )

    def test_privacy_scan_respects_gitignore_in_git_repo(self) -> None:
        skills = {
            ("content", "demo-skill"): (
                "---\nname: demo-skill\ndescription: Demo skill description.\n---\n"
            )
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(root, skills)
            (root / ".gitignore").write_text(
                ".env\n.claude/settings.local.json\nlocal-ignored.txt\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "init", "-q"], cwd=str(root), check=True)
            (root / ".env").write_text(f"SECRET={'/' + 'home/local/secret'}\n", encoding="utf-8")
            (root / "local-ignored.txt").write_text(f"{'/' + 'Users/local/cache'}\n", encoding="utf-8")
            (root / ".claude" / "settings.local.json").write_text(
                f'{{"p": "{"/" + "home/local/x"}"}}\n', encoding="utf-8"
            )
            self.assertEqual(validate_repo.validate_repo(root).errors, [])

            (root / ".claude" / "settings.json").write_text(
                f'{{"p": "{"/" + "home/shared/x"}"}}\n', encoding="utf-8"
            )
            res = validate_repo.validate_repo(root)
            self.assertTrue(
                any(".claude/settings.json:1: hardcoded machine user path" in e for e in res.errors),
                res.errors,
            )

    def test_optional_per_skill_unit_tests(self) -> None:
        skills = {
            ("content", "tested-skill"): (
                "---\nname: tested-skill\ndescription: Skill with tests.\n---\n"
            )
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(root, skills)
            tests_dir = root / "skills" / "content" / "tested-skill" / "tests"
            tests_dir.mkdir()
            (tests_dir / "test_sample.py").write_text(
                "import unittest\n\n"
                "class SampleTest(unittest.TestCase):\n"
                "    def test_ok(self):\n"
                "        self.assertEqual(1 + 1, 2)\n",
                encoding="utf-8",
            )
            ok_result = validate_repo.validate_repo(root)
            self.assertEqual(ok_result.errors, [])
            self.assertEqual(ok_result.skill_test_suites, 1)

            (tests_dir / "test_sample.py").write_text(
                "import unittest\n\n"
                "class SampleTest(unittest.TestCase):\n"
                "    def test_fail(self):\n"
                "        self.assertEqual(1 + 1, 3)\n",
                encoding="utf-8",
            )
            fail_result = validate_repo.validate_repo(root)
            self.assertTrue(
                any("skills/content/tested-skill/tests: unit tests failed" in e for e in fail_result.errors),
                fail_result.errors,
            )

            (tests_dir / "test_sample.py").write_text(
                "# Empty test file should not pass silently\n",
                encoding="utf-8",
            )
            hollow_result = validate_repo.validate_repo(root)
            self.assertTrue(
                any("skills/content/tested-skill/tests: unit tests failed" in e for e in hollow_result.errors),
                hollow_result.errors,
            )

            # Python 3.11 unittest discover exits 0 on 0 tests; verify the stderr guard catches it.
            from unittest.mock import patch

            fake_proc = subprocess.CompletedProcess(
                args=[], returncode=0, stdout="", stderr="Ran 0 tests in 0.000s\n\nOK\n"
            )
            with patch.object(validate_repo.subprocess, "run", return_value=fake_proc):
                py311_hollow = validate_repo.validate_repo(root)
            self.assertTrue(
                any("skills/content/tested-skill/tests: unit tests failed" in e for e in py311_hollow.errors),
                py311_hollow.errors,
            )

    def test_duplicate_skill_name_across_domains_and_frontmatter_edge_cases(self) -> None:
        skills = {
            ("automation", "shared-name"): (
                "---\nname: shared-name\ndescription: First copy.\n---\n"
            ),
            ("content", "shared-name"): (
                "---\nname: shared-name\ndescription: Second copy.\n---\n"
            ),
            ("content", "dup-key"): (
                "---\nname: dup-key\nname: dup-key\ndescription: Dup key.\n---\n"
            ),
            ("content", "tab-block"): (
                "---\nname: tab-block\ndescription: >\n\tTabbed line.\n---\n"
            ),
            ("content", "unclosed-fm"): (
                "---\nname: unclosed-fm\ndescription: Missing closing delimiter.\n"
            ),
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(root, skills, create_symlinks=False)
            result = validate_repo.validate_repo(root)
            self.assertTrue(
                any("duplicate skill name 'shared-name'" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("duplicate frontmatter key 'name'" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("tab indentation is not allowed" in e for e in result.errors),
                result.errors,
            )
            self.assertTrue(
                any("missing closing '---' frontmatter delimiter" in e for e in result.errors),
                result.errors,
            )

    def test_zero_skills_repo_and_external_readme_url(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _create_skill_repo(
                root,
                {},
                readme_extra="Reference: https://example.com/org/repo/blob/main/skills/content/other/SKILL.md",
            )
            result = validate_repo.validate_repo(root)
            self.assertEqual(result.errors, [])
            self.assertEqual(result.skill_count, 0)

    def test_real_repository_root_passes_via_cli(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                str(REPO_ROOT / "scripts" / "validate_repo.py"),
                "--root",
                str(REPO_ROOT),
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertIn("validate_repo: OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
