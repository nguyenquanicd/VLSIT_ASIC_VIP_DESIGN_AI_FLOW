#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate the VIP source tree (rule v2, layout VFIL-01) from vip_config.json.

Everything that follows from the specification is generated completely: the
interface with clocking blocks, the checker (complete when the specification
gives the check expression), check indices and group masks, parameter macros,
the package, configuration, item, coverage, agent with the check summary,
self-test package and tests, quickstart and passive examples, file lists, the
run script, README, CHANGELOG, and decisions log. Everything that needs protocol
understanding is generated as a stub that announces itself and carries a
`VIP_TODO(<id>)` marker: checker bodies without an expression, monitor
collection, driver bodies, transaction-level checks, sequence bodies, and the
counterpart stimulus tasks.

Generated code stays inside the portable SystemVerilog subset (rule Section 21).

Usage:
    python gen_vip_skeleton.py --config vip_config.json --out-dir DIR/<tag>_vip \
        --author "NAME" --project "PROJECT" [--requirements requirements.csv] [--spec SPEC.md] [--date YYYY-MM-DD]

The output directory must not exist. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import textwrap
from datetime import date
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
BASE_DIR = SKILL_DIR / "assets" / "base"


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------

class Ctx:
    def __init__(self, cfg: dict, author: str, project: str, day: str):
        self.cfg, self.author, self.project, self.day = cfg, author, project, day
        self.tag = cfg["tag"]
        self.TAG = cfg["tag"].upper()
        self.rst = cfg["clock"]["reset"]
        self.clk = cfg["clock"]["signal"]
        self.sva = [c for c in cfg["checks"] if c["type"] == "SVA"]
        self.cls = [c for c in cfg["checks"] if c["type"] == "CLASS"]
        self.inj_field = next((f["name"] for f in cfg["item_fields"] if f["type"].endswith("_inj_e")), None)

    def hdr(self, desc: str) -> str:
        lines = textwrap.wrap(desc, 78) or [""]
        body = [f" * Description  : {lines[0]}"] + [f" *                {x}" for x in lines[1:]]
        return "\n".join([
            "/*", f" * Project      : {self.project}", f" * Author       : {self.author} (user)",
            " * AI Flow      : VLSIT ASIC VIP Design AI Flow", f" * Date         : {self.day}",
            f" * spec_rev     : {self.cfg['spec_rev']}", *body, " */"]) + "\n"

    @property
    def rst_on(self) -> str:
        return "1'b0" if self.cfg["clock"]["reset_active_low"] else "1'b1"

    @property
    def rst_off(self) -> str:
        return "1'b1" if self.cfg["clock"]["reset_active_low"] else "1'b0"


def cmt(text: str, indent: int = 0) -> str:
    pad = " " * indent
    out = []
    for para in text.split("\n"):
        for ln in (textwrap.wrap(para, 96 - indent) or [""]):
            out.append(f"{pad}// {ln}".rstrip())
    return "\n".join(out)


