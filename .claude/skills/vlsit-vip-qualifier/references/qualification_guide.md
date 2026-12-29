# Qualification guide

Qualification treats the VIP as a design under test (VQUA-01). The goal is evidence that every protocol check fires for a violation and stays silent for legal traffic, and that the VIP can generate and observe every capability. Rule IDs refer to `VLSIT_VIP_Design_Rule.md`. The method follows Cerisier et al. (DVCon), Venkataramanan and Kumari (DVCon), and the process in `docs/VLSIT_VIP_Build_Process.md`.

## Required verification methods

Use [the evidence contract](artifact_contract.md) for the exact collection commands. The counterpart below qualifies individual checks in self-test. Additionally run clause-derived vectors with independent expected values and verify the frozen VIP with approved RTL after the original DUT regression passes. Require separate logs and a human review of origin, license, hierarchy, options and independence. If RTL disagrees with the expected protocol, review the cited clause and classify the defect before changing anything. Do not derive VIP behavior from DUT observations.

## 1. Evidence rules

1. An entry is `PASS` only from logs: a `VLSIT_VIP_QUAL_RESULT ... status=PASS` line for the test, a UVM summary with zero `UVM_ERROR` and `UVM_FATAL`, and exit code 0, for every required seed on every variant (VQUA-08, VQUA-10).
2. A missing log is `NOT_RUN`. A log without a result line is `FAIL`. Lint, compile, portability, and coverage evidence are separate items with their own logs.
3. Never edit an expected result, a log, or an evidence entry to make a test pass. Fix the VIP, the trace, or the specification, record why, and re-run.
4. User acceptance does not change an evidence status.

## 2. The independent counterpart (VQUA-03)

The counterpart is a small behavioral model of the protocol that can emit valid and invalid traffic with cycle-level control. It lives in `selftest/<tag>_counterpart.svh` and is written from the specification, not from the VIP code. It shares no checker, monitor, or driver code with the VIP.

- The counterpart plays the role that produces the violation (host for `M` checks, device for `S` checks) and the VIP observes with its monitor and embedded checker.
- To qualify the VIP's own driver and responder, run the VIP in active mode against the counterpart of the opposite role (`configure_vip` hook of the self-test base test).
- Connecting the VIP host to the VIP device is only a smoke test (`examples/quickstart`), never qualification evidence (VQUA-03).
- Each injection of the specification becomes one counterpart task that produces exactly one violation.

## 3. Trace patterns

| Trace | Content | Result |
|---|---|---|
| Positive (`_pos`) | Legal traffic that reaches the valid boundary of the check: the antecedent is true and the property holds. Declare no expected error. | No `uvm_error`; the paired cover of the check is hit |
| Negative (`_neg`) | One violation, one unit beyond the boundary, produced by the injection of the requirement. Declare the expected error before the stimulus. | Exactly one error carrying the check ID, demoted inside the window |
| Capability (`_cap`) | The VIP generates or observes the capability and the monitor reports it. | No error; the capability coverage item is hit |
| Topic (`st_<topic>`, VQUA-07) | `st_passive`: counterpart traffic, VIP passive, no pin driven by the VIP. `st_two_instances`: one violation on the first interface, a second agent on `u_if_b` stays clean. `st_x_idle`: VIP host active, payload is X while the qualifier is low. `st_reset_mid_transfer`: reset mid-transfer, recovery. `st_double_fault`: two independent violations, both IDs reported once. | As declared in the test; `selftest/regression.list` lists the expectation |
| Mutation (`<neg>__mut`, VQUA-06) | Generated, no code to write: the negative test rerun with `+VLSIT_MUTATE=<check ID>`, which waives that check. | The negative test must now FAIL with the expected error missing; if it still passes, the check is `UNPROVEN` |

Negative trace pattern:

```systemverilog
virtual task run_phase(uvm_phase phase);
  phase.raise_objection(this, "<test name>");
  m_catcher.expect_error("<CHECK_ID>", 1, 1);   // ID, minimum, maximum
  m_catcher.start_window();
  counterpart.<injection task>();                // exactly one violation
  counterpart.wait_cycles(<enough cycles to observe the check>);
  m_catcher.end_window();                        // reports a missing expected error
  phase.drop_objection(this, "<test name>");
endtask
```

Declare an expected error for a `REC` check the same way; the warning is counted and not demoted. Remove the stub error and the `VIP_TODO` marker from a trace only when it is implemented. The base test fails a negative trace that declares nothing and a positive trace that declares something (vacuous trace guard).

For every numeric boundary of the specification produce traces at the valid minimum, the valid maximum, one below, and one above. Each invalid value is a negative trace of the check that owns the boundary.

## 4. Checker mutation (VQUA-06)

