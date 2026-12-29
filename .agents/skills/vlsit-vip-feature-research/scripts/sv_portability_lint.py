#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Lexical portability lint of VIP SystemVerilog sources (rule Section 21, VPRT).

It flags constructs whose support differs between simulators, vendor system tasks,
simulator-detection macros, declarations in the compilation-unit scope, and the SVA,
constraint, coverage, and process forms outside the portable subset. It is a lexical
scan: comments and string literals are removed first; it does not parse SystemVerilog.
A finding names the rule ID, the file, and the line.

MUST rules report ERROR (exit status 1); SHOULD rules report WARN.
Files under `formal/` are exempt from VPRT-31 (unbounded SVA is allowed in formal).
`base/vlsit_vip_tool_compat.svh` is the only file allowed to test simulator macros.

Usage:
    python sv_portability_lint.py DIR_OR_FILE [...] [--json] [--show 3] [--full]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

EXTS = {".sv", ".svh", ".v", ".vh"}

STD_SYSTF = set("""
display displayb displayh displayo write writeb writeh writeo strobe strobeb strobeh strobeo
monitor monitorb monitorh monitoro monitoron monitoroff fdisplay fdisplayb fdisplayh fdisplayo
fwrite fwriteb fwriteh fwriteo fstrobe fstrobeb fstrobeh fstrobeo fmonitor fmonitorb fmonitorh fmonitoro
fopen fclose fflush feof ferror fgetc ungetc fgets fscanf fread fseek ftell rewind sscanf
sformat sformatf swrite swriteb swriteh swriteo finish stop exit time stime realtime timeformat
printtimescale random urandom urandom_range dist_chi_square dist_erlang dist_exponential dist_normal
dist_poisson dist_t dist_uniform bits size dimensions unpacked_dimensions left right low high increment
signed unsigned cast clog2 countbits countones onehot onehot0 isunknown past rose fell stable changed
sampled past_gclk rose_gclk fell_gclk stable_gclk changed_gclk future_gclk rising_gclk falling_gclk
steady_gclk changing_gclk typename info warning error fatal value$plusargs test$plusargs
readmemh readmemb writememh writememb dumpfile dumpvars dumpon dumpoff dumpall dumplimit dumpflush
dumpports dumpportsoff dumpportson dumpportsall dumpportslimit dumpportsflush
asserton assertoff assertkill assertcontrol assertpasson assertpassoff assertfailon assertfailoff
assertnonvacuouson assertvacuousoff coverage_control coverage_get_max coverage_get coverage_merge
coverage_save get_coverage set_coverage_db_name load_coverage_db
itor rtoi bitstoreal realtobits shortrealtobits bitstoshortreal
ln log10 exp sqrt pow floor ceil sin cos tan asin acos atan atan2 hypot sinh cosh tanh asinh acosh atanh
unit root system_unused
""".split())
VENDOR_SYSTF = {"fsdbDumpvars", "fsdbDumpfile", "fsdbDumpon", "fsdbDumpoff", "fsdbDumpMDA", "vcdpluson",
                "vcdplusoff", "vcdplusfile", "vcdplusmemon", "shm_open", "shm_probe", "shm_close", "recordvars",
                "recordfile", "get_initial_random_seed", "psprintf", "system", "test_plusargs"}
SIM_MACROS = r"(VCS|INCA|XCELIUM|MODEL_TECH|QUESTA|VERILATOR|RIVIERA|ALDEC|SYNTHESIS)"

