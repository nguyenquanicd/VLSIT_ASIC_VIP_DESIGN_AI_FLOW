# Release checklist

Gate VIP-3 criteria and the usability trial. Rule IDs refer to `VLSIT_VIP_Design_Rule.md`. A check is `PASS` only with evidence; otherwise `NOT_RUN` or `FAIL`.

## 1. Entry conditions

1. Gates 1, 2, and 3 are `APPROVED` and their artifacts are unchanged since approval (`vip_state.py require --stage S7`).
2. `trace_lint.py --stage release` is the final check; run it again at the end of this stage.

## 2. Package content (VDOC-05)

| Item | Check |
|---|---|
| VIP sources | No `VIP_TODO` marker, no tab, no stub; `make_manifest.py` lists no file with `VIP_TODO` |
| `README.md` and `CHANGELOG.md` at the VIP root | Complete (Section 3) |
| Quickstart | Runs and passes with the project simulator; log kept |
| `spec/requirements.csv` | Statuses are `qualified`, `waived`, or `withdrawn`; reviewer recorded |
| Trace report | One row per requirement: check, coverage, sequence or injection, positive trace, negative trace, result |
| Qualification report and evidence | Final, with logs and the coverage summary |
| Manifest | `vip_manifest.json` with version, `spec_rev`, base library version, and SHA-256 of every file |
| Release notes | Added, changed, and withdrawn requirements; waivers; known limitations; the tool matrix (VPRT-03): per simulator, version and the status of compile, self-test, and coverage; compliance worded as VDOC-06 (never "certified") |

## 3. README sections (VDOC-01)

The generator writes these sections in this order; the release stage completes every **TODO**.

1. Purpose and `spec_rev`.
2. Quickstart in three steps, with code; the quickstart and passive examples.
3. Configuration table: knob, type, default, legal values, runtime-changeable (VCFG-06).
4. Interface and widths: clocking blocks, clock and reset assumptions, width macros (VIFC-08).
5. Ports and transaction types; the `uvm_config_db` key; the meaning of `item_done()` (VDRV-02); the clone-before-keep rule (VMON-02).
6. Check list: check ID, requirement, severity, owner; waiver by ID, group switches, `<TAG>_VIP_CHK_OFF`; the end-of-test summary.
7. Coverage summary.
8. Extension points: subclass and factory override, hook methods, `ap` (VEXT-02).
9. Error injection: the item field and the error sequence; `exp_chk_id`.
10. Debug: message format, transaction recording and per-instance log.
11. Limitations (VSCP-05).
12. Compile and run: the `sim/` file lists, `sim/run.py`, and the tool matrix.

## 4. Usability trial (VAPI-01, VAPI-02, VAPI-05)

A person who has not worked on this VIP does the trial with the README only.

1. Create the cfg, set the interface, create the agent, start a sequence (three steps). Count the extra steps the person needed.
2. Run the quickstart.
3. Switch the agent between host, device, and passive monitor (`role`, `is_active`).
4. Waive one check with a reason and see it as `WAIVED` in the check summary.
5. Change a width with a `+define` and recompile.
6. Record every question and every place the person was stuck. Each is a README or API defect and must be fixed, then the trial is repeated on that point.

The trial passes when steps 1 to 5 were done without help from the authors. Record the person, date, and findings in `release_notes.md`.

## 5. Gate VIP-3 criteria

| Criterion | Evidence |
|---|---|
| Multi-seed regression passes on every variant of every built profile | Evidence JSON and logs; seeds as set in the specification |
| Every MUST check has passing positive and negative traces, and a killed mutation (no `UNPROVEN`) | `trace_lint.py --stage release` |
| Topic tests pass (passive, two instances, X on idle, reset mid-transfer, double fault) | Evidence JSON |
| No check is `NOT_EXERCISED` across the regression | Check summary lines of the logs |
| Portability lint clean; at least two simulators run or the missing ones `NOT_RUN` in the tool matrix | `vip check-vip --record`, release notes |
| Coverage closed except waived items with reason | Coverage summary and exclusion list |
| Independent review recorded | Reviewer in `requirements.csv`; QP-02 satisfied |
| README complete; usability trial passed | Release notes |
| Version and `spec_rev` tagged; manifest written | `vip_manifest.json` |
| Waivers: each has a reason and a reviewer; a waived MUST check has the user's explicit approval | Release notes |

## 6. Specification change (VDOC-03)

When the standard or the specification changes:

```text
vip diff <old spec or requirements.csv> <new spec or requirements.csv>
```

The report lists added, removed, and changed requirements and the re-qualification scope. Added and behavior-changed requirements return to the planning stage (new run, new numbered directory); wording-only changes need a review of the spec reference. A removed requirement is kept with status `withdrawn`; the diff exits with status 1 until it is.

## 7. Gate 4

Present the release notes, the manifest, and the final trace-lint result. Ask:

- Do you approve release `<version>` for `<spec_rev>`, including the listed files, variants, waivers, and limitations? Reply APPROVE, REVISE, or STOP.
