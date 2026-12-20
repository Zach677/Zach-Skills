# Zach-Skills

Personal AI agent skills repository for Claude Code, Codex, Antigravity, and compatible agents.

## Layout

```text
Zach-Skills/
├── README.md
├── AGENTS.md
├── .agents/skills/                     # flat symlinks for Codex-compatible agents
├── .claude/skills/                     # flat symlinks for Claude Code
├── .githooks/
│   └── pre-commit                      # invokes scripts/validate_repo.py
├── .github/workflows/
│   └── validate.yml                    # CI validation and unit tests
├── scripts/
│   └── validate_repo.py                # repository integrity validator (stdlib only)
├── tests/
│   └── test_validate_repo.py           # validator unit tests
├── skills/
│   └── <domain>/                       # stable bucket: content, automation, research, ...
│       └── <skill-name>/
│           ├── SKILL.md                # required
│           └── references/ scripts/ templates/ tests/ assets/   # optional
└── templates/
    ├── SKILL.template.md
    └── SKILL.with-references.template.md
```

This tree shows structure only. The [Skills](#skills) table below is the authoritative inventory, enforced bidirectionally by `scripts/validate_repo.py`.

## Conventions

- Store active skills only under `skills/<domain>/<skill-name>/SKILL.md`.
- Name skill directories and frontmatter `name` fields in lowercase kebab-case (`^[a-z0-9]+(-[a-z0-9]+)*$`). Do not add an author prefix unless the skill name requires it.
- Group skills under stable domain buckets such as `content`, `automation`, `research`, `writing`, or `infrastructure`. Do not use transient project names as domains.
- Keep one skill per directory with a required `SKILL.md` file and valid YAML frontmatter (`name` matching the directory name, plus a non-empty `description`).
- Use optional `references/`, `scripts/`, `templates/`, `tests/`, and `assets/` subdirectories only when they add clear value.
- Keep `templates/` for reusable skill skeletons only; files there are not active skills.
- Never commit secrets, API tokens, or hardcoded machine-specific user paths.
- Remove empty leftover directories under `skills/` when deleting or refactoring skills.

## Skills

### Content

> Product showcase media, launch demos, and visual communication workflows.

| Skill | Purpose |
| ----- | ------- |
| [`product-promo-video`](skills/content/product-promo-video/SKILL.md) | Build product launch and demo videos for macOS, iOS, and Web apps using 1:1 Editorial UI Twins or real captures, synthesized audio, and visual QA gates |

### Infrastructure

> Cross-language repository governance, guardrails, and agent-native engineering harnesses.

| Skill | Purpose |
| ----- | ------- |
| [`repo-harness`](skills/infrastructure/repo-harness/SKILL.md) | Overlay or retrofit language-agnostic agent-native guardrails (lean `AGENTS.md` map, `docs/decisions.md` index, Python 3.9 monotonic file-size ratchet) onto any new or existing repo |

## Agent Integration and Exposure

Repo-local discovery uses **flat symlinks** directly inside `.agents/skills/` and `.claude/skills/`. Agents expect each skill one level deep:

```text
.agents/skills/<skill-name> -> ../../skills/<domain>/<skill-name>
.claude/skills/<skill-name> -> ../../skills/<domain>/<skill-name>
```

Do not symlink the entire `skills/` directory; agents do not recurse across domain buckets.

Machine-global exposure (linking skills into a personal control plane or user-level agent home directories) is managed outside this public repository.

## Adding a Skill

1. Create `skills/<domain>/<skill-name>/`.
2. Copy `templates/SKILL.template.md` or `templates/SKILL.with-references.template.md` to `skills/<domain>/<skill-name>/SKILL.md`.
3. Fill in the YAML frontmatter (`name` must match `<skill-name>`) and concise instructions. Quote `description` or use a YAML block scalar (`>-`, `|`) if it contains `: `.
4. Add optional `references/`, `scripts/`, `templates/`, `tests/`, or `assets/` directories only when needed.
5. Add the skill row to the [Skills](#skills) table in `README.md`.
6. Create both flat symlinks:
   ```bash
   ln -s ../../skills/<domain>/<skill-name> .agents/skills/<skill-name>
   ln -s ../../skills/<domain>/<skill-name> .claude/skills/<skill-name>
   ```
7. Run `python3 scripts/validate_repo.py`.

## Removing a Skill

1. Delete `skills/<domain>/<skill-name>/`, and remove `skills/<domain>/` if it is now empty.
2. Remove `.agents/skills/<skill-name>` and `.claude/skills/<skill-name>`.
3. Remove the skill row from the [Skills](#skills) table in `README.md`.
4. Run `python3 scripts/validate_repo.py`.

## Verification and Repository Hooks

Run the validator and its unit tests locally with Python 3.11+ (stdlib only):

```bash
python3 scripts/validate_repo.py
python3 -m unittest discover -s tests -v
```

`scripts/validate_repo.py` checks skill directory depth, empty directories, YAML frontmatter syntax, bidirectional `README.md` inventory sync, bidirectional flat symlinks, hardcoded machine user paths, and any per-skill `tests/test_*.py` suites.

Enable the repository pre-commit hook once per clone:

```bash
git config core.hooksPath .githooks
```

GitHub Actions (`.github/workflows/validate.yml`) runs both validation and unit tests on every push to `main` and every pull request.
