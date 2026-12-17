# SOLID at the Architectural Scale and Component Principles (Cohesion, Coupling & Metrics)

Synthesized from *Clean Architecture* Chapters 7–14. Load this reference when reviewing module responsibilities, SOLID violations, interface design, monorepo/package structure, circular dependencies, shared-library bloat, or component coupling metrics.

## Table of Contents

1. [SRP: Actor Cohesion vs. Accidental Duplication (CA Ch 7)](#1-srp-actor-cohesion-vs-accidental-duplication-ca-ch-7)
2. [OCP: Unidirectional Component Protection Hierarchies (CA Ch 8)](#2-ocp-unidirectional-component-protection-hierarchies-ca-ch-8)
3. [LSP: Behavioral & Service-Contract Substitutability (CA Ch 9)](#3-lsp-behavioral--service-contract-substitutability-ca-ch-9)
4. [ISP: Language Coupling vs. Architectural Baggage (CA Ch 10)](#4-isp-language-coupling-vs-architectural-baggage-ca-ch-10)
5. [DIP: Volatility, Curved Boundaries & Abstract Factories (CA Ch 11)](#5-dip-volatility-curved-boundaries--abstract-factories-ca-ch-11)
6. [Component Cohesion: REP, CCP, CRP & The Tension Triangle (CA Ch 12–13)](#6-component-cohesion-rep-ccp-crp--the-tension-triangle-ca-ch-1213)
7. [Component Coupling: ADP, SDP, SAP & The `(I, A, D)` Metrics (CA Ch 14)](#7-component-coupling-adp-sdp-sap--the-i-a-d-metrics-ca-ch-14)

---

## 1. SRP: Actor Cohesion vs. Accidental Duplication (CA Ch 7)

### Correcting the Classic Misconception

- **What SRP is NOT:** *"A function/module should do just one thing."* That is the low-level function decomposition rule (`G30`), **not** SOLID's SRP!
- **What SRP IS:**
  > *"A module should be responsible to one, and only one, **actor**."*
  An **actor** is a distinct group of stakeholders/users sharing a single business reporting line and reason to request changes (e.g., CFO's accounting team vs. COO's HR operations team vs. CTO's DBA team). **Cohesion** is the force binding together the code responsible to a single actor.

### The Two Failure Modes (`Employee` Case Study)

When `Employee` combines `calculatePay()` (CFO), `reportHours()` (COO), and `save()` (CTO):
1. **Accidental Duplication Trap (Million-Dollar DRY Bug):** Both `calculatePay()` and `reportHours()` need non-overtime hours, so an engineer "cleans up duplication" into one shared `regularHours()` helper. Six months later, the CFO's team asks to tweak non-overtime hour rules for payroll; the developer edits `regularHours()`, payroll tests pass, and HR's `reportHours()` silently emits corrupted numbers!
   - **Review Rule:** **Never merge ("DRY") two similar-looking formulas, validators, or DTOs that serve different organizational actors!** Their similarity is *accidental*; coupling them turns independent stakeholder evolutions into cross-team landmines.
2. **Merge & Collision Churn:** Unrelated teams editing the same file for DBA schema tweaks and HR report changes trigger risky merge conflicts and cross-actor regressions.

### Structural Remedies

- Separate pure data (`EmployeeData`) from actor-dedicated modules (`PayCalculator`, `HourReporter`, `EmployeeSaver`) that know nothing about each other, each encapsulating its own private family of helper methods.
- If callers want a single convenient entry point, add a near-zero-logic **`EmployeeFacade`** (or let the primary domain object delegate lesser actor operations to dedicated collaborators).

---

## 2. OCP: Unidirectional Component Protection Hierarchies (CA Ch 8)

At the architectural level, Open-Closed means **extending system behavior (new reports, channels, storage, rules) without modifying high-value existing components**, achieved by combining **SRP partitioning** + **DIP arrow inversion**.

### Protection Hierarchy Rule (`FinancialReportGenerator` Blueprint)

> *"If component A should be protected from changes in component B, then component B must depend on component A."*

In the Financial Report architecture (`Web View -> Screen Presenter -> Controller -> Interactor <- Database`, and `PDF View -> Print Presenter -> Controller`):
- **`Interactor` sits at the apex, depending on nothing external:** Changes in SQL schemas, PDF pagination, HTML rendering, or HTTP controllers cause **zero line edits** inside `Interactor`.
- **Interfaces Belong to the Protected Consumer:** `FinancialDataGateway` is declared *inside* the `Interactor` component and implemented by `FinancialDataMapper` in `Database`. Placing `OrderRepository` inside `infrastructure/db/` instead of `domain/` or `usecases/` **fails to invert the component dependency**!
- **Block Transitive Dependencies (Information Hiding):** `Controller` calls `Interactor` through a narrow `FinancialReportRequester` input port using `FinancialReportRequest` (`<DS>`) rather than touching `FinancialReportGenerator` directly — preventing `Controller` from acquiring a transitive source dependency on internal `Financial entities`!

---

## 3. LSP: Behavioral & Service-Contract Substitutability (CA Ch 9)

Liskov Substitution governs **every interface/contract and its implementations** — class inheritance, Java/TS/Go/Rust interfaces, duck-typed Python/Ruby plugins, webhook payloads, and REST/gRPC service contracts.

### Two Archetypal Violations

- **Type/Class Contract Violation (`Square extends Rectangle`):** `Rectangle` promises `setW(5); setH(2)` leaves `area() == 10` (width and height vary independently). `Square` couples width and height side effects, breaking callers unless they pollute their logic with `if (r instanceof Square)`.
- **Service/API Contract Violation (Acme Taxi Dispatch):** An aggregator dispatches rides to partner taxi REST APIs via `/pickupAddress/.../pickupTime/.../destination/...`. Partner **Acme** misreads the spec and expects `/dest/...`.
  - *Toxic fix:* Hardcoding `if (driver.uri.startsWith("acme.com"))` inside dispatch logic — breeding bugs and cascading branches when Acme later acquires Purple Cab!
  - *Clean containment:* Isolating provider quirks into a **data-driven URI format configuration table** (or dedicated outer boundary adapter) so core dispatch orchestration treats all providers uniformly.

### Universal Review Smell for LSP

Whenever a generic consumer of an interface, base class, union port, or external API has to inspect concrete identity (`instanceof`, `type === "specialProvider"`, `if (vendor == "stripe")`, catching `UnsupportedOperationException`, or special-casing `null` from one implementation), **substitutability is broken**. Fix the hierarchy (stop claiming `Square` is-a mutable `Rectangle`) or push normalization into an outer adapter/config table.

---

## 4. ISP: Language Coupling vs. Architectural Baggage (CA Ch 10)

- **Class-Level ISP (`User1 -> U1Ops` vs `OPS`):** When `User1` calls only `op1()` on a fat `OPS` type exposing `op1..op3`, static type imports couple `User1` to signature changes in `op2()` and `op3()`. Narrow role interfaces (`U1Ops`) sever that compile/redeploy link.
- **Static vs. Dynamic Language Nuance:** In dynamically typed languages (Python, Ruby), duck typing avoids compile-time interface declarations, making *class-level* ISP less acute — **but architectural ISP still bites hard in every language!**
- **Architectural ISP (`System S -> Framework F -> Database D`):** When `S` depends on a bloated library/framework/shared-service `F` that drags in `D` (containing features `S` never uses), breaking changes, build failures, or unnecessary upgrades inside unused parts of `D` cascade straight into `S`.
- **Review Signals:** Implementations throwing `NotImplementedError` / `UnsupportedOperationException`; unit tests forced to mock 12 unused methods on a fat repository/service interface; importing a monolithic `common-sdk` that pulls Postgres, Kafka, and S3 clients into a pure domain worker.

---

## 5. DIP: Volatility, Curved Boundaries & Abstract Factories (CA Ch 11)

### The Volatility Filter (Crucial Anti-Dogma Rule!)

DIP does **NOT** mean *"wrap every concrete class in an interface"*!
- **Stable Concretions Are Safe:** `java.lang.String`, `std::vector`, `Instant`, or immutable domain value types (`Money`, `EmailAddress`) are concrete yet **non-volatile**. Depending on them directly is desirable; wrapping them in interfaces is cargo-cult bloat.
- **Volatile Concretions Require Inversion:** Modules actively under development, stateful infrastructure clients, external integrations, and mutable business strategies are **volatile** — depend on caller-owned abstract interfaces instead, because interfaces change far less frequently than implementations.

### Four DIP Coding Rules & The `AbstractFactory` Boundary Pattern

1. Do not refer to volatile concrete classes.
2. **Do not derive from volatile concrete classes** (inheritance is the tightest, most rigid coupling in static languages).
3. **Do not override concrete functions** (concrete base methods drag along hidden dependencies; extract an abstract base method instead).
4. Never mention the name of anything concrete and volatile inside abstract policy components.

**How Object Creation Crosses the Curved Boundary (Figure 11.1):**
- **Abstract Side (High-Level Component):** Owns `Application`, `Service` (`<<I>>`), and `ServiceFactory` (`<<I>>` with `makeSvc()`).
- **Concrete Side (Low-Level Component):** Owns `ConcreteImpl` (implements `Service`) and `ServiceFactoryImpl` (implements `ServiceFactory` and creates `ConcreteImpl`).
- Every source dependency crossing the boundary points **toward the Abstract side**, opposite to runtime control flow! Unavoidable concrete instantiations are **quarantined inside `Main`**.

---

## 6. Component Cohesion: REP, CCP, CRP & The Tension Triangle (CA Ch 12–13)

A **Component** is a **unit of deployment** (`.jar`, `.dll`, wheel, npm package, crate, service image) capable of independent development when boundaries hold. Three principles govern which classes belong together:

- **REP (Reuse/Release Equivalence Principle — Inclusive):** *"The granule of reuse is the granule of release."* Everything in a reusable component must share a coherent theme, version, and release notes. (`utils`/`common` grab-bags fail REP.)
- **CCP (Common Closure Principle — Inclusive):** *"Gather into components those classes that change for the same reasons and at the same times."* SRP/OCP at component scale: a typical requirement change should touch **1 component**, not 8!
- **CRP (Common Reuse Principle — Exclusive):** *"Don't force users of a component to depend on things they don't need."* ISP at component scale: if consumers only want 1 class out of 40 in component `B`, every unrelated edit to the other 39 classes forces consumers of `B` to rebuild, retest, and redeploy.

### The Cohesion Tension Triangle (Figure 13.1)

Optimizing any two vertices penalizes the third:
- **REP + CRP (neglecting CCP):** *Too many components change* on every simple feature (micro-package shotgun surgery!).
- **REP + CCP (neglecting CRP):** *Too many unneeded releases/rebuilds* hit unaffected downstream consumers (monolithic shared libraries!).
- **CCP + CRP (neglecting REP):** *Hard for external teams to reuse.*

**Maturity Rule for Code Review:** Early-stage / single-product repos belong on the **right edge (`CCP + CRP`)** — optimize for rapid developability and localized changes rather than premature library versioning! Slide toward **REP** only as genuine multi-project reuse emerges.

---

## 7. Component Coupling: ADP, SDP, SAP & The `(I, A, D)` Metrics (CA Ch 14)

### 1. ADP (Acyclic Dependencies Principle)

> *"Allow no cycles in the component dependency graph."*

- **Why Cycles Are Critical Defects:** A cycle `Entities -> Authorizer -> Interactors -> Entities` fuses all three components into **one indivisible super-component** — destroying isolated unit testing, topological build order, and staged releases.
- **Two Exact Ways to Break Any Cycle:**
  1. **Apply DIP:** Create an interface (`Permissions`) *inside* `Entities` and have `Authorizer` implement it, flipping the arrow `Authorizer -> Entities`.
  2. **Extract a New Shared Leaf Component:** Move the data/types both need into a new component `C` with `Fan-out = 0` so both point downward to `C`.

### 2. SDP (Stable Dependencies Principle) & Instability Metric `I`

> *"Depend in the direction of stability."*

- **Definitions:**
  - `Ca` (**Fan-in**): external classes depending on classes inside this component.
  - `Ce` (**Fan-out**): internal classes depending on classes outside this component.
  - **Instability:** `I = Ce / (Ca + Ce)` in `[0, 1]`.
    - `I = 0`: Maximally **stable** (heavily depended on, zero outgoing dependencies -> high responsibility, hard to change).
    - `I = 1`: Maximally **unstable** (zero dependents, depends on others -> irresponsible, trivial to change).
- **SDP Rule:** Every dependency arrow `X -> Y` should flow toward **decreasing `I`** (`I(Y) < I(X)`). When a stable core module (`I = 0.1`) imports a flexible/volatile feature module (`I = 0.9`), break the SDP violation by extracting a pure-interface port component (`I = 0`) that both depend on!

### 3. SAP (Stable Abstractions Principle) & Main Sequence Distance `D`

> *"A component should be as abstract as it is stable."* (`SDP + SAP = Component DIP`)

- **Abstractness:** `A = Na / Nc` in `[0, 1]` (`Na` = interfaces/abstract types/traits/protocols; `Nc` = total types in component).
- **The `(I, A)` Plane & Zones of Exclusion:**
  - **Ideal Main Sequence:** Diagonal line from `(I=0, A=1)` (stable abstract policy/ports) to `(I=1, A=0)` (unstable concrete adapters & `Main`).
  - **Zone of Pain `(I ≈ 0, A ≈ 0)`:** Concrete *and* heavily depended upon!
    - *Benign case:* Non-volatile stdlib/value-object packages (`String`, `Money`) — nobody changes them, so zero pain.
    - *Pathological case:* **Volatile** concrete database schemas, ORM models, or concrete `common` utility God-packages imported by 50 modules — every change hurts everywhere!
  - **Zone of Uselessness `(I ≈ 1, A ≈ 1)`:** Abstract interfaces/base classes with **zero incoming dependents** — dead speculative over-engineering!
- **Distance from the Main Sequence:**
  `D = |A + I - 1|` in `[0, 1]` (`0` = right on the Main Sequence; `> 0.5` = strong outlier worth inspecting, using git churn/volatility to distinguish benign `(0, 0)` value packages from painful ones).
