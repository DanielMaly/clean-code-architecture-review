# Refactoring and Remediation Playbooks (Safe, Incremental, Test-Preserving)

Synthesized from *Clean Code* Chapters 3, 10, 12, 14 (`Args`), 15 (`ComparisonCompactor`), 16 (`SerialDate`) and *Clean Architecture* Chapters 14, 24, 28, 34. Load this reference when formulating concrete remediation steps for review findings so recommendations are incremental, behavior-preserving, and proportional rather than risky "rewrite from scratch" mandates.

## Table of Contents

1. [Golden Rules of Clean Remediation](#1-golden-rules-of-clean-remediation)
2. [Playbook 1: Strangling Parallel Type-Maps & Switch Proliferation (`Args`, CC Ch 14)](#2-playbook-1-strangling-parallel-type-maps--switch-proliferation-args-cc-ch-14)
3. [Playbook 2: Eliminating Hidden Temporal Coupling & Index Soup (`ComparisonCompactor`, CC Ch 15)](#3-playbook-2-eliminating-hidden-temporal-coupling--index-soup-comparisoncompactor-cc-ch-15)
4. [Playbook 3: Healing Implementation-Leaking Types, Base-to-Subtype Cycles & Primitive Codes (`SerialDate`, CC Ch 16)](#4-playbook-3-healing-implementation-leaking-types-base-to-subtype-cycles--primitive-codes-serialdate-cc-ch-16)
5. [Playbook 4: Splitting Low-Cohesion Classes & Long Multi-Arg Functions (`PrintPrimes` & `SetupTeardownIncluder`)](#5-playbook-4-splitting-low-cohesion-classes--long-multi-arg-functions-printprimes--setupteardownincluder)
6. [Playbook 5: Decoupling Domain Policy from Framework/DB/Web Marriage (CA Ch 20–24, 30–34)](#6-playbook-5-decoupling-domain-policy-from-frameworkdbweb-marriage-ca-ch-2024-3034)
7. [Playbook 6: Breaking Component Cycles & De-Fragilizing Test Suites (CA Ch 14, 28)](#7-playbook-6-breaking-component-cycles--de-fragilizing-test-suites-ca-ch-14-28)

---

## 1. Golden Rules of Clean Remediation

- **Never Recommend a Big-Bang Rewrite:** *"One of the best ways to ruin a program is to make massive changes to its structure in the name of improvement."* Every remediation must decompose into tiny steps where unit and acceptance tests stay **green after every commit**.
- **Keep a Safety Net First:** Before restructuring poorly tested legacy code (`SerialDate`), establish characterization tests around the public boundary so structural refactorings stay verifiably behavior-preserving.
- **Stop Feature Addition at the Inflection Point:** When a PR adds the **3rd parallel type/branch** onto a straining structure (`intArgs` alongside `booleanArgs` and `stringArgs`), recommend pausing to extract the abstraction *first*, then landing the new variant cleanly in a fraction of the diff risk.
- **Expect Temporary Scaffolding ("Rubik's Cube" Moves):** Safe incremental refactoring temporarily introduces dual-writes, adapter shims, or widening before deleting old maps/branches. Judge the trajectory and settled state.
- **Apply Beck's Rule 4 Counterweight:** Stop refactoring once tests pass (Rule 1), real duplication is gone (Rule 2), and intent is clear (Rule 3) — **never add interfaces, wrapper classes, or DTO layers that fail to earn their keep!**

---

## 2. Playbook 1: Strangling Parallel Type-Maps & Switch Proliferation (`Args`, CC Ch 14)

**Trigger Smell:** A class/module maintains parallel collections (`booleanArgs`, `stringArgs`, `intArgs`), parallel `parseX` / `validateX` / `setX` / `getX` methods, `if/else` or `instanceof` dispatch chains, and shared mutable cursor/error fields (`errorCode`, `currentArgument++`).

**Incremental Strangler Steps:**
1. **Verify safety net:** Ensure unit + integration tests cover every existing variant plus invalid/missing/wrong-type inputs (watch for hidden contracts like wrong-type getters returning `false`/`0` instead of throwing!).
2. **Introduce empty handler/marshaler interface alongside existing code:** Define `ArgumentMarshaler` (or closed ADT + exhaustive handler table if operations vary faster than types) with `set(Iterator<String>)` and `get()`. Nothing calls it yet; tests stay green.
3. **Migrate ONE simplest variant (`Boolean`) end-to-end:** Replace `Map<Key, Boolean>` with `Map<Key, ArgumentMarshaler>` for booleans only, routing `set` and `getBoolean` through `BooleanArgumentMarshaler`. Run tests; fix null/cast edge cases immediately.
4. **Add unified `Map<Key, ArgumentMarshaler>` beside legacy maps:** Dual-populate both the unified map and remaining legacy maps (`stringArgs`, `intArgs`), migrate lookups one variant at a time (`String`, then `Integer`), and **delete each legacy map the moment its last reader is gone**.
5. **Collapse type dispatch into polymorphism:** Move per-type parsing and validation errors inside each `Marshaler` implementation so the central `if/else` chain collapses to a single `marshaler.set(currentArgument)` call.
6. **Replace shared array + mutable index cursor with an explicit `Iterator` / stream value** passed into `set(...)`.
7. **Extract error representation (`ArgsException` + `ErrorCode`) into its own module** so parsing logic contains zero human-string formatting.
8. **Prove extensibility:** Add the new requested variant (`DoubleArgumentMarshaler`) test-first — touching *only* the new marshaler class, one factory/schema registration line, and one typed accessor.

---

## 3. Playbook 2: Eliminating Hidden Temporal Coupling & Index Soup (`ComparisonCompactor`, CC Ch 15)

**Trigger Smell:** Sequential `void` helper calls (`findCommonPrefix(); findCommonSuffix();`) silently communicating via mutated instance fields; `...Index` vs `...Length` variables littered with `+ 1` / `- 1` adjustments; mixed analysis and string formatting; negative conditionals (`!shouldNotCompact()`).

**Incremental Steps:**
1. **Positivize and encapsulate guard conditionals (`G28`, `G29`):** Extract complex entry guards into a positive predicate (`canBeCompacted()`), avoiding double negations.
2. **Separate computation/analysis from presentation/formatting (`G30`):** Split methods that both compute bounds/diffs and build output strings into an analysis phase and clean formatting helpers.
3. **Convert `void` field-mutating helpers to value-returning functions (`G11`)** to expose hidden dataflow dependencies!
4. **Cure exposed temporal coupling (`G31`) without arbitrary parameters (`G32`):**
   - If `findCommonSuffix()` breaks unless `findCommonPrefix()` ran first, either chain them via a **bucket brigade** (`suffix = findCommonSuffix(expected, actual, prefixLength)` where `prefixLength` is genuinely part of the suffix bound!) OR compose them inside one orchestrating method (`findCommonPrefixAndSuffix()`) while keeping individual steps private.
5. **Normalize 0-based `Index` vs. `Length` vocabulary (`G33`):** Replace 1-based pseudo-indices with true 0-based `suffixLength = 0` and encapsulate end-indexing in a single named helper (`charFromEnd(s, offset)`).
6. **Prune newly exposed dead guards (`G9`):** Once off-by-one arithmetic disappears, re-check surrounding `if (len > 0)` guards against the test suite and delete unreachable branches.

---

## 4. Playbook 3: Healing Implementation-Leaking Types, Base-to-Subtype Cycles & Primitive Codes (`SerialDate`, CC Ch 16)

**Trigger Smell:** Abstract/domain type named after storage mechanics (`SerialDate`), base class instantiating concrete subclass (`SpreadsheetDate`), `int`/`string` type codes validated by `isValidXCode()` everywhere, constants placed on the wrong class in a hierarchy.

**Incremental Steps:**
1. **Break Base -> Derivative dependency cycles (`G7`) with `AbstractFactory`:** Extract `DayDateFactory` (`makeDate`, `getMinimumYear`, `getMaximumYear`) implemented by `SpreadsheetDateFactory` so the abstract base layer never imports or mentions any concrete derivative.
2. **Push implementation constants to their true owner (`G6`) & make logical dependencies physical (`G22`):** Move Excel-epoch bounds down into `SpreadsheetDate`. Where a base algorithm silently assumes a subclass fact (e.g., ordinal day 0 is Saturday), add an explicit abstract hook (`getDayOfWeekForOrdinalZero()`).
3. **Replace primitive integer/string codes with rich Enums/ADTs (`J3`, `G14`):** Introduce `Month`, `Day`, `DateInterval` types owning their own `parse()`, `quarter()`, `lastDay()` operations — deleting scattered `isValidMonthCode()` checks and curing Feature Envy.
4. **Rename mutator-sounding pure methods (`G20`):** Rename immutable `date.addDays(7)` (which looks like an in-place mutation when return value is ignored!) to `date.plusDays(7)`.
5. **Rename implementation-leaking public types (`N2`)** (`SerialDate -> DayDate`, `toSerial -> toOrdinal`) using deprecation shims if external callers exist.

---

## 5. Playbook 4: Splitting Low-Cohesion Classes & Long Multi-Arg Functions (`PrintPrimes` & `SetupTeardownIncluder`)

**Trigger Smell:** A 60–300 line function with 10 locals and 4 levels of nesting, OR a 500-line class whose methods divide into disjoint field-usage clusters.

**Incremental Steps:**
1. **Method -> Class Promotion (`SetupTeardownIncluder`):**
   - Create a dedicated package-private/internal helper class whose constructor accepts the function's parameters (`pageData`, `isSuite`) and initializes shared working state (`buffer`, `crawler`) as private fields.
   - Move the long function body into `execute()` / `render()` on the new class.
   - Extract single-level-of-abstraction private methods (`includeSetupPages()`, `includeTeardownPages()`) — notice they now require **zero parameter threading** because they share cohesive fields!
2. **Cohesion-Cluster Class Extraction (`PrintPrimes`):**
   - Once small methods exist, inspect `methods × fields`.
   - When `{printPage, printRow, printHeader}` touch only `{rowsPerPage, columnsPerPage, printStream}` while `{generate, crossOutMultiples}` touch only `{primes, multiplesOfPrimeFactors}`, extract `RowColumnPagePrinter` and `PrimeGenerator` as standalone cohesive classes coordinated by a thin entry point (`PrimePrinter`).

---

## 6. Playbook 5: Decoupling Domain Policy from Framework/DB/Web Marriage (CA Ch 20–24, 30–34)

**Trigger Smell:** Controller/route handler or `@Injectable` service mixes HTTP status codes, `req`/`res`/headers, ORM `@Entity` queries, `.where()` joins, and critical business calculations in one tangled flow.

**Proportional Extraction Steps:**
1. **Isolate pure Critical Business Rules into plain Entities/functions (CA Ch 20):** Pull calculations and state invariants (`Loan.applyInterest`, pricing, eligibility) into plain types/functions with zero framework, ORM, or HTTP imports. Unit-test them directly in memory.
2. **Define a consumer-owned Gateway port (CA Ch 8, 22, 23):** Declare a narrow domain-language repository/gateway interface (`LoanRepository.findById`, `save`) *inside* the use-case/domain package — returning plain domain `Entity` objects, never ORM rows or `ResultSet`s.
3. **Extract the Use Case Interactor with plain `Request`/`Response` structs (CA Ch 20, 31):**
   - Accept a plain `InputData` struct (no `HttpServletRequest`, `NextRequest`, JWT headers, or ORM entities) and return a plain `OutputData` / domain error sum type (no HTTP `404`/`422` codes or `Entity` references!).
4. **Make outer shells Humble Objects (CA Ch 23):**
   - **Controller/Handler:** Parse HTTP/queue payload -> call Use Case -> map `OutputData` / domain error to HTTP status/JSON (or invoke `Presenter -> ViewModel`).
   - **Database Gateway Impl:** Run SQL/ORM queries and map persistence rows <-> domain Entities.
5. **Lock the seam with compiler visibility (Simon Brown, CA Ch 34):** Make concrete `*RepositoryImpl`, ORM models, and internal use-case helpers **package-private / `internal` / unexported** so outer controllers *cannot* bypass the Use Case port to hit the DB directly!

---

## 7. Playbook 6: Breaking Component Cycles & De-Fragilizing Test Suites (CA Ch 14, 28)

### Breaking a Package/Module Cycle (`A -> B -> C -> A`, ADP)

1. Identify the weakest/wrong-direction edge in the cycle (specifically where a **higher-level / lower-`I` policy module `A`** imports a **lower-level / higher-`I` module `B`**).
2. **Option A — Invert via DIP:** Define the narrow interface `A` actually needs *inside `A`* (`PermissionsVerifier`), remove `A`'s import of `B`, have `B` implement `A.PermissionsVerifier`, and wire `B` into `A` in `Main`.
3. **Option B — Extract Shared Leaf Component:** If `A` and `B` merely share pure value types/schemas, move those pure types into a leaf package `D` (`Ce = 0`) so both `A -> D` and `B -> D` point cleanly toward stability.
4. Add a CI cycle check (`madge --circular`, `dependency-cruiser`, `ArchUnit`, `tach`) immediately so the cycle never regresses.

### Curing Mock-Heavy, Structurally Coupled Fragile Tests (CA Ch 28)

1. Identify unit tests mirroring internal helper classes 1:1 with brittle `verify(mockInternalCollaborator)` interaction assertions.
2. Introduce an in-memory **Testing API** at the Use Case / Component boundary backed by fast deterministic in-memory fakes (`InMemoryOrderRepository`, `FakeClock`) rather than pervasive internal mocks.
3. Migrate fragile internal-wiring tests into behavioral **Single-Concept** tests (`Build-Operate-Check` in a small Domain-Specific Testing Language) at the Use Case boundary — freeing internal classes to be merged, split, or refactored with zero test breakage!
