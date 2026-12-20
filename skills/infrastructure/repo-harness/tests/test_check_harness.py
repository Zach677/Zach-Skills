from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "check_harness.py"
SPEC = importlib.util.spec_from_file_location("check_harness", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
check_harness = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_harness)


class CheckHarnessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="repo-harness-test-"))
        self.addCleanup(shutil.rmtree, self.root)

    def _write(self, rel: str, content: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def _git_init_add_all(self) -> None:
        subprocess.run(["git", "init", "-q"], cwd=str(self.root), check=True)
        subprocess.run(["git", "add", "."], cwd=str(self.root), check=True)

    def test_clean_repo_passes(self) -> None:
        self._write("AGENTS.md", "# Rules\n\nSee [decisions](docs/decisions.md).\n")
        self._write("docs/decisions.md", "# Decisions\n")
        self._write("src/app.py", "def main():\n    return 1\n")
        self._git_init_add_all()

        result = check_harness.run_checks(self.root)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["scanned_prod_files"], 1)
        self.assertEqual(result["warnings"], [])

    def test_agents_md_byte_budget_catches_few_lines_huge_bytes(self) -> None:
        # 10 lines, ~20 KB -> would fool line-count checks, must fail byte check.
        lines = [f"- item {i}: " + ("x" * 2000) for i in range(10)]
        self._write("AGENTS.md", "\n".join(lines) + "\n")
        self._git_init_add_all()

        result = check_harness.run_checks(self.root)
        self.assertFalse(result["ok"])
        self.assertTrue(any("exceeds hard budget" in e for e in result["errors"]))

    def test_single_line_limit_skips_code_fences_and_tables(self) -> None:
        long_code = "x" * 3000
        long_table = "| " + ("y" * 2600) + " | ok |"
        doc = (
            "# Rules\n\n"
            "```text\n"
            f"{long_code}\n"
            "```\n\n"
            "| A | B |\n"
            "| --- | --- |\n"
            f"{long_table}\n"
        )
        self._write("AGENTS.md", doc)
        self._write(
            ".harness-ratchet.json",
            json.dumps({"docs": {"agents_md_hard_bytes": 20000, "agents_md_soft_bytes": 18000}}),
        )
        self._git_init_add_all()

        result = check_harness.run_checks(self.root)
        self.assertTrue(result["ok"], result["errors"])

    def test_broken_relative_link_fails_while_valid_and_external_pass(self) -> None:
        self._write(
            "AGENTS.md",
            "# Map\n"
            "- [ok](docs/guide.md#section)\n"
            "- [ext](https://example.com/a)\n"
            "- [bad](docs/missing.md)\n"
            "- `[ignored](docs/nope.md)`\n",
        )
        self._write("docs/guide.md", "# Guide\n")
        self._git_init_add_all()

        result = check_harness.run_checks(self.root)
        self.assertFalse(result["ok"])
        self.assertEqual(len(result["errors"]), 1)
        self.assertIn("docs/missing.md", result["errors"][0])

    def test_require_decisions_fails_when_missing(self) -> None:
        self._write("AGENTS.md", "# Map\n")
        self._write(
            ".harness-ratchet.json",
            json.dumps({"docs": {"require_decisions": True}}),
        )
        self._git_init_add_all()

        result = check_harness.run_checks(self.root)
        self.assertFalse(result["ok"])
        self.assertTrue(any("docs/decisions.md" in e for e in result["errors"]))

    def test_ratchet_enforces_monotonic_ceiling_and_reports_tighten_hint(self) -> None:
        self._write("src/big.rs", "\n".join(f"let x{i} = {i};" for i in range(1200)) + "\n")
        self._write(
            ".harness-ratchet.json",
            json.dumps(
                {
                    "ratchet": {
                        "src/big.rs": {
                            "max_lines": 1200,
                            "reason": "Legacy store pending modular split",
                        }
                    }
                }
            ),
        )
        self._git_init_add_all()

        ok_res = check_harness.run_checks(self.root)
        self.assertTrue(ok_res["ok"], ok_res["errors"])

        # Growing by 1 line must fail.
        self._write("src/big.rs", "\n".join(f"let x{i} = {i};" for i in range(1201)) + "\n")
        fail_res = check_harness.run_checks(self.root)
        self.assertFalse(fail_res["ok"])
        self.assertTrue(any("exceeds ratchet ceiling 1200" in e for e in fail_res["errors"]))

        # Shrinking by >= 50 lines emits a tighten hint.
        self._write("src/big.rs", "\n".join(f"let x{i} = {i};" for i in range(1100)) + "\n")
        shrink_res = check_harness.run_checks(self.root)
        self.assertTrue(shrink_res["ok"])
        self.assertTrue(any("can tighten ratchet" in h for h in shrink_res["hints"]))

    def test_ratchet_requires_reason(self) -> None:
        self._write("src/big.py", "x = 1\n" * 1050)
        self._write(
            ".harness-ratchet.json",
            json.dumps({"ratchet": {"src/big.py": {"max_lines": 1050, "reason": "   "}}}),
        )
        self._git_init_add_all()

        result = check_harness.run_checks(self.root)
        self.assertFalse(result["ok"])
        self.assertTrue(any("reason must be a non-empty string" in e for e in result["errors"]))

    def test_banned_inline_ignore_comment_fails(self) -> None:
        self._write("src/mod.ts", "// ratchet-ignore\nexport const x = 1;\n")
        self._git_init_add_all()

        result = check_harness.run_checks(self.root)
        self.assertFalse(result["ok"])
        self.assertTrue(any("inline harness ignore marker" in e for e in result["errors"]))

    def test_test_and_generated_files_exempt_from_hard_cap(self) -> None:
        self._write("tests/test_huge.py", "assert True\n" * 1600)
        self._write("src/server/tests.rs", "#[test] fn t() {}\n" * 1600)
        self._write("src/gen.ts", "// @generated\n" + ("export const a = 1;\n" * 1400))
        self._write("types/env.d.ts", "declare const x: number;\n" * 1400)
        self._git_init_add_all()

        result = check_harness.run_checks(self.root)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["scanned_prod_files"], 0)
        self.assertEqual(result["scanned_test_files"], 2)

    def test_same_prefix_aggregate_warning_catches_horizontal_splits(self) -> None:
        self._write("App/HomeViewController.swift", "// line\n" * 600)
        self._write("App/HomeViewController+Layout.swift", "// line\n" * 550)
        self._write("App/HomeViewController+Actions.swift", "// line\n" * 500)
        self._git_init_add_all()

        result = check_harness.run_checks(self.root)
        self.assertTrue(result["ok"], result["errors"])
        self.assertTrue(
            any("HomeViewController*" in w and "1650 lines" in w for w in result["warnings"]),
            result["warnings"],
        )

    def test_untracked_non_ignored_files_are_checked(self) -> None:
        subprocess.run(["git", "init", "-q"], cwd=str(self.root), check=True)
        self._write(".gitignore", "ignored.py\n")
        self._write("ignored.py", "x = 1\n" * 1200)
        self._write("src/new_untracked.swift", "// line\n" * 1050)

        result = check_harness.run_checks(self.root)
        self.assertFalse(result["ok"])
        self.assertEqual(result["scanned_prod_files"], 1)
        self.assertTrue(any("src/new_untracked.swift" in e for e in result["errors"]))

    def test_nested_agents_md_and_per_file_90_percent_budget(self) -> None:
        self._write("AGENTS.md", "# Root\n")
        self._write("docs/AGENTS.md", "a" * 920 + "\n")
        self._write(
            ".harness-ratchet.json",
            json.dumps(
                {
                    "docs": {
                        "scan_nested_agents_md": True,
                        "agents_warn_ratio": 0.9,
                        "agents_budgets": {"docs/AGENTS.md": 1000},
                    }
                }
            ),
        )
        self._git_init_add_all()

        warn_res = check_harness.run_checks(self.root)
        self.assertTrue(warn_res["ok"], warn_res["errors"])
        self.assertEqual(warn_res["scanned_agents_docs"], 2)
        self.assertTrue(
            any("docs/AGENTS.md" in w and "reached soft budget" in w for w in warn_res["warnings"]),
            warn_res["warnings"],
        )

        # Exceeding per-file hard override must fail with relocate advice.
        self._write("docs/AGENTS.md", "a" * 1050 + "\n")
        fail_res = check_harness.run_checks(self.root)
        self.assertFalse(fail_res["ok"])
        self.assertTrue(
            any("docs/AGENTS.md" in e and "relocate details" in e for e in fail_res["errors"]),
            fail_res["errors"],
        )

    def test_import_boundaries_enforces_globs_and_skips_comments(self) -> None:
        self._write(
            ".harness-ratchet.json",
            json.dumps(
                {
                    "import_boundaries": [
                        {
                            "name": "core-no-ui",
                            "include_globs": ["Packages/Core/Sources/**/*.swift"],
                            "exclude_globs": ["Packages/Core/Sources/Bridge/*.swift"],
                            "forbid_patterns": [r"^\s*import\s+(UIKit|SwiftUI|AppKit)\b"],
                            "reason": "Keep Core UI-free",
                        }
                    ]
                }
            ),
        )
        # Comment-only mention and excluded bridge file must pass.
        self._write("Packages/Core/Sources/Clean.swift", "// Do not import UIKit here\nimport Foundation\n")
        self._write("Packages/Core/Sources/Bridge/Adapter.swift", "import UIKit\n")
        # Direct root file under ** (zero intermediate dirs) with forbidden import must fail.
        self._write("Packages/Core/Sources/Leaky.swift", "import Foundation\nimport UIKit\n")
        # Nested file with forbidden import must also fail.
        self._write("Packages/Core/Sources/Core/DeepLeaky.swift", "import SwiftUI\n")
        self._git_init_add_all()

        result = check_harness.run_checks(self.root)
        self.assertFalse(result["ok"])
        self.assertEqual(result["boundary_rules"], 1)
        self.assertEqual(len(result["errors"]), 2, result["errors"])
        self.assertTrue(any("Leaky.swift:2" in e and "core-no-ui" in e for e in result["errors"]))
        self.assertTrue(any("DeepLeaky.swift:1" in e and "core-no-ui" in e for e in result["errors"]))

    def test_v2_edge_hardening_titled_links_missing_extra_generated_boundary_and_basename(self) -> None:
        self._write(
            "AGENTS.md",
            '# Map\n- [titled broken](docs/gone.md "Old Title")\n',
        )
        self._write(
            ".harness-ratchet.json",
            json.dumps(
                {
                    "docs": {"extra_checked_docs": ["docs/missing-extra.md"]},
                    "import_boundaries": [
                        {
                            "name": "core-no-ui",
                            "include_globs": ["Packages/Core/Sources/**/*.swift"],
                            "forbid_patterns": [
                                r"(?:^|;)\s*(?:@[A-Za-z_][A-Za-z0-9_]*(?:\([^)]*\))?\s+)*(?:(?:public|package|internal|fileprivate|private)\s+)?import\s+(?:(?:typealias|struct|class|enum|protocol|let|var|func)\s+)?(?:UIKit|SwiftUI|AppKit)\b"
                            ],
                            "reason": "Keep Core UI-free",
                        }
                    ],
                }
            ),
        )
        # @generated must NOT bypass import_boundaries, and Swift 6 forms must be caught.
        self._write(
            "Packages/Core/Sources/Gen.swift",
            "// @generated\n@preconcurrency internal import class UIKit.UIView\nlet a = 1; import SwiftUI\n",
        )
        # Suffix match like foo_check_harness.py must NOT bypass banned inline ignore check.
        self._write("scripts/foo_check_harness.py", "# ratchet-ignore\nx = 1\n")
        self._git_init_add_all()

        result = check_harness.run_checks(self.root)
        self.assertFalse(result["ok"])
        errs = "\n".join(result["errors"])
        self.assertIn("docs/gone.md", errs)
        self.assertIn("docs/missing-extra.md", errs)
        self.assertIn("Gen.swift:2", errs)
        self.assertIn("Gen.swift:3", errs)
        self.assertIn("foo_check_harness.py:1", errs)

    def test_cli_init_ratchet_and_json_output(self) -> None:
        self._write("src/large.swift", "// line\n" * 1050)
        self._git_init_add_all()

        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--root", str(self.root), "--init-ratchet"],
            capture_output=True,
            text=True,
            check=True,
        )
        generated = json.loads(proc.stdout)
        self.assertEqual(generated["ratchet"]["src/large.swift"]["max_lines"], 1050)

        json_proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--root", str(self.root), "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(json_proc.returncode, 1)
        payload = json.loads(json_proc.stdout)
        self.assertFalse(payload["ok"])


if __name__ == "__main__":
    unittest.main()
