#!/usr/bin/env python3
"""
Read-only structural scanner for Clean Code & Clean Architecture reviews.

Computes deterministic structural signals on a repository or module directory:
  1. Screaming Architecture top-level layout check (CA Ch 21)
  2. File-size distribution & >200 / >500 LOC outliers (CC Ch 5)
  3. Internal component import graph & Tarjan ADP cycles (CA Ch 14)
  4. Component metrics: Fan-in (Ca), Fan-out (Ce), Instability (I),
     Abstractness (A), and Distance from Main Sequence (D) (CA Ch 14)
  5. Public/export surface exposure (CA Ch 34) & boundary-leak signals
     (scattered env reads, raw SQL, framework/ORM annotations — CA Ch 22, 26, 30-32)

Usage:
  python3 structural_scan.py <path-to-repo-or-module> [--json]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "dist", "build", "out", "target",
    "coverage", ".next", ".nuxt", ".turbo", ".cache", "__pycache__", ".venv",
    "venv", "env", "vendor", ".idea", ".vscode", ".gradle", ".mypy_cache",
    ".pytest_cache", ".ruff_cache", "generated", "gen",
}

CODE_EXTS = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".py", ".go", ".java", ".kt", ".scala", ".rs", ".cs", ".rb",
}

LAYER_SMELL_NAMES = {
    "controllers", "controller", "models", "model", "views", "view",
    "repositories", "repository", "services", "service", "helpers", "helper",
    "utils", "util", "common", "shared", "dto", "dtos", "entities", "dao",
}

TEST_PAT = re.compile(
    r"(^|/)(test|tests|__tests__|spec|specs)(/|$)|(^|/)test_[^/]+\.py$|(\.|_)(test|spec)\.[a-z0-9]+$|Test\.java$|Spec\.scala$",
    re.IGNORECASE,
)

# Import patterns
JS_IMPORT_RE = re.compile(
    r"""(?:import\s+(?:type\s+)?(?:[^'"]*?\s+from\s+)?|export\s+[^'"]*?\s+from\s+|require\s*\(\s*)['"]([^'"]+)['"]""",
    re.MULTILINE,
)
PY_IMPORT_RE = re.compile(r"^\s*(?:from\s+([.\w]+)\s+import|import\s+([\w.]+))", re.MULTILINE)
GO_IMPORT_RE = re.compile(r'"([^"]+)"')
JVM_IMPORT_RE = re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+)", re.MULTILINE)
JVM_PKG_RE = re.compile(r"^\s*package\s+([\w.]+)", re.MULTILINE)
RS_USE_RE = re.compile(r"^\s*use\s+(crate(?:::\w+)+)", re.MULTILINE)

# Abstraction vs Concretion heuristics (CA Ch 14)
ABSTRACT_RE = re.compile(
    r"\b(interface\s+\w+|abstract\s+class\s+\w+|trait\s+\w+|class\s+\w+\s*\(\s*(?:Protocol|ABC)\s*\))",
    re.MULTILINE,
)
CONCRETE_RE = re.compile(
    r"\b(class\s+\w+|struct\s+\w+|func\s+\w+|def\s+\w+|function\s+\w+)",
    re.MULTILINE,
)
PUBLIC_EXPORT_RE = re.compile(
    r"^\s*(export\s+(?:default\s+)?(?:class|function|const|interface|type|enum)|public\s+(?:abstract\s+|final\s+|static\s+)*(?:class|interface|enum|record|void|\w+\s+\w+\s*\())",
    re.MULTILINE,
)

# Detail / boundary leak signals
ENV_READ_RE = re.compile(
    r"\b(process\.env\b|os\.environ\b|os\.getenv\s*\(|os\.Getenv\s*\(|System\.getenv\s*\(|Environment\.GetEnvironmentVariable)"
)
RAW_SQL_RE = re.compile(r"\b(SELECT\s+.+\s+FROM\s+\w+|INSERT\s+INTO\s+\w+|UPDATE\s+\w+\s+SET\b)", re.IGNORECASE)
FRAMEWORK_INNER_RE = re.compile(r"@(Entity|Table|Column|Autowired|Inject|Injectable)\b")


def is_test_file(rel_path: str) -> bool:
    return bool(TEST_PAT.search(rel_path))


def detect_component(rel_path: str) -> str:
    parts = Path(rel_path).parts
    if len(parts) == 1:
        return "(root)"
    if parts[0] in {"packages", "apps", "services", "modules", "crates"} and len(parts) >= 2:
        if len(parts) >= 4 and parts[2] == "src":
            return f"{parts[0]}/{parts[1]}/{parts[3]}" if len(parts) > 4 else f"{parts[0]}/{parts[1]}"
        return f"{parts[0]}/{parts[1]}"
    if parts[0] in {"src", "lib", "internal", "pkg", "cmd", "app"} and len(parts) >= 2:
        return f"{parts[0]}/{parts[1]}" if len(parts) > 2 else parts[0]
    return parts[0]


def read_go_module(root: Path) -> str | None:
    gomod = root / "go.mod"
    if gomod.is_file():
        for line in gomod.read_text(errors="ignore").splitlines():
            if line.startswith("module "):
                return line.split()[1].strip()
    return None


def resolve_js_import(src_file: Path, spec: str, root: Path) -> Path | None:
    if spec.startswith("."):
        base = (src_file.parent / spec).resolve()
    elif spec.startswith("@/") or spec.startswith("~/"):
        base = (root / "src" / spec[2:]).resolve()
    else:
        return None
    candidates = [base] + [base.with_suffix(ext) for ext in (".ts", ".tsx", ".js", ".jsx", ".mjs")] + [
        base / f"index{ext}" for ext in (".ts", ".tsx", ".js", ".jsx")
    ]
    for c in candidates:
        if c.is_file() and root in c.parents:
            return c
    return None


def tarjan_scc(nodes: set[str], adj: dict[str, set[str]]) -> list[list[str]]:
    index_counter = [0]
    stack: list[str] = []
    lowlink: dict[str, int] = {}
    index: dict[str, int] = {}
    on_stack: set[str] = set()
    sccs: list[list[str]] = []

    def strongconnect(v: str) -> None:
        index[v] = index_counter[0]
        lowlink[v] = index_counter[0]
        index_counter[0] += 1
        stack.append(v)
        on_stack.add(v)
        for w in sorted(adj.get(v, ())):
            if w not in nodes:
                continue
            if w not in index:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], index[w])
        if lowlink[v] == index[v]:
            comp: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1:
                sccs.append(list(reversed(comp)))

    for n in sorted(nodes):
        if n not in index:
            strongconnect(n)
    return sccs