BANNED_KW = [  # VPRT-20 (MUST NOT)
    (r"\bprogram\b|\bendprogram\b", "program block"),
    (r"\bchecker\b(?=\s+[A-Za-z_]\w*\s*[;(#])|\bendchecker\b", "checker construct"),
    (r"\blet\b(?=\s+[A-Za-z_]\w*\s*[=(])", "let declaration"),
    (r"\brandsequence\b", "randsequence"),
    (r"\brandcase\b", "randcase"),
    (r"\bconfig\b\s+[A-Za-z_]\w*\s*;|\bendconfig\b|\bliblist\b", "configuration block"),
    (r"\balias\b", "alias"),
    (r"\bnettype\b", "nettype"),
    (r"\binterconnect\b", "interconnect"),
    (r"\bspecify\b|\bendspecify\b", "specify block"),
    (r"\bprimitive\b|\bendprimitive\b", "UDP primitive"),
    (r"\bdefparam\b", "defparam"),
    (r"\bforce\b|\brelease\b", "force/release"),
    (r"^\s*bind\b", "bind inside VIP source"),
    (r"\bimport\s+\"DPI|\bexport\s+\"DPI", "DPI import/export"),
    (r"\bchandle\b", "chandle"),
    (r"\binterface\s+class\b|\bimplements\b", "interface class"),
    (r"#\s*0\b(?!\s*\.)|\bwait\s*\(\s*0\s*\)", "#0 delay or wait(0)"),
]
SVA_BANNED = [  # VPRT-31 (MUST NOT in simulation checks)
    r"\bs_eventually\b", r"\beventually\b", r"\bs_always\b", r"\bnexttime\b", r"\bs_nexttime\b",
    r"\buntil\b", r"\bs_until\b", r"\buntil_with\b", r"\bs_until_with\b", r"\baccept_on\b", r"\breject_on\b",
    r"\bsync_accept_on\b", r"\bsync_reject_on\b", r"\bstrong\b", r"\bweak\b", r"\bfirst_match\b",
    r"\bintersect\b", r"\bwithin\b", r"\bthroughout\b", r"\.triggered\b", r"\.matched\b", r"\bexpect\b",
    r"\brestrict\b", r"##\s*\[\s*\d+\s*:\s*\$\s*\]", r"\[\s*\*\s*\d+\s*:\s*\$\s*\]", r"\[\s*->", r"\[\s*=",
]
RESERVED_IDS = ["checker", "let", "global", "untyped", "soft", "restrict", "eventually", "nexttime", "until",
                "strong", "weak", "implements", "interconnect", "nettype", "config", "library", "cell", "design",
                "instance", "use", "table", "sequence", "property", "covergroup", "unique0", "accept_on"]
DECL_TYPES = r"(?:logic|bit|byte|shortint|int|longint|integer|reg|wire|string|real|time|event|uvm_\w+|[a-z_]\w*_[et])"

UNIT_OPEN = re.compile(r"\b(module|macromodule|interface|package|program|class|function|task|covergroup|"
                       r"property|sequence|clocking|checker|config|primitive)\b")
UNIT_CLOSE = re.compile(r"\b(endmodule|endinterface|endpackage|endprogram|endclass|endfunction|endtask|endgroup|"
                        r"endproperty|endsequence|endclocking|endchecker|endconfig|endprimitive)\b")


