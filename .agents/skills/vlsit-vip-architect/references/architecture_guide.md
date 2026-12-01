# Architecture guide

The architect fixes the shape of the VIP before any code exists, so every VIP has the same structure and the same user-facing API (VEXT-05, VAPI-01). The default architecture is the one below; a deviation needs a decision row in the specification.

## 1. Default architecture

The layout is rule VFIL-01; `docs/VLSIT_VIP_Structure_v2.md` explains it with figures.

```text
hdl/ (UVM-free)
  <tag>_defines.svh     width macros with defaults, spec_rev
  <tag>_chk_pkg.sv      check indices, REC / X / SVA masks, index and name lookup
  <tag>_checker.sv      assert / assume / cover per check, enable vector, fire and antecedent counters
  <tag>_if.sv           signals, clocking blocks host_cb / device_cb / mon_cb, modports, embedded checker
uvm/
  <tag>_vip_pkg.sv      typedef virtual <tag>_if (macros bind widths), sequencer typedef, classes below
  <tag>_cfg.svh         extends vlsit_vip_agent_cfg: vif, protocol knobs, validate()
  <tag>_item.svh        transaction item, injection enum, exp_chk_id, status
  <tag>_monitor.svh     extends vlsit_vip_monitor_base: decodes pins, publishes new items; never checks
  <tag>_txn_checker.svh extends vlsit_vip_txn_checker_base: CLASS checks (only when the spec has them)
  <tag>_driver_host.svh / <tag>_driver_device.svh   extend vlsit_vip_driver_base; device gets requests from req_fifo
  <tag>_coverage.svh    extends vlsit_vip_cov_base: covergroups
  <tag>_agent.svh       extends vlsit_vip_agent_base: waivers and group switches, check summary
  seq/                  base sequence, error sequence, one sequence per capability
selftest/               counterpart, base test, pos / neg / cap / topic tests, regression.list
examples/               quickstart (host to device) and passive
sim/                    file lists per build and run.py
base/                   vlsit_vip_base_pkg 2.0.0 (shared base classes, catcher, self-test base)
```

Roles map as follows: `ROLE` letter `M` becomes `role = VIP_HOST`, `S` becomes `VIP_DEVICE`, `B` becomes a passive agent (`is_active = 0`). Role and `is_active` are independent (VCFG-02).

Check ownership (VARC-02): `SIG` and `SEQ` requirements are SVA checks in `hdl/<tag>_checker.sv`; `TXN` requirements are CLASS checks in `uvm/<tag>_txn_checker.svh`; `CFG` requirements are rejected by `<tag>_cfg::validate()`. The monitor, the drivers, and the coverage never report a protocol violation (VP-17).

## 2. Decisions to make and record

| Decision | Default | Ask the user when |
|---|---|---|
| Profile to build first | The first profile in the specification | Several profiles exist. Each profile is a separate build (artifact contract, Section 1) |
| Build, reuse, or extend | As recorded in Section 1.2 | An existing VIP covers more than half of the requirements |
| UVM version | IEEE 1800.2-2020 | The project simulator supports only UVM 1.2. The base library uses only the common subset (VLIF-02) and the portable SystemVerilog subset (VPRT) |
| Width binding | Parameter macros with defaults (VIFC-08) | A testbench needs two widths at once; this needs a second compile unit, and is rare |
| Checker container | `interface` embedded in `<tag>_if` | The project wants the checker bound to a DUT; the same checker interface can be bound |
| Formal use of checkers | Not used | The project plans formal; then `PARA_DUT_ROLE` and the `VLSIT_VIP_FORMAL` macro apply |
| Base library | `vlsit_vip_base_pkg` from the generator skill | The project already has a base library; map the same API or extend |
| Variants | From the specification | Variants imply different profiles; each profile needs its own build and evidence |

## 3. Derive and review the configuration

```text
vip set profile=<PROF-nn> version=0.1.0
vip config        # derives the file; run again after an edit to check it
```

The configuration filters signals, checks, capabilities, injections, and tests to the selected profile. Review it:

1. The signal list, widths, drivers, and reset values equal Section 4.3 for that profile.
2. Every parameter has a macro name `<TAG>_VIP_<NAME>` and a default.
3. Check indices run 0 to N-1 in order, and `is_rec` is true exactly for `REC` checks.
4. Every MUST check has an injection; every capability has a sequence.
5. Item fields cover every field a driver sets and a monitor reads.

Edit `vip_config.json` only for architecture choices the specification does not state (for example item field order). Re-run `--check` after an edit. A change that alters a requirement, a check, or a trace belongs in the specification, not here.

## 4. Write `vip_arch.md`

Use `references/vip_arch_template.md`. It must let a reviewer judge the design without opening the code: structure, interface and clocking, check inventory, API contract fulfillment (UC-01 to UC-13), usability, qualification structure, and risks.

## 5. Gate 2

Present `vplan.md`, `vip_config.json`, and `vip_arch.md` together. The prompt names the exact versions, files, profile, and the checks, tests, and variants in scope. Approval covers those items only.
