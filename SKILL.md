---
name: clean-code-architecture-review
description: Critically review a pull request, changeset, diff, module, service, or entire codebase through the combined lens of Robert C. Martin's Clean Code and Clean Architecture (plus Simon Brown's compiler-enforced boundary principles), focusing strictly on maintainability, readability, architecture, and structure without dogmatic over-abstraction. Explicitly excludes runtime correctness, bug hunting, race conditions, security, and test-coverage audits. Use when asked to review, audit, critique, or plan refactorings of code or architecture for Clean Code, Clean Architecture, SOLID, code smells, naming/function/class craft, cohesion and coupling, architectural boundaries, layering, dependency direction, test structure/fragility, or long-term maintainability.
---

# Clean Code & Clean Architecture Critical Review

Evaluate software across the full continuum from line-level craft (*Clean Code*) to component coupling and boundary topology (*Clean Architecture*). Every finding must link a concrete code observation to an operational **maintainability or structural mechanism of harm** (change amplification, inverted source dependencies, multi-actor collision, hidden temporal coupling, cognitive load, or fragile test lock-in) and pair it with a **safe, incremental remediation path**.

## Scope Boundary (Strictly Enforced)

- **In Scope:** Maintainability, readability, naming, function/class craft, cohesion and coupling, SOLID, architectural boundaries, dependency direction, packaging/visibility, error-boundary ergonomics, and test structure/maintainability.
- **Out of Scope (Ignore — Do Not Report):** Functional correctness bugs, edge-case or off-by-one defects, null-dereference risks, race conditions, deadlocks, thread-safety/async hazards, data-integrity bugs, security vulnerabilities, performance micro-optimizations, and missing bug-catching or branch-coverage tests. Dedicated correctness, security, and testing tools handle those concerns; assume runtime behavior is already verified elsewhere.

## Core Stance & Anti-Dogma Charter

The sole objective of Clean Code and Clean Architecture is **minimizing the lifetime human effort required to understand and change a system** so change cost scales with the *scope* of a requirement rather than fighting the *shape* of the codebase (*CA Ch 1–2*). Apply these six tie-breakers ruthlessly so reviews never degenerate into slogan-quoting or ceremony bloat:

- **Kent Beck's Four Rules Priority Order (*CC Ch 12*)** — Taking Rule 1 (*passes tests*) as a given precondition handled by other tools, evaluate structural trade-offs in strict rank order: **(2) Eliminates *true* duplication -> (3) Expresses author intent -> (4) Minimizes classes, interfaces, and methods.** Rule 4 is the built-in counterweight against dogmatism: reject single-implementation `IFoo` interfaces, pass-through wrapper layers, and hyper-fragmented 2-line functions unless they eliminate real duplication, clarify intent, or establish a needed boundary/test seam.
- **Actor-Based SRP Over Knee-Jerk DRY (*CA Ch 7, 16, 33*)** — SOLID's SRP means *"responsible to one organizational **actor**"*, not "a function does one thing." Before flagging duplication across two modules, use cases, or screens, ask whether both serve the same stakeholder group. Merging coincidentally similar logic across distinct actors (`regularHours()` shared by CFO payroll and COO HR reporting, or sharing one validator/DTO across `CreateOrder` and `AmendOrder`) turns **accidental duplication** into **accidental coupling**. Keep accidental duplicates separate.
- **Data/Object Anti-Symmetry & Demeter Scope (*CC Ch 6*)** — Objects hide data behind behavior (making *new variant types* cheap and *new operations* expensive); Data Structures / ADTs expose data to pure functions (making *new operations* cheap and *new variants* expensive). Critique mismatches against the real axis of change rather than treating "everything is an object" as law. Never flag chained field access on pure passive data structures (`config.server.tls.certPath`) or immutable fluent pipelines as Law of Demeter (`G36`) violations; flag **Hybrids** (classes mixing business rules with public state/bean accessors) and train wrecks across *behavioral* objects.
- **Volatility-Filtered DIP (*CA Ch 11, 14*)** — Dependency Inversion targets **volatile** concretions (databases, HTTP/UI adapters, external vendor SDKs, actively shifting business strategies). Depending directly on **stable, non-volatile** concretions (language stdlib, `String`, `Instant`, pure domain value types like `Money`) is clean and idiomatic.
- **Proportional Boundaries & Inflection-Point Calculus (*CA Ch 24, 25, 27*)** — Full boundaries (reciprocal Input/Output ports + boundary DTOs + separate deployable artifacts) are expensive to build and maintain. Recommend the **lightest boundary** matching actual friction and team scale: *Nothing yet (YAGNI) -> Facade -> One-way Strategy -> Same-artifact Inverted Port -> Compiler-enforced Package-by-Component -> Separate Build Artifact -> Network Service*. Flag premature distribution and chatty microservices (*Company P*, *The Kitty Problem*) as severely as missing persistence/UI seams.
- **Architectural Direction Beats Local Cosmetics (*CC Ch 17 `G14`*, *CA Ch 8*)** — When a report formatter or presenter pulls multiple getters off a domain entity, tolerate controlled Feature Envy rather than pushing presentation formatting inward onto the domain entity. Never break the inward Dependency Rule to satisfy a local class smell.

