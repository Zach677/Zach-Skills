---
name: repo-harness
description: Overlay or retrofit language-agnostic agent-native repository guardrails (multi-scope AGENTS.md byte budgets, docs/decisions.md index, declarative import_boundaries, and Python 3.9 stdlib check_harness.py monotonic file-size ratchet) onto any new or existing Swift, Rust, TypeScript, Go, or Python repository.
---

# Repo Harness

Add deterministic, low-maintenance agent guardrails to any repository without imposing language boilerplate or rewriting legacy code.

## When to Use

- Bootstrapping a new repository right after running its native initializer (`cargo init`, `uv init`, `pnpm create`, or `Modern.UIKit` for programmatic iOS UIKit).
- Retrofitting an existing repository whose `AGENTS.md` is bloating, where layers leak across package boundaries, or where coding agents keep appending into 1,000+ line monolithic files.
- Running a read-only harness health audit against any local git repository (`python3 scripts/check_harness.py --root <repo> --json`).

## Core Principles

1. **Multi-scope `AGENTS.md` routing with byte budgets**: Scan root `AGENTS.md` and nested `**/AGENTS.md` (ignoring `CLAUDE.md` symlinks). Warn at `90%` (`agents_warn_ratio`) and hard-fail above the ceiling (default `16 KB`, overridable per file in `docs.agents_budgets`). When over budget, **relocate** content into a child `AGENTS.md`, `README.md`, or `docs/`—never compress full sentences into unreadable fragments.
2. **One decisions index with explicit status words**: Use `docs/decisions.md` (template in `templates/decisions.md`) with `Decided`, `Default`, `Open`, and `Not verified`, splitting into `docs/decisions/<domain>.md` once a topic grows. If the repository already maintains an established ADR/notes system (such as `.agents/notes/`), keep it and leave `"require_decisions": false`.
3. **Declarative `import_boundaries`**: Turn architectural prose rules into hard gates in `.harness-ratchet.json` (comment-only lines `//` and `#` are ignored automatically):
   - Pure Swift core packages (`Packages/Core/Sources/**/*.swift`): forbid `(?:^|;)\s*(?:@[A-Za-z_][A-Za-z0-9_]*(?:\([^)]*\))?\s+)*(?:(?:public|package|internal|fileprivate|private)\s+)?import\s+(?:(?:typealias|struct|class|enum|protocol|let|var|func)\s+)?(?:UIKit|SwiftUI|AppKit)\b`.
   - Frontend/browser code (`web/src/**/*.ts`, `web/src/**/*.tsx`): forbid `node:` runtime builtins or server internals.
   - Edge workers (`Server/**/*.js`): forbid forbidden cross-module imports or `node:` imports.
4. **Dual-threshold monotonic ratchet, not blind rewrites**:
   - New source files stay under `soft_lines` (700) warning / `hard_lines` (1000) error.
   - Legacy oversized files get explicit, auditable ceilings in `.harness-ratchet.json` (`max_lines` + non-empty `reason`) that may only shrink or hold steady.
   - Same-prefix sibling groups (`Foo+*.swift`, `foo_*.rs`) emit an aggregate warning above `1500` lines so horizontal pseudo-splits stay visible.
   - Test files are exempt from hard line caps by default (never incentivize deleting edge-case tests).
   - Inline bypass comments (`ratchet-ignore`, `harness-ignore`) are forbidden.
5. **Python 3.9 standard library only**: `scripts/check_harness.py` runs directly on `/usr/bin/python3` on stock macOS and Linux CI with zero external packages.

## Procedure: Overlay or Retrofit a Repository

1. **Inspect existing tooling first (read-only)**:
   - Check `git status`, `AGENTS.md`, `docs/`, `mise.toml`, `package.json`, `Cargo.toml`, or `pyproject.toml`.
   - Never overwrite existing doc validators, linters, or ADR systems; integrate alongside them.
2. **Audit current baseline**:
   ```bash
   /usr/bin/python3 <skill-dir>/scripts/check_harness.py --root <repo> --init-ratchet
   ```
   Review every file listed under `ratchet` and write a concise, concrete `reason` for each legacy ceiling. Add 1–3 high-value `import_boundaries` rules matching the repository's real layer contracts.
3. **Install the harness files**:
   - Copy `<skill-dir>/scripts/check_harness.py` to `<repo>/scripts/check_harness.py` (or `<repo>/Scripts/check_harness.py` in Apple repos matching existing casing) and make it executable.
   - Write `<repo>/.harness-ratchet.json` from Step 2 (set `"require_decisions": true` if using `docs/decisions.md`).
   - If the repository has no decision index yet, copy `<skill-dir>/templates/decisions.md` to `<repo>/docs/decisions.md` and link it from `AGENTS.md`.
   - Wire `check_harness.py` into the repository's primary check entrypoint (`mise.toml` `check` task or `package.json` `check-all` / `check:harness` script).
4. **Verify**:
   - Run `/usr/bin/python3 <script-path>` (must exit `0`).
   - Run the repository's existing check suite (e.g., `mise check` or `pnpm run check:docs`) to confirm zero regressions.

## Read-Only Multi-Repo Audit

To audit another repository without modifying it:

```bash
/usr/bin/python3 <skill-dir>/scripts/check_harness.py --root <repo> --json
```