def percentile(sorted_vals: list[int], pct: float) -> int:
    if not sorted_vals:
        return 0
    idx = min(len(sorted_vals) - 1, int(round((pct / 100.0) * (len(sorted_vals) - 1))))
    return sorted_vals[idx]


def scan(target: Path) -> dict:
    root = target.resolve()
    go_mod = read_go_module(root)

    prod_files: list[tuple[str, Path, int, str]] = []
    test_files: list[tuple[str, int]] = []
    jvm_pkg_to_comp: dict[str, str] = {}

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in sorted(dirnames) if d not in SKIP_DIRS and not d.startswith(".")]
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            if fpath.suffix.lower() not in CODE_EXTS:
                continue
            rel = str(fpath.relative_to(root))
            try:
                text = fpath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            loc = len(text.splitlines())
            if is_test_file(rel):
                test_files.append((rel, loc))
                continue
            comp = detect_component(rel)
            prod_files.append((rel, fpath, loc, text))
            if fpath.suffix in {".java", ".kt", ".scala"}:
                m = JVM_PKG_RE.search(text)
                if m:
                    jvm_pkg_to_comp[m.group(1)] = comp

    # Top-level screaming architecture check
    top_dirs = sorted(
        d.name for d in root.iterdir()
        if d.is_dir() and d.name not in SKIP_DIRS and not d.name.startswith(".")
    ) if root.is_dir() else []
    src_subdirs = sorted(
        d.name for d in (root / "src").iterdir()
        if d.is_dir() and d.name not in SKIP_DIRS and not d.name.startswith(".")
    ) if (root / "src").is_dir() else []
    layer_smell_hits = [
        d for d in (src_subdirs or top_dirs) if d.lower() in LAYER_SMELL_NAMES
    ]

    # LOC stats
    locs = sorted(loc for _, _, loc, _ in prod_files)
    over_200 = sorted([(rel, loc) for rel, _, loc, _ in prod_files if loc > 200], key=lambda x: -x[1])
    over_500 = [(rel, loc) for rel, loc in over_200 if loc > 500]

    # Component metrics & import graph
    comp_files: dict[str, list[str]] = defaultdict(list)
    comp_abstract: dict[str, int] = defaultdict(int)
    comp_concrete: dict[str, int] = defaultdict(int)
    comp_exports: dict[str, int] = defaultdict(int)
    comp_edges: dict[str, set[str]] = defaultdict(set)
    in_edges_by_file: dict[str, set[str]] = defaultdict(set)
    out_edges_by_file: dict[str, set[str]] = defaultdict(set)

    env_leaks: list[str] = []
    sql_hits: list[str] = []
    framework_annotation_hits: list[str] = []

    py_mod_to_comp: dict[str, str] = {}
    for rel, fpath, _, _ in prod_files:
        comp = detect_component(rel)
        comp_files[comp].append(rel)
        if fpath.suffix == ".py":
            mod_dotted = rel[:-3].replace("/", ".")
            if mod_dotted.startswith("src."):
                mod_dotted = mod_dotted[4:]
            py_mod_to_comp[mod_dotted] = comp

    for rel, fpath, _, text in prod_files:
        src_comp = detect_component(rel)
        abs_cnt = len(ABSTRACT_RE.findall(text))
        conc_cnt = max(0, len(CONCRETE_RE.findall(text)) - abs_cnt)
        comp_abstract[src_comp] += abs_cnt
        comp_concrete[src_comp] += conc_cnt
        comp_exports[src_comp] += len(PUBLIC_EXPORT_RE.findall(text))

        if ENV_READ_RE.search(text):
            env_leaks.append(rel)
        if RAW_SQL_RE.search(text):
            sql_hits.append(rel)
        if FRAMEWORK_INNER_RE.search(text):
            framework_annotation_hits.append(rel)

        ext = fpath.suffix.lower()
        targets: set[tuple[str, str]] = set()
        if ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
            for m in JS_IMPORT_RE.finditer(text):
                resolved = resolve_js_import(fpath, m.group(1), root)
                if resolved:
                    t_rel = str(resolved.relative_to(root))
                    if not is_test_file(t_rel):
                        targets.add((detect_component(t_rel), t_rel))
        elif ext == ".py":
            for m in PY_IMPORT_RE.finditer(text):
                imp = (m.group(1) or m.group(2) or "").lstrip(".")
                for mod_name, t_comp in py_mod_to_comp.items():
                    if imp == mod_name or imp.startswith(mod_name + "."):
                        targets.add((t_comp, mod_name))
        elif ext == ".go" and go_mod:
            for m in GO_IMPORT_RE.finditer(text):
                spec = m.group(1)
                if spec.startswith(go_mod + "/"):
                    sub = spec[len(go_mod) + 1:]
                    targets.add((detect_component(sub + "/x.go"), sub))
        elif ext in {".java", ".kt", ".scala"}:
            for m in JVM_IMPORT_RE.finditer(text):
                imp = m.group(1)
                pkg_prefix = ".".join(imp.split(".")[:-1])
                if pkg_prefix in jvm_pkg_to_comp:
                    targets.add((jvm_pkg_to_comp[pkg_prefix], imp))
        elif ext == ".rs":
            for m in RS_USE_RE.finditer(text):
                parts = m.group(1).split("::")
                if len(parts) >= 2:
                    targets.add((f"src/{parts[1]}", m.group(1)))

        for dst_comp, dst_id in targets:
            if dst_comp != src_comp and dst_comp in comp_files:
                comp_edges[src_comp].add(dst_comp)
                out_edges_by_file[src_comp].add(f"{rel}->{dst_id}")
                in_edges_by_file[dst_comp].add(f"{rel}->{dst_id}")

    all_comps = set(comp_files.keys())
    cycles = tarjan_scc(all_comps, comp_edges)

    comp_metrics = []
    for c in sorted(all_comps):
        ca = len(in_edges_by_file[c])
        ce = len(out_edges_by_file[c])
        instability = round(ce / (ca + ce), 2) if (ca + ce) > 0 else None
        tot_decls = comp_abstract[c] + comp_concrete[c]
        abstractness = round(comp_abstract[c] / tot_decls, 2) if tot_decls > 0 else 0.0
        distance = round(abs(abstractness + instability - 1.0), 2) if instability is not None else None
        zone = None
        if instability is not None:
            if ca >= 3 and instability <= 0.25 and abstractness <= 0.15:
                zone = "ZONE_OF_PAIN_CANDIDATE (check git churn/volatility)"
            elif ca == 0 and ce >= 1 and instability >= 0.85 and abstractness >= 0.75:
                zone = "ZONE_OF_USELESSNESS_CANDIDATE"
        comp_metrics.append({
            "component": c,
            "prod_files": len(comp_files[c]),
            "public_exports": comp_exports[c],
            "Ca_fan_in": ca,
            "Ce_fan_out": ce,
            "I_instability": instability,
            "A_abstractness": abstractness,
            "D_main_seq_distance": distance,
            "depends_on": sorted(comp_edges[c]),
            "zone_flag": zone,
        })

    return {
        "target": str(root),
        "summary": {
            "production_files": len(prod_files),
            "test_files": len(test_files),
            "total_production_loc": sum(locs),
            "loc_p50": percentile(locs, 50),
            "loc_p90": percentile(locs, 90),
            "loc_max": locs[-1] if locs else 0,
            "files_over_200_loc": len(over_200),
            "files_over_500_loc": len(over_500),
            "components_detected": len(all_comps),
            "adp_component_cycles": len(cycles),
        },
        "screaming_architecture": {
            "top_level_dirs": top_dirs,
            "src_subdirs": src_subdirs,
            "generic_layer_or_dumping_ground_dirs": layer_smell_hits,
        },
        "large_files_over_500_loc": over_500[:25],
        "files_201_to_500_loc": [(r, l) for r, l in over_200 if l <= 500][:25],
        "adp_cycles": cycles,
        "component_metrics": comp_metrics,
        "boundary_leak_signals": {
            "env_var_reads": env_leaks[:30],
            "raw_sql_files": sql_hits[:30],
            "framework_or_orm_annotations": framework_annotation_hits[:30],
        },
    }


