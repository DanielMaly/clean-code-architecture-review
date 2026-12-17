# Data vs. Objects, Paradigm Restraints, Error Handling, and Third-Party Boundaries

Synthesized from *Clean Code* Chapters 6, 7, 8, 10 and *Clean Architecture* Chapters 3–6. Load this reference when reviewing domain modeling, class cohesion, ADTs vs. OOP polymorphism, mutability, error handling, nullability, or third-party SDK/API integration seams.

## Table of Contents

1. [The Three Paradigm Restraints (CA Ch 3–6)](#1-the-three-paradigm-restraints-ca-ch-36)
2. [Segregation of Mutability: Functional Core & Mutable Shell (CA Ch 6)](#2-segregation-of-mutability-functional-core--mutable-shell-ca-ch-6)
3. [Data/Object Anti-Symmetry & Law of Demeter Nuances (CC Ch 6)](#3-dataobject-anti-symmetry--law-of-demeter-nuances-cc-ch-6)
4. [Class Size, Cohesion Clusters & Change Organization (CC Ch 10)](#4-class-size-cohesion-clusters--change-organization-cc-ch-10)
5. [Error Handling & Caller-Shaped Error Boundaries (CC Ch 7)](#5-error-handling--caller-shaped-error-boundaries-cc-ch-7)
6. [Third-Party Boundaries, Wrappers & Learning Tests (CC Ch 8)](#6-third-party-boundaries-wrappers--learning-tests-cc-ch-8)

---

## 1. The Three Paradigm Restraints (CA Ch 3–6)

Programming paradigms are **negative disciplines** — each removes a dangerous capability rather than adding expressive power, and each governs one of the three core architectural concerns:

| Paradigm | Capability Removed / Disciplined | Architectural Domain | Primary Review Question |
|---|---|---|---|
| **Structured Programming** | Unrestricted **direct** transfer of control (`goto`) -> `sequence`, `selection`, `iteration` | **Algorithmic Decomposition** & **Readability** | Is control flow decomposed into small, linear, single-purpose units without tangled nested branching? |
| **Object-Oriented Programming** | Unrestricted **indirect** transfer of control (raw function pointers) -> safe **polymorphism** | **Component Separation** & **Dependency Inversion** | Do source-code `import`s point *against* runtime control flow where high-level policy calls low-level details? |
| **Functional Programming** | Unrestricted **variable assignment** -> **immutability** | **Data Flow** & **Local Reasoning** | Where does mutable state live, who mutates it, and would a pure transformation make this module simpler to read and compose? |

- **Encapsulation Reality Check (CA Ch 5):** Modern OO languages (`C++`, `Java`, `C#`, `TypeScript`) actually provide *weaker* physical compilation encapsulation than C forward-declared opaque `struct` pointers in `.h`/`.c` splits. Do not confuse `private` fields accompanied by reflexive getters/setters with real encapsulation.

---

## 2. Segregation of Mutability: Functional Core & Mutable Shell (CA Ch 6)

Separating pure computation from state mutation dramatically improves **local reasoning, modularity, and structural testability**:
- **Immutable Functional Core + Thin Mutable Shell:** Partition modules explicitly into an **Immutable Functional Core** (pure calculations, domain rules, state transitions `(state, event) -> (nextState, commands)` with zero in-place mutation) and a **Thin Mutable/I/O Shell** (persistence, state updates, external I/O). Flag business calculations that mutate shared state in place when returning new values would keep data flow explicit and self-contained.
- **Append-Only / Event-Sourced Modeling (`CR`, Not `CRUD`):** In ledger, billing, workflow, and audit domains, modeling state as append-only immutable facts/events with derived projections often simplifies domain boundaries and decouples read models from write models.

---

## 3. Data/Object Anti-Symmetry & Law of Demeter Nuances (CC Ch 6)

**"Everything is an object" is a myth.** Objects and Data Structures are **diametrical opposites**:
- **Objects** *hide* their data representation behind abstractions (`Vehicle.getPercentFuelRemaining()`, `Point.setPolar(r, theta)`) and expose **behavioral operations**.
- **Data Structures** (DTOs, records, ADTs, structs) *expose* their data publicly and carry little or no behavior.

### The Axis-of-Change Decision Matrix (Crucial Review Tool!)

| Expected Future Change Axis | Best Fit: **Data Structures + Functions (Procedural / Functional ADTs)** | Best Fit: **Polymorphic Objects (OO Interfaces / Subtypes)** |
|---|---|---|
| **Adding new operations/functions** (`perimeter()`, `serialize()`, `render()`) | **Easy:** Add one new function matching over existing types; zero existing data types change. | **Hard:** Must modify the interface and *every single implementing class*! |
| **Adding new data variants/types** (`Triangle`, `CryptoPaymentMethod`, `S3StorageAdapter`) | **Hard:** Every existing function's `switch`/`match` statement must be modified! | **Easy:** Add one new class implementing the interface; zero existing callers change! |

**Review Diagnostic:**
- Flag **forced OO polymorphism** over a *closed, stable set of domain data shapes* where new operations/reports/transformations are added constantly (causing interface churn or clumsy Visitor boilerplate).
- Flag **procedural `switch`/`if-else`/`instanceof` sprawl** over an *open, growing set of plugin/provider/variant types* where adding one variant touches 12 files.

### Hybrids: The Worst of Both Worlds

- **Smell:** A class mixing non-trivial business methods with public fields or reflexive getters/setters (`getGallonsOfGasoline()` / `setGallonsOfGasoline()`) that expose its internal representation to external procedural callers — including **Active Record** classes stuffed with business rules alongside `save()`/`find()`.
- **Harm:** Hard to add new functions *and* hard to add new data structures; invites Feature Envy across callers.
- **Fix:** Split cleanly! Keep DTOs, database rows, and Active Records strictly as behavior-free data structures, and wrap/consume them inside true domain objects or pure domain functions that hide internal state.

### Law of Demeter (`G36`) — Avoiding False Positives!

Method `f` on object `C` may call methods only on `C`, objects `f` creates, arguments passed to `f`, and fields of `C` — *never* on objects returned by previous calls (`ctxt.getOptions().getScratchDir().getAbsolutePath()`).
- **When to FLAG:** When `ctxt`, `Options`, and `ScratchDir` are **behavioral objects** whose internal graph should be hidden! Remedy: **Tell, Don't Ask** — ask `ctxt` to perform the high-level goal (`ctxt.createScratchFileStream(classFileName)`). Note: assigning intermediates to 3 local variables does *not* cure the transitive coupling!
- **When NOT to flag (False Positive!):** When `ctxt.options.scratchDir.absolutePath` navigates **pure, passive data structures** (configuration trees, parsed ASTs, immutable DTOs, JSON payloads), or chains **immutable fluent builders / collection pipelines** (`items.filter(...).map(...)`). Data structures naturally expose their shape; Law of Demeter applies only to behavioral objects!

---

## 4. Class Size, Cohesion Clusters & Change Organization (CC Ch 10)

Functions are measured in physical lines; **classes are measured in responsibilities**. Even a 5-method class (`SuperDashboard` mixing UI focus state with `getMajorVersionNumber`/`getBuildNumber`) has too many responsibilities.

### Concrete Class-Splitting Diagnostics

- **The 25-Word Test:** Describe what the class does in <=25 words *without* using `"if"`, `"and"`, `"or"`, or `"but"`. Any conjunction exposes multiple responsibilities.
- **Weasel-Word Class Names:** `Manager`, `Processor`, `Super`, `Coordinator`, `Helper`, `Handler`, `Util`, `Service` (when masking an incoherent grab-bag).
- **Bipartite Method × Field Cohesion Clustering (`PrintPrimes` Technique):**
  - Construct a mental matrix of `methods × instance fields`.
  - High cohesion means almost every method uses almost every field (`Stack` with `elements` and `topOfStack`).
  - **The Extraction Signal:** When decomposing a large method into smaller helpers with short parameter lists, you promote shared locals into instance fields. Whenever **subset A of methods touches only fields `{f1, f2}`** while **subset B of methods touches only fields `{f3, f4, f5}`**, those disjoint clusters are **separate classes crying to get out** (`PrimePrinter` vs. `RowColumnPagePrinter` vs. `PrimeGenerator`).
  - *Expectation check:* Splitting one tangled 1-page script into 3 cohesive classes often increases total line count (due to descriptive names, explicit constructor/method signatures, and whitespace) while drastically cutting cognitive load and testing scope.
- **Real-Change Trigger vs. Premature Explosion (`Sql` Rule):** Refactoring monolithic `Sql` into `SelectSql`, `InsertSql`, `UpdateSql` pays off **as soon as you actually open up `Sql` to add `Update` or modify `Select`**. If a class is logically complete and dormant, leave it alone until real change arrives!

---

## 5. Error Handling & Caller-Shaped Error Boundaries (CC Ch 7)

> *"Error handling is important, but if it obscures logic, it's wrong."*

### Core Diagnostics & Refactorings

- **Separate the Algorithm from Error Policy:** When `sendShutDown()` interleaves business steps with error checks and logging, extract the clean business path into `tryToShutDown()` and leave `sendShutDown()` as a crisp `try { tryToShutDown(); } catch (DeviceShutDownError e) { logger.log(e); }`.
- **Define Error Types in Terms of the *Caller's* Needs (`LocalPort` Wrapper Pattern — High Leverage!):**
  - *Smell:* Five callers of third-party `ACMEPort.open()` each write triplicated `catch` blocks (or `match` arms) for `DeviceResponseException`, `ATM1212UnlockedException`, and `GMXError`, doing the exact same error reporting in every block.
  - *Fix:* Wrap `ACMEPort` inside a domain-owned `LocalPort` that catches all vendor exceptions and translates them into a single `PortDeviceFailure`! Only introduce distinct error subtypes when a caller genuinely takes *different recovery actions* for one failure vs. another.
- **Signature Ripple Across Layers (Checked Exceptions & Typed `Result<T, E>`):**
  - Java checked exceptions failed at scale because adding a low-level `throws` forced signature edits across every intermediate layer, violating OCP and breaking encapsulation.
  - **Modern `Result<T, E>` / `Either` Translation Rule (Rust, TypeScript, Scala, Kotlin, Go):** Explicit return-type errors are clean **if and only if** each architectural layer translates low-level adapter errors (`SqlxError`, `ReqwestError`, `RedisError`) into **domain/port error types owned by that boundary**, rather than leaking union/nested infrastructure error types all the way up through domain signatures!
- **Eliminate Exception-as-Control-Flow via Special Case Pattern:**
  - *Smell:* `try { total += dao.getMeals(id).getTotal(); } catch (MealExpensesNotFound e) { total += getMealPerDiem(); }` — using exceptions for a normal, expected business case ("employee claimed per-diem instead of itemized meals").
  - *Fix:* Have `getMeals(id)` return a `PerDiemMealExpenses implements MealExpenses` **Special Case object** whose `getTotal()` returns the per-diem rate. Caller simplifies to `total += dao.getMeals(id).getTotal();`.
- **Avoid Defensive Null-Check Clutter:**
  - Return empty collections (`[]`, `Collections.emptyList()`) instead of `null` so callers iterate cleanly without repetitive `if (list != null)` guards.
  - Use `Option<T>` / nullable types only at honest absence boundaries and Special Case objects where default polymorphic behavior exists, keeping interior domain functions clean of defensive `null`/`undefined` boilerplate.

---

## 6. Third-Party Boundaries, Wrappers & Learning Tests (CC Ch 8)

Library and SDK providers optimize for **broad applicability**; application teams need **narrow, domain-constrained interfaces**.

- **Confine Broad/Foreign Types Behind Narrow Wrappers (`Sensors` over `Map`):**
  - Passing raw third-party types (`aws-sdk` responses, `AxiosResponse`, ORM query builders, unconstrained `Map<String, Object>`) across public module signatures exposes dangerous mutation methods (`clear()`), scatters type/schema assumptions, and turns vendor major-version upgrades into 100-file rewrites.
  - *Pragmatic Nuance:* Do **not** wrap every local `Map` or collection used privately inside a single module! Wrap or adapt foreign/broad types **when they would otherwise cross module/layer boundaries**.
- **Design "The Interface You Wish You Had" (`Transmitter` -> `TransmitterAdapter`):**
  - When integrating an unstable, external, or not-yet-built subsystem, define a clean domain-vocabulary port (`Transmitter.transmit(frequency, stream)`) owned by your caller, test your caller immediately against a lightweight `FakeTransmitter`, and isolate all vendor-API impedance mismatch inside a thin `TransmitterAdapter`.
- **Learning Tests as Zero-Cost Upgrade Canaries:**
  - Instead of debugging third-party library quirks inside production workflows, write standalone **Learning Tests** (`LogTest`) that verify the exact third-party behavior your adapter relies on. Keep them in the repo: whenever Renovate/Dependabot bumps that dependency, those boundary tests catch silent behavioral breaking changes immediately!
