# Clean Code & Clean Architecture Review Skill

An [Agent Skill](https://agentskills.io/) for critically reviewing pull requests, diffs, modules, services, or whole codebases through the combined lens of Robert C. Martin's *Clean Code* and *Clean Architecture* (plus Simon Brown's compiler-enforced boundary principles).

## What It Focuses On

- **Strictly in scope:** Maintainability, readability, naming, function and class craft, cohesion and coupling, SOLID, architectural boundaries, dependency direction, packaging/visibility, error-boundary ergonomics, and test structure/fragility.
- **Explicitly out of scope:** Runtime correctness bugs, race conditions, security vulnerabilities, performance micro-optimizations, and branch/test-coverage audits. Dedicated tools handle those concerns; this skill stays focused on structural health.
- **Anti-dogma stance:** Grounded in Kent Beck's Four Rules (eliminating *true* duplication -> expressing intent -> minimizing classes/interfaces/methods), actor-based SRP over knee-jerk DRY, volatility-filtered DIP, and proportional boundaries. Reports explicitly include a *Deliberate Restraint* section noting structures intentionally left alone.

## Installation

### Using `skills` CLI

```bash
npx skills add DanielMaly/clean-code-architecture-review
```

### Manual Installation

Clone this repository directly into your coding agent's skills directory:

```bash
# Claude Code (personal)
git clone https://github.com/DanielMaly/clean-code-architecture-review.git ~/.claude/skills/clean-code-architecture-review

# OpenCode (global)
git clone https://github.com/DanielMaly/clean-code-architecture-review.git ~/.config/opencode/skills/clean-code-architecture-review

# Project-local (universal .agents layout)
git clone https://github.com/DanielMaly/clean-code-architecture-review.git .agents/skills/clean-code-architecture-review
```

## What's Included

| Path | Purpose |
| --- | --- |
| `SKILL.md` | Core skill definition, scope boundary, anti-dogma charter, multi-scale diagnostic lenses, severity calibration, and output format. |
| `scripts/structural_scan.py` | Standalone, read-only Python 3 static scanner (stdlib only) for Screaming Architecture layout, LOC outliers, Tarjan `ADP` cycles, `(Ca, Ce, I, A, D)` coupling metrics, public surface exposure, and boundary-leak signals. |
| `references/clean-code-craft-and-heuristics.md` | Naming (`N1–N7`), functions (`F1–F4`), comments (`C1–C5`), semantic formatting, and Chapter 17 maintainability heuristics with false-positive guardrails. |
| `references/data-objects-errors-and-boundaries.md` | Data/Object Anti-Symmetry, Law of Demeter scope, `methods × fields` cohesion clustering, caller-shaped error wrappers, Special Case pattern, and third-party adapters. |
| `references/test-structure-and-boundaries.md` | Unit test readability (`Build-Operate-Check` DSLs, Single Concept) and eliminating fragile, structurally coupled tests via a Testing API. |
| `references/solid-and-component-principles.md` | Architectural SOLID, `REP`/`CCP`/`CRP` tension triangle, and `ADP`/`SDP`/`SAP` `(I, A, D)` coupling metrics. |
| `references/clean-architecture-boundaries-and-details.md` | Policy levels, Entities vs. Use Cases vs. DTOs, Humble Objects, partial boundaries, `Main` composition roots, microservice boundaries, and Simon Brown's packaging styles. |
| `references/refactoring-and-remediation-playbooks.md` | Incremental, test-preserving refactoring playbooks for common structural issues. |

## Example Prompts

- *"Run a clean code and architecture review on PR #42."*
- *"Audit `src/billing/` for SOLID, cohesion, and boundary issues."*
- *"Review this codebase's architecture and propose an incremental refactoring plan."*

## License

MIT
