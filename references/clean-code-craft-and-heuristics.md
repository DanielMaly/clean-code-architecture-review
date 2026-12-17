# Clean Code: Craft, Readability, and the Complete Heuristics Catalog

Synthesized from *Clean Code* Chapters 1–5 and Chapter 17. Load this reference when reviewing naming, function structure, abstraction levels, comments, file/vertical organization, or line-level code smells in PRs, changesets, and modules.

## Table of Contents

1. [Economics of Cleanliness & The 10:1 Reading Ratio](#1-economics-of-cleanliness--the-101-reading-ratio)
2. [Naming Diagnostics & Refactoring Moves (Ch 2 & N1–N7)](#2-naming-diagnostics--refactoring-moves-ch-2--n1n7)
3. [Functions: Abstraction Levels, Arguments & Side Effects (Ch 3 & F1–F4)](#3-functions-abstraction-levels-arguments--side-effects-ch-3--f1f4)
4. [Comments: High-Value Rationale vs. Rot & Noise (Ch 4 & C1–C5)](#4-comments-high-value-rationale-vs-rot--noise-ch-4--c1c5)
5. [Semantic Formatting: What Auto-Formatters Cannot Fix (Ch 5)](#5-semantic-formatting-what-auto-formatters-cannot-fix-ch-5)
6. [Master Smells & Heuristics Reference (`C1–T9`, Ch 17)](#6-master-smells--heuristics-reference-c1t9-ch-17)

---

## 1. Economics of Cleanliness & The 10:1 Reading Ratio

- **Why messes slow velocity immediately:** Productivity decays asymptotically toward zero as tangles force engineers to trace unintended cross-module interactions before every edit. Adding headcount worsens the curve because newcomers cannot distinguish changes that honor design intent from changes that subvert it. A "Grand Redesign in the Sky" tiger-team rewrite rarely escapes the trap: the legacy system keeps evolving while the rewrite chases a moving target for years.
- **The 10:1 Reading-to-Writing Ratio:** Developers spend >10× more time reading and navigating surrounding code than typing new characters. Making code easier to read *is* what makes code faster to write.
- **Complementary Practitioner Lenses (Ch 1):**
  - *Bjarne Stroustrup:* Elegant, **efficient**, straightforward logic where bugs cannot hide, minimal dependencies, **complete error handling** following an explicit strategy (broken windows tempt unprincipled hacks).
  - *Grady Booch:* Reads like well-written prose; crisp, matter-of-fact abstractions rather than speculative clutter.
  - *"Big" Dave Thomas:* Easy for *someone else* to enhance; minimal dependencies and minimal API; **untested code is unclean by definition**.
  - *Michael Feathers:* Looks like it was written by someone who cared.
  - *Ron Jeffries / Kent Beck:* Runs all tests -> no duplication -> expresses every design idea -> minimizes entities.
  - *Ward Cunningham:* **Principle of Least Surprise** — every routine turns out to do pretty much what its name and signature led you to expect.
- **Boy Scout Rule in PR Reviews:** A changeset need not rewrite legacy neighbours wholesale, *but* it should leave touched routines slightly cleaner than it found them and must never plant new broken windows because "this file was already messy."

---

## 2. Naming Diagnostics & Refactoring Moves (Ch 2 & N1–N7)

Names carry **intent** (why it exists, what it does), **domain context**, and **searchability**.

### High-Signal Naming Smells

- **Implicit Context ("Implicity"):** Code like `if (cell[0] == 4)` is syntactically tiny yet cognitively opaque because all meaning lives outside the code (`cell` = minesweeper board square, `0` = status slot, `4` = flagged). Replace raw array/tuple indexing with named constants or a small domain type (`cell.isFlagged()`).
- **Disinformation:** Calling a `Set` or `Map` `accountList` (encoding a false container contract), using names that vary only in subtle trailing characters (`XYZControllerForEfficientHandlingOfStrings` vs `...StorageOfStrings`), or reusing well-known domain/platform abbreviations (`hp`, `sco`, `ctx`) for unrelated concepts.
- **Noise Words & False Distinctions:** Having both `Product`, `ProductInfo`, and `ProductData` (or `getActiveAccount()` vs `getActiveAccountInfo()`, `moneyAmount` vs `money`, `theMessage` vs `message`) leaves callers unable to tell which to call without reading both implementations.
- **Punning vs. Inconsistent Lexicon:**
  - *Inconsistent lexicon:* Mixing `fetch`, `retrieve`, `get`, and `load` for identical read semantics across sibling classes forces memorizing per-class trivia. Pick one word per concept across the codebase.
  - *Punning:* Using the *same* word (`add`) for two semantically different operations — e.g., combining two existing values to return a new one vs. appending a single element into a collection (`insert` / `append`).
- **Wrong Level of Abstraction (`N2`):** `Modem.dial(String phoneNumber)` bakes PSTN telephone assumptions into an interface also implemented by USB, leased-line, or network modems. Name interfaces for *what* the caller achieves (`Modem.connect(ConnectionLocator)`), not *how* one concrete implementation works (`SerialDate` -> `DayDate`).
- **Hidden Side Effects in Names (`N7`):** `getOos()` that lazily opens a socket/stream when null, or `checkPassword()` that silently calls `Session.initialize()`, is a lie. Either split the side effect out (Command-Query Separation) or name it honestly (`createOrReturnOos()`).
- **Shared-Prefix Variable Clusters (Missing Context Type):** Variables like `addrFirstName`, `addrLastName`, `addrState` (or `number`, `verb`, `pluralModifier` inside `printGuessStatistics`) signal an unextracted concept (`Address`, `GuessStatisticsMessage`).
- **Gratuitous Project Prefixes:** Prefixing every type in "Gas Station Deluxe" with `GSD...` pollutes autocomplete and hinders module reuse.
- **Scope-Length Mismatch (`N5`):**
  - **Variables:** Short names (`i`, `j`) belong *only* in 3–5 line scopes; wide-scope fields and module variables need descriptive searchable names (`WORK_DAYS_PER_WEEK` over `5`).
  - **Functions/Classes (Inverse Rule!):** Public functions called from many places should have short, crisp names (`openFile`), whereas private helper functions called once from a single parent can and should have long, unambiguous explanatory names (`renamePageAndOptionallyAllReferences`).

### Naming False-Positive Guardrails

- **Do not flag Solution-Domain Names (`AccountVisitor`, `JobQueue`, `RetryBackoffPolicy`):** Forcing tortured business metaphors onto pure CS/architectural patterns confuses programmers. Use **Problem-Domain Names** (DDD ubiquitous language) for business concepts and **Solution-Domain Names** for technical mechanisms.
- **Do not flag established domain acronyms (`MPAN`, `IBAN`, `VAT`, `JWT`):** If domain experts speak the acronym daily, expanding it everywhere adds noise.
- **Respect public contract stability:** Flagging a suboptimal name on a published wire API or external library export requires weighing migration/deprecation cost rather than demanding a breaking rename in a routine PR.

---

## 3. Functions: Abstraction Levels, Arguments & Side Effects (Ch 3 & F1–F4)

### What "Do One Thing" Actually Means Operationally

"A function should do one thing" is useless as a vague platitude. *Clean Code* defines it via **two falsifiable tests**:
1. **The One-Level-Below Test (`G34`):** Every statement in a function sits at **one consistent level of abstraction**, directly one step below the stated name of the function (reading like a LOGO *"TO X, we do A, then B, then C"* paragraph). Mixing `pageData.getHtml()` (high-level), `PathParser.render(pagePath)` (mid-level), and `buffer.append("\n")` (low-level punctuation) in one body violates this rule.
2. **The Non-Restatement Extraction Test:** If you can extract a contiguous sub-block into a function whose name is *meaningfully more abstract* than merely restating the syntax inside it, the original function was doing more than one thing. Conversely, if the only honest name you can give an extracted block merely paraphrases its 1-line code (`includeSetupsIfTestPage`), stop extracting!

### The Stepdown Rule

Order functions top-down so each caller sits directly above the callees it invokes. Readers grasp the high-level narrative at the top of the file and stop reading as soon as they reach the level of detail they care about.

### Function Arguments (`F1–F3`, `G15`)

Every argument forces a reader to pause, mentally bind a parameter at a lower level of abstraction than the function name, and consider extra input combinations in tests:
- **Niladic (0) & Monadic (1):** Preferred. Legitimate monadic shapes:
  1. *Predicate question:* `boolean fileExists("MyFile")`
  2. *Pure transformation:* `InputStream fileOpen("MyFile")` (input in -> transformed return value out; never use a `void` output argument!)
  3. *Explicit event:* `passwordAttemptFailedNTimes(int attempts)`
- **Flag & Selector Arguments (`F3`, `G15`):** Passing `render(boolean isSuite)` or `calculateWeeklyPay(boolean overtime)` loudly proclaims the function does two things and leaves call sites unreadable (`render(true)`). Split into `renderForSuite()` and `renderForSingleTest()` (unless the boolean is genuine data being stored/forwarded rather than branching the function's behavior).
- **Dyadic (2) & Triadic (3+):** Acceptable when arguments are natural ordered components of a single value (`new Point(x, y)`), hazardous when they lack natural ordering (`assertEquals(expected, actual)` or `writeField(outputStream, name)`). Remedies:
  - Promote shared context (`outputStream`) to a receiver field (`fieldWriter.write(name)`).
  - Bundle cohesive parameters into a named **Argument Object** (`makeCircle(Point center, double radius)` over `(x, y, radius)`).
  - Encode argument roles into the function name (`assertExpectedEqualsActual(expected, actual)`).
- **Output Arguments (`F2`):** `appendFooter(reportBuffer)` forces readers to inspect the signature to discover `reportBuffer` is mutated rather than read. Prefer `report.appendFooter()` or returning a new value.

### Command-Query Separation (CQS) & Side Effects

- **CQS:** A function should either *change state* (command, returning `void`/unit or ack) or *answer a question* (query, side-effect-free), never both (`if (set("username", "bob"))` makes readers guess whether `"set"` is a past-participle check or a mutating verb that succeeded).
- **Temporal Coupling via Hidden Side Effects (`G31`):** Functions that secretly initialize sessions, mutate cursors, or require `stepA()` before `stepB()` create fragile temporal traps. Convert sequential state-mutating `void` calls into a **bucket brigade** (`b = stepB(stepA(input))`) where compile-time dataflow makes out-of-order execution impossible.
- **Method-to-Class Promotion (`SetupTeardownIncluder`):** When decomposing a complex 60-line function causes 4–5 local state variables (`buffer`, `pageData`, `crawler`) to be threaded awkwardly through every extracted helper, promote the function into a small dedicated class whose fields hold that working state so helpers become clean niladic/monadic methods.

### Switch Statements & The "ONE SWITCH" Rule (`G23`)

- **Problem:** Repeating `switch (employee.type)` across `calculatePay`, `isPayday`, and `deliverPay` violates SRP (multiple reasons to change) and OCP (every new employee type edits every function).
- **OO Remedy:** Bury the `switch` *once* inside an `EmployeeFactory` returning a polymorphic `Employee` (`CommissionedEmployee`, `HourlyEmployee`, `SalariedEmployee`).
- **Anti-Dogma Guardrail (Cross-Ref Ch 6!):** In languages with **closed Algebraic Data Types (ADTs / discriminated unions)** and compiler-checked exhaustive pattern matching, switching across a *stable set of variants* when *new operations* are added frequently is **superior** to OO polymorphism! Flag repeated switches when *new variants* require shotgun edits across many files or lack exhaustiveness checks.
- **Anti-Hyper-Fragmentation Guardrail:** Do *not* demand chopping a clear 15-line sequential calculation into seven 2-line private methods scattered across a file when every line is already at the same abstraction level. Hyper-fragmentation destroys locality and violates Beck's Rule 4.

---

## 4. Comments: High-Value Rationale vs. Rot & Noise (Ch 4 & C1–C5)

**Core Rule:** Code is the only source of truth that the compiler and tests verify. Comments drift as code moves and refactors; therefore, **never use a comment to explain *what* messy code does when renaming or extracting a function/variable can make the code say it directly.**

### Comments Worth Defending & Requesting in Review

- **Explanation of Intent / "Why Not X":** Why an unintuitive tie-breaker, ordering, or design constraint was chosen (e.g., why √n bounds prime iteration, or why a seemingly slower algorithm avoids a subtle protocol bug).
- **Warning of Consequences:** Thread-unsafety (`SimpleDateFormat`), non-idempotent external calls, performance cliffs, or why a `trim()` / flush call that looks removable is load-bearing (**Amplification**).
- **Clarification of Unmodifiable External APIs:** Documenting cryptic bitflags, regexes (if not wrapped in a dedicated parser), or standard-library return conventions (`compareTo` `< 0`), verified carefully for accuracy.
- **Concise Public API Contracts** for externally consumed libraries/SDKs.

### Comment Smells to Flag (`C1–C5`)

- **Commented-Out Code (`C5`):** Delete unconditionally; git preserves history, and readers assume commented-out lines were left for a mysterious reason.
- **Obsolete / Contradictory Comments (`C2`):** Worse than zero comments — e.g., `// returns null on bad input` above `return new int[0];`, or misleading timeout semantics in `waitForClose`. Contradictory comments actively mislead readers and erode trust in all comments.
- **Redundant / Mandated / Noise Comments (`C3`):** `@param duration The duration`, `/** Default constructor */`, `i++; // increment i`. Trains readers to tune out *all* comments, including critical warnings.
- **Block-Header "Section" Comments:** `// 1. Validate input ... // 2. Compute tax ... // 3. Persist` inside a long function -> extract `validateInput()`, `computeTax()`, `persist()` and delete the section comments!
- **Nonlocal Information:** Documenting a system-wide default port (`Defaults to 8082`) inside a low-level consumer comment that has zero control when that default changes elsewhere.
- **Mumbling:** Half-baked notes (`// No properties file means defaults are loaded` inside an empty `catch` — *who* loads them, and *did* they?!).
- **Journal / Byline Comments (`C1`):** Changelogs and `Added by Alice` headers duplicating `git log`/`git blame`.

---

## 5. Semantic Formatting: What Auto-Formatters Cannot Fix (Ch 5)

Never waste human review comments on brace placement, indentation width, or trailing commas that Prettier/Biome/gofmt/rustfmt/Spotless enforce automatically. **Focus strictly on semantic layout signals that formatters never touch:**

- **File Length as Cohesion Signal:** Empirical measurements across JUnit, FitNesse, and Time & Money show complex 50K+ LOC systems thrive with **~65–200 line files** and a soft ceiling around **500 lines** (vs. multi-thousand-line monolith files in Ant/Tomcat). Files exceeding 300–500 lines rarely represent a single cohesive responsibility.
- **The Newspaper Metaphor:** Top of file = headline (module name) + high-level public entry points/synopsis; middle = mid-level orchestration; bottom = low-level private utilities. If a reader must scroll to line 480 to find the public entry point (C-style bottom-up ordering in a language that doesn't require forward declarations), reorder top-down.
- **Vertical Distance (`G10`):**
  - Declare local variables immediately above first use, not 40 lines up at the top of the function.
  - Keep instance fields in one predictable location (top of class), never wedged randomly between methods (`TestSuite` anti-pattern).
  - Place private callees directly beneath their first caller, not alphabetically or at random.
- **Conceptual Affinity:** Sibling operations sharing a common nomenclature and purpose (`assertTrue`, `assertFalse`, `assertEquals`) belong grouped together.
- **High-Level Constant Placement (`G35`):** Never bury a domain default (`"FrontPage"`, default HTTP port `80`, retry timeout) deep inside a low-level utility helper; define configurable constants at the top level and pass them down explicitly.
- **Horizontal Column Alignment as a Class-Split Smell:** Tabular whitespace alignment of 15 field declarations draws the eye away from types and reveals that the class has **too many fields** and wants splitting.

---

## 6. Master Smells & Heuristics Reference (`C1–T9`, Ch 17)

Use exact heuristic IDs when citing *Clean Code* Chapter 17 findings.

### Comments (`C1–C5`), Environment (`E1–E2`), Functions (`F1–F4`)

| ID | Name | Diagnostic Signal & Harm | Concrete Fix |
|---|---|---|---|
| **C1** | Inappropriate Information | Change history, authors, ticket logs in source comments | Keep in VCS/issue tracker; keep comments strictly technical |
| **C2** | Obsolete Comment | Comment contradicts current behavior/types | Fix or delete immediately |
| **C3** | Redundant Comment | Restates signature or self-evident code | Delete; let code speak |
| **C4** | Poorly Written Comment | Rambling, ambiguous, or ungrammatical rationale | Rewrite concisely or express in code |
| **C5** | Commented-Out Code | Dead commented blocks left in diff/file | Delete; rely on `git log` |
| **E1** | Multi-Step Build | Arcane scripts/manual setup required to build | Automate into a single deterministic build command |
| **E2** | Multi-Step Tests | Manual env/DB rituals needed to run unit suite | Make full unit suite runnable in one command |
| **F1** | Too Many Arguments | 4+ parameters (or awkward 3-arg calls) | Extract Parameter Object, promote to field, or split responsibility |
| **F2** | Output Arguments | Mutating a passed-in argument as the "return" | Mutate receiver (`this`) or return a new value |
| **F3** | Flag Arguments | Boolean parameter toggling two behaviors | Split into two explicitly named functions |
| **F4** | Dead Function | Unreferenced function/method | Delete it |

### General (`G1–G36`, Maintainability & Structure Subset)

*(Correctness-focused heuristics `G2`, `G3`, and `G26` are intentionally omitted — out of scope for this skill.)*

| ID | Name | Diagnostic Signal & Harm | Concrete Fix / Nuance |
|---|---|---|---|
| **G1** | Multiple Languages in One File | Embedded raw SQL, HTML, Regex, JS, YAML inside host code | Isolate into templates, gateways, or dedicated compilers/parsers |
| **G4** | Overridden Safeties | `@ts-ignore`, `# type: ignore`, `@SuppressWarnings` hiding poor type/boundary design | Fix the underlying type/interface seam instead of bypassing the compiler |
| **G5** | Duplication | Copy-pasted blocks, repeated `switch` chains, parallel algorithms | Extract helper (same actor!), polymorphism, or Template Method / Strategy |
| **G6** | Wrong Level of Abstraction | `percentFull()` on unbounded `Stack`; subclass constants on base class | Move derivative-specific concepts to the exact subtype/layer (`BoundedStack`) |
| **G7** | Base Depending on Derivatives | Abstract base `DayDate` importing/instantiating `SpreadsheetDate` | Invert via `AbstractFactory` or polymorphic hooks (exception: closed state machines) |
| **G8** | Too Much Information | Wide interfaces, 30 public methods, exposed mutable fields | Narrow public surface; hide data and internal helpers |
| **G9** | Dead Code | Impossible `if`/`else` guards, unreachable `catch`, unused tables/fields | Delete dead branches so they don't mislead readers |
| **G10** | Vertical Separation | Locals or private helpers defined screens away from use | Move declarations adjacent to first usage/caller |
| **G11** | Inconsistency | `resp` vs `response`; `deletePage` vs `processVerificationRequest`; mixed return/mutate styles | Unify vocabulary and structural conventions across module |
| **G12** | Clutter | Empty constructors, unused imports/vars, pass-through noise | Delete clutter |
| **G13** | Artificial Coupling | General `enum`/utility nested inside an unrelated specific class | Move to its rightful standalone/domain scope |
| **G14** | Feature Envy | Method pulling 5 getters off another object to compute its result | Move method onto data owner — **EXCEPT** when keeping domain `Employee` decoupled from `HourlyEmployeeReport` formatting (SRP wins!) |
| **G15** | Selector Arguments | Enum/int/bool argument selecting which algorithm runs | Split into separate functions or polymorphic implementations |
| **G16** | Obscured Intent | Dense one-liners, bit-twiddling without names, cryptic abbreviations | Extract explanatory variables and clear helper names |
| **G17** | Misplaced Responsibility | `PI` on `Employee`; running total computed inside report printer | Place logic where a reader naturally looks (Principle of Least Surprise) |
| **G18** | Inappropriate Static | `HourlyPayCalculator.calculatePay(emp)` static method blocking polymorphism | Make instance method on receiver unless genuinely pure & non-polymorphic (`Math.max`) |
| **G19** | Explanatory Variables | Complex boolean/arithmetic/regex subexpressions inline | Break subexpressions into named local constants |
| **G20** | Names Must Say What They Do | `date.add(5)` (5 what? mutates or returns new?) | Rename to `plusDays(5)` (pure) or `addDaysTo(...)` (mutating) |
| **G21** | Patchwork Control Flow | Accreted trial-and-error `if` patches obscuring the core structure | Step back and restructure cleanly around the underlying concept |
| **G22** | Make Logical Dependencies Physical | `HourlyReporter` hardcoding `PAGE_SIZE = 55` assumed of `Formatter` | Replace silent assumption with explicit call (`formatter.getMaxPageSize()`) |
| **G23** | Polymorphism over Switch/If-Else | Repeated type-code branching across methods | Apply ONE SWITCH in factory, *unless* operating over closed ADTs where functions vary faster than types |
| **G24** | Follow Standard Conventions | Lone-wolf style/naming fighting repo conventions | Match existing repository conventions |
| **G25** | Named Constants over Magic Literals | Raw `86400`, `"ACTIVE"`, `4` scattered in logic/tests | Extract named constants/enums (skip self-evident `rate * 8.0` when `8.0` is `HOURS_PER_DAY` in context or name it if unclear) |
| **G27** | Structure over Convention | Hoping subclasses/implementers remember a protocol by convention | Enforce via type system, abstract methods, or exhaustive sum types |
| **G28** | Encapsulate Conditionals | `if (timer.hasExpired() && !timer.isRecurrent())` | Extract `if (shouldBeDeleted(timer))` |
| **G29** | Avoid Negative Conditionals | `if (!buffer.shouldNotCompact())` | Express positively: `if (buffer.shouldCompact())` |
| **G30** | Functions Do One Thing | Multi-phase function validating, computing, persisting, and formatting | Split into single-abstraction-level steps |
| **G31** | Hidden Temporal Couplings | `init(); parse(); compute();` communicating via mutated fields | Chain inputs->outputs as a **bucket brigade** (`compute(parse(init()))`) |
| **G32** | Don't Be Arbitrary | Public types nested arbitrarily or ad-hoc conventions | Make every structural decision purposeful and uniform |
| **G33** | Encapsulate Boundary Conditions | `level + 1` repeated across multiple lines/branches | Capture once in an intent-revealing variable: `const nextLevel = level + 1;` |
| **G34** | Descend One Level of Abstraction | High-level business policy mixed with string/byte formatting | Extract lower-level mechanics into dedicated helpers/adapters |
| **G35** | Configurable Data at High Levels | Default URLs/ports/thresholds buried in leaf functions | Hoist defaults to composition root / config top level and pass down |
| **G36** | Avoid Transitive Navigation | `a.getB().getC().doWork()` across behavioral objects | Tell immediate collaborator what to accomplish (`a.doWork()`) |

### Language Types (`J1–J3`), Names (`N1–N7`), Test Structure (`T9`)

*(Coverage and bug-hunting test heuristics `T1–T8` are intentionally omitted — out of scope for this skill.)*

| ID | Name | Diagnostic Signal & Harm | Concrete Fix |
|---|---|---|---|
| **J1** | Long Import Fan-Out | File importing 35 concrete modules across layers | Treat massive import fan-out as an SRP/coupling warning |
| **J2** | Inheriting Constants | Subclassing/implementing an interface solely to bring constants into scope | Import constants explicitly |
| **J3** | Constants vs. Rich Enums/ADTs | Raw `int`/`string` status codes + manual `isValidCode()` checks | Replace with rich enums/ADTs owning behavior (`Month.quarter()`, `PayGrade.rate()`) |
| **N1–N7** | Naming Heuristics | Vague (`N1`), wrong abstraction (`N2`), non-standard (`N3`), ambiguous (`N4`), scope-mismatched (`N5`), encoded (`N6`), hidden side effect (`N7`) | Apply Section 2 naming refactorings |
| **T9** | Slow / Structurally Coupled Tests | Slow suites or brittle mock-heavy tests impeding refactoring | Cross-ref `test-structure-and-boundaries.md` |
