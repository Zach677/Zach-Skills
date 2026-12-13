---
name: skill-name
description: State precisely what the skill does, when to use it, and what repeatable workflow or domain knowledge it provides.
---

# Skill Title

Use this skill when the task requires a repeatable workflow that benefits from stable procedural guidance.

## Scope

Use this skill when:

- Define the target task class.
- State the required environment or prerequisites.

Not for:

- State adjacent tasks that belong to other skills or workflows.
- State explicit non-goals and boundaries.

## Inputs

| Variable | Meaning |
| --- | --- |
| `INPUT_NAME` | Explain the required input |

## Workflow

```text
[1] Gather context
      -> identify required inputs and constraints

[2] Execute the core procedure
      -> apply the domain-specific method

[3] Validate the result
      -> confirm correctness before reporting completion
```

## Rules

- Keep instructions concise.
- Prefer deterministic commands for fragile steps.
- Move large reference material into `references/` when necessary.
- Never embed secrets, tokens, or machine-specific user paths.

## Verification

- State the minimum non-destructive checks to run before completion.
