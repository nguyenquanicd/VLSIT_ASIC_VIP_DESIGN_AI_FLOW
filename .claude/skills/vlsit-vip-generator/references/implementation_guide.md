# Implementation guide

`vip gen` creates the whole VIP tree. Everything that follows from the specification is complete. Every SVA check that has a check expression in Section 8.1 of the specification is a complete assertion. What is left are stubs marked `VIP_TODO(<id>)` that need protocol understanding. This guide explains how to complete each kind under `VLSIT_VIP_Design_Rule.md`; `vip rules <PREFIX>` prints the exact rule text.

`vip` is `python3 scripts/vip.py`. `vip worklist` is the entry point: it lists the stubs that remain with their requirement context, so you open only the regions it names.

Verification status of the material here: the checker macros, the nine APB checks, the generated interface, checker, base library, agent, item, coverage, quickstart, and the self-test classes were linted with Verilator 5.053 (UVM-free part, simulation and `VLSIT_VIP_FORMAL` modes) and type-checked with slang 12.0.0 against the Accellera UVM 2020.3.1 reference implementation (`vip check-vip`). That proves the code parses, types, and uses the UVM API correctly. It does not prove run-time behavior: no simulation was run. The monitor and driver patterns below are patterns; a simulator run of the quickstart and the qualification traces is what proves them.

## 1. Stub inventory and order

| Order | Stub | Marker | File | How to finish |
|---|---|---|---|---|
| 1 | SVA check without an expression | `VIP_TODO(<check ID>)`, `VLSIT_VIP_CHK_TODO` | `hdl/<tag>_checker.sv` | `vip impl-check` (Section 2) |
| 2 | Monitor `collect_trans` | `VIP_TODO(MON-nnn)` | `uvm/<tag>_monitor.svh` | Section 3 |
| 3 | CLASS check and pending check | `VIP_TODO(<check ID>)`, `VIP_TODO(txn-pending)` | `uvm/<tag>_txn_checker.svh` | Section 3 |
| 4 | Host and device drivers | `VIP_TODO(<tag>_driver_host)`, `..._device` | `uvm/` | Section 4 |
| 5 | Cfg knob ranges | `VIP_TODO(cfg-validate)` | `uvm/<tag>_cfg.svh` | Section 4 |
| 6 | Sequences | `VIP_TODO(CAP-nnn)` or `VIP_TODO(SEQ-nnn)` | `uvm/seq/` | Section 5 |
| 7 | Covergroup sampling and the minimum model | `VIP_TODO(<COV ID>)`, `VIP_TODO(cov-inj)`, `VIP_TODO(cov-minimum)` | `uvm/<tag>_coverage.svh` | Section 6 |
| 8 | Counterpart stimulus tasks | `VIP_TODO(<test name>)` | `selftest/<tag>_counterpart.svh` | Qualifier stage |

Write every line inside the portable subset of rule Section 21 (VPRT); `vip check-vip` runs `sv_portability_lint.py` first.

After each group: `vip check-vip` then `vip lint impl`.

## 2. SVA checks

The preferred path is to put the property in the specification (Section 8.1) so it is reviewed at Gate 1, then regenerate. For a stub that remains, complete it from the command line:

```text
vip impl-check --id APB_ERRM_PADDR_STABLE --op NEXT --ante "psel && !(penable && pready)" --cons "!psel OR \$stable(paddr)" --msg "paddr changed before the transfer completed"
```

The tool checks the identifiers against the signals, replaces the stub with the complete macro call, keeps the requirement and coverage-ID comments, removes the markers, and prints the row to add to Section 8.1 of the specification so the specification and the code stay in step (VCHK-11).

Rules for a property (look up `vip rules VCHK`):

1. State the requirement and nothing else (orthogonality): a single violation fires a single check. Guard with `!psel OR ...` when the select-hold rule is a separate row.
2. Guard first-cycle history: `$past`, `$rose`, `$fell` need a previous cycle; the reset disable covers the cycles in reset.
3. Single-cycle boolean expressions only: `|->` (operator SAME) or `|=>` (operator NEXT); write `OR` for `||` in the specification.
4. The antecedent is the condition under which the property does real work; the paired cover shows the stimulus reached it (VCHK-12).

The generated `VLSIT_VIP_CHK_ERR` or `VLSIT_VIP_CHK_REC` call adds the clock, the reset and per-check enable disable, the UVM report, and the paired `cover`. In `VLSIT_VIP_FORMAL` mode the checks of the role that is not the DUT become assumptions.

Lint passing means the property parses and is consistent. Whether it is right is shown by the positive and negative traces of the qualification stage.

## 3. Monitor and transaction-level checks

`track_reset` is generated. Complete `collect_trans`: observe through `cfg.vif.mon_cb`, build one new item per transfer, set its `status`, `start_time`, `end_time`, and `malformed`, and publish it. For a reactive device, also call `publish_request(item)` when the request is seen (VDRV-04). Pattern for a two-phase request and response protocol:

```systemverilog
virtual task collect_trans();
  <tag>_item item;
  bit        in_transfer;
  forever begin
    @(cfg.vif.mon_cb);
    if (cfg.in_reset) begin
      if (in_transfer) begin
        transfer_ended();          // reset abandoned the transfer: release the objection
        in_transfer = 1'b0;
      end
      continue;
    end
    if (!in_transfer && <start condition on cfg.vif.mon_cb.*>) begin
      item = <tag>_item::type_id::create("item");
      item.<field> = cfg.vif.mon_cb.<signal>;      // capture request fields
      transfer_started();
      in_transfer = 1'b1;
    end else if (in_transfer && <completion condition>) begin
      item.<field> = cfg.vif.mon_cb.<signal>;      // capture response fields
      publish(item);                               // checks run in the txn checker, not here
      transfer_ended();
      in_transfer = 1'b0;
    end
  end
endtask
```