def print_markdown(report: dict) -> None:
    s = report["summary"]
    print(f"# Structural Scan: `{report['target']}`\n")
    print(
        f"- **Production files:** {s['production_files']} ({s['total_production_loc']} LOC; "
        f"p50={s['loc_p50']}, p90={s['loc_p90']}, max={s['loc_max']}; **Test files:** {s['test_files']})"
    )
    print(
        f"- **File-size outliers (CC Ch 5):** {s['files_over_500_loc']} files >500 LOC, "
        f"{s['files_over_200_loc']} files >200 LOC"
    )
    print(
        f"- **Components:** {s['components_detected']} | "
        f"**ADP Component Cycles (CA Ch 14):** {s['adp_component_cycles']}"
    )

    sa = report["screaming_architecture"]
    print("\n## Screaming Architecture & Top-Level Layout (CA Ch 21)")
    print(f"- **Top-level dirs:** `{', '.join(sa['top_level_dirs']) or '(none)'}`")
    if sa["src_subdirs"]:
        print(f"- **`src/` subdirs:** `{', '.join(sa['src_subdirs'])}`")
    if sa["generic_layer_or_dumping_ground_dirs"]:
        print(
            f"- **Technical-layer / dumping-ground directory names flagged:** "
            f"`{', '.join(sa['generic_layer_or_dumping_ground_dirs'])}`"
        )

    if report["adp_cycles"]:
        print("\n## ADP Component Dependency Cycles (CA Ch 14 — Critical)")
        for cyc in report["adp_cycles"]:
            print(f"- Cycle SCC: `{' <-> '.join(cyc)}`")

    print("\n## Component Coupling & Main Sequence Metrics (CA Ch 14 & Ch 34)")
    print("| Component | Files | Exports | Ca | Ce | I | A | D | Outgoing Deps / Flags |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---|")
    for m in report["component_metrics"]:
        i_str = f"{m['I_instability']:.2f}" if m["I_instability"] is not None else "—"
        d_str = f"{m['D_main_seq_distance']:.2f}" if m["D_main_seq_distance"] is not None else "—"
        notes = ", ".join(m["depends_on"][:5])
        if len(m["depends_on"]) > 5:
            notes += f" (+{len(m['depends_on']) - 5} more)"
        if m["zone_flag"]:
            notes = f"**{m['zone_flag']}**" + (f"; deps: {notes}" if notes else "")
        print(
            f"| `{m['component']}` | {m['prod_files']} | {m['public_exports']} | "
            f"{m['Ca_fan_in']} | {m['Ce_fan_out']} | {i_str} | {m['A_abstractness']:.2f} | {d_str} | {notes or '—'} |"
        )

    if report["large_files_over_500_loc"] or report["files_201_to_500_loc"]:
        print("\n## File-Size Outliers (CC Ch 5)")
        for rel, loc in report["large_files_over_500_loc"]:
            print(f"- **>500 LOC:** `{rel}` ({loc} lines)")
        for rel, loc in report["files_201_to_500_loc"][:10]:
            print(f"- **>200 LOC:** `{rel}` ({loc} lines)")

    leaks = report["boundary_leak_signals"]
    if any(leaks.values()):
        print("\n## Detail & Boundary Leak Candidates (Verify Inner vs. Outer Circle)")
        if leaks["env_var_reads"]:
            print(f"- **Direct env reads ({len(leaks['env_var_reads'])}):** `{', '.join(leaks['env_var_reads'][:10])}`")
        if leaks["raw_sql_files"]:
            print(f"- **Raw SQL strings ({len(leaks['raw_sql_files'])}):** `{', '.join(leaks['raw_sql_files'][:10])}`")
        if leaks["framework_or_orm_annotations"]:
            print(
                f"- **Framework/ORM annotations ({len(leaks['framework_or_orm_annotations'])}):** "
                f"`{', '.join(leaks['framework_or_orm_annotations'][:10])}`"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean Code & Clean Architecture structural scanner")
    parser.add_argument("target", help="Path to repository or module directory")
    parser.add_argument("--json", action="store_true", help="Output raw JSON")
    args = parser.parse_args()

    target = Path(args.target)
    if not target.exists():
        print(f"Error: path does not exist: {target}", file=sys.stderr)
        sys.exit(1)

    report = scan(target)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_markdown(report)


if __name__ == "__main__":
    main()
