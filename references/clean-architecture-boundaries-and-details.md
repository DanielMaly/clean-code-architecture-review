# Clean Architecture: Policy Levels, Boundaries, Humble Objects, Services, Details & Packaging

Synthesized from *Clean Architecture* Chapters 15–27, 29–34, and Appendix A. Load this reference when reviewing system/service architecture, layering, domain/use-case boundaries, DTOs, controllers/presenters/views, ORMs/databases, web/framework coupling, microservices, or package/visibility enforcement.

## Table of Contents

1. [Architecture's Purpose: Keeping Options Open & Topological Level (CA Ch 15, 19)](#1-architectures-purpose-keeping-options-open--topological-level-ca-ch-15-19)
2. [Entities, Use Cases & Boundary Request/Response DTOs (CA Ch 20, 22)](#2-entities-use-cases--boundary-requestresponse-dtos-ca-ch-20-22)
3. [Screaming Architecture & The 2D Actor × Layer Matrix (CA Ch 16, 21, 33)](#3-screaming-architecture--the-2d-actor--layer-matrix-ca-ch-16-21-33)
4. [The Dependency Rule & Humble Objects Across Every Seam (CA Ch 22, 23)](#4-the-dependency-rule--humble-objects-across-every-seam-ca-ch-22-23)
5. [Proportional Boundaries & The Inflection-Point Calculus (CA Ch 17, 18, 24, 25)](#5-proportional-boundaries--the-inflection-point-calculus-ca-ch-17-18-24-25)
6. [`Main` as Plugin & Services / Distributed Monoliths (CA Ch 26, 27)](#6-main-as-plugin--services--distributed-monoliths-ca-ch-26-27)
7. [Details Quarantine: Hardware/Platform, Database, Web & Frameworks (CA Ch 29–32)](#7-details-quarantine-hardwareplatform-database-web--frameworks-ca-ch-2932)
8. [The Missing Chapter: Packaging & Compiler-Enforced Visibility (CA Ch 34 & App A)](#8-the-missing-chapter-packaging--compiler-enforced-visibility-ca-ch-34--app-a)

---

## 1. Architecture's Purpose: Keeping Options Open & Topological Level (CA Ch 15, 19)

Architecture scarcely dictates whether a program *works* today; it dictates **development friction, single-step deployability, operational visibility, and maintenance cost** (cutting *spelunking* time and inadvertent regression risk).

- **Policy vs. Details:** Every system divides into **Policy** (business rules and procedures — the true value of the system) and **Details** (databases, web servers, UI, REST/gRPC/queues, cloud SDKs, DI frameworks).
  > *"A good architect maximizes the number of decisions NOT made."*
  Even when an organization has already mandated Postgres, Kafka, and React, **pretend those decisions could change tomorrow** so Policy never couples to Details!
- **Team-Size Calibration:** A 5-engineer team moves fastest in a clean monolith without heavy multi-repo/component release ceremony; 5 teams of 7 require crisp component boundaries. Architecture must fit organizational scale (Rational ROSE died partly from crushing enterprise over-architecture).
- **Strict Definition of Policy "Level" (CA Ch 19):**
  > *"Level is the **distance from the inputs and outputs**. The farther a policy is from both the inputs and the outputs of the system, the **higher** its level."*
  - Code reading/writing sockets, HTTP, CLI, SQL, filesystems, or queues is **Level 0 (lowest level)** — it changes frequently and urgently for trivial reasons.
  - Domain rules operating on pure values sit at the **highest level** — they change rarely and for profound business reasons.
  - **The `encrypt` Inversion Pattern:** Data flows `ConsoleReader -> Encrypt -> ConsoleWriter`, while compile-time source dependencies point `ConsoleReader -> Encrypt <- ConsoleWriter` (via `CharReader` and `CharWriter` owned by `Encrypt`). **Decouple source dependencies from runtime dataflow and couple them strictly to Level!**

---

## 2. Entities, Use Cases & Boundary Request/Response DTOs (CA Ch 20, 22)

| Layer | Exact Definition & Litmus Test | Allowed Dependencies | Forbidden Leakage |
|---|---|---|---|
| **Entities** (Innermost) | **Critical Business Rules + Critical Business Data** — rules that make/save money **even if run manually on paper by a clerk with an abacus** (`Loan.applyInterest()`, `chargeLateFee()`). Can be OO classes or pure functions over data types. | Language stdlib & pure domain value types **only**. | Zero Use Cases, zero ORM `@Entity`/`@Column` tags, zero JSON/HTTP decorators, zero SQL/frameworks! |
| **Use Cases** (Interactors) | **Application-Specific Business Rules** — rules governing how an *automated system* orchestrates Entities (`GatherNewLoanInfo`: validate input, check credit score >= 500, invoke `Customer`/`Loan`, emit output). UI-neutral! | Entities + Use-Case-owned Input/Output/Gateway Port interfaces + Request/Response structs. | Zero HTML/HTTP status codes, zero SQL/ORM query builders, zero concrete Presenters/Controllers! |
| **Interface Adapters** | **Controllers, Presenters, Gateways** — translate between shapes convenient for Use Cases/Entities and shapes convenient for Web, CLI, Queue, or SQL (**all SQL lives strictly here!**). | Use Cases, Entities, Input/Output Ports, ViewModels. | Zero core business policy calculations; zero raw DB rows passed inward! |
| **Frameworks & Drivers** | Web framework, DB engine, ORM data mappers, message brokers, OS, **`Main`**. | Interface Adapters & inward ports. | Must never be imported by inner circles! |

### Crucial Request/Response Anti-Coupling Rule (CA Ch 20 & 22)

1. **Never pass `Entity` objects or ORM/Database Row structs across Use Case boundaries** inside `Request` or `Response` DTOs! Even when fields look identical today, Entities change for core domain reasons while Request/Response DTOs change for API/UI interaction reasons — linking them violates SRP/CCP and breeds tramp data and defensive conditionals.
2. **Data crossing any boundary must always be shaped in the form most convenient for the INNER circle**, never the outer circle (e.g., never pass raw JSON patch payloads, HTTP query maps, or SQL column maps into a Use Case!).

---

## 3. Screaming Architecture & The 2D Actor × Layer Matrix (CA Ch 16, 21, 33)

- **The Top-Level `ls` Test (Screaming Architecture, Ch 21):** Inspecting top-level packages/directories should immediately scream the business domain (`loan-origination/`, `settlement/`, `tariff-billing/`), **never** framework scaffolding (`controllers/`, `models/`, `views/`, `repositories/`). Where a framework forces a root folder (`app/` in Next.js or Rails), keep `app/` as a wafer-thin delivery shell delegating into a framework-free domain tree.
- **2D Partitioning Matrix (Horizontal Layers × Vertical Actor/Use-Case Slices, Ch 16 & 33):**
  - Partition **horizontally** by technical policy level (`View -> Presenter -> Interactor <- Controller`, `Gateway <- DB`).
  - Partition **vertically** by Actor and Use Case (`Viewer`, `Purchaser`, `Author`, `Admin`; `AddOrder` vs `CancelOrder`).
- **True vs. Accidental Duplication Across Both Axes:**
  - *Vertical trap:* Merging `AddOrder` and `UpdateOrder` validators/screens, or merging `Viewer` and `Purchaser` catalog flows into one concrete class just because they look 80% alike today. (If genuinely shared policy exists, extract an abstract base policy while keeping **separate concrete derivatives per actor** as in *Video Sales* `ViewCatalog`!)
  - *Horizontal trap:* Passing a database record straight through to the API/UI response because the columns match today's screen fields.

---

## 4. The Dependency Rule & Humble Objects Across Every Seam (CA Ch 22, 23)

### Resolving Outward Control Flow Without Outward Dependencies

When `Controller` invokes `UseCaseInteractor` and execution must continue into `Presenter`:
- *Wrong:* `UseCaseInteractor` imports and instantiates/calls `WebPresenter` directly.
- *Right (Figure 22.1 Inset):* `UseCaseInteractor` calls `OutputBoundary` (an interface declared *inside* the Use Case circle) passing plain `OutputData`; `WebPresenter` in the outer Adapter circle implements `OutputBoundary`. Control flows outward; source dependency points **inward**!

### The Humble Object Pattern (Meszaros, CA Ch 23)

At every boundary where **hard-to-test I/O/rendering** meets **testable logic**, split into a **Testable Object** (owns all branching, formatting, calculation) and a **Humble Object** (zero logic — needs no unit tests):

- **Presenter (Testable) + ViewModel (Strings/Booleans/Enums) + View (Humble):**
  - `Presenter` converts `Money`/`Date`/domain state into formatted currency strings (`"($42.50)"`), color flags (`isNegative = true`), and button-disabled booleans inside `ViewModel`.
  - `View` (React component / template / mobile view) merely binds `ViewModel` properties with zero formatting math or domain branching.
- **Gateway Interface (Use Case Port) + SQL/ORM Gateway Impl (Humble):**
  - Interactor calls `userGateway.getLastNamesOfUsersWhoLoggedInAfter(cutoffDate)`.
  - **"There is no such thing as an ORM" in the Entity layer:** ORMs (Hibernate, Prisma, TypeORM, SQLAlchemy, Diesel) are **Data Mappers** between relational tables and public data structures. Keep ORM models and queries strictly inside the outer Database layer behind Humble Gateways that map rows <-> domain Entities!
- **Service / Queue Listeners (Humble):** Parse incoming wire message -> construct plain `InputData` -> invoke Use Case Input Port. Zero business rules inside consumer callbacks!

---

## 5. Proportional Boundaries & The Inflection-Point Calculus (CA Ch 17, 18, 24, 25)

### Boundary Spectrum: Cost vs. Isolation

Full architectural boundaries (dual input/output ports + DTOs + separate build/release artifacts) are **expensive**. Match boundary weight to actual team, deployment, and volatility reality:

1. **No Boundary Yet (Pure YAGNI):** Cohesive code changing together for one actor inside one module.
2. **Facade (CA Ch 24):** `Client -> Facade -> Subsystem`. Zero DIP (transitive compile dependency remains), high bypass risk, useful lightweight seam.
3. **One-Way Strategy (`Client -> ServiceBoundary <- ServiceImpl`, CA Ch 24):** Inverts dependency in one direction for variation/testing (`FitNesse` `WikiPage` -> `InMemoryPage` / `FileSystemWikiPage` deferring DB choice for 18 months!). *Review check:* Audit for secret backchannel imports from `ServiceImpl` back into `Client`!
4. **Skip-the-Last-Step Port Boundary (CA Ch 24):** Full dual interfaces + boundary DTOs compiled inside a **single deployable artifact**. Zero release-management overhead, ready to split later — *provided* linter/visibility rules stop boundary erosion!
5. **Deployment Component Boundary (`.jar`/package, CA Ch 18):** Shared address space, nanosecond function calls, separate build/versioning.
6. **Local Process / Network Service Boundary (CA Ch 16, 17, 18):** Separate address space, millisecond-to-second network latency, serialization tax. **Zero tolerance for chatty N+1 crossings!** Never commit Company P's sin (3-tier process/socket serialization on a single-server deployment) or Company W's sin (heavyweight enterprise SOA bus before basic workflows work).

### The Inflection-Point Rule (*Hunt the Wumpus*, CA Ch 25)

Even tiny domains harbor multiple potential axes of change (language vs. SMS/console delivery vs. storage vs. movement vs. player rules). Neither build all boundaries up front (over-engineering) nor ignore friction until coupling calcifies (under-engineering): **introduce a partial or full boundary right at the inflection point where the observed cost of friction exceeds the cost of the seam.**

---

## 6. `Main` as Plugin & Services / Distributed Monoliths (CA Ch 26, 27)

### `Main` Is the Dirtiest Outermost Plugin (CA Ch 26)

- `Main` (`main.go`, `index.ts`, `Program.cs`, Spring `@Configuration` bootstrap) creates all concrete Factories, Gateways, Strategies, reads env/config, wires the graph (using DI *only* here!), and hands control inward.
- Because all dependency arrows point *inward* away from `Main`, **`Main` is a swappable plugin** (`MainDev`, `MainTest`, `MainProd`, `MainRegionEU`).
- **Review Smells:** Business rules inside `Main`; `process.env`/`os.Getenv` or `new ConcreteClient()` scattered inside inner modules ("shadow composition roots"); `@Autowired`/`@Inject` annotations polluting domain classes.

### Services Are NOT an Architecture — Avoiding Distributed Monoliths (CA Ch 27)

- A microservice call is merely an **expensive function call across a network**.
- **Myth 1 — Decoupling Fallacy:** Separate process memory does *not* decouple services when they share fat wire/event data records; adding or reinterpreting a field couples every producer and consumer.
- **Myth 2 — Independent Deployability & The Kitty Problem:** Slicing taxi services functionally (`TaxiUI`, `TaxiFinder`, `TaxiSelector`, `TaxiDispatcher`) means adding a cross-cutting business capability (**kitten delivery** with cat-allergy driver/vehicle constraints) forces **coordinated edits and lockstep deploys across ALL services**!
- **Architectural Truth:** **Architectural boundaries do not fall BETWEEN services; they run THROUGH services**, dividing each service internally into high-level abstract policy components (`Rides`, `Kittens` plugins) and low-level detail adapters!

---

## 7. Details Quarantine: Hardware/Platform, Database, Web & Frameworks (CA Ch 29–32)

- **Software vs. Firmware ("Cloud-ware" / "Browser-ware" Test, CA Ch 29):**
  - *Software* survives platform replacements; *Firmware* dies with its platform. Letting hardware registers, RTOS calls, vendor C macros, AWS SDK intrinsics, or browser `window`/`DOM` APIs spread through business logic degrades your software into **untestable firmware** trapped in the **target-hardware bottleneck** (testable only on physical hardware / deployed cloud / live browser!).
  - Isolate behind behavioral **HAL / OSAL / Port** interfaces (`Indicate_LowBattery()` rather than `WriteRegister(0x42)`, key-value config rather than flash sector offsets) so 95%+ of logic tests **off-target** in milliseconds.
- **The Database Is a Detail (CA Ch 30):**
  - **Data Model** (domain entities, aggregates, value graphs) = architecturally vital.
  - **Database** (SQL tables, B-tree indexes, disk-seek caching) = persistence detail born of slow rotating disks. Nobody stores pure RAM domain models as normalized foreign-key tables! Quarantine SQL, row shapes, query hints, and caching optimizations inside outer Gateways.
- **The Web Is a Detail (CA Ch 31):**
  - Compute has swung between server and client for 60 years and will keep swinging. While chatty UI validation interactions stay in the UI layer, **Use Cases must remain chunky, transport-ignorant operations** invokable identically from HTTP, SPA stores, CLI, or batch jobs — zero HTTP status codes (`404`/`422`), `req`/`res` objects, headers, cookies, or URLs inside Use Cases!
- **Frameworks Are Details — "Date, Don't Marry" (CA Ch 32):**
  - Frameworks demand total asymmetric commitment (subclassing their models, scattering `@Entity`/`@Injectable` in your core) while taking zero responsibility when you outgrow them. Keep frameworks in outer adapter/`Main` plugins pointing inward toward plain domain code.

---

## 8. The Missing Chapter: Packaging & Compiler-Enforced Visibility (CA Ch 34 & App A)

Simon Brown demonstrates why clean architecture diagrams rot in production (**Laser Trim** law: unenforced boundaries always erode under deadline pressure):

### Why `public` / `export` Everywhere Destroys Architecture

If every class/interface in `web/`, `domain/`, and `data/` is marked `public` / `export`, **packages are mere folder organization with zero encapsulation**: nothing stops a rushed developer from wiring `OrdersController -> JdbcOrdersRepository` directly, bypassing `OrdersService` and eroding the architectural boundary between web and persistence.

### Comparing the Four Packaging Strategies

| Packaging Approach | Structure | Screams Domain? | Visibility & Bypass Assessment |
|---|---|---|---|
| **Package by Layer** | `web/`, `service/`, `data/` | No | **Weakest:** `OrdersService` & `OrdersRepository` must be `public`; `web -> data` layer-skipping compiles cleanly! |
| **Package by Feature** | `orders/` (all layers flat) | Yes | Strong outer encapsulation (only `OrdersController` public), *but* zero internal boundary between domain and DB inside `orders/`, and non-web entry points can't call `orders`. |
| **Ports & Adapters** | `domain/`, `web/`, `db/` | Partial | Clean inward dependencies, *yet* `Orders` repository port in `domain/` must be `public` so `db/` can implement it — leaving `web/` able to call `Orders` directly unless separate build modules forbid `web -> db` / port misuse! (Watch out for the **Périphérique anti-pattern**: 1 `domain` build module + 1 shared `infrastructure` build module where `web` and `db` still mingle freely!) |
| **Package by Component** (Brown's Hybrid) | `orders/` exposing *only* `public interface OrdersComponent` | **Yes** | **Compiler-Enforced:** `OrdersComponentImpl`, `OrdersRepository`, and `JdbcOrdersRepository` are all **package-private / `internal` / unexported** inside `orders/`! External callers *physically cannot compile* against persistence internals! |

### Implementation-Level Review Checks

1. **Audit `public` / `export` Minimality:** Every exported concrete `*Impl`, `*Repository`, mapper, or internal DTO that has no legitimate external caller should be tightened to `package-private`, `internal`, `pub(crate)`, or unexported from the module's public barrel/manifest.
2. **Detect Relaxed-Layering Bypasses:** Check whether controllers/handlers invoke persistence repositories/ORMs directly, bypassing application services/use cases (valid *only* for an explicit, documented read-only CQRS query path).
3. **Require Build/Compiler Enforcement Over Honor-System Rules:** Recommend visibility modifiers, workspace/build-module dependency graphs, or automated CI architecture tests (`ArchUnit`, `dependency-cruiser`, `eslint-plugin-boundaries`, `tach`, `go-arch-lint`) so boundaries cannot silently rot.
4. **Reuse Requires Multiple Real Consumers (ETS Archaeological Rule, App A):** Flag premature internal "reusable frameworks" extracted from `0` or `1` real use case (*"You cannot build a reusable framework until you first build a usable one alongside multiple real consumers"*).
