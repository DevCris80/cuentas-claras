# Domain Docs

How the engineering skills should consume this repo's domain documentation when exploring the codebase.

## Layout: single-context

```
/
├── CONTEXT.md
├── docs/adr/
└── docs/cuentasclaras.md   ← fuller architecture narrative (stack, roadmap, open decisions)
```

## Before exploring, read these

- **`CONTEXT.md`** at the repo root — domain glossary and entity model.
- **`docs/adr/`** — read ADRs that touch the area you're about to work in.
- **`docs/cuentasclaras.md`** — the original architecture document: scope, data sources, stack, phased roadmap, and pending decisions. Not machine-consumed by any skill, but useful for "why" context beyond what `CONTEXT.md` covers.

If `docs/adr/` doesn't exist yet or is empty, **proceed silently**. Don't flag their absence; don't suggest creating ADRs upfront. The `/domain-modeling` skill (reached via `/grill-with-docs` and `/improve-codebase-architecture`) creates them lazily when decisions actually get resolved.

## Use the glossary's vocabulary

When your output names a domain concept (in an issue title, a refactor proposal, a hypothesis, a test name), use the Spanish term as defined in `CONTEXT.md` (`Movimiento`, `Cuenta`, `Categoría`, etc.) — don't translate to English or drift to synonyms.

If the concept you need isn't in the glossary yet, that's a signal — either you're inventing language the project doesn't use (reconsider) or there's a real gap (note it for `/domain-modeling`).

## Flag ADR conflicts

If your output contradicts an existing ADR, surface it explicitly rather than silently overriding:

> _Contradicts ADR-0007 (event-sourced orders) — but worth reopening because…_