CLASS checks live in `<tag>_txn_checker.svh` (VCHK-20 to VCHK-23). Each `check_<id>(item)` calls `note_ante(id)` when the item is in its scope and `report_violation(id, is_rec, text)` on a violation; the message ID is the check ID, so the expected-error catcher can match it. Bound every queue and report what is still pending in `check_pending()`. A monitor never checks and never drives a signal (VARC-03, VMON-01).

## 4. Drivers

Drive only through the clocking block (`host_cb` or `device_cb`, VIFC-03). `reset_signals` is generated. Complete `get_and_drive`:

```systemverilog
virtual task get_and_drive();
  seq_item_port.get_next_item(req);
  item_in_flight = 1'b1;
  pre_drive(req);                                // hook for factory subclasses (VDRV-06)
  repeat (<idle cycles from req or the cfg knobs, zero when cfg.zero_delays>) @(cfg.vif.host_cb);
  cfg.vif.host_cb.<signal> <= req.<field>;       // present the request
  @(cfg.vif.host_cb);
  // ... remaining phases, one clocking-block event per cycle ...
  // payload outside the valid window: drive cfg.idle_value (X by default, VIFC-10)
  post_drive(req);
  seq_item_port.item_done();
  item_in_flight = 1'b0;
endtask
```

1. Set `item_in_flight` right after `get_next_item` and clear it right after `item_done`, so reset can return the handshake (VDRV-03); `abort_item` marks the item `VIP_STATUS_ABORTED_BY_RESET`.
2. Randomize delays inside the knob range; `cfg.zero_delays` forces zero.
3. Error injection reads the item field named in the specification and produces exactly the violation of the injection row, then returns to legal operation (VDRV-05). The item's `exp_chk_id` names the check that must fire. The driver does not decide legality (VARC-03).
4. The device driver is reactive: it takes observed requests from `req_fifo` (filled by the monitor, never blocking it), decides the response from the cfg knobs, and may take an override item with `seq_item_port.try_next_item` (VDRV-04).
5. No `#` delays, no `##` in class code, no `$display`, no `force` (`vip rules VP`, `vip rules VPRT`).
6. Complete `validate()` in `<tag>_cfg.svh` with the legal ranges of the protocol knobs (VCFG-04).

## 5. Sequences and 6. Covergroups

Each capability sequence constrains the items to exercise its capability using item fields and cfg knobs; no hard-coded protocol constants (VP-09). Wire each generated covergroup in `write()`: `cg_<cov id lowercase>.sample(<value>)` for bounds, `.sample(<condition>)` for scenarios. Invalid bins are hit only by negative traces. `cg_status` (status and malformed) is sampled already; add the minimum model of VCOV-03: reset in each protocol state, outstanding depth 0 / 1 / max, transitions between consecutive transfer types, and every observed injection. Remove the `VIP_TODO` comments when done.

## 7. Check the result

```text
vip check-vip      # portability lint (VPRT), Verilator lint of hdl/ (simulation and formal), slang UVM type-check of quickstart, passive, selftest
vip lint impl      # traceability, stubs, hygiene
```

`vip check-vip` writes full tool output to a log and prints a few lines. VIP-1 holds when it passes, every MUST signal and sequence check is implemented, and `vip lint impl` has no error. A simulator compile and the quickstart run remain `NOT_RUN` until a UVM simulator runs them.

## 8. Base library API

| Class | Use |
|---|---|
| `vlsit_vip_agent_cfg` | `is_active`, `role`, `en_monitor_ap`, `en_cov`, `en_txn_chk`, `zero_delays`, `idle_value`, `drain_time_ns`, `trace_en`, `rec_en`, `xchk_en`, `eot_chk_en`, `expect_traffic`, `in_reset` and `outstanding` (monitor-maintained), `waive(id, reason)`, `validate()` |
| `vlsit_vip_agent_base` | Validates the cfg; builds the monitor always, coverage and txn checker when enabled, the sequencer and the role's driver when active; `apply_check_controls` and `report_check_summary` hooks |
| `vlsit_vip_driver_base` | `reset_signals`, `get_and_drive`, `abort_item`, `item_in_flight`, `req_fifo`, hooks `pre_drive` / `post_drive`; reset handling in `run_phase` |
| `vlsit_vip_monitor_base` | `track_reset`, `collect_trans`, `publish`, `publish_request`, `transfer_started`, `transfer_ended`, hook `post_observe`; no-traffic and pending checks in `check_phase`; per-instance trace log |
| `vlsit_vip_sequencer_base`, `vlsit_vip_cov_base`, `vlsit_vip_txn_checker_base` | cfg handle; `write` for coverage and transaction checks; `check_pending` |
| `vlsit_vip_expect_catcher` | `get`, `clear`, `expect_error(id, min, max)`, `start_window`, `end_window`, `final_report` |
| `vlsit_vip_st_test_base` | Resets the catcher, reads `+VLSIT_SEED` and `+VLSIT_MUTATE`, rejects vacuous tests, prints the `VLSIT_VIP_QUAL_RESULT` line |

Do not edit `base/` of a generated VIP. Improve the base library in the skill's `assets/base`, so every VIP benefits, and regenerate.