def lc(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def sv_str(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def if_range(w) -> str:
    if isinstance(w, int):
        return "" if w == 1 else f"[{w - 1}:0]"
    return f"[({w})-1:0]"


def macro_expr(ctx: Ctx, w) -> str:
    """Width expression for class code: PARA_X becomes `<TAG>_VIP_X."""
    if isinstance(w, int):
        return str(w)

    def rep(m):
        name = m.group(0)
        return f"(`{ctx.TAG}_VIP_{name[len('PARA_'):]})" if name.startswith("PARA_") else name
    return re.sub(r"[A-Za-z_][A-Za-z0-9_]*", rep, w)


def class_range(ctx: Ctx, w) -> str:
    if isinstance(w, int):
        return "" if w == 1 else f"[{w - 1}:0]"
    return f"[({macro_expr(ctx, w)})-1:0]"


def reset_literal(val: str, w) -> str:
    v = val.strip().lower()
    if v in ("0", "'0", "0x0"):
        return "'0"
    if v in ("x", "z"):
        return "'x"
    if v == "1" and (isinstance(w, int) and w == 1):
        return "1'b1"
    if v.isdigit():
        return v
    return "'0"


def sig_by_driver(cfg: dict, letter: str) -> list[dict]:
    return [s for s in cfg["signals"] if s["driver"] == letter]


def chk_pkg_name(ctx: Ctx) -> str:
    return f"{ctx.tag}_chk_pkg"


def is_xchk(ck: dict) -> bool:
    ex = ck.get("expr") or {}
    return bool(re.search(r"_X(_|$)", ck["id"])) or "isunknown" in (ex.get("cons", "") + ex.get("ante", ""))


def param_decl(p: dict, last: bool, indent: str = "  ") -> str:
    lines = [
        f"{indent}// Parameter Description: {p['description']}",
        f"{indent}// Parameter values: legal values are {p['legal']}; default is {p['default']}.",
        f"{indent}// Parameter unit: {p['unit']}",
    ]
    wrapped = []
    for ln in lines:
        wrapped.extend(textwrap.wrap(ln, 98, subsequent_indent=indent + "//   ") or [ln])
    wrapped.append(f"{indent}parameter logic [31:0] {p['name']} = {p['default']}{'' if last else ','}")
    return "\n".join(wrapped)


def vif_params(c: Ctx) -> str:
    return ", ".join(f".{p['name']}(`{p['macro']})" for p in c.cfg["parameters"])


def if_inst(c: Ctx, name: str) -> str:
    params = vif_params(c)
    return (f"  {c.tag}_if #({params}) {name} (.{c.clk}({c.clk}), .{c.rst}({c.rst}));" if params
            else f"  {c.tag}_if {name} (.{c.clk}({c.clk}), .{c.rst}({c.rst}));")


# --------------------------------------------------------------------------
# hdl/ (UVM-free)
# --------------------------------------------------------------------------

def gen_defines(c: Ctx) -> str:
    cfg = c.cfg
    guard = f"{c.TAG}_DEFINES_SVH"
    out = [c.hdr(f"Parameter macros of the {c.tag} VIP. They bind the UVM class library to the interface "
                 f"parameters (VIFC-08). Override one with +define+<MACRO>=<value> at compile time."),
           f"`ifndef {guard}", f"`define {guard}", ""]
    for p in cfg["parameters"]:
        out += [cmt(f"{p['name']}: {p['description']} Unit: {p['unit']}. Legal values: {p['legal']}."),
                f"`ifndef {p['macro']}", f"  `define {p['macro']} {p['default']}", "`endif", ""]
    out += [cmt("Specification revision implemented by this VIP (spec_rev, VAPI-04)."),
            f"`define {c.TAG}_VIP_SPEC_REV \"{sv_str(cfg['spec_rev'])}\"", "", "`endif", ""]
    return "\n".join(out)


def gen_chk_pkg(c: Ctx) -> str:
    checks = c.cfg["checks"]
    n = max(1, len(checks))

    def mask(pred) -> str:
        return "".join("1" if (i < len(checks) and pred(checks[i])) else "0" for i in reversed(range(n)))
    out = [c.hdr(f"Check indices, group masks, and check names of the {c.tag} VIP. UVM-free so lint and "
                 f"formal tools can use it (VIFC-06)."),
           "`timescale 1ns/1ps", "", f"package {chk_pkg_name(c)};", "",
           "  // Number of checks, which is the width of the enable vector.",
           f"  localparam int unsigned LPARA_NCHK = {n};", "",
           "  // Bit i is 1 when check i is a recommendation (REC) check (group switch rec_en).",
           f"  localparam bit [LPARA_NCHK-1:0] LPARA_REC_MASK = {n}'b{mask(lambda k: k['is_rec'])};", "",
           "  // Bit i is 1 when check i is an X check (group switch xchk_en, VCHK-13).",
           f"  localparam bit [LPARA_NCHK-1:0] LPARA_XCHK_MASK = {n}'b{mask(is_xchk)};", "",
           "  // Bit i is 1 when check i is a pin-level SVA check (it has fire and antecedent counters).",
           f"  localparam bit [LPARA_NCHK-1:0] LPARA_SVA_MASK = {n}'b{mask(lambda k: k['type'] == 'SVA')};", ""]
    for ck in checks:
        out.append(f"  localparam int unsigned CHK_IDX_{ck['id']} = {ck['index']};")
    out += ["", "  // Returns the enable-vector index of a check ID, or -1 for an unknown ID.",
            f"  function automatic int {c.tag}_chk_index(string id);"]
    for ck in checks:
        out.append(f"    if (id == \"{ck['id']}\") return {ck['index']};")
    out += ["    return -1;", "  endfunction", "",
            "  // Returns the check ID of an index, or an empty string.",
            f"  function automatic string {c.tag}_chk_name(int unsigned idx);"]
    for ck in checks:
        out.append(f"    if (idx == {ck['index']}) return \"{ck['id']}\";")
    out += ["    return \"\";", "  endfunction", "", "endpackage", ""]
    return "\n".join(out)


def emit_check(ck: dict, macro: str) -> str:
    """One complete check macro call from a check expression (Section 8.1 of the specification)."""
    ex = ck["expr"]
    msg = sv_str(ex["msg"])
    return "\n".join([f"  `{macro}({ck['id']}, {ck['role']}, \"{ck['req_id']} {sv_str(ck['spec_ref'])}\", \"{msg}\",",
                      f"    ({ex['ante']}) {ex['op']} ({ex['cons']}),",
                      f"    {ex['ante']})"])


def gen_checker(c: Ctx) -> str:
    cfg = c.cfg
    params = cfg["parameters"]
    out = [c.hdr(f"Pin-level protocol checker of the {c.tag} VIP: one assertion per requirement with check "
                 f"type SVA, a paired cover of its antecedent, fire and antecedent counters for the check "
                 f"summary (VCHK-07), and one enable bit per check. UVM-free (VIFC-06); SVA subset VPRT-30."),
           "`timescale 1ns/1ps", "", '`include "vlsit_vip_chk_macros.svh"', "",
           f"interface {c.tag}_checker",
           f"  import {chk_pkg_name(c)}::*;", "#("]
    plist = [param_decl(p, False) for p in params]
    plist.append(param_decl({"name": "PARA_DUT_ROLE", "default": 0, "unit": "none",
                             "description": "role of the DUT in a formal run: 0 none (every check is asserted), "
                                            "1 DUT is the host, 2 DUT is the device.",
                             "legal": "0, 1, or 2"}, True))
    out += ["\n".join(plist), ") ("]
    ports = [f"  input logic {(if_range(s['width']) + ' ') if if_range(s['width']) else ''}{s['name']}" for s in cfg["signals"]]
    ports.append("  input logic [LPARA_NCHK-1:0] i_chk_en")
    ports.append("  output int unsigned o_fire_cnt [LPARA_NCHK]")
    ports.append("  output int unsigned o_ante_cnt [LPARA_NCHK]")
    out += [",\n".join(ports), ");", "",
            cmt("Roles whose checks become assumptions in a formal run (VCHK-10).", 2),
            "  localparam bit LPARA_ASSUME_M = (PARA_DUT_ROLE == 2);",
            "  localparam bit LPARA_ASSUME_S = (PARA_DUT_ROLE == 1);",
            "  localparam bit LPARA_ASSUME_B = 1'b0;", "",
            cmt("Clock and reset used by every check.", 2),
            f"  wire w_clk = {c.clk};",
            f"  wire w_rst_active = {'~' if cfg['clock']['reset_active_low'] else ''}{c.rst};", "",
            cmt("Counters of the check summary (VCHK-07): failures and antecedent matches per check.", 2),
            "  int unsigned r_fire_cnt [LPARA_NCHK] = '{default: 0};",
            "  int unsigned r_ante_cnt [LPARA_NCHK] = '{default: 0};",
            "  assign o_fire_cnt = r_fire_cnt;",
            "  assign o_ante_cnt = r_ante_cnt;", ""]
    for ck in c.sva:
        out.append(cmt(f"{ck['req_id']} ({ck['strength']}, role {ck['role']}): {ck['text']}", 2))
        out.append(cmt(f"Spec reference: {ck['spec_ref']}", 2))
        macro = "VLSIT_VIP_CHK_REC" if ck["is_rec"] else "VLSIT_VIP_CHK_ERR"
        if ck.get("expr"):
            out.append(cmt(f"Coverage ID {ck['cov_id']}: cover of the antecedent (label c_{ck['id']}).", 2))
            out.append(cmt("Property from the specification Section 8.1.", 2))
            out.append(emit_check(ck, macro))
        else:
            out.append(cmt(f"Coverage ID {ck['cov_id']}: cover of the antecedent. VIP_TODO({ck['cov_id']})", 2))
            out.append(cmt(f"VIP_TODO({ck['id']}): replace the stub with the implemented check:", 2))
            out.append(cmt(f"`{macro}({ck['id']}, {ck['role']}, \"{ck['req_id']}\", \"<message>\", <property>, <antecedent>)", 2))
            out.append(f"  `VLSIT_VIP_CHK_TODO({ck['id']}, \"{ck['req_id']}\")")
        out.append("")
    out += ["endinterface", ""]
    return "\n".join(out)


def gen_if(c: Ctx) -> str:
    cfg = c.cfg
    params = cfg["parameters"]
    sigs = cfg["signals"]
    hostdrv = [s for s in sigs if s["driver"] == "M"]
    devdrv = [s for s in sigs if s["driver"] == "S"]
    data = [s for s in sigs if s["driver"] in ("M", "S")]
    out = [c.hdr(f"Interface of the {c.tag} VIP: signals, clocking blocks per role, modports, the embedded "
                 f"checker, its enable vector, and its counters. Reset polarity: "
                 f"{'active-low' if cfg['clock']['reset_active_low'] else 'active-high'}. Define "
                 f"{c.TAG}_VIP_CHK_OFF to remove the checker without editing the testbench (VCHK-03)."),
           "`timescale 1ns/1ps", "", f"interface {c.tag}_if", f"  import {chk_pkg_name(c)}::*;", "#("]
    if params:
        out.append("\n".join(param_decl(p, i == len(params) - 1) for i, p in enumerate(params)))
    else:
        out.append("  parameter logic [31:0] PARA_UNUSED = 0")
    out += [") (", f"  input logic {c.clk},", f"  input logic {c.rst}", ");", "", cmt("Protocol signals (VIFC-02).", 2)]
    for s in sigs:
        if s["driver"] in ("CLK", "RST"):
            continue
        r = if_range(s["width"])
        out.append(f"  logic {r + ' ' if r else ''}{s['name']};  // driven by {'host' if s['driver'] == 'M' else 'device'}")
    out += ["", cmt("Enable bit per check; the agent clears bits for waivers and group switches (VCHK-03).", 2),
            "  logic [LPARA_NCHK-1:0] chk_en = '1;", "",
            cmt("Check summary counters (VCHK-07) and the flag that lets one agent print the summary.", 2),
            cmt("Driven only by the checker outputs (or tied to zero without the checker).", 2),
            "  int unsigned chk_fire_cnt [LPARA_NCHK];",
            "  int unsigned chk_ante_cnt [LPARA_NCHK];",
            "  bit          summary_done;", ""]

    def clocking(name: str, outs: list[dict], ins: list[dict], skew_out: bool) -> list[str]:
        L = [f"  clocking {name} @(posedge {c.clk});"]
        L.append("    default input #1step output #1;" if skew_out else "    default input #1step;")
        if outs:
            L.append("    output " + ", ".join(s["name"] for s in outs) + ";")
        if ins:
            L.append("    input " + ", ".join(s["name"] for s in ins) + ";")
        L.append("  endclocking")
        return L
    out += [cmt("Clocking blocks per role (VIFC-03, VPRT-62). Output skew 1 time unit; inputs sampled at 1step.", 2)]
    out += clocking("host_cb", hostdrv, devdrv, True) + [""]
    out += clocking("device_cb", devdrv, hostdrv, True) + [""]
    out += clocking("mon_cb", [], data, False) + [""]
    out += [cmt("Modports document the direction per role (VIFC-05).", 2),
            f"  modport host_mp (clocking host_cb, input {c.clk}, input {c.rst});",
            f"  modport device_mp (clocking device_cb, input {c.clk}, input {c.rst});",
            f"  modport mon_mp (clocking mon_cb, input {c.clk}, input {c.rst});", "",
            cmt("Embedded protocol checker (VCHK-16).", 2),
            f"`ifndef {c.TAG}_VIP_CHK_OFF", f"  {c.tag}_checker #("]
    conn = [f"    .{p['name']}({p['name']})" for p in params] + ["    .PARA_DUT_ROLE(0)"]
    out += [",\n".join(conn), "  ) u_checker ("]
    pc = [f"    .{s['name']}({s['name']})" for s in sigs] + ["    .i_chk_en(chk_en)", "    .o_fire_cnt(chk_fire_cnt)",
                                                            "    .o_ante_cnt(chk_ante_cnt)"]
    out += [",\n".join(pc), "  );", "`else", "  assign chk_fire_cnt = '{default: 0};", "  assign chk_ante_cnt = '{default: 0};",
            "`endif", "", "endinterface", ""]
    return "\n".join(out)


# --------------------------------------------------------------------------
# uvm/
# --------------------------------------------------------------------------

def gen_cfg(c: Ctx) -> str:
    out = [c.hdr(f"The only configuration object of the {c.tag} agent (VCFG-01): base knobs from "
                 f"vlsit_vip_agent_cfg, the virtual interface, and the protocol knobs of the specification."),
           f"class {c.tag}_cfg extends vlsit_vip_agent_cfg;", "",
           cmt("Virtual interface of the agent; set it before the agent is built (VCFG-05).", 2),
           f"  {c.tag}_vif_t vif;", ""]
    for k in c.cfg["knobs"]:
        out.append(cmt(k["description"], 2))
        out.append(f"  {k['type'].strip()} {k['name']} = {k['default'].strip()};")
    out += ["", f"  `uvm_object_utils({c.tag}_cfg)", "",
            f"  function new(string name = \"{c.tag}_cfg\");", "    super.new(name);",
            f"    spec_rev = `{c.TAG}_VIP_SPEC_REV;", "  endfunction", "",
            cmt("Rejects an unusable configuration before traffic starts (VCFG-04). VIP_TODO(cfg-validate): add "
                "the legal ranges of the protocol knobs from the specification.", 2),
            "  virtual function void validate();", "    super.validate();", "    if (vif == null) begin",
            f"      `uvm_fatal(\"{c.TAG}_VIP_CFG\", \"cfg.vif is not set; set the virtual interface before building the agent\")",
            "    end", "  endfunction", "", "endclass", ""]
    return "\n".join(out)


def inj_members(c: Ctx) -> list[tuple[str, str, str]]:
    members = []
    for i in c.cfg["injections"]:
        m = re.search(r"=\s*([A-Za-z_][A-Za-z0-9_]*)\s*$", i["mechanism"].strip())
        name = m.group(1) if m else f"{c.TAG}_INJ_{i['id'].split('-')[-1]}"
        members.append((name, i["id"], i.get("expected_check", "")))
    return members


def item_type(c: Ctx, f: dict) -> str:
    t = f["type"].strip()
    if t.startswith("enum:"):
        return t.split(":", 1)[1]
    if t.startswith("logic") or t.startswith("bit"):
        base = t.split()[0]
        r = class_range(c, f["width"])
        return f"{base} {r}".strip()
    return t


def gen_item(c: Ctx) -> str:
    cfg = c.cfg
    out = [c.hdr(f"Transaction item of the {c.tag} VIP: one protocol transfer (VITM-01 to VITM-05). The "
                 f"injection field and exp_chk_id request a violation; status and timestamps describe the "
                 f"observation. do_compare compares protocol payload only."), ""]
    enums = sorted({f["type"].split(":", 1)[1] for f in cfg["item_fields"] if f["type"].startswith("enum:")})
    for e in enums:
        if e.endswith("_inj_e"):
            names = [f"{c.TAG}_INJ_NONE"] + [m for m, _, _ in inj_members(c)]
            out.append(cmt("Error injection kinds, one per INJ row of the specification (VITM-03, VDRV-05)."))
            out.append("typedef enum int unsigned {")
            out.append(",\n".join(f"  {n}" + (" = 0" if i == 0 else "") for i, n in enumerate(names)))
            out.append(f"}} {e};")
        else:
            out.append(cmt(f"VIP_TODO(item-enum-{e}): define the enum type {e} from the specification."))
            out.append(f"typedef enum int unsigned {{ {e.upper()}_UNSPECIFIED = 0 }} {e};")
        out.append("")
    out.append(f"class {c.tag}_item extends uvm_sequence_item;")
    out.append("")
    for f in cfg["item_fields"]:
        rnd = "" if f["rand"] == "none" else f["rand"] + " "
        out.append(cmt(f["description"], 2))
        out.append(f"  {rnd}{item_type(c, f)} {f['name']};")
    out += ["", cmt("Check ID the requested injection must trigger; derived from the injection (VQUA-04).", 2),
            "  string exp_chk_id;", "",
            cmt("Completion status and observation times, set by the driver or the monitor (VITM-01).", 2),
            "  vlsit_vip_status_e status = VIP_STATUS_OK;", "  time start_time;", "  time end_time;", "",
            cmt("Set by the monitor when the transfer broke the protocol framing (VITM-04).", 2),
            "  bit    malformed;", "  string malformed_reason;", "",
            f"  `uvm_object_utils({c.tag}_item)", "",
            f"  function new(string name = \"{c.tag}_item\");", "    super.new(name);", "  endfunction", ""]
    if c.inj_field:
        out += [cmt("Derives exp_chk_id from the injection so the expectation cannot drift (VQUA-04).", 2),
                "  function void post_randomize();", f"    case ({c.inj_field})"]
        for name, _iid, chk in inj_members(c):
            if chk and chk != "-":
                out.append(f"      {name}: exp_chk_id = \"{chk}\";")
        out += ["      default: exp_chk_id = \"\";", "    endcase", "  endfunction", ""]

    def fmt(f):
        t = f["type"]
        return ("%s", f"{f['name']}.name()") if t.startswith("enum:") else (
            ("%0h", f["name"]) if t.startswith("logic") or t.startswith("bit") else ("%0d", f["name"]))
    fm = [fmt(f) for f in cfg["item_fields"]]
    fmt_s = " ".join(f"{f['name']}={fm[i][0]}" for i, f in enumerate(cfg["item_fields"])) + " status=%s"
    args = ", ".join([a for _, a in fm] + ["status.name()"])
    payload = [f for f in cfg["item_fields"] if f["name"] != c.inj_field]
    out += ["  virtual function string convert2string();",
            f"    return $sformatf(\"{fmt_s}\",", f"                     {args});", "  endfunction", "",
            "  virtual function void do_copy(uvm_object rhs);", f"    {c.tag}_item r;",
            "    super.do_copy(rhs);", "    if (!$cast(r, rhs)) begin",
            f"      `uvm_fatal(\"{c.TAG}_VIP_ITEM\", \"do_copy: rhs is not a {c.tag}_item\")", "    end"]
    for f in cfg["item_fields"]:
        out.append(f"    {f['name']} = r.{f['name']};")
    out += ["    exp_chk_id       = r.exp_chk_id;", "    status           = r.status;", "    start_time       = r.start_time;",
            "    end_time         = r.end_time;", "    malformed        = r.malformed;",
            "    malformed_reason = r.malformed_reason;", "  endfunction", "",
            cmt("Compares protocol payload only; injection, status, and timestamps are excluded (VITM-05).", 2),
            "  virtual function bit do_compare(uvm_object rhs, uvm_comparer comparer);",
            f"    {c.tag}_item r;", "    if (!$cast(r, rhs)) begin", "      return 1'b0;", "    end",
            "    return super.do_compare(rhs, comparer)"]
    for f in payload:
        out.append(f"        && ({f['name']} === r.{f['name']})")
    out += ["        ;", "  endfunction", "", "endclass", ""]
    return "\n".join(out)


def gen_monitor(c: Ctx) -> str:
    cfg = c.cfg
    rst = c.rst
    out = [c.hdr(f"Monitor of the {c.tag} VIP: decodes the pins through mon_cb into one new {c.tag}_item per "
                 f"transfer and tracks the reset (VMON-01 to VMON-05). It never checks and never drives."),
           f"class {c.tag}_monitor extends vlsit_vip_monitor_base #({c.tag}_item, {c.tag}_cfg);", "",
           f"  `uvm_component_utils({c.tag}_monitor)", "",
           "  function new(string name, uvm_component parent);", "    super.new(name, parent);", "  endfunction", "",
           cmt("Maintains cfg.in_reset from the protocol reset (VMON-03).", 2),
           "  virtual task track_reset();",
           f"    cfg.in_reset = (cfg.vif.{rst} === {c.rst_on});",
           "    forever begin", f"      @(cfg.vif.{rst});",
           f"      cfg.in_reset = (cfg.vif.{rst} === {c.rst_on});", "    end", "  endtask", ""]
    mons = cfg.get("monitors", []) or [{"id": "MON-001", "event": "transfer complete"}]
    out += ["  virtual task collect_trans();"]
    for m in mons:
        out.append(cmt(f"VIP_TODO({m['id']}): {m.get('event', 'observe the interface')}. Sample through "
                       f"cfg.vif.mon_cb only, create a new {c.tag}_item, set start_time, end_time, status, and "
                       f"malformed, call transfer_started and transfer_ended around it, then call publish(item). "
                       f"For a reactive device, call publish_request(item) when the request is seen.", 4))
    out += [f"    `uvm_warning(\"{c.TAG}_VIP_MON\", \"VIP_TODO monitor collect_trans is not implemented\")",
            "    forever begin", "      @(cfg.vif.mon_cb);", "    end", "  endtask", "", "endclass", ""]
    return "\n".join(out)


def gen_txn_checker(c: Ctx) -> str:
    t = c.tag
    out = [c.hdr(f"Transaction-level checker of the {t} VIP (VCHK-20 to VCHK-23). It owns every CLASS "
                 f"check, subscribes to the monitor, bounds its queues, and reports pending work at the end of "
                 f"the test. It never re-checks a pin-level rule."),
           f"class {t}_txn_checker extends vlsit_vip_txn_checker_base #({t}_item, {t}_cfg);", "",
           cmt("Check summary counters per check ID (VCHK-07).", 2),
           "  protected int unsigned m_fire[string];", "  protected int unsigned m_ante[string];", "",
           f"  `uvm_component_utils({t}_txn_checker)", "",
           "  function new(string name, uvm_component parent);", "    super.new(name, parent);", "  endfunction", "",
           cmt("Counts an antecedent match; call it when the item is in the scope of the check.", 2),
           "  protected function void note_ante(string id);",
           "    m_ante[id] = m_ante.exists(id) ? m_ante[id] + 1 : 1;", "  endfunction", "",
           cmt("Reports a violation with the check ID as message ID (VCHK-02), unless the check is waived.", 2),
           "  protected function void report_violation(string id, bit is_rec, string text);",
           "    if (cfg.is_waived(id) || (is_rec && !cfg.rec_en)) begin", "      return;", "    end",
           "    m_fire[id] = m_fire.exists(id) ? m_fire[id] + 1 : 1;", "    if (is_rec) begin",
           "      `uvm_warning(id, text)", "    end else begin", "      `uvm_error(id, text)", "    end",
           "  endfunction", ""]
    for ck in c.cls:
        lid = lc(ck["id"])
        out += [cmt(f"{ck['req_id']} ({ck['strength']}, role {ck['role']}): {ck['text']} Spec reference: "
                    f"{ck['spec_ref']}. Coverage ID {ck['cov_id']}. VIP_TODO({ck['id']}): call note_ante when the "
                    f"item is in scope and report_violation(\"{ck['id']}\", {1 if ck['is_rec'] else 0}, "
                    f"\"{ck['req_id']} {sv_str(ck['spec_ref'])}: <seen, expected>\") on a violation.", 2),
                f"  protected function void check_{lid}({t}_item item);",
                f"    `uvm_warning(\"{ck['id']}\", \"VIP_TODO transaction check is not implemented\")",
                "  endfunction", ""]
    out += ["  virtual function void write(" + f"{t}_item t);"]
    for ck in c.cls:
        out.append(f"    check_{lc(ck['id'])}(t);")
    out += ["  endfunction", "",
            cmt("VIP_TODO(txn-pending): report requests still waiting for a response (VCHK-22).", 2),
            "  virtual function void check_pending();", "  endfunction", "",
            "  virtual function void report_phase(uvm_phase phase);", "    super.report_phase(phase);"]
    for ck in c.cls:
        i = ck["id"]
        out += [f"    `uvm_info(\"VLSIT_VIP_CHK_SUMMARY\", $sformatf(\"check={i} fired=%0d antecedent=%0d state=%s\",",
                f"              m_fire.exists(\"{i}\") ? m_fire[\"{i}\"] : 0, m_ante.exists(\"{i}\") ? m_ante[\"{i}\"] : 0,",
                f"              cfg.is_waived(\"{i}\") ? \"WAIVED\" : (m_ante.exists(\"{i}\") ? \"ACTIVE\" : \"NOT_EXERCISED\")), UVM_NONE)"]
    out += ["  endfunction", "", "endclass", ""]
    return "\n".join(out)


def drive_resets(c: Ctx, letter: str) -> list[str]:
    L = [f"    cfg.vif.{s['name']} = {reset_literal(s['reset'], s['width'])};" for s in sig_by_driver(c.cfg, letter)]
    return L or ["    // No signal is driven by this role."]


def gen_driver(c: Ctx, host: bool) -> str:
    letter = "M" if host else "S"
    name = f"{c.tag}_driver_{'host' if host else 'device'}"
    cb = "host_cb" if host else "device_cb"
    role_txt = ("Starts transfers from sequence items." if host else
                "Reactive: takes observed requests from req_fifo (filled by the monitor) and answers with the "
                "cfg response knobs (VDRV-04).")
    todo = (f"VIP_TODO({name}): pull an item with get_next_item, set item_in_flight, call pre_drive, drive it "
            f"through cfg.vif.{cb} only (VIFC-03), drive cfg.idle_value on payload while the qualifier is "
            f"inactive (VIFC-10), produce exactly the violation of item.{c.inj_field or 'inj'} when it is not "
            f"NONE (VDRV-05), honor the delay knobs and zero_delays, call post_drive, then item_done. "
            f"The stub completes the item without driving so sequences finish.")
    if not host:
        todo += " For each request use req_fifo.get(req_obs) and answer it in the same transfer."
    out = [c.hdr(f"{'Host' if host else 'Device'} driver of the {c.tag} VIP. {role_txt}"),
           f"class {name} extends vlsit_vip_driver_base #({c.tag}_item, {c.tag}_cfg);", "",
           f"  `uvm_component_utils({name})", "",
           "  function new(string name, uvm_component parent);", "    super.new(name, parent);", "  endfunction", "",
           cmt("Drives every signal of this role to its reset value (VDRV-03). Values: specification Section 4.3.", 2),
           "  virtual task reset_signals();"]
    out += drive_resets(c, letter)
    out += ["  endtask", "",
            cmt("Marks the item in flight as aborted by reset (VDRV-03).", 2),
            "  virtual function void abort_item();", "    if (req != null) begin",
            "      req.status = VIP_STATUS_ABORTED_BY_RESET;", "    end", "  endfunction", "",
            cmt(todo, 2), "  virtual task get_and_drive();",
            f"    `uvm_warning(\"{c.TAG}_VIP_DRV\", \"VIP_TODO {name} get_and_drive is not implemented\")",
            "    seq_item_port.get_next_item(req);", "    item_in_flight = 1'b1;", "    pre_drive(req);",
            f"    @(cfg.vif.{cb});", "    post_drive(req);", "    seq_item_port.item_done();", "    item_in_flight = 1'b0;",
            "  endtask", "", "endclass", ""]
    return "\n".join(out)


def bin_values(b: dict) -> list[str]:
    def num(x):
        x = x.strip()
        return None if x in ("-", "") else x
    bins = []
    vmin, vmax = num(b["valid_min"]), num(b["valid_max"])
    if vmin is not None and vmax is not None:
        bins.append(f"bins valid_range = {{[{vmin}:{vmax}]}};" if vmin != vmax else f"bins valid_value = {{{vmin}}};")
    if num(b["invalid_below"]) is not None:
        bins.append(f"bins inv_below = {{{num(b['invalid_below'])}}};")
    if num(b["invalid_above"]) is not None:
        bins.append(f"bins inv_above = {{{num(b['invalid_above'])}}};")
    return bins


def gen_cov(c: Ctx) -> str:
    cfg = c.cfg
    bounds = {b["id"]: b for b in cfg["bounds"]}
    groups = []
    out = [c.hdr(f"Functional coverage of the {c.tag} VIP (VCOV-01 to VCOV-07). It samples observed items "
                 f"only. Valid and invalid boundary values are separate bins; malformed and aborted transfers "
                 f"have their own covergroup. Covergroup forms follow VPRT-50."),
           f"class {c.tag}_coverage extends vlsit_vip_cov_base #({c.tag}_item, {c.tag}_cfg);", "",
           f"  `uvm_component_utils({c.tag}_coverage)", ""]
    for cv in cfg["coverage"]:
        if cv["check"] and cv["bound"] is None:
            continue
        gname = f"cg_{lc(cv['id'])}"
        groups.append((gname, cv))
        if cv["bound"]:
            b = bounds[cv["bound"]]
            out += [cmt(f"{cv['id']} for {cv['req_id']}: {b['quantity']} ({b['unit']}) from {b['id']}.", 2),
                    f"  covergroup {gname} with function sample(int unsigned value);",
                    "    option.per_instance = 1;", f"    option.name = \"{cv['id']}\";",
                    "    cp_value : coverpoint value {"]
            out += [f"      {x}" for x in bin_values(b)]
            out += ["    }", "  endgroup", ""]
        else:
            out += [cmt(f"{cv['id']} for {cv['req_id']}: the scenario was observed at least once.", 2),
                    f"  covergroup {gname} with function sample(bit seen);",
                    "    option.per_instance = 1;", f"    option.name = \"{cv['id']}\";",
                    "    cp_seen : coverpoint seen { bins hit = {1'b1}; }", "  endgroup", ""]
    out += [cmt("Status of every observed transfer, including aborted and malformed ones (VCOV-04).", 2),
            "  covergroup cg_status with function sample(vlsit_vip_status_e st, bit bad);",
            "    option.per_instance = 1;", f"    option.name = \"COV_{c.TAG}_STATUS\";",
            "    cp_status : coverpoint st;", "    cp_malformed : coverpoint bad { bins clean = {1'b0}; bins malformed = {1'b1}; }",
            "  endgroup", ""]
    if c.inj_field:
        out += [cmt("Every injection kind observed on the bus (VCOV-03 f). VIP_TODO(cov-inj): sample it from "
                    "the observed violation, not from the request.", 2),
                f"  covergroup cg_injection with function sample({c.tag}_inj_e kind);",
                "    option.per_instance = 1;", f"    option.name = \"COV_{c.TAG}_INJECTION\";",
                "    cp_kind : coverpoint kind;", "  endgroup", ""]
    out += ["  function new(string name, uvm_component parent);", "    super.new(name, parent);"]
    out += [f"    {g} = new();" for g, _ in groups] + ["    cg_status = new();"]
    if c.inj_field:
        out.append("    cg_injection = new();")
    out += ["  endfunction", "", f"  virtual function void write({c.tag}_item t);", "    cg_status.sample(t.status, t.malformed);"]
    for g, cv in groups:
        arg = "<value>" if cv["bound"] else "1'b1"
        out.append(cmt(f"VIP_TODO({cv['id']}): call {g}.sample({arg}) when t shows the scenario of {cv['req_id']}.", 4))
    out.append(cmt("VIP_TODO(cov-minimum): add reset x protocol state, outstanding depth 0/1/max, and "
                   "transitions between consecutive transfer types (VCOV-03 c to e).", 4))
    out += ["  endfunction", "", "endclass", ""]
    return "\n".join(out)


def gen_agent(c: Ctx) -> str:
    t, T, cp = c.tag, c.TAG, chk_pkg_name(c)
    txn = f"{t}_txn_checker" if c.cls else f"vlsit_vip_txn_checker_base #({t}_item, {t}_cfg)"
    return "\n".join([
        c.hdr(f"Agent of the {t} VIP (VAGT-01 to VAGT-04). It applies the waivers and group switches of the "
              f"cfg to the checker enable vector and prints the check summary at the end of the test."),
        f"class {t}_agent extends vlsit_vip_agent_base #({t}_cfg, {t}_item, {t}_driver_host, {t}_driver_device,",
        f"                                              {t}_sequencer, {t}_monitor, {t}_coverage,",
        f"                                              {txn});", "",
        f"  `uvm_component_utils({t}_agent)", "",
        "  function new(string name, uvm_component parent);", "    super.new(name, parent);", "  endfunction", "",
        "  virtual function bit has_txn_checker();", f"    return 1'b{1 if c.cls else 0};", "  endfunction", "",
        cmt("Clears enable bits for waived checks, disabled REC checks, and disabled X checks. Bits are only "
            "cleared, so several agents on one interface never re-enable each other's waivers.", 2),
        "  virtual function void apply_check_controls();", "    string ids[$];", "    int    idx;",
        "    if (!cfg.rec_en) begin", "      `uvm_warning(\"VLSIT_VIP_CHK_GROUP\", \"all REC checks are disabled (rec_en = 0)\")", "    end",
        "    if (!cfg.xchk_en) begin", "      `uvm_warning(\"VLSIT_VIP_CHK_GROUP\", \"all X checks are disabled (xchk_en = 0)\")", "    end",
        f"    for (int unsigned i = 0; i < {cp}::LPARA_NCHK; i++) begin",
        f"      if ({cp}::LPARA_REC_MASK[i] && !cfg.rec_en) begin", "        cfg.vif.chk_en[i] = 1'b0;", "      end",
        f"      if ({cp}::LPARA_XCHK_MASK[i] && !cfg.xchk_en) begin", "        cfg.vif.chk_en[i] = 1'b0;", "      end",
        "    end", "    cfg.get_waived(ids);", "    foreach (ids[i]) begin",
        f"      idx = {cp}::{t}_chk_index(ids[i]);", "      if (idx < 0) begin",
        f"        `uvm_error(\"{T}_VIP_CFG\", $sformatf(\"waiver of unknown check ID %s\", ids[i]))",
        "      end else begin", "        cfg.vif.chk_en[idx] = 1'b0;", "      end", "    end", "  endfunction", "",
        cmt("One line per pin-level check (VCHK-07): fired count, antecedent count, and state. A check whose "
            "antecedent never occurred is NOT_EXERCISED. Printed once per interface.", 2),
        "  virtual function void report_check_summary();", "    string id;", "    string state;",
        "    if (cfg.vif.summary_done) begin", "      return;", "    end", "    cfg.vif.summary_done = 1'b1;",
        f"    for (int unsigned i = 0; i < {cp}::LPARA_NCHK; i++) begin",
        f"      if (!{cp}::LPARA_SVA_MASK[i]) begin", "        continue;", "      end",
        f"      id = {cp}::{t}_chk_name(i);",
        "      state = !cfg.vif.chk_en[i] ? \"WAIVED\" : ((cfg.vif.chk_ante_cnt[i] == 0) ? \"NOT_EXERCISED\" : \"ACTIVE\");",
        "      `uvm_info(\"VLSIT_VIP_CHK_SUMMARY\", $sformatf(\"check=%s fired=%0d antecedent=%0d state=%s\",",
        "                id, cfg.vif.chk_fire_cnt[i], cfg.vif.chk_ante_cnt[i], state), UVM_NONE)",
        "    end", "  endfunction", "", "endclass", ""])


def seq_names(c: Ctx) -> list[tuple[str, str]]:
    names: dict[str, str] = {}
    for s in c.cfg["sequences"]:
        names.setdefault(s["name"], s["id"])
    for cp in c.cfg["caps"]:
        names.setdefault(cp["sequence"], cp["id"])
    skip = {f"{c.tag}_base_seq", f"{c.tag}_error_seq"}
    return [(n, i) for n, i in names.items() if n not in skip]


def gen_base_seq(c: Ctx) -> str:
    t = c.tag
    return "\n".join([
        c.hdr(f"Base sequence of the {t} VIP (VSEQ-01): sends a number of random legal items."),
        f"class {t}_base_seq extends uvm_sequence #({t}_item);", "",
        cmt("Number of items the sequence sends.", 2), "  rand int unsigned num_items = 1;", "",
        "  constraint c_num_items { num_items inside {[1:64]}; }", "",
        f"  `uvm_object_utils({t}_base_seq)", "",
        f"  function new(string name = \"{t}_base_seq\");", "    super.new(name);", "  endfunction", "",
        "  virtual task body();", "    repeat (num_items) begin", f"      {t}_item item = {t}_item::type_id::create(\"item\");",
        "      start_item(item);",
        f"      if (!item.randomize(){(' with { ' + c.inj_field + ' == ' + c.TAG + '_INJ_NONE; }') if c.inj_field else ''}) begin",
        f"        `uvm_error(\"{c.TAG}_VIP_SEQ\", \"randomization of the item failed\")", "      end",
        "      finish_item(item);", "    end", "  endtask", "", "endclass", ""])


def gen_error_seq(c: Ctx) -> str:
    t = c.tag
    return "\n".join([
        c.hdr(f"Error sequence of the {t} VIP (VSEQ-03): sends one item that carries the requested injection. "
              f"The driver produces exactly that violation; exp_chk_id names the check that must fire."),
        f"class {t}_error_seq extends uvm_sequence #({t}_item);", "",
        cmt("Injection to request; never NONE.", 2), f"  rand {t}_inj_e inj_kind;", "",
        f"  constraint c_inj_kind {{ inj_kind != {c.TAG}_INJ_NONE; }}", "",
        cmt("Check ID the injection must trigger, copied from the item after randomization.", 2),
        "  string exp_chk_id;", "", f"  `uvm_object_utils({t}_error_seq)", "",
        f"  function new(string name = \"{t}_error_seq\");", "    super.new(name);", "  endfunction", "",
        "  virtual task body();", f"    {t}_item item = {t}_item::type_id::create(\"item\");", "    start_item(item);",
        f"    if (!item.randomize() with {{ {c.inj_field} == inj_kind; }}) begin",
        f"      `uvm_error(\"{c.TAG}_VIP_SEQ\", \"randomization of the error item failed\")", "    end",
        "    exp_chk_id = item.exp_chk_id;", "    finish_item(item);", "  endtask", "", "endclass", ""])


def gen_seq(c: Ctx, name: str, sid: str) -> str:
    t = c.tag
    purpose = next((s["purpose"] for s in c.cfg["sequences"] if s["name"] == name),
                   next((cp["capability"] for cp in c.cfg["caps"] if cp["sequence"] == name), name))
    return "\n".join([
        c.hdr(f"Sequence {name}: {purpose}."),
        f"class {name} extends {t}_base_seq;", "",
        f"  `uvm_object_utils({name})", "",
        f"  function new(string name = \"{name}\");", "    super.new(name);", "  endfunction", "",
        "  virtual task body();",
        cmt(f"VIP_TODO({sid}): constrain the items so they exercise: {purpose}. Use rand fields, item fields, "
            f"and cfg knobs; no hard-coded protocol constants (VP-09, VSEQ-02).", 4),
        f"    `uvm_warning(\"{c.TAG}_VIP_SEQ\", \"VIP_TODO {name} is not implemented; sending default items\")",
        "    super.body();", "  endtask", "", "endclass", ""])


def gen_pkg(c: Ctx) -> str:
    t = c.tag
    params = vif_params(c)
    incs = [f'  `include "{t}_cfg.svh"', f'  `include "{t}_item.svh"', "",
            cmt("The sequencer needs no protocol code: a typedef of the base sequencer (VFIL-01).", 2),
            f"  typedef vlsit_vip_sequencer_base #({t}_item, {t}_cfg) {t}_sequencer;", "",
            f'  `include "{t}_monitor.svh"']
    if c.cls:
        incs.append(f'  `include "{t}_txn_checker.svh"')
    incs += [f'  `include "{t}_coverage.svh"', f'  `include "{t}_driver_host.svh"', f'  `include "{t}_driver_device.svh"',
             f'  `include "{t}_agent.svh"', f'  `include "{t}_seq_list.svh"']
    return "\n".join([
        c.hdr(f"Package of the {t} VIP: the only package a user imports (VAPI-01). Compile after uvm_pkg, "
              f"vlsit_vip_base_pkg, and the hdl/ files. VIP version {c.cfg['version']}."),
        "`timescale 1ns/1ps", "", '`include "uvm_macros.svh"', f'`include "{t}_defines.svh"', "",
        f"package {t}_vip_pkg;", "", "  import uvm_pkg::*;", "  import vlsit_vip_base_pkg::*;",
        f"  import {chk_pkg_name(c)}::*;", "",
        cmt("spec_rev and semantic version of this VIP (VAPI-04).", 2),
        f"  localparam string {c.TAG}_VIP_SPEC_REV_STR = `{c.TAG}_VIP_SPEC_REV;",
        f"  localparam string {c.TAG}_VIP_VERSION = \"{c.cfg['version']}\";", "",
        cmt("Virtual interface type bound to the width macros (VIFC-08).", 2),
        f"  typedef virtual {t}_if #({params}) {t}_vif_t;" if params else f"  typedef virtual {t}_if {t}_vif_t;", "",
        *incs, "", "endpackage", ""])


def gen_seq_list(c: Ctx, seqs: list[tuple[str, str]]) -> str:
    out = [c.hdr(f"Includes every sequence of the {c.tag} VIP (included inside the package)."),
           f'`include "{c.tag}_base_seq.svh"']
    if c.inj_field:
        out.append(f'`include "{c.tag}_error_seq.svh"')
    out += [f'`include "{n}.svh"' for n, _ in seqs]
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------
# selftest/
# --------------------------------------------------------------------------

def trace_doc(c: Ctx, t: dict) -> str:
    k = t["kind"]
    if k == "neg":
        inj = next((i for i in c.cfg["injections"] if i["requirement"] == t["req_id"]), None)
        return (f"Produce exactly one violation for {t['check']}"
                + (f" with {inj['id']}: {inj['violation']}." if inj else ".")
                + " Nothing else may violate the protocol.")
    if k == "pos":
        return f"Drive legal traffic that reaches the valid boundary of {t['check']}, so its antecedent is true and the property holds."
    if k == "cap":
        return f"Show the capability of {t['req_id']}: generate or present it so the VIP monitor reports it with matching fields."
    return {
        "st_passive": "Drive legal traffic from the counterpart while the VIP agent is passive; the VIP must observe every transfer and drive no pin (VAGT-03).",
        "st_two_instances": "Inject one violation on the first interface only; a second agent with a different cfg on the second interface must stay clean (VAGT-04).",
        "st_x_idle": "With the VIP host active and idle_value X, check from the counterpart that payload is X whenever its qualifier is inactive (VIFC-10).",
        "st_reset_mid_transfer": "Assert reset in the middle of a transfer; the VIP must abandon it, drive reset values, and recover after release (VDRV-03).",
        "st_double_fault": "Inject two independent violations in one run; both check IDs must be reported exactly once each (VQUA-07).",
    }.get(t["name"], "Topic test.")


def gen_counterpart(c: Ctx) -> str:
    t = c.tag
    out = [c.hdr(f"Independent counterpart of the {t} VIP self-test (VQUA-03). It shares no checker, monitor, "
                 f"or driver code with the VIP and drives legal and illegal traffic cycle by cycle."),
           f"class {t}_counterpart extends uvm_object;", "", f"  {t}_vif_t vif;", f"  {t}_vif_t vif_b;", "",
           f"  `uvm_object_utils({t}_counterpart)", "",
           f"  function new(string name = \"{t}_counterpart\");", "    super.new(name);", "  endfunction", "",
           "  // Waits for n clocks of the monitor clocking block.", "  task wait_cycles(int unsigned n);",
           "    repeat (n) begin", "      @(vif.mon_cb);", "    end", "  endtask", "",
           cmt("One stimulus task per self-test. Each stub fails until it is implemented. Write the stimulus "
               "from the specification, not from the VIP code (VQUA-03).", 2), ""]
    for tr in c.cfg["tests"]:
        out += [cmt(f"VIP_TODO({tr['name']}): {trace_doc(c, tr)}", 2), f"  task {tr['name']}_stim();",
                f"    `uvm_error(\"VLSIT_VIP_QUAL\", \"VIP_TODO {tr['name']} stimulus is not implemented\")", "  endtask", ""]
    out += ["endclass", ""]
    return "\n".join(out)


def gen_st_base(c: Ctx) -> str:
    t, T = c.tag, c.TAG
    return "\n".join([
        c.hdr(f"Base test of the {t} self-test: the VIP agent under test (passive by default) and the "
              f"independent counterpart on the same interface. +VLSIT_MUTATE=<check ID> waives that check for "
              f"checker mutation (VQUA-06)."),
        f"class {t}_st_test_base extends vlsit_vip_st_test_base;", "",
        f"  {t}_cfg         vip_cfg;", f"  {t}_agent       vip_agent;", f"  {t}_counterpart counterpart;", "",
        f"  `uvm_component_utils({t}_st_test_base)", "",
        "  function new(string name, uvm_component parent);", "    super.new(name, parent);", "  endfunction", "",
        cmt("Tests override this hook to select the VIP role under test (default: passive host-side monitor).", 2),
        f"  virtual function void configure_vip({t}_cfg c);", "    c.is_active = 1'b0;", "  endfunction", "",
        "  virtual function void build_phase(uvm_phase phase);", "    super.build_phase(phase);",
        f"    vip_cfg = {t}_cfg::type_id::create(\"vip_cfg\");",
        f"    counterpart = {t}_counterpart::type_id::create(\"counterpart\");",
        f"    if (!uvm_config_db #({t}_vif_t)::get(this, \"\", \"vif\", vip_cfg.vif)) begin",
        f"      `uvm_fatal(\"{T}_VIP_QUAL\", \"virtual interface vif not found in uvm_config_db\")", "    end",
        f"    void'(uvm_config_db #({t}_vif_t)::get(this, \"\", \"vif_b\", counterpart.vif_b));",
        "    counterpart.vif = vip_cfg.vif;", "    configure_vip(vip_cfg);", "    if (m_mutate != \"\") begin",
        "      vip_cfg.waive(m_mutate, \"checker mutation (VQUA-06)\");", "    end",
        f"    uvm_config_db #({t}_cfg)::set(this, \"vip_agent\", \"cfg\", vip_cfg);",
        f"    vip_agent = {t}_agent::type_id::create(\"vip_agent\", this);", "  endfunction", "", "endclass", ""])


def gen_st_test(c: Ctx, t: dict) -> str:
    name, kind, chk = t["name"], t["kind"], t["check"]
    tag = c.tag
    extra_decl, extra_build, cfg_hook = [], [], []
    expects = [chk] if kind == "neg" else list(t.get("expect", []))
    if name == "st_two_instances":
        extra_decl = [f"  {tag}_cfg   cfg_b;", f"  {tag}_agent agent_b;", ""]
        extra_build = ["  virtual function void build_phase(uvm_phase phase);", "    super.build_phase(phase);",
                       f"    cfg_b = {tag}_cfg::type_id::create(\"cfg_b\");", "    cfg_b.vif = counterpart.vif_b;",
                       "    cfg_b.is_active = 1'b0;", "    cfg_b.rec_en = 1'b0;",
                       f"    uvm_config_db #({tag}_cfg)::set(this, \"agent_b\", \"cfg\", cfg_b);",
                       f"    agent_b = {tag}_agent::type_id::create(\"agent_b\", this);", "  endfunction", ""]
    if name == "st_x_idle":
        cfg_hook = [f"  virtual function void configure_vip({tag}_cfg c);", "    c.is_active = 1'b1;", "    c.role = VIP_HOST;",
                    "    c.idle_value = VIP_IDLE_X;", "  endfunction", ""]
    body = []
    if expects:
        body += [f"    m_catcher.expect_error(\"{e}\", 1, 1);" for e in expects] + ["    m_catcher.start_window();"]
    body += [f"    counterpart.{name}_stim();", "    counterpart.wait_cycles(4);"]
    if expects:
        body += ["    m_catcher.end_window();"]
    return "\n".join([
        c.hdr(f"Self-test {name}: {trace_doc(c, t)}"),
        f"class {name} extends {tag}_st_test_base;", "", *extra_decl, f"  `uvm_component_utils({name})", "",
        "  function new(string name, uvm_component parent);", "    super.new(name, parent);", "  endfunction", "",
        *cfg_hook, *extra_build,
        "  virtual task run_phase(uvm_phase phase);", f"    phase.raise_objection(this, \"{name}\");", *body,
        f"    phase.drop_objection(this, \"{name}\");", "  endtask", "", "endclass", ""])


def gen_st_pkg(c: Ctx, tests: list[dict]) -> str:
    t = c.tag
    out = [c.hdr(f"Self-test package of the {t} VIP: counterpart, base test, and one class per self-test."),
           "`timescale 1ns/1ps", "", '`include "uvm_macros.svh"', "", f"package {t}_st_pkg;", "",
           "  import uvm_pkg::*;", "  import vlsit_vip_base_pkg::*;", f"  import {t}_vip_pkg::*;", "",
           f'  `include "{t}_counterpart.svh"', f'  `include "{t}_st_test_base.svh"']
    out += [f'  `include "{x["name"]}.svh"' for x in tests]
    out += ["", "endpackage", ""]
    return "\n".join(out)


def clock_reset(c: Ctx) -> list[str]:
    return [f"  logic {c.clk};", f"  logic {c.rst};", "",
            cmt("Clock and reset generation is the only place where a delay is allowed (VP-08).", 2),
            f"  initial {c.clk} = 1'b0;", f"  always #5 {c.clk} = ~{c.clk};", "",
            "  initial begin", f"    {c.rst} = {c.rst_on};", f"    repeat (5) @(posedge {c.clk});",
            f"    {c.rst} <= {c.rst_off};", "  end", ""]


def gen_st_top(c: Ctx) -> str:
    t = c.tag
    return "\n".join([
        c.hdr(f"Self-test top of the {t} VIP: clock, reset, two interfaces (the second for st_two_instances), "
              f"and the test selected with +UVM_TESTNAME."),
        "`timescale 1ns/1ps", "", f'`include "{t}_defines.svh"', "", f"module {t}_st_tb_top;", "",
        "  import uvm_pkg::*;", f"  import {t}_vip_pkg::*;", f"  import {t}_st_pkg::*;", "", *clock_reset(c),
        if_inst(c, "u_if"), if_inst(c, "u_if_b"), "",
        "  initial begin", f"    uvm_config_db #({t}_vif_t)::set(null, \"uvm_test_top\", \"vif\", u_if);",
        f"    uvm_config_db #({t}_vif_t)::set(null, \"uvm_test_top\", \"vif_b\", u_if_b);",
        "    run_test();", "  end", "", "endmodule", ""])


def gen_regression(c: Ctx, tests: list[dict]) -> str:
    L = ["# Self-test regression of the VIP (VQUA-08): test, kind, expected result.",
         "# expected: 'clean' = no error; '1x <CHECK_ID>' = exactly one report of that check.",
         "# Checker mutation (VQUA-06) re-runs every neg test with +VLSIT_MUTATE=<CHECK_ID>; it must then fail.", ""]
    for t in tests:
        exp = [t["check"]] if t["kind"] == "neg" else list(t.get("expect", []))
        L.append(f"{t['name']:44s} {t['kind']:6s} " + (" ".join(f"1x {e}" for e in exp) if exp else "clean"))
    return "\n".join(L) + "\n"


# --------------------------------------------------------------------------
# examples/
# --------------------------------------------------------------------------

def gen_example_pkg(c: Ctx, kind: str) -> str:
    t, T = c.tag, c.TAG
    if kind == "quickstart":
        title = f"Quickstart of the {t} VIP: a host and a device of this VIP on one interface (VAPI-02)."
        decl = [f"    {t}_cfg   host_cfg;", f"    {t}_cfg   device_cfg;", f"    {t}_agent host;", f"    {t}_agent device;"]
        build = [f"      host_cfg   = {t}_cfg::type_id::create(\"host_cfg\");",
                 f"      device_cfg = {t}_cfg::type_id::create(\"device_cfg\");",
                 f"      if (!uvm_config_db #({t}_vif_t)::get(this, \"\", \"vif\", host_cfg.vif)) begin",
                 f"        `uvm_fatal(\"{T}_VIP_CFG\", \"virtual interface vif not found in uvm_config_db\")", "      end",
                 "      device_cfg.vif  = host_cfg.vif;", "      host_cfg.role   = VIP_HOST;", "      device_cfg.role = VIP_DEVICE;",
                 f"      uvm_config_db #({t}_cfg)::set(this, \"host\", \"cfg\", host_cfg);",
                 f"      uvm_config_db #({t}_cfg)::set(this, \"device\", \"cfg\", device_cfg);",
                 f"      host   = {t}_agent::type_id::create(\"host\", this);",
                 f"      device = {t}_agent::type_id::create(\"device\", this);"]
    else:
        title = f"Passive example of the {t} VIP: an observe-only agent next to the traffic source (VAPI-02)."
        decl = [f"    {t}_cfg   host_cfg;", f"    {t}_cfg   device_cfg;", f"    {t}_cfg   mon_cfg;", f"    {t}_agent host;",
                f"    {t}_agent device;", f"    {t}_agent observer;"]
        build = [f"      host_cfg   = {t}_cfg::type_id::create(\"host_cfg\");",
                 f"      device_cfg = {t}_cfg::type_id::create(\"device_cfg\");",
                 f"      mon_cfg    = {t}_cfg::type_id::create(\"mon_cfg\");",
                 f"      if (!uvm_config_db #({t}_vif_t)::get(this, \"\", \"vif\", host_cfg.vif)) begin",
                 f"        `uvm_fatal(\"{T}_VIP_CFG\", \"virtual interface vif not found in uvm_config_db\")", "      end",
                 "      device_cfg.vif  = host_cfg.vif;", "      mon_cfg.vif     = host_cfg.vif;", "      device_cfg.role = VIP_DEVICE;",
                 "      mon_cfg.is_active = 1'b0;   // observe only: no sequencer, no driver",
                 f"      uvm_config_db #({t}_cfg)::set(this, \"host\", \"cfg\", host_cfg);",
                 f"      uvm_config_db #({t}_cfg)::set(this, \"device\", \"cfg\", device_cfg);",
                 f"      uvm_config_db #({t}_cfg)::set(this, \"observer\", \"cfg\", mon_cfg);",
                 f"      host     = {t}_agent::type_id::create(\"host\", this);",
                 f"      device   = {t}_agent::type_id::create(\"device\", this);",
                 f"      observer = {t}_agent::type_id::create(\"observer\", this);"]
    return "\n".join([
        c.hdr(title), "`timescale 1ns/1ps", "", '`include "uvm_macros.svh"', "", f"package {t}_{kind}_pkg;", "",
        "  import uvm_pkg::*;", "  import vlsit_vip_base_pkg::*;", f"  import {t}_vip_pkg::*;", "",
        f"  class {t}_{kind}_test extends uvm_test;", "", *decl, "", f"    `uvm_component_utils({t}_{kind}_test)", "",
        "    function new(string name, uvm_component parent);", "      super.new(name, parent);", "    endfunction", "",
        "    virtual function void build_phase(uvm_phase phase);", "      super.build_phase(phase);", *build,
        "    endfunction", "", "    virtual task run_phase(uvm_phase phase);",
        f"      {t}_base_seq seq = {t}_base_seq::type_id::create(\"seq\");", f"      phase.raise_objection(this, \"{kind}\");",
        "      seq.num_items = 16;", "      seq.start(host.sequencer);", f"      phase.drop_objection(this, \"{kind}\");",
        "    endtask", "", "  endclass", "", "endpackage", ""])


def gen_example_top(c: Ctx, kind: str) -> str:
    t = c.tag
    return "\n".join([
        c.hdr(f"Top of the {kind} example of the {t} VIP: clock, reset, interface, and the {kind} test."),
        "`timescale 1ns/1ps", "", f'`include "{t}_defines.svh"', "", f"module {t}_{kind}_top;", "", "  import uvm_pkg::*;",
        f"  import {t}_vip_pkg::*;", f"  import {t}_{kind}_pkg::*;", "", *clock_reset(c), if_inst(c, "u_if"), "",
        "  initial begin", f"    uvm_config_db #({t}_vif_t)::set(null, \"uvm_test_top\", \"vif\", u_if);",
        f"    run_test(\"{t}_{kind}_test\");", "  end", "", "endmodule", ""])


# --------------------------------------------------------------------------
# sim/ and documents
# --------------------------------------------------------------------------

def gen_filelists(c: Ctx) -> dict[str, str]:
    t = c.tag
    hdr = ["// Run the simulator from the VIP root directory; paths are relative to it.",
           "// Compile order: VPKG-01. Every simulator option lives outside the VIP source (VPKG-04).", ""]
    inc = ["+incdir+base", "+incdir+hdl", "+incdir+uvm", "+incdir+uvm/seq"]
    core = ["// Define VLSIT_VIP_UVM so the checker reports through UVM.", "+define+VLSIT_VIP_UVM", "",
            "base/vlsit_vip_base_pkg.sv", f"hdl/{t}_chk_pkg.sv", f"hdl/{t}_checker.sv", f"hdl/{t}_if.sv", f"uvm/{t}_vip_pkg.sv"]
    lint = hdr + ["+incdir+base", "+incdir+hdl", "", "// Interface and checker only: no UVM needed (VIFC-06).",
                  f"hdl/{t}_chk_pkg.sv", f"hdl/{t}_checker.sv", f"hdl/{t}_if.sv", ""]
    files = {f"sim/{t}_vip.f": "\n".join(hdr + inc + [""] + core + [""]),
             f"sim/{t}_vip_lint.f": "\n".join(lint)}
    for name, d, extra in (("quickstart", "examples/quickstart", [f"examples/quickstart/{t}_quickstart_pkg.sv", f"examples/quickstart/{t}_quickstart_top.sv"]),
                           ("passive", "examples/passive", [f"examples/passive/{t}_passive_pkg.sv", f"examples/passive/{t}_passive_top.sv"]),
                           ("selftest", "selftest", [f"selftest/{t}_st_pkg.sv", f"selftest/{t}_st_tb_top.sv"])):
        incs = inc + [f"+incdir+{d}"] + (["+incdir+selftest/tests"] if name == "selftest" else [])
        files[f"sim/{name}.f"] = "\n".join(hdr + incs + [""] + core + ["", f"// {name}"] + extra + [""])
    return files


def gen_run_py(c: Ctx) -> str:
    t = c.tag
    return f'''#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build and run one {t} VIP build with simulator command templates (VPKG-04).

The VIP source holds no simulator option; give the commands here. Placeholders:
  {{filelist}} {{top}} {{test}} {{seed}} {{defines}}
Builds: quickstart (top {t}_quickstart_top), passive ({t}_passive_top), selftest ({t}_st_tb_top).

Example (illustrative; adapt to the installed simulator):
  python sim/run.py --build selftest --test st_<check>_neg --seed 1 \\
    --compile "xrun -uvm -sv -f {{filelist}} {{defines}} -top {{top}} -elaborate" \\
    --run "xrun -R +UVM_TESTNAME={{test}} -svseed {{seed}}"
"""
import argparse
import subprocess
import sys
from pathlib import Path

TOPS = {{"quickstart": "{t}_quickstart_top", "passive": "{t}_passive_top", "selftest": "{t}_st_tb_top"}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", choices=sorted(TOPS), default="quickstart")
    ap.add_argument("--compile", required=True, help="compile command template")
    ap.add_argument("--run", required=True, help="run command template")
    ap.add_argument("--test", default="")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--define", action="append", default=[], help="MACRO=VALUE, for example {c.TAG}_VIP_ADDR_W=16")
    a = ap.parse_args()
    root = Path(__file__).resolve().parent.parent
    fields = {{"filelist": f"sim/{{a.build}}.f", "top": TOPS[a.build], "test": a.test, "seed": a.seed,
              "defines": " ".join(f"+define+{{d}}" for d in a.define)}}
    for tmpl in (a.compile, a.run):
        cmd = tmpl.format(**fields)
        if a.build == "selftest" and tmpl is a.run and "+VLSIT_SEED=" not in cmd:
            cmd += f" +VLSIT_SEED={{a.seed}}"
        print(f"run.py: {{cmd}}")
        rc = subprocess.run(cmd, shell=True, cwd=root).returncode
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def gen_readme(c: Ctx) -> str:
    cfg = c.cfg
    t, T = c.tag, c.TAG
    L = [f"# {cfg['vip_name']}", "",
         "## 1. Purpose and spec_rev", "",
         f"Verification IP for `{cfg['spec_rev']}`, profile `{cfg['profile']}`, VIP version `{cfg['version']}`. "
         f"It drives, observes, and checks the {t.upper()} interface. Sections marked **TODO** are completed in "
         f"the release stage (VDOC-01).", "",
         "## 2. Quickstart (three steps)", "", "```systemverilog", f"import {t}_vip_pkg::*;", "",
         f"{t}_cfg cfg = {t}_cfg::type_id::create(\"cfg\");          // 1. cfg, interface, role",
         "cfg.vif  = vif;", "cfg.role = VIP_HOST;                                   //    or VIP_DEVICE; is_active = 0 for passive",
         f"uvm_config_db #({t}_cfg)::set(this, \"agent\", \"cfg\", cfg);  // 2. set it and create the agent",
         f"agent = {t}_agent::type_id::create(\"agent\", this);",
         f"seq = {t}_base_seq::type_id::create(\"seq\");              // 3. optional: start a sequence",
         "seq.start(agent.sequencer);", "```", "",
         f"Runnable examples: `examples/quickstart/` (host connected to device, no DUT) and `examples/passive/`.", "",
         "## 3. Configuration", "",
         "| Knob | Type | Default | Legal values | Runtime-changeable |", "|---|---|---|---|---|",
         "| `is_active` | bit | 1 | 0, 1 | no |", "| `role` | vlsit_vip_role_e | VIP_HOST | VIP_HOST, VIP_DEVICE | no |",
         "| `en_monitor_ap` | bit | 1 | 0, 1 | no |", "| `en_cov` | bit | 1 | 0, 1 | no |", "| `en_txn_chk` | bit | 1 | 0, 1 | no |",
         "| `zero_delays` | bit | 0 | 0, 1 | next item |", "| `idle_value` | vlsit_vip_idle_e | VIP_IDLE_X | X, ZERO, RANDOM, HOLD | next item |",
         "| `drain_time_ns` | int unsigned | 100 | > 0 | no |", "| `trace_en` | bit | 0 | 0, 1 | no |",
         "| `rec_en`, `xchk_en`, `eot_chk_en` | bit | 1 | 0, 1 | no |", "| `expect_traffic` | bit | 1 | 0, 1 | no |"]
    for k in cfg["knobs"]:
        L.append(f"| `{k['name']}` | {k['type']} | {k['default']} | {k['description']} | **TODO** |")
    L += ["", "The test owns the cfg; components only read it (VCFG-06). `in_reset` and `outstanding` are maintained by the monitor.", "",
          "## 4. Interface and widths", "", f"Interface `{t}_if`; clock `{c.clk}`, reset `{c.rst}` "
          f"({'active-low' if cfg['clock']['reset_active_low'] else 'active-high'}). Clocking blocks `host_cb`, `device_cb`, `mon_cb`.", "",
          "| Macro | Parameter | Default | Legal values | Unit |", "|---|---|---|---|---|"]
    for p in cfg["parameters"]:
        L.append(f"| `{p['macro']}` | `{p['name']}` | {p['default']} | {p['legal']} | {p['unit']} |")
    L += ["", "Override with `+define+<MACRO>=<value>`. One compile supports one set of widths (VIFC-08).", "",
          "## 5. Ports and transaction types", "",
          f"- `agent.ap`: `uvm_analysis_port #({t}_item)`, one new item per observed transfer. A subscriber that keeps or "
          f"modifies an item clones it first (VMON-02).",
          f"- `uvm_config_db` key: `cfg` of type `{t}_cfg` at the agent path (VCFG-05).",
          f"- `item_done()` meaning: **TODO** (accepted or completed, VDRV-02).", "",
          "## 6. Check list", "",
          f"Disable one check: `cfg.waive(\"<CHECK_ID>\", \"<reason>\")`. Groups: `cfg.rec_en`, `cfg.xchk_en`, `cfg.eot_chk_en`. "
          f"Whole checker: `+define+{T}_VIP_CHK_OFF`. The end-of-test summary lists every check with `ACTIVE`, `WAIVED`, or `NOT_EXERCISED`.", "",
          "| Check ID | Requirement | Strength | Role | Owner |", "|---|---|---|---|---|"]
    for ck in cfg["checks"]:
        L.append(f"| `{ck['id']}` | {ck['req_id']} | {ck['strength']} | {ck['role']} | "
                 f"{'hdl/' + t + '_checker.sv' if ck['type'] == 'SVA' else 'uvm/' + t + '_txn_checker.svh'} |")
    L += ["", "## 7. Coverage summary", "", f"Covergroups in `uvm/{t}_coverage.svh`; every name carries its coverage ID. **TODO**: closure figures.", "",
          "## 8. Extension points", "",
          f"- Subclass `{t}_item`, `{t}_cfg`, or a sequence, and register a factory override.",
          f"- Hook methods: `pre_drive(item)`, `post_drive(item)` in the drivers; `post_observe(item)` in the monitor (VDRV-06).",
          "- Subscribe to `agent.ap`. No `uvm_callback` (VP-03).", "",
          "## 9. Error injection", "",
          (f"Set `{c.inj_field}` on an item or start `{t}_error_seq` with `inj_kind`; the item's `exp_chk_id` names the check "
           f"that must fire." if c.inj_field else "No injection is defined in this profile."), "",
          "## 10. Debug", "", "`cfg.trace_en = 1` records transactions and writes `<agent path>.trace.log`. Every message ID is a check ID "
          f"or `{T}_VIP_<TOPIC>`.", "",
          "## 11. Limitations", "", "**TODO**: unsupported features of the standard; unimplemented items (VSCP-05).", "",
          "## 12. Compile and run", "",
          f"File lists in `sim/`: `{t}_vip.f` (VIP only), `{t}_vip_lint.f` (hdl only), `quickstart.f`, `passive.f`, `selftest.f`. "
          "`sim/run.py` builds and runs one of them with your simulator command templates. Tool matrix: see the release notes (VPRT-03).", ""]
    return "\n".join(L)


def gen_changelog(c: Ctx) -> str:
    return "\n".join([f"# Changelog of {c.cfg['vip_name']}", "",
                      f"## {c.cfg['version']} - {c.day}", "", f"- spec_rev: `{c.cfg['spec_rev']}`, profile `{c.cfg['profile']}`",
                      f"- Generated from the VIP specification: {len(c.cfg['checks'])} check(s), {len(c.cfg['tests'])} self-test(s).",
                      "- Added, changed, and removed requirement IDs: **TODO** at release (VDOC-03).", ""])


def gen_decisions(c: Ctx) -> str:
    return "\n".join([f"# Decisions of {c.cfg['vip_name']}", "",
                      "Ambiguities resolved, deviations from SHOULD rules (VRUL-03), waivers (VDOC-04), and coverage exclusions (VCOV-06).", "",
                      "| ID | Kind | Subject | Decision and reason | Rule or requirement | Approver |", "|---|---|---|---|---|---|",
                      "| DEC-000 | none | - | No decision recorded yet | - | - |", ""])


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def build(cfg: dict, author: str, project: str, day: str) -> dict[str, str]:
    c = Ctx(cfg, author, project, day)
    t = c.tag
    seqs = seq_names(c)
    tests = cfg["tests"]
    files: dict[str, str] = {
        "README.md": gen_readme(c),
        "CHANGELOG.md": gen_changelog(c),
        "spec/decisions.md": gen_decisions(c),
        "spec/vip_config.json": json.dumps(cfg, indent=2) + "\n",
        "spec/vip_generation.json": json.dumps({"schema": "vlsit_vip_generation/2", "author": author, "project": project,
                                                "date": day, "version": cfg["version"], "profile": cfg["profile"],
                                                "rule": "VLSIT VIP Design Rules v2", "base": "2.0.0"}, indent=2) + "\n",
        f"hdl/{t}_defines.svh": gen_defines(c),
        f"hdl/{t}_chk_pkg.sv": gen_chk_pkg(c),
        f"hdl/{t}_checker.sv": gen_checker(c),
        f"hdl/{t}_if.sv": gen_if(c),
        f"uvm/{t}_vip_pkg.sv": gen_pkg(c),
        f"uvm/{t}_cfg.svh": gen_cfg(c),
        f"uvm/{t}_item.svh": gen_item(c),
        f"uvm/{t}_monitor.svh": gen_monitor(c),
        f"uvm/{t}_driver_host.svh": gen_driver(c, True),
        f"uvm/{t}_driver_device.svh": gen_driver(c, False),
        f"uvm/{t}_coverage.svh": gen_cov(c),
        f"uvm/{t}_agent.svh": gen_agent(c),
        f"uvm/seq/{t}_base_seq.svh": gen_base_seq(c),
        f"uvm/seq/{t}_seq_list.svh": gen_seq_list(c, seqs),
        f"selftest/{t}_counterpart.svh": gen_counterpart(c),
        f"selftest/{t}_st_test_base.svh": gen_st_base(c),
        f"selftest/{t}_st_pkg.sv": gen_st_pkg(c, tests),
        f"selftest/{t}_st_tb_top.sv": gen_st_top(c),
        "selftest/regression.list": gen_regression(c, tests),
        f"examples/quickstart/{t}_quickstart_pkg.sv": gen_example_pkg(c, "quickstart"),
        f"examples/quickstart/{t}_quickstart_top.sv": gen_example_top(c, "quickstart"),
        f"examples/passive/{t}_passive_pkg.sv": gen_example_pkg(c, "passive"),
        f"examples/passive/{t}_passive_top.sv": gen_example_top(c, "passive"),
        "sim/run.py": gen_run_py(c),
    }
    if c.cls:
        files[f"uvm/{t}_txn_checker.svh"] = gen_txn_checker(c)
    if c.inj_field:
        files[f"uvm/seq/{t}_error_seq.svh"] = gen_error_seq(c)
    for n, sid in seqs:
        files[f"uvm/seq/{n}.svh"] = gen_seq(c, n, sid)
    for tst in tests:
        files[f"selftest/tests/{tst['name']}.svh"] = gen_st_test(c, tst)
    files.update(gen_filelists(c))
    for p in sorted(BASE_DIR.iterdir()):
        text = p.read_text(encoding="utf-8").replace("<USER_NAME>", author)
        text = re.sub(r"Date         : \d{4}-\d{2}-\d{2}", f"Date         : {day}", text)
        files[f"base/{p.name}"] = text
    return files


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out-dir", required=True, help="VIP root directory to create (must not exist)")
    ap.add_argument("--author", required=True, help="human author for the file headers")
    ap.add_argument("--project", required=True)
    ap.add_argument("--requirements", help="requirements.csv to copy into spec/")
    ap.add_argument("--spec", help="locked VIP specification to copy into spec/")
    ap.add_argument("--date", default=date.today().isoformat())
    args = ap.parse_args()
    out = Path(args.out_dir)
    if out.exists():
        raise SystemExit(f"error: output directory exists and will not be overwritten: {out}")
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    if cfg.get("schema") != "vlsit_vip_config/1":
        raise SystemExit("error: unsupported config schema")
    files = build(cfg, args.author, args.project, args.date)
    for rel, text in files.items():
        p = out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text.replace("\t", "  "), encoding="utf-8", newline="\n")
    if args.requirements:
        (out / "spec" / "requirements.csv").write_bytes(Path(args.requirements).read_bytes())
    if args.spec:
        (out / "spec" / f"{cfg['tag']}_vip_spec.md").write_bytes(Path(args.spec).read_bytes())
    print(f"generated {len(files)} file(s) in {out}")
    print(f"  checks: {len(cfg['checks'])}, tests: {len(cfg['tests'])}, coverage items: {len(cfg['coverage'])}")
    print("  stubs carry VIP_TODO markers; run `vip worklist` or trace_lint.py --stage impl to list them")
    return 0


if __name__ == "__main__":
    sys.exit(main())