`vip qual-init` adds one mutation entry per MUST or SHOULD negative test. `vip qual-run` reruns that negative test with `+VLSIT_MUTATE=<check ID>`; the self-test base test waives the check through the cfg, so the expected error must go missing. `vip qual-collect` sets the entry `PASS` (mutation killed) only when the result line reports `FAIL` with `missing>=1` and `unexpected=0`. A negative test that still passes proves nothing about its check: the entry is `FAIL` (`UNPROVEN`) and blocks Gate 3 (`vip lint qual`, QU-07). Typical causes: the stimulus never reaches the antecedent, another check fires with the same ID, or the catcher window is wrong.

## 5. Orthogonality check

For each negative trace read the log: only the declared check ID may fire. Another check firing means either the property is not orthogonal (fix the property and the specification note) or the injection violates two rules (fix the injection). Do not add the second ID to the expected list unless the specification says both rules are violated.

## 6. Coverage

1. Compile with coverage enabled and merge the runs of all variants and seeds.
2. Every valid bin of the boundary covergroups and every capability covergroup must be hit; every antecedent cover must be hit by a positive trace. The check summary of each run (`VLSIT_VIP_CHK_SUMMARY` lines) must show no `NOT_EXERCISED` check across the regression (VCHK-07).
3. The minimum model of VCOV-03 is closed: reset in each protocol state, outstanding depth 0 / 1 / max, transitions, every observed injection; coverage is filtered by the configuration (VCOV-07).
4. Invalid bins are hit only by negative traces; their hit shows the boundary was crossed.
5. Each exclusion carries a category (`UNSUPPORTED`, `UNREACHABLE`, `LOW_RISK`, or `EXTERNAL`, VCOV-06) and a reason in `spec/decisions.md`, and the reviewer signs it.
6. Record the database path and a summary with `vip qual-item coverage`. Coverage from a simulator that does not collect covergroups is `NOT_RUN` (VPRT-03).

## 7. Run the regression

```text
vip qual-init
vip set build_cmd="<build command>" run_cmd="<run command>" seeds=<N>
vip check-vip --record     # portability, lint, and UVM type-check evidence
vip qual-run               # one log per run; +VLSIT_SEED=<seed> (and +VLSIT_MUTATE for mutation entries) is appended
vip qual-collect
vip lint qual
```

The build and run commands are the project's own; the runner appends `+VLSIT_SEED=<seed>` to the run command, and the test base prints it in the result line. Illustrative templates (not verified in this repository; confirm the flags against the installed simulator):

| Simulator | Build | Run |
|---|---|---|
| Synopsys VCS | `vcs -sverilog -full64 -ntb_opts uvm -timescale=1ns/1ps -f {vipdir}/sim/selftest.f {defines} -top <tag>_st_tb_top -o {builddir}/simv` | `{builddir}/simv +UVM_TESTNAME={test} +ntb_random_seed={seed}` |
| Cadence Xcelium | `xrun -elaborate -uvm -f {vipdir}/sim/selftest.f {defines} -top <tag>_st_tb_top -xmlibdirname {builddir}/xm` | `xrun -R -xmlibdirname {builddir}/xm +UVM_TESTNAME={test} -svseed {seed}` |
| Siemens Questa | `vlog -sv -f {vipdir}/sim/selftest.f {defines} -work {builddir}/work` | `vsim -c -work {builddir}/work <top> +UVM_TESTNAME={test} -sv_seed {seed} -do "run -all; quit"` |

The self-test top is `<tag>_st_tb_top`; it instantiates `u_if` and `u_if_b` (for `st_two_instances`). Add the simulator's coverage options to the commands. The checker is built with `+define+VLSIT_VIP_UVM` (already in the file list). Run the file lists from the VIP root. Record each simulator and version in the release tool matrix (VPRT-03); a second simulator is expected before release (VPRT-04).

## 8. Triage a failure

Classify before fixing, and record the classification in `qualification_report.md`:

| Class | Signs | Action |
|---|---|---|
| VIP defect | A positive trace shows a check error, a negative trace shows none, the driver breaks the protocol | Fix the VIP; re-run the affected traces and every trace that shares the code |
| Trace defect | The stimulus does not reach the boundary, the wrong injection, a vacuous pass | Fix the trace |
| Counterpart defect | The counterpart violates the protocol where it should not | Fix the counterpart independently of the VIP |
| Specification defect | The requirement is wrong, ambiguous, or incomplete | Stop; edit the specification; Gate 1 reopens |
| Environment defect | Tool, license, or script error | Fix the environment; the evidence stays `NOT_RUN` until the run is valid |

## 9. Gate 3

Present `qualification_report.md` with: counts of PASS, FAIL, NOT_RUN by variant and by kind (pos, neg, cap, topic, mut); every FAIL with its class; mutation results (no `UNPROVEN` check); `NOT_EXERCISED` checks (none); coverage summary and exclusions; portability, lint, and compile status; waivers; and the exact tool versions. Ask:

- Do you approve the qualification evidence version N, including variants `<list>`, seeds `<N>`, and the waivers listed? Reply APPROVE, REVISE, or STOP.