---

## Workflow

1. **Acquire the Target & Establish Context (Read-Only)**
   - Read repository conventions (`AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, architecture docs, linter/boundary configs) first; local conventions govern language-specific idioms (e.g., `Result<T, E>` vs. exceptions).
   - **For a PR or Changeset:** Fetch metadata and full diff (`gh pr view`, `gh pr diff > <tmpdir>/review.diff`, or `git diff <base>...<head>`). Never judge hunks in isolation — read the full enclosing files and grep callers/implementers on the base/head tree to verify invariants, contracts, and blast radius.
   - **For a Module / Package:** Read all public entry points, internal files, tests, and build/package manifests, plus external callers (`Fan-in`) and outgoing imports (`Fan-out`). Run `python3 <this-skill-dir>/scripts/structural_scan.py <module-path>`.
   - **For a Whole Codebase / Service:** Run `python3 <this-skill-dir>/scripts/structural_scan.py <repo-path>` first to map top-level Screaming Architecture, LOC outliers, Tarjan component cycles (`ADP`), `(Ca, Ce, I, A, D)` coupling metrics, export exposure, and outer-detail leak candidates. Then inspect `Main` / bootstrap wiring, representative vertical use-case slices, core domain entities, outer adapters, and test suites.

2. **Map Policy Levels, Actors, and Axes of Change**
   - Rank modules by **topological Level** = *distance from inputs and outputs* (*CA Ch 19*): raw HTTP, CLI, UI, SQL, filesystem, and queue adapters sit at **Level 0** (lowest, highest-churn); application Use Cases sit inward; enterprise/core **Entities** (Critical Business Rules + Data that would exist even on paper without a computer, *CA Ch 20*) sit at the **highest level**.
   - Identify distinct **Actors** (stakeholder groups driving independent requirements) and likely **axes of change** (open set of variants vs. growing set of operations; delivery/storage volatility; team topology).

3. **Load Deep Reference Guides Matching Scope**
   Consult the bundled references in `references/` before finalizing findings — do not rely on memory for heuristic nuances or architectural edge cases:
   - **PRs / Function & Class Craft / Smell IDs (`C1–T9`):** Read `references/clean-code-craft-and-heuristics.md`.
   - **Domain Modeling, ADTs vs. OOP, Mutability, Error Boundaries & SDK Wrappers:** Read `references/data-objects-errors-and-boundaries.md`.
   - **Unit Test Structure, Readability & Fragile/Mock-Heavy Suites:** Read `references/test-structure-and-boundaries.md`.
   - **SOLID, Monorepo Packages, Cycles (`ADP`) & `(I, A, D)` Coupling Metrics:** Read `references/solid-and-component-principles.md`.
   - **Layering, Use Cases, Humble Objects, Frameworks/DB/Web, Microservices & Visibility:** Read `references/clean-architecture-boundaries-and-details.md`.
   - **Formulating Step-by-Step Remediations:** Read `references/refactoring-and-remediation-playbooks.md`.
   - *For whole-codebase or major module audits, load all relevant architectural and craft references.*

4. **Execute Multi-Scale Critical Audit**
   Check the target systematically across all four diagnostic lenses below. Stay strictly within the Scope Boundary — skip correctness bugs, race conditions, and coverage gaps even if you notice them.

5. **Verify Claims & Calibrate Remediation**
   - Verify every structural claim directly in code before asserting it (grep actual callers, import graphs, fan-in/fan-out, and stakeholder actors rather than guessing).
   - Pair every finding with concrete, test-preserving refactoring steps (`references/refactoring-and-remediation-playbooks.md`).
   - When an imperfection sits below the **inflection point** (*CC Ch 10 `Sql` rule*, *CA Ch 25*), say **do not refactor yet** and name the exact future trigger (e.g., *"Extract `ArgumentMarshaler` when a 3rd schema type is added"*).

6. **Deliver the Review Report** using the structure at the end of this skill.

---

## Multi-Scale Diagnostic Lenses

### Lens 1: Architectural Boundaries, Dependency Direction & Details (*CA Ch 15–34*)

- **Inward Dependency Rule Violation (*CA Ch 19, 22*)** — Any inner-circle file (`domain`, `entities`, `usecases`) importing or naming an outer-circle symbol, framework annotation (`@Entity`, `@Autowired`, `@Injectable`), ORM model, HTTP type (`Request`, `NextRequest`, `404`/`422` status codes), SQL query builder, or cloud SDK client. Source dependencies must point strictly *away* from I/O toward higher-level policy, even when runtime control or data flows outward (use an inner-owned Output Port / Gateway interface!).
- **Misplaced Port / Factory Interfaces (*CA Ch 8, 11*)** — Defining `OrderRepository` or `ServiceFactory` inside the outer `db/` or `infra/` adapter package instead of the inner consumer package that needs protection, forcing the core to depend outward on the adapter package.
- **Polluted or Anemic Entities & Leaky Use-Case DTOs (*CA Ch 20, 22*)** — Either (a) domain Entities are stripped into anemic row bags while Critical Business Rules leak into controllers/services, or (b) Use Case `Request`/`Response` DTOs pass raw `Entity` references or ORM row objects across the boundary (coupling outer presentation churn directly to inner domain models, or shaping inputs for outer JSON/SQL convenience instead of inner-circle convenience).
- **Fat Humble Objects (*CA Ch 23*)** — Business branching, date/money formatting, or validation buried inside hard-to-test shells: JSX/UI views (instead of a testable `Presenter` producing a string/boolean/enum `ViewModel`), HTTP route handlers, Kafka/queue listeners, or SQL/ORM repositories.
- **Composition-Root (`Main`) Leaks (*CC Ch 11*, *CA Ch 26*)** — `new ConcreteClient()`, lazy-init global singletons, DI container lookups, or `process.env` / `os.Getenv` reads scattered across business modules ("shadow composition roots"), OR domain business logic written directly inside `main` / bootstrap files.
- **Software Degraded into "Firmware" (*CA Ch 29–32*)** — Core logic so entangled with platform/vendor details (SQL tables/foreign-key joins, web framework request lifecycles, AWS/K8s SDKs, hardware registers) that it cannot execute off-target in millisecond in-memory unit tests.
- **Visibility & Relaxed-Layering Erosion (*CA Ch 34*)** — Reflexive `public`/`export` modifiers on concrete `*Impl` and `*Repository` classes allowing controllers to skip use-case services and query persistence directly (`OrdersController -> JdbcOrdersRepository`), or relying on folder names without compiler visibility / build-rule enforcement.
- **Distributed Monolith & The Kitty Problem (*CA Ch 16–18, 27*)** — Chatty N+1 RPCs across process/network boundaries, fat shared wire/event schemas coupling producers and consumers, or functional microservice splits where one cross-cutting domain feature requires lockstep edits and coordinated deploys across many services instead of polymorphic component seams *inside* services.
- **Non-Screaming Architecture (*CA Ch 21*)** — Top-level repository structure organized around generic framework slots (`controllers/`, `models/`, `views/`, `utils/`) that hide what business domain and use cases the system actually serves.

### Lens 2: Component Cohesion, Coupling & SOLID (*CA Ch 7–14*, *CC Ch 10*)

- **ADP Component Cycles (*CA Ch 14* — High/Critical)** — Any cycle `A -> B -> ... -> A` across packages/modules collapses them into one coupled monolith for builds, tests, and releases. Break via consumer-owned interface (`DIP`) or extracting a shared pure leaf component (`Ce = 0`).
- **SDP Violation & Volatile Zone of Pain (*CA Ch 14*)** — Stable, heavily depended-on core modules (`I` near `0`) importing volatile outer modules (`I` near `1`), OR a concrete, frequently edited module sitting at `(I ≈ 0, A ≈ 0)` (`D = |A + I - 1| ≈ 1`) where every edit triggers wide downstream breakage.
- **Zone of Uselessness (*CA Ch 14*)** — Purely abstract interfaces/base packages at `(I ≈ 1, A ≈ 1)` with zero or single unvaried dependents — leftover speculative BDUF scaffolding to inline and delete.
- **`common` / `utils` Dumping Grounds vs. Micro-Package Shotgun Surgery (*CA Ch 13*)** — Grab-bag shared packages violate `REP` (incoherent theme) and `CRP` (forcing consumers to rebuild/redeploy over unrelated dependencies). Conversely, hyper-split packages where every PR edits 6 packages in lockstep violate `CCP`.
- **Multi-Actor SRP & Low Class Cohesion (*CA Ch 7*, *CC Ch 10*)** — A module serving multiple stakeholder groups, failing the 25-word no-`and/or/if/but` test, hiding behind `Manager`/`Processor`/`Helper` weasel names, or exhibiting disjoint `methods × fields` clusters (`PrintPrimes` split signal).
- **LSP Substitutability Breakdowns (*CA Ch 9*)** — Generic callers branching on subtype/provider identity (`instanceof`, `provider === "acme"`, catching `NotImplementedError`) instead of uniform contracts + outer normalization adapters/config tables.

### Lens 3: Function, Naming, Data & Error-Boundary Craft (*CC Ch 2–8, 13–17*)

- **Parallel Type-Map / Branch Proliferation (*CC Ch 14 `Args`*)** — Adding a 3rd parallel map/field and parallel `parseX`/`setX`/`getX` or `switch` arm instead of extracting a cohesive polymorphic handler or exhaustive ADT.
- **Mixed Levels of Abstraction & Temporal Coupling (*CC Ch 3, 15, 17 `G30–G34`*)** — High-level domain policy interleaved with low-level string/byte/SQL mechanics; `F3`/`G15` boolean/selector flags; `F2` output arguments; CQS violations; or sequential `void` methods (`stepA(); stepB();`) silently coupled via mutated fields instead of a value-returning **bucket brigade**.
- **Misleading / Wrong-Abstraction Names & Rotting Comments (*CC Ch 2, 4, 16, 17*)** — Implementation-leaking names (`SerialDate`, `Modem.dial`), mutator-sounding pure functions (`date.addDays` vs. `plusDays`, `G20`), side-effecting getters (`N7`), unnamed magic values (`G25`), repeated unencapsulated offset expressions (`level + 1`, `G33`), commented-out code (`C5`), contradictory comments (`C2`), or "what" comments compensating for unextracted functions (`C3`). *(Preserve genuine "why / why-not / consequence" comments!)*
- **Caller-Hostile Error & Boundary Handling (*CC Ch 7, 8*)** — Catch fan-out across callers for vendor exceptions instead of a `LocalPort`-style wrapper translating into caller-needs domain errors; low-level `Result`/exception types leaking across layers; exceptions used for normal business cases instead of a **Special Case** object (`PerDiemMealExpenses`); nullable collection returns forcing repetitive null-check clutter; or raw third-party SDK/collection types crossing module APIs.
- **Concurrency SRP (*CC Ch 13*)** — Threading, worker-pool, or async scheduling plumbing tangled directly into domain logic instead of isolated behind a dedicated scheduler/executor seam. *(Structural separation only — do not audit for race conditions, deadlocks, or thread-safety bugs.)*

### Lens 4: Test Structure & The Test Boundary (*CC Ch 9, 17 `T9`*, *CA Ch 28*)

- **Structurally Coupled Fragile Tests (*CA Ch 28*)** — 1:1 test-class-per-internal-class suites mocking every private collaborator and asserting call sequences, freezing internal production structure so harmless refactorings break dozens of tests. Remedy: test behavior through a stable Use Case / **Testing API** boundary using fast in-memory fakes.
- **Full-Stack Plumbing in Business-Rule Tests (*CA Ch 28*)** — Exercising pure domain/use-case scenarios through volatile UI, login/auth, HTTP, and live database layers instead of isolating adapter tests from fast in-memory use-case tests.
- **Noisy Setup & Multi-Concept Grab-Bags (*CC Ch 9*)** — 30-line incidental setup drowning out `Build-Operate-Check` (missing a small Domain-Specific Testing Language), or stuffing multiple unrelated concepts into one `testMisc()` method (while *not* dogmatically splitting cohesive assertions on one result!).

---

## Severity Calibration

- **Critical:** Severe structural or architectural knots that block independent change or deployment — multi-component `ADP` dependency cycles cementing a monolith, core domain policy welded directly to outer DB/framework details across a module, or architectural erosion causing systemic change amplification across components.
- **High:** Inverted architectural dependencies (`Domain -> Infra/Web`), missing boundary at an active inflection point (3rd parallel type/switch sprawl, Kitty Problem across services), structural test coupling blocking refactoring, layer-skipping (`Controller -> Repository`) eroding the Use Case boundary, or multi-actor SRP collisions.
- **Medium:** Low class cohesion (`methods × fields` split candidates), Fat Humble Objects (logic in Views/Controllers/Gateways), `common`/`utils` CRP bloat, leaky Request/Response DTOs, error catch fan-out, mixed abstraction levels inside functions, concurrency plumbing tangled with domain logic, or noisy multi-concept tests.
- **Low:** Localized naming precision (`N1–N7`), semantic vertical ordering (`G10`), magic constants (`G25`), redundant/stale comments (`C2–C5`), or unexported `public` modifiers with low immediate blast radius.

---

## Output Format

Scale report length proportionally to target size (concise for a 60-line PR; comprehensive for a codebase audit). Cite exact `path/to/file:line` locations and relevant principle/heuristic IDs (e.g., `CA-DIP`, `CA-Ch34`, `CC-G31`).

```markdown
## Executive Verdict: <Sound | Sound with Targeted Fixes | Structural Debt Accumulating | Architectural Intervention Needed>

<2–4 sentences summarizing overall health: whether change cost tracks scope or fights shape, dependency direction integrity, and the single highest-leverage structural theme.>

### Architecture & Boundary Snapshot
- **Scope reviewed:** <PR #N / files / module / repo + structural_scan highlights if run>
- **Policy-to-Detail Direction:** <Pass / Leaking — summarize Level 0 I/O vs. Use Case / Entity isolation>
- **Cohesion, Coupling & Visibility:** <Actor alignment, ADP cycles, notable I/A/D or public-surface signals>
- **Test Boundary Health:** <Build-Operate-Check readability, structural coupling vs. Testing API, adapter isolation>

### Prioritized Findings

#### [CRITICAL | HIGH | MEDIUM | LOW] <Short, specific finding title> (`<Principle / Heuristic ID>`)
- **Location:** `<path/to/file:line>` (and related coupled sites)
- **Evidence:** <What the code currently does, quoting only minimal load-bearing lines/imports>
- **Why It Hurts:** <Concrete maintainability/structural mechanism: what change amplifies across N files, which actors collide, how dependencies invert, or why readability/refactoring suffers>
- **Incremental Remediation:**
  1. <Safe, test-preserving step 1>
  2. <Step 2 — proportional boundary/refactoring move, naming target visibility/ownership>

### Deliberate Restraint (Dogma Rejected)
- <1–3 brief bullets noting structures intentionally NOT flagged — e.g., why an ADT switch beats OO polymorphism here, why two actor-specific similar helpers must NOT be DRYed, or which seam should wait until a named inflection trigger.>

### Recommended Remediation Sequence
1. <Immediate / pre-merge or safety-net step>
2. <High-leverage structural seam>
3. <Opportunistic Boy-Scout cleanups>
```

---

## Reference Files & Tooling

| Path | Purpose & When to Read |
|---|---|
| `scripts/structural_scan.py` | Deterministic read-only static scanner (Screaming Architecture layout, LOC percentiles/outliers, Tarjan `ADP` cycles, `Ca`/`Ce`/`I`/`A`/`D` Main Sequence metrics, `public`/`export` counts, env/SQL/framework leak candidates). Run on module and codebase reviews. |
| `references/clean-code-craft-and-heuristics.md` | Deep guide to naming (`N1–N7`), function abstraction & arguments (`F1–F4`), comments (`C1–C5`), semantic formatting, and the maintainability/readability Chapter 17 catalog (`G1–G36`, `J1–J3`) with false-positive guardrails. |
| `references/data-objects-errors-and-boundaries.md` | Paradigm restraints, Immutable Core vs. Mutable Shell separation, Data/Object Anti-Symmetry, Law of Demeter nuances, `methods × fields` class cohesion clustering, caller-shaped error wrappers, Special Case pattern, and third-party Learning Tests/Adapters. |
| `references/test-structure-and-boundaries.md` | Clean unit test readability (`"HBchL"` Dual Standard, Build-Operate-Check DSLs, Single Concept) and curing the Fragile Tests Problem via a Testing API. |
| `references/solid-and-component-principles.md` | Architectural SOLID (Actor SRP & accidental duplication, OCP protection hierarchies, behavioral/REST LSP, static vs. architectural ISP, volatility DIP & Abstract Factories), `REP`/`CCP`/`CRP` Tension Triangle, and `ADP`/`SDP`/`SAP` `(I, A, D)` coupling metrics. |
| `references/clean-architecture-boundaries-and-details.md` | Topological Policy Level, Entities vs. Use Cases vs. DTOs, Screaming Architecture, 2D Actor × Layer slicing, Dependency Rule & Humble Objects, Partial Boundaries & Inflection-Point Calculus, `Main` plugins, Microservice Kitty Problem, Firmware/DB/Web/Framework quarantine, and Simon Brown's 4 Packaging Styles + compiler-enforced visibility. |
| `references/refactoring-and-remediation-playbooks.md` | Six step-by-step, green-tests refactoring playbooks (`Args` strangler migration, `ComparisonCompactor` temporal decoupling, `SerialDate` hierarchy/enum cleanup, `PrintPrimes` cohesion splitting, Framework/DB decoupling, and cycle/fragile-test healing). |