def strip(text: str) -> str:
    """Remove comments and string literals, keeping line structure."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            seg = text[i:n if j < 0 else j + 2]
            out.append("\n" * seg.count("\n"))
            i = n if j < 0 else j + 2
        elif c == '"' and (i == 0 or text[i - 1] != "`"):
            j = i + 1
            while j < n and text[j] != '"' and text[j] != "\n":
                j += 2 if text[j] == "\\" else 1
            out.append('""')
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


class Lint:
    def __init__(self) -> None:
        self.findings: list[dict] = []

    def add(self, rule: str, sev: str, path: Path, line: int, msg: str) -> None:
        self.findings.append({"rule": rule, "severity": sev, "file": path.as_posix(), "line": line, "message": msg})


def rel_parts(path: Path, root: Path) -> tuple[str, ...]:
    try:
        return path.relative_to(root).parts
    except ValueError:
        return path.parts


def lint_file(path: Path, root: Path, L: Lint, included: set[str] | None = None) -> None:
    raw = path.read_text(encoding="utf-8", errors="replace")
    text = strip(raw)
    lines = text.splitlines()
    parts = rel_parts(path, root)
    in_formal = "formal" in parts
    in_base = "base" in parts
    in_hdl = "hdl" in parts or path.name.endswith("_checker.sv") or path.name == "vlsit_vip_chk_macros.svh"
    is_compat = path.name == "vlsit_vip_tool_compat.svh"
    is_class_file = path.suffix == ".svh" and not path.name.endswith(("_macros.svh", "_defines.svh", "_defs.svh"))
    depth: list[str] = []  # stack of open unit keywords (top-level scope tracking for .sv files)

    for no, ln in enumerate(lines, 1):
        s = ln.strip()
        if not s:
            continue
        # VPRT-10 simulator-detection macros
        if not is_compat and re.search(rf"`(ifdef|ifndef|elsif)\s+{SIM_MACROS}\b", s):
            L.add("VPRT-10", "ERROR", path, no, "simulator-detection macro outside base/vlsit_vip_tool_compat.svh")
        # VPRT-14 protected regions (checked on raw text: the pragma is not a comment)
        # VPRT-11 system tasks and functions
        for m in re.finditer(r"\$([A-Za-z_][\w$]*)", s):
            name = m.group(1)
            if name in VENDOR_SYSTF:
                L.add("VPRT-11", "ERROR", path, no, f"vendor or non-standard system task ${name}")
            elif name not in STD_SYSTF and not name.startswith(("q_", "dist_")):
                L.add("VPRT-11", "ERROR", path, no, f"${name} is not an IEEE 1800-2017 system task or function")
        # VPRT-20 banned constructs
        for rx, what in BANNED_KW:
            if re.search(rx, s):
                if what == "#0 delay or wait(0)" and re.search(r"#\s*0\s*\.\d", s):
                    continue
                L.add("VPRT-20", "ERROR", path, no, f"{what} is outside the portable subset")
        if is_class_file and re.search(r"##\s*[\d(\[]", s):
            L.add("VPRT-20", "ERROR", path, no, "## cycle delay in class code; use repeat (n) @(vif.<cb>)")
        if re.search(r"\bcovergroup\b", s) and depth and depth[-1] in ("module", "interface", "program"):
            L.add("VPRT-20", "ERROR", path, no, "covergroup declared in a module or interface")
        # VPRT-30 $past depth
        for m in re.finditer(r"\$past\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)", s):
            args = [a.strip() for a in m.group(1).split(",")]
            if len(args) >= 2 and args[1].isdigit() and int(args[1]) > 16:
                L.add("VPRT-30", "ERROR", path, no, f"$past depth {args[1]} exceeds 16")
        # VPRT-31 SVA operators outside the subset (hdl sources only; formal profile exempt)
        if in_hdl and not in_formal:
            for rx in SVA_BANNED:
                if re.search(rx, s):
                    form = rx.replace(r"\b", "").replace("\\", "")
                    L.add("VPRT-31", "ERROR", path, no, f"SVA form '{form}' is not in the portable subset")
                    break
        # VPRT-42 (SHOULD NOT)
        if re.search(r"\bsolve\b.*\bbefore\b", s):
            L.add("VPRT-42", "WARN", path, no, "solve ... before")
        m = re.search(r"\brandc\s+(?:bit|logic)\s*\[\s*(\d+)\s*:\s*0\s*\]", s)
        if m and int(m.group(1)) >= 8:
            L.add("VPRT-42", "WARN", path, no, f"randc wider than 8 bits ({int(m.group(1)) + 1})")
        if re.search(r"\bsoft\b", s):
            L.add("VPRT-42", "WARN", path, no, "soft constraint: confirm it sets a default, not legality")
        # VPRT-51 coverage forms
        if re.search(r"\btype_option\s*\.\s*\w+\s*=", s) and not re.search(r"^\s*type_option", s):
            L.add("VPRT-51", "ERROR", path, no, "type_option assignment at runtime")
        if re.search(r"\bbins\b[^;]*\bwith\s*\(", s):
            L.add("VPRT-51", "ERROR", path, no, "bins with a with clause")
        if re.search(r"\bbins\b[^;]*=>[^;]*(\[\s*\*|\[\s*->|\[\s*=)", s):
            L.add("VPRT-51", "ERROR", path, no, "transition bins with repetition")
        if re.search(r"\bdefault\s+sequence\b", s):
            L.add("VPRT-51", "ERROR", path, no, "default sequence bins")
        # VPRT-60 process control outside base
        if not in_base and re.search(r"\bdisable\s+fork\b|\bwait\s+fork\b|\bprocess\s*::|\bprocess\s+\w+\s*[;=]", s):
            L.add("VPRT-60", "ERROR", path, no, "process control outside the base library")
        # VPRT-72 reserved words used as identifiers
        for kw in RESERVED_IDS:
            if re.search(rf"\b{DECL_TYPES}\s+(?:\[[^\]]*\]\s*)*{kw}\b\s*[;=,)\[]", s) or re.search(rf"\.\s*{kw}\s*\(", s) \
                    or re.search(rf"\b\w+\.{kw}\b(?!\s*\()", s):
                L.add("VPRT-72", "ERROR", path, no, f"keyword '{kw}' used as an identifier")
        # VPRT-75 wildcard associative index
        if re.search(r"\[\s*\*\s*\]", s):
            L.add("VPRT-75", "ERROR", path, no, "wildcard associative array index [*]")
        # VPRT-12 compilation-unit scope (compiled .sv files only)
        if path.suffix in (".sv", ".v") and path.name not in (included or set()):
            if not depth and not s.startswith("`") and re.match(
                    r"(typedef|function|task|class|virtual\s+class|import|parameter|localparam|logic|bit|int|wire)\b", s):
                L.add("VPRT-12", "ERROR", path, no, "declaration in the compilation-unit scope ($unit)")
        for m in re.finditer(r"\b\w+\b", s):
            w = m.group(0)
            if UNIT_OPEN.fullmatch(w):
                prev = s[:m.start()].rstrip()
                if w in ("function", "task") and (re.search(r"\b(import|export|extern|pure)\b", prev)
                                                 or re.search(r"\bwith\s*$", prev) or prev.endswith("(")):
                    continue
                if w == "interface" and re.search(r"\bvirtual\s*$", prev):
                    continue
                if w in ("property", "sequence") and re.search(r"\b(assert|assume|cover|restrict|expect)\s*$", prev):
                    continue
                if w == "class" and (re.search(r"\btypedef\s*$", prev) or re.search(r"\binterface\s*$", prev)):
                    continue
                if w == "covergroup" and re.search(r"\b(type_option)\b", prev):
                    continue
                depth.append(w)
            elif UNIT_CLOSE.fullmatch(w) and depth:
                depth.pop()
    # VPRT-73 and VPRT-14 on the raw text (inside strings or pragmas)
    for no, ln in enumerate(raw.splitlines(), 1):
        if re.search(r"`pragma\s+protect", ln):
            L.add("VPRT-14", "ERROR", path, no, "protected (encrypted) region")
        if re.search(r'"[^"\n]*%p[^"\n]*"', ln) and not ln.lstrip().startswith("//"):
            L.add("VPRT-73", "WARN", path, no, "%p format; print fields explicitly")


def collect(paths: list[str]) -> list[tuple[Path, Path]]:
    out = []
    for p in paths:
        root = Path(p)
        if root.is_file():
            out.append((root, root.parent))
        elif root.is_dir():
            for f in sorted(root.rglob("*")):
                if f.suffix in EXTS and f.is_file():
                    out.append((f, root))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--show", type=int, default=3, help="examples printed per rule")
    ap.add_argument("--full", action="store_true", help="print every finding")
    a = ap.parse_args()
    L = Lint()
    files = collect(a.paths)
    included = set()
    for f, _ in files:
        included.update(Path(x).name for x in re.findall(r'`include\s+"([^"]+)"', f.read_text(encoding="utf-8", errors="replace")))
    for f, root in files:
        lint_file(f, root, L, included)
    errors = sum(1 for x in L.findings if x["severity"] == "ERROR")
    warns = len(L.findings) - errors
    if a.json:
        print(json.dumps({"files": len(files), "errors": errors, "warnings": warns, "findings": L.findings}, indent=2))
    else:
        by: dict[str, list[dict]] = {}
        for x in L.findings:
            by.setdefault(f"{x['severity']} {x['rule']}", []).append(x)
        for k in sorted(by):
            items = by[k]
            for x in (items if a.full else items[:a.show]):
                print(f"{k} {x['file']}:{x['line']}: {x['message']}")
            if not a.full and len(items) > a.show:
                print(f"{k} ... {len(items) - a.show} more")
        print(f"portability: {len(files)} file(s), {errors} error(s), {warns} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
