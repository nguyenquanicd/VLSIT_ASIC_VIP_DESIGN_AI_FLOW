# VLSIT Verification IP Design Rules (v2)

> **Status:** v2.1 working revision. Extends the approved v2.0 of 2026-12-01. Replaces v1; Section 22 maps every v1 rule to v2.
> **Basis:** the section order and the intent of `VIP_STRUCTURE_GUIDE.md` (the "guide"), turned into checkable rules; the v1 rules that the flow already enforced; the review `docs/VIP_STRUCTURE_GUIDE_REVIEW.md`; commercial and published VIP practice in `docs/VIP_Commercial_Research.md`.
> **Purpose:** rules for a SystemVerilog/UVM Verification IP (VIP) that drives, observes, and checks an ASIC interface protocol. Priority order when two rules pull apart: (1) every protocol violation is detected and none is reported falsely, (2) the same source runs on as many simulators as possible, (3) reuse across projects without editing VIP source, (4) an engineer can use the VIP from the README alone, (5) the smallest file set that achieves 1 to 4.
> **Language baseline:** IEEE 1800-2017 restricted to the portable subset of Section 21; UVM IEEE 1800.2-2020 (a UVM 1.2 profile is allowed when the VIP specification selects it).
> **Companion files:** `VLSIT_ASIC_VIP_Specification_Template.md` (mandatory input), `docs/VLSIT_VIP_Structure_v2.md` (the structure explained for engineers), `VLSIT_RTL_Design_Rule.md` (design RTL only).

## 0. How to read and apply this document

- **VRUL-01** [MUST] Each rule carries one strength. **MUST / MUST NOT**: mandatory; a release with a violated MUST is refused. **SHOULD / SHOULD NOT**: the default; a deviation needs a deviation record (VRUL-03). **MAY**: permitted option; when used, the rules that govern it become mandatory.
- **VRUL-02** [MUST] Rule IDs start with `V` so they never collide with RTL rule IDs. IDs are permanent: a withdrawn rule keeps its ID with the text `Withdrawn in vN`.
- **VRUL-03** [MUST] A deviation from a SHOULD is recorded in `spec/decisions.md` with the rule ID, the reason, the risk, and the approver. A deviation from a MUST is not allowed; change the VIP specification instead.
- **VRUL-04** [MUST] Evidence states are `PASS`, `FAIL`, `NOT_RUN`, and `N/A`. `N/A` needs proof that the feature is absent from the selected profile. A missing tool, log, or database is `NOT_RUN`, never `PASS`.
- **VRUL-05** [MUST] Do not weaken a rule to make a VIP pass. Resolve a conflict by changing the specification, the implementation, or by asking the user.
- **VRUL-06** [SHOULD] A rule is stated in one place only; other places cite its ID.

## 1. Purpose and scope (guide Section 1)

- **VSCP-01** [MUST] The rules cover the verification source set of a VIP: the SystemVerilog interface, the checker, the UVM class library, the self-test environment, the examples, and the documentation.
- **VSCP-02** [MUST NOT] VIP sources appear in a synthesis file list.
- **VSCP-03** [MUST] The RTL rules do not apply to VIP sources except where the table below inherits them. The table is the only place that resolves the relationship.

| RTL rule | Treatment in VIP sources |
|---|---|
| FIL-01 header | Inherited with the VIP header (VFIL-04) |
| FIL-03, P29 spaces only | Inherited (VFIL-05) |
| CMT-01 to CMT-03, CMT-05 | Inherited (VCMT-01) |
| NAM-01, NAM-02, NAM-05, NAM-04/NAM-08 | Inherited (VNAM-01 to VNAM-05) |
| NAM-07 30-character limit | Replaced by VNAM-08 |
| PAR-01, PAR-02 | Inherited for interface and checker parameters; class parameters may be `int` or `type` |
| PRT-01 to PRT-04 | Apply to DUT-facing ports of integration tops only |
| TYP-*, COM-*, ARI-*, SEQ-*, RST-*, CLK-*, HIE-*, ENM-* | Not applicable |
| P11, P14, P19, P21, P22, P27 | Permitted in VIP sources within the VP rules; interface signals stay 4-state |
| P1 delay controls | Only for clock and reset generation in examples and self-test (VP-08) |

- **VSCP-04** [MUST] A released VIP provides all six capabilities of guide Section 1, each with evidence: stimulus and pin driving (when an active role is in scope), independent observation, protocol checks, functional coverage with diagnostics, configuration with extension points and examples, and a self-test regression.
- **VSCP-05** [MUST] A VIP that implements only part of the standard states the unsupported features in the README `Limitations` section. A placeholder is never presented as supported behavior.

### 1.1 Research, approval and information boundaries

- **VRES-01** [MUST] R0 surveys existing VIPs for the requested revision before design. Cite vendor documentation and open-source repositories searched, versions, limitations and unsuccessful searches.
- **VRES-02** [MUST] Produce a feature comparison with sources, roles, configuration/API, checks, coverage, injection, gaps and build/reuse decisions. The protocol standard and its errata determine normative behavior. A feature claim needs a clause or an explicitly non-normative user requirement.
- **VRES-03** [MUST] R1 selects pre-existing independent RTL for qualification. Gate 0 requires review of both records, provenance, independence and planned role coverage before design. If a candidate is unavailable, document the gap and block qualification. Research may be refreshed for a change. Reverse inventory alone is outside qualification.
- **VRES-04** [MUST NOT] Use a verification DUT, its implementation, register map, tests, outputs or quirks to derive VIP requirements, architecture, timing, property expressions, drivers, coverage, expected results or protocol models. S0–S4 receive only R1 approval status. Keep integration glue and DUT sources outside the VIP. Resolve discrepancies against cited clauses and reopen the appropriate gate.

## 2. Architectural layers and check ownership (guide Section 2)

- **VARC-01** [MUST] The VIP is built from the layers below; each file belongs to exactly one layer.

| Layer | Files (Section 3) | Depends on UVM |
|---|---|---|
| Signal and timing | `hdl/<tag>_defines.svh`, `hdl/<tag>_if.sv` | No |
| Pin-level checking | `hdl/<tag>_checker.sv` | No (UVM reporting behind a macro) |
| Transaction model | `uvm/<tag>_cfg.svh`, `uvm/<tag>_item.svh` | Yes |
| Stimulus | `uvm/<tag>_driver_*.svh`, `uvm/seq/*` | Yes |
| Observation | `uvm/<tag>_monitor.svh` | Yes |
| Transaction-level checking | `uvm/<tag>_txn_checker.svh` | Yes |
| Measurement | `uvm/<tag>_coverage.svh` | Yes |
| Assembly | `uvm/<tag>_agent.svh`, `uvm/<tag>_vip_pkg.sv` | Yes |
| Self-test and integration | `selftest/`, `examples/` | Yes |

- **VARC-02** [MUST] Each kind of check has one owner, so a violation is reported once:

| Requirement kind (spec template) | Owner | Why |
|---|---|---|
| `SIG` (stability, X, range, cycle timing) | `<tag>_checker` (SVA) | Cycle-accurate, independent of the monitor's decoding, reusable in formal |
| `SEQ` (handshake and order within a few cycles) | `<tag>_checker` (SVA) | Same |
| `TXN` (ordering across transfers, IDs, outstanding limits, response matching) | `<tag>_txn_checker` | Needs data structures; an SVA would be large or slow |
| `CFG` (option combinations) | `<tag>_cfg::validate()` | Rejected before traffic starts |
| End-to-end data correctness | Project scoreboard, outside the VIP | Depends on the DUT |

- **VARC-03** [MUST NOT] The monitor, the driver, or the coverage collector report protocol violations. The monitor marks malformed observations in the item (VITM-04); the owner of the rule reports.
- **VARC-04** [MUST] Protocol mechanisms stay inside the VIP; DUT-specific prediction, register maps, and end-to-end expectations stay in the integration environment.

## 3. Directory and file structure (guide Section 3)

- **VFIL-01** [MUST] A delivered VIP has this layout. Directories marked `(profile)` exist only when the profile is selected (Section 14).

```text
<tag>_vip/
|-- README.md                  Start here: quickstart, cfg table, check list, limitations
|-- CHANGELOG.md               Version, spec_rev, added/changed/removed requirement IDs
|-- spec/                      WHAT the VIP checks
|   |-- <tag>_vip_spec.md      Locked VIP specification
|   |-- requirements.csv       Single source of truth: requirement -> check -> coverage -> test
|   |-- vip_config.json        Architecture derived from the specification (machine-readable)
|   `-- decisions.md           Ambiguities resolved, deviations (VRUL-03), waivers, exclusions
|-- hdl/                       Pins and pin-level checks; compiles WITHOUT UVM
|   |-- <tag>_defines.svh      Width macros with defaults, spec_rev
|   |-- <tag>_chk_pkg.sv       Check indices, group masks, check names (UVM-free)
|   |-- <tag>_checker.sv       SVA: assert/assume/cover per check ID, counters
|   `-- <tag>_if.sv            Signals, clocking blocks, modports, embedded checker
|-- uvm/                       The UVM agent
|   |-- <tag>_vip_pkg.sv       The only package a user imports (sequencer is a typedef here)
|   |-- <tag>_cfg.svh          The only configuration object
|   |-- <tag>_item.svh         The transaction
|   |-- <tag>_driver_host.svh  Active host role (if the role is in scope)
|   |-- <tag>_driver_device.svh Active device role, reactive (if the role is in scope)
|   |-- <tag>_monitor.svh      Decodes pins into items; never checks, never drives
|   |-- <tag>_txn_checker.svh  Transaction-level checks (if any CLASS check exists)
|   |-- <tag>_coverage.svh     Functional coverage
|   |-- <tag>_agent.svh        Builds and connects the above, prints the check summary
|   `-- seq/                   <tag>_base_seq.svh, <tag>_error_seq.svh, one sequence per capability
|-- base/                      Pinned copy of vlsit_vip_base_pkg (shared by all VLSIT VIPs)
|-- selftest/                  Tests that verify the VIP itself (the VIP is the DUT)
|   |-- <tag>_st_pkg.sv        Self-test package; <tag>_st_tb_top.sv is its top
|   |-- <tag>_counterpart.svh  Independent protocol model
|   |-- <tag>_st_test_base.svh Base test: VIP agent under test plus the counterpart
|   |-- tests/                 st_<check>_pos/_neg, st_<cap>_cap, topic tests (VQUA-07)
|   `-- regression.list        test x kind with the expected result
|-- examples/
|   |-- quickstart/            Host connected to device; runs with no DUT
|   `-- passive/               Observe-only use
|-- sim/
|   |-- <tag>_vip.f            VIP file list (user compile: base, hdl, uvm)
|   |-- <tag>_vip_lint.f       hdl/ only, no UVM
|   |-- quickstart.f, passive.f, selftest.f   One complete build each
|   `-- run.py                 One entry point: build and run with simulator command templates
`-- (profile) ral/ env/ suite/ formal/
```

- **VFIL-02** [MUST] One class, interface, or checker per file; the file name equals the declaration name. Class files (`.svh`) are included by their package and never compiled on their own.
- **VFIL-03** [MUST] Build outputs, logs, waveforms, and coverage databases are written outside the source tree.
- **VFIL-04** [MUST] File header fields: Project, Author (`<USER_NAME> (user)`), AI Flow (`VLSIT ASIC VIP Design AI Flow`), Date, `spec_rev`, Description with the requirement IDs the file implements.
- **VFIL-05** [MUST] Spaces only, two per indent level; no tab characters.
- **VFIL-06** [MUST] Every file with a design unit starts with `` `timescale 1ns/1ps `` or documents a different unit in the README; all VIP files use the same unit.
- **VFIL-07** [SHOULD NOT] Add files outside this layout. An extra file needs a decision record naming the layer it belongs to.

## 4. Naming

- **VNAM-01** [MUST] Names follow the table. `<tag>` is the lowercase protocol tag (`apb`, `axi`, `i2c`).

| Object | Convention | Example |
|---|---|---|
| VIP directory | `<tag>_vip` | `apb_vip` |
| Interface / checker / packages | `<tag>_if`, `<tag>_checker`, `<tag>_chk_pkg`, `<tag>_vip_pkg`, `<tag>_st_pkg` | `apb_if` |
| Classes | `<tag>_cfg`, `<tag>_item`, `<tag>_monitor`, `<tag>_driver_host`, `<tag>_driver_device`, `<tag>_txn_checker`, `<tag>_coverage`, `<tag>_agent`, `<tag>_sequencer` (typedef) | `apb_cfg` |
| Sequence | `<tag>_<capability>_seq` | `apb_wait_state_seq` |
| Requirement ID | `VREQ-<TAG>-<NNNN>`, permanent | `VREQ-APB-0002` |
| Check ID | `<TAG>_<ERR\|REC><M\|S\|B>_<SIGNAL>_<RULE>` uppercase | `APB_ERRM_PADDR_STABLE` |
| Coverage ID | `COV_<TAG>_<NNNN>` (number of the primary requirement) | `COV_APB_0002` |
| Self-test | `st_<check_id>_pos`, `st_<check_id>_neg`, `st_<topic>` | `st_apb_errm_paddr_stable_neg` |
| Parameter / macro | `PARA_<NAME>` / `<TAG>_VIP_<NAME>` | `PARA_ADDR_W`, `APB_VIP_ADDR_W` |
| Enum type / member | `<tag>_<name>_e` / `<TAG>_<VALUE>` | `apb_resp_e`, `APB_RESP_OKAY` |
| Knob | lowercase snake_case | `host_delay_max` |
| Virtual interface handle | `vif` | `cfg.vif` |

- **VNAM-02** [MUST] Interface signals keep the protocol mnemonic in lowercase, never shortened.
- **VNAM-03** [MUST] Requirement, check, and coverage IDs are permanent: never renumbered or reused after a release; a withdrawn item keeps its ID with status `withdrawn`.
- **VNAM-04** [SHOULD] Knob and member names use the abbreviation table of the RTL rules; protocol words keep their external form.
- **VNAM-05** [MUST] An active-low non-reset signal or knob ends in `_n`.
- **VNAM-06** [MUST] In a check ID, `ERR` marks a MUST requirement and `REC` a SHOULD or a used MAY option; `M`, `S`, or `B` names the role that must obey (host, device, bus-level). `<TAG>_AUX_<NAME>` marks a check of the VIP's own parameters or internal limits (VCHK-17), following the Arm `AXI4_AUX_*` convention.
- **VNAM-07** [MUST] The UVM message ID of a protocol check is its check ID; every other message uses `<TAG>_VIP_<TOPIC>` (for example `APB_VIP_CFG`).
- **VNAM-08** [SHOULD] Identifiers stay within 40 characters; check IDs and test names are exempt.

## 5. Interface, timing, and widths (guide Sections 5 "Driver and optional BFM" and 9)

- **VIFC-01** [MUST] Interface signals are 4-state `logic`. Clock and reset are ports named as the protocol names them; the reset polarity is in the header.
- **VIFC-02** [MUST] The interface declares every signal of the selected profile and its enabled options, and no signal outside them.
- **VIFC-03** [MUST] Every timed drive and sample goes through a clocking block: `host_cb`, `device_cb`, `mon_cb`. Skews are explicit; the default `#0` input skew is not used.
- **VIFC-04** [MUST] Direct assignments outside a clocking block are limited to initialization and asynchronous reset, each with a comment.
- **VIFC-05** [SHOULD] Modports document direction per role; they are not relied on to detect errors.
- **VIFC-06** [MUST] The interface and the checker compile without `uvm_pkg`.
- **VIFC-07** [MUST NOT] Use hierarchical references into the DUT or another VIP instance.
- **VIFC-08** [MUST] Widths use one strategy, stated in the README: by default one macro per width (`<TAG>_VIP_<NAME>`) with a default in `<tag>_defines.svh`, bound to the interface parameters and to one `typedef virtual <tag>_if #(...) <tag>_vif_t`. A width change is a recompile with `+define+`, never a source edit.
- **VIFC-09** [MAY] When one simulation needs two widths of the same protocol, use the max-width strategy: the interface is declared at the maximum width and the cfg holds the active width; then the driver drives, and the checker and coverage mask, only the active bits (VCOV-05), and a self-test runs each active width.
- **VIFC-10** [MUST] When the qualifying signal (valid, select, enable) is inactive, the VIP host and device drive `'x` on payload signals by default (knob `idle_value`: `X`, `ZERO`, `RANDOM`, `HOLD`), so a consumer that samples payload outside the valid window is exposed. Signals that must stay defined during reset are driven to their reset values.

## 6. Transaction item (guide Section 5 "Transaction model")

- **VITM-01** [MUST] Item fields come from protocol semantics, not from a DUT: request fields, response fields, correlation ID where the protocol has one, direction or channel, start and end timestamps, and completion status (`OK`, `ERROR`, `ABORTED_BY_RESET`, `TIMEOUT`).
- **VITM-02** [MUST] Random request fields have constraints that produce only legal values unless an injection is selected. Constraints for distributions are separate named blocks so a test can switch them off.
- **VITM-03** [MUST] Fault controls are separate from detected-error information: `inj` (enum of injections from the specification, default `NONE`) and `exp_chk_id` set the requested violation; the monitor never writes them.
- **VITM-04** [MUST] An item built by the monitor represents what was on the pins, including malformed traffic: 4-state values are kept where X or Z matters, and a `malformed` flag with a reason marks a transfer that broke the protocol framing.
- **VITM-05** [MUST] The item implements `do_copy`, `do_compare`, `convert2string`, and `do_record`. `do_compare` compares protocol payload only; timestamps, `inj`, and observation metadata are excluded and the README lists the compared fields.
- **VITM-06** [SHOULD] Use separate request, response, or event types only when one type would be ambiguous; then each type follows VITM-01 to VITM-05.

## 7. Configuration (guide Section 5 "Configuration")

- **VCFG-01** [MUST] One configuration object, `<tag>_cfg`, holds every runtime knob of an agent, including `vif`. No component has its own configuration class.
- **VCFG-02** [MUST] The base configuration provides `is_active`, `role` (`VIP_HOST`, `VIP_DEVICE`), `en_monitor_ap`, `en_cov`, `en_txn_chk`, `zero_delays`, `idle_value`, `drain_time_ns`, `trace_en`, and the waiver list. `role` and `is_active` are independent: a passive agent still has a role for message wording and coverage labels, and an active role is never inferred from `is_active`.
- **VCFG-03** [MUST] Default values give legal, useful traffic with bounded random delays; `zero_delays = 1` sets every delay to zero for debug.
- **VCFG-04** [MUST] `validate()` runs at the start of `build_phase` of the agent and rejects with `uvm_fatal` and message ID `<TAG>_VIP_CFG`: a missing cfg or `vif`, an unsupported role, an illegal knob combination, an invalid timing value, and an option outside the compiled profile.
- **VCFG-05** [MUST] Configuration delivery has one path: the test sets one `<tag>_cfg` handle per agent with `uvm_config_db#(<tag>_cfg)::set(this, "<relative agent path>", "cfg", cfg)`. Type and key are the same at set and get. The agent passes the handle to its children.
- **VCFG-06** [MUST] The test owns the cfg. Components read it; they never change knobs during traffic. A knob that may change at runtime is listed in the README with the boundary at which it takes effect (next item, next transfer, after reset), and in-flight transfers complete under the old value.
- **VCFG-07** [MUST] Every runtime option is a cfg knob; recompilation is needed only for widths (VIFC-08) or a profile change.

## 8. Agent and components (guide Sections 4, 5, 6, 7, 8)

### 8.1 Agent

- **VAGT-01** [MUST] The agent always creates the monitor. It creates the sequencer and the driver only when `is_active = 1`; `role` selects `<tag>_driver_host` or `<tag>_driver_device`. It creates the txn checker when `en_txn_chk = 1` and the coverage collector when `en_cov = 1`.
- **VAGT-02** [MUST] The agent exposes the monitor's analysis port as `ap` (one per channel when the protocol has independent channels) and passes the cfg handle to every child.
- **VAGT-03** [MUST] A passive agent never drives a protocol pin and runs no response logic; monitoring, checking, and coverage keep working subject to their enables.
- **VAGT-04** [MUST] Instances are fully isolated: no static or global mutable state is shared between agents (VP-14).

### 8.2 Driver

- **VDRV-01** [MUST] A driver drives only through its clocking block and drives `idle_value` (VIFC-10) when idle.
- **VDRV-02** [MUST] The README and the driver header state what `item_done()` means: request accepted or transfer completed. For a pipelined protocol, the driver calls `item_done()` on acceptance and returns the completion with `put_response()` carrying the request's correlation ID.
- **VDRV-03** [MUST] Reset may assert in any cycle. On reset the driver releases its signals to reset values, ends the current item with status `ABORTED_BY_RESET`, completes the sequencer handshake for it and for every outstanding item, and resumes after reset without restarting the simulation.
- **VDRV-04** [MUST] The device driver is reactive. It receives observed requests from the monitor through a dedicated request path (a blocking FIFO or the sequencer's response sequence), separate from the analysis subscribers, so observation can never wait for a response. Its latency, back-pressure, queue depth, and reset behavior are cfg knobs listed in the README.
- **VDRV-05** [MUST] An injection is produced only when `item.inj != NONE`; the driver produces exactly the requested violation and nothing else, then returns to legal operation so the next item is clean. Without an injection the driver never emits an illegal sequence; legality checking stays in the checker (VARC-03). All injection logic lives in the driver, selected by `inj`; sequences only choose the value of `inj`.
- **VDRV-06** [SHOULD] The driver and the monitor provide empty virtual hook methods (`pre_drive(item)`, `post_drive(item)`, `post_observe(item)`) that a user overrides by a factory-registered subclass. They are the extension points instead of `uvm_callback` (VP-03). Rationale: commercial VIPs use callbacks because their source is often encrypted and several users must attach hooks at runtime; a VLSIT VIP ships readable source, so a subclass and a factory override give the same reach with one class to read when debugging.

### 8.3 Monitor

- **VMON-01** [MUST] The monitor decodes the pins through `mon_cb` only. It never reads the driver's queues, never drives a signal, and observes VIP traffic and DUT traffic through the same path.
- **VMON-02** [MUST] The monitor publishes a new item object for every observed transfer. A subscriber that keeps or modifies a received item clones it first; this ownership rule is stated in the README.
- **VMON-03** [MUST] The monitor defines and documents the transfer boundaries, how a partial transfer is reported (status `ABORTED_BY_RESET` or `malformed`), and how reset interrupts decoding. It maintains `in_reset` for the other components.
- **VMON-04** [MUST] The monitor keeps the count of outstanding transfers and publishes it for the txn checker, coverage, and end-of-test check (VLIF-04).
- **VMON-05** [MUST] The monitor holds an objection while a transfer is in progress and for `drain_time_ns` afterwards, so the run phase does not end mid-transfer.

### 8.4 Sequences

- **VSEQ-01** [MUST] `<tag>_base_seq` gives every sequence access to the cfg and common helpers. Each capability (`CAP` requirement) of the specification has one named sequence.
- **VSEQ-02** [MUST] Test-varying values are `rand` fields with constraints; no test value is hard-coded.
- **VSEQ-03** [MUST] Each injection of the specification can be requested by setting `inj` on an item; an `<tag>_error_seq` wraps this for one requested check ID.
- **VSEQ-04** [SHOULD] Boundary sequences reach the minimum and maximum of every numeric parameter in the boundary table of the specification (lengths, delays, outstanding depth, back-pressure).
- **VSEQ-05** [MUST NOT] A protocol sequence drives reset or other non-protocol pins. Reset is owned by the testbench top or a reset agent; a sequence requests it.
- **VSEQ-06** [MAY] Coordinate several agents with a virtual sequence that holds sequencer handles; a virtual sequencer component is optional (Section 14).

## 9. Checkers (guide Section 5 "Checker, coverage, and scoreboard")

### 9.1 Common to both checkers

- **VCHK-01** [MUST] Every requirement with check type `SVA` or `CLASS` has exactly one named check whose label and message carry the check ID.
- **VCHK-02** [MUST] A violation reports through UVM: `uvm_error` for `ERR`, `uvm_warning` for `REC`, with message ID = check ID and text `[<check_id>] <VREQ id> <spec clause>: <what was seen, expected, time>`.
- **VCHK-03** [MUST] Check control has three levels and never edits source: (1) one check by check ID through the cfg waiver list with a recorded reason; (2) a group: all `REC` checks (`rec_en`), all X checks (`xchk_en`), all end-of-test checks (`eot_chk_en`); (3) the whole pin-level checker by the define `<TAG>_VIP_CHK_OFF`, without editing the testbench. Disabling a group or the whole checker prints one warning at time 0 naming what was disabled. Masking or catching the message is not a way to disable a check (VP-11).
- **VCHK-04** [MAY] The cfg may lower the severity of a `REC` check to `UVM_INFO`. The severity of an `ERR` check changes only through a waiver (VCHK-03) and appears in the end-of-test summary.
- **VCHK-05** [MUST] An unimplemented check announces itself at time 0 with its check ID. A release contains no stub for a MUST requirement.
- **VCHK-06** [MUST] When the specification gives a check expression (template Section 8.1), the check implements exactly that expression; a change to the expression is a change to the specification.
- **VCHK-07** [MUST] At the end of the test each checker prints a summary: per check ID, the number of times it fired, the number of times its antecedent occurred, and whether it is waived. A check whose antecedent never occurred is listed as `NOT_EXERCISED`.

### 9.2 Pin-level checker (`hdl/<tag>_checker.sv`)

- **VCHK-10** [MUST] A property is written once. A role parameter selects `assert` for the role that drives the signals and `assume` for the role that receives them in a formal flow; `cover` states the desired behavior. The role selection never copies a property.
- **VCHK-11** [MUST] Every property has `disable iff` on the protocol reset and evaluates only when the history it uses exists (guard `$past`, `$rose`, `$fell` in the first cycle after reset).
- **VCHK-12** [MUST] Every assertion has a paired `cover` of its antecedent, so vacuity is visible (VCHK-07).
- **VCHK-13** [MUST] Control signals (valid, select, enable, ready, response qualifiers) are checked for X or Z outside reset by a dedicated check per signal group.
- **VCHK-14** [SHOULD] Liveness requirements (a handshake that never completes) are checked with a bounded `REC` check and a knob `max_wait_cycles`; an unbounded `s_eventually` is used only in formal.
- **VCHK-15** [MUST] UVM calls inside the checker are guarded by a macro so the checker compiles for formal and lint tools without UVM.
- **VCHK-16** [SHOULD] The checker is an `interface` instantiated inside `<tag>_if`; the same checker can be bound to a DUT port for SoC-level monitoring without the UVM agent. A `module` container and the SystemVerilog `checker` construct are not used (a module cannot sit inside an interface; `checker` support is uneven across tools).
- **VCHK-17** [MUST] The checker checks its own parameters at time 0 (legal widths, limits, option combinations) with `<TAG>_AUX_*` checks, and reports an overflow of any internal tracking structure as an `AUX` check.
- **VCHK-18** [MUST] When the checker is used with assumptions (formal), the role table (which property is an assert and which an assume for each role) is reviewed at Gate 2, because an assumption that is too strong hides bugs.

### 9.3 Transaction-level checker (`uvm/<tag>_txn_checker.svh`)

- **VCHK-20** [MUST] The txn checker exists when the specification has at least one `CLASS` check. It subscribes to the monitor's analysis port(s) and is the only owner of `TXN` checks.
- **VCHK-21** [MUST] The txn checker bounds every queue it keeps (outstanding limit from the cfg) and reports overflow as a check.
- **VCHK-22** [MUST] In `check_phase` the txn checker reports every outstanding request without a response as a check (`<TAG>_ERRB_PENDING_AT_EOT` or the protocol's own ID).
- **VCHK-23** [MUST NOT] The txn checker re-check a rule owned by the pin-level checker (VARC-02).

## 10. Coverage (guide Section 5 and the review, Section 3.3 G9)

- **VCOV-01** [MUST] Coverage samples observed activity only (monitor items and checker antecedents), never stimulus requests. Stimulus statistics, if reported, are labelled as such.
- **VCOV-02** [MUST] Every covergroup, coverpoint, and cover property carries its coverage ID in its name or comment.
- **VCOV-03** [MUST] The coverage model contains, where the protocol has the feature: (a) every request field value class and enum; (b) the legal boundary values of every numeric parameter, with illegal values as `illegal_bins` or a separate covergroup fed by injected traffic; (c) reset asserted in every protocol state of the transfer; (d) outstanding depth and back-pressure at 0, 1, and maximum; (e) transitions between consecutive transfer types; (f) every injection observed by the monitor; (g) the antecedent `cover` of every assertion (VCHK-12).
- **VCOV-04** [MUST] Malformed and aborted transfers are sampled into their own bins, never into ordinary bins.
- **VCOV-05** [MUST] With the max-width strategy (VIFC-09), coverage bins depend on the active width.
- **VCOV-06** [MUST] Every coverage exclusion has a category (`UNSUPPORTED`, `UNREACHABLE`, `LOW_RISK`, `EXTERNAL`) and a reason in `spec/decisions.md`.
- **VCOV-07** [MUST] Coverage is filtered by the configuration: bins of a feature that is outside the compiled profile or disabled in the cfg are not built (or are excluded automatically with category `UNSUPPORTED`), so an unsupported option never shows as a hole and a supported one never hides.

## 11. Extension and reuse (guide Section 8)

- **VEXT-01** [MUST] Every component, object, and sequence is factory-registered and created with `type_id::create`.
- **VEXT-02** [MUST] The supported extension points are: subclassing the item, cfg, and sequences; factory overrides of any component; the hook methods of VDRV-06; and subscribing to `ap`. The README lists them.
- **VEXT-03** [MUST NOT] Use `uvm_callback` as a VIP extension point, or phase jumping (VP-03).
- **VEXT-04** [MUST] A VIP built for one project is reused in another without editing VIP source: widths by macro, options by cfg, behavior changes by factory override.
- **VEXT-05** [MUST] Every VIP is built on `vlsit_vip_base_pkg`, so all VLSIT VIPs share the base knobs, agent structure, end-of-test checks, and expected-error catcher. The VIP ships the pinned base version recorded in the manifest.

## 12. Construction, lifecycle, and completion (guide Section 7)

- **VLIF-01** [MUST] The HDL top instantiates clocks, reset, interfaces, and the DUT or counterpart, and publishes each interface through the cfg path before calling `run_test()` in the same initial block.
- **VLIF-02** [MUST] Phases used: `build`, `connect`, `run`, `check`, `report`. Phase jumping and runtime sub-phases are not used.
- **VLIF-03** [MUST] The test or the top virtual sequence owns the objection for its scenario; VIP components object only per VMON-05.
- **VLIF-04** [MUST] The run ends on observed completion: the expected transfers were observed and the outstanding count is zero, with a bounded timeout (`<TAG>_VIP_TIMEOUT` fatal). A fixed delay alone is not a completion condition.
- **VLIF-05** [MUST] A test that observes no transfer fails (base test `<TAG>_VIP_NO_TRAFFIC`), unless the test declares that no traffic is expected.
- **VLIF-06** [MUST] The `report_phase` of the base test prints the checker summaries (VCHK-07), the waivers in force, the coverage totals, the seed, and the build identity.

## 13. Compilation and packaging (guide Section 9)

- **VPKG-01** [MUST] Compile order: UVM; `base/` package; `hdl/<tag>_defines.svh`; `hdl/<tag>_checker.sv` and `hdl/<tag>_if.sv`; `uvm/<tag>_vip_pkg.sv`; examples or tests; the HDL top. `sim/<tag>_vip.f` encodes this order with include directories.
- **VPKG-02** [MUST] `<tag>_vip_pkg.sv` includes class files in dependency order: cfg, item, sequencer typedef, monitor, txn checker, coverage, drivers, agent, sequences. Each `.svh` has an include guard.
- **VPKG-03** [MUST] Each package is compiled once; no file is both included and compiled.
- **VPKG-04** [MUST] Simulator-specific switches live in `sim/run.py` options or `sim/tool_options/`; the VIP source has one canonical implementation without simulator `ifdef`s, except a documented workaround with the tool version.
- **VPKG-05** [SHOULD] The release is compiled and the self-test regression run on at least two simulators; a simulator that was not run is `NOT_RUN` in the release notes.

## 14. Optional profiles (guide Sections 10 and 12)

- **VOPT-01** [MUST] An optional capability is added only as a profile selected in the VIP specification, in its own directory, without changing the core files except through their documented extension points.

| Profile | Adds | Selected when | Strength |
|---|---|---|---|
| `ral` | `ral/<tag>_reg_adapter.svh`, predictor connection example | The protocol carries register accesses | SHOULD for register buses (APB, AXI-Lite, AHB) |
| `env` | `env/<tag>_env_cfg.svh`, `env/<tag>_env.svh` (array of agents, optional virtual sequencer), `env/<tag>_system_checker.svh` for cross-port checks (address map, ID tracking across ports); the agent keeps port-level checks only | Several agents of the protocol must be coordinated, or a requirement spans ports | MAY |
| `suite` | `suite/`: DUT-facing compliance tests built from the capability sequences, with an expected-result list | The VIP is delivered to DUT teams | SHOULD for a release to another team |
| `formal` | `formal/`: wrapper that binds the checker with role parameters, tool scripts | A formal tool is available | SHOULD for handshake protocols with fewer than about 30 signals |
| `trace` | Subscriber that writes a text transaction log | External analysis is required | MAY |
| `ipxact` | Component metadata | Automated assembly is required | MAY |

- **VOPT-02** [MUST] A monitor-only VIP omits drivers, sequences, and the sequencer typedef, and keeps decoding, both checkers, coverage, `ap`, and the self-test of passive observation.

## 15. Self-test: qualification of the VIP (guide Section 11)

- **VQUA-01** [MUST] Treat the VIP as a design under test. Every MUST check has one positive test (legal at the boundary; no error) and one negative test (one unit beyond the boundary; exactly one error with the check ID and no other error).
- **VQUA-02** [MUST] Every SHOULD check has a positive test and a negative test that expects exactly one warning with its check ID.
- **VQUA-03** [MUST] Self-test stimulus comes from an independent counterpart: a protocol model that emits legal and illegal traffic on demand and shares no checker, monitor, or driver code with the VIP. Host and device of the same VIP may be connected to each other only in `examples/quickstart`, never as qualification evidence.
- **VQUA-04** [MUST] Expected errors are declared before the negative stimulus with check ID, minimum count, maximum count, and time window (`vlsit_vip_expect_catcher`). An unexpected error fails the test; a missing expected error fails the test. When the stimulus is an item with `inj` set, the declaration is derived from its `exp_chk_id`, so the injection and its expectation cannot drift apart.
- **VQUA-05** [MUST NOT] A test pass by demoting or ignoring errors globally; demotion applies only to declared check IDs inside declared windows.
- **VQUA-06** [MUST] Checker mutation: for every check ID, the negative test is rerun with that check disabled through its waiver, and it must then FAIL (the expected error is missing). A check whose disabling leaves every test passing is reported `UNPROVEN` and blocks VIP-2.
- **VQUA-07** [MUST] The self-test also covers: every capability sequence observed back by the monitor with matching fields; reset in every protocol state (from the coverage of VCOV-03 c) with recovery; passive mode against the counterpart with no pin driven by the VIP; two agent instances with different cfgs where an injection on one leaves the other clean; X on payload outside the valid window (VIFC-10) detected by a counterpart that samples early; two simultaneous independent injections producing both check IDs.
- **VQUA-08** [MUST] Qualification runs on every variant of the specification and the seeds fixed in `regression.list`; the seed and build identity are recorded per run.
- **VQUA-09** [MUST] The requirement analysis is reviewed by a person who did not implement the VIP; the reviewer is recorded in `requirements.csv`.
- **VQUA-10** [MUST] Evidence is the simulator log and coverage database; a result without a log is `NOT_RUN`.
- **VQUA-11** [SHOULD] With the `formal` profile, each assertion is proven or bounded-proven against assumptions of the other role, and each `cover` is shown reachable; the proof depth is recorded.
- **VQUA-12** [SHOULD] When an independent reference checker exists for the protocol (for example the Arm protocol assertions for AMBA), the self-test runs it alongside the VIP checker on the same traces; any disagreement is analysed and recorded as a VIP defect, a reference defect, or a specification ambiguity.

### 15.1 Three mandatory and complementary verification methods

- **VQUA-13** [MUST] Execute a standard-based verification suite per variant. An independent reviewer maps every in-scope normative clause to expected behavior, legal boundary cases and violations, including expected IDs and severity. Use standard vectors where available. Document the independent derivation otherwise. Compare observed outcomes against those expectations. Neither the DUT nor the VIP supplies the oracle. Inspection, generation and type checking alone cannot establish a simulation result.
- **VQUA-14** [MUST] Retain all self-tests, mutation and coverage obligations. A separately written behavioral counterpart may inject faults in self-test only. It cannot qualify as independent RTL or replace the standard-based checks.
- **VDUT-01** [MUST] Exercise every declared VIP role with at least one compatible, independently developed, pre-existing RTL implementation. Pin each approved DUT and document role, variant, observed traffic and unsupported combinations.
- **VDUT-02** [MUST NOT] Generate, rewrite or adapt RTL to supply a missing reference DUT. Reject AI-generated substitutes, loopback, stubs, transactors, behavioral models and sources of unknown independence. A harness may connect signals and report results without implementing DUT behavior.
- **VDUT-03** [MUST] Record repository origin, full Git revision, provenance, license, top, tracked RTL path, protocol revision, configuration, native regression and reviewer. Review the actual elaborated hierarchy and build inputs against the approved RTL.
- **VDUT-04** [MUST] Run the original DUT regression before integration. Keep its original acceptance criteria, pass log and build identity. A missing or failing baseline blocks use of that DUT.
- **VDUT-05** [MUST] Execute an actual simulator with the frozen VIP and approved, unmodified RTL. Record tool and version, command, exit status, build ID, configuration, seed, logs and results. Check both VIP observations and protocol outcomes. Disagreement is triaged against the standard. Never tune the VIP to accept nonconforming RTL.
- **VDUT-06** [MUST] Keep separate proof for standard verification, VIP self-test, DUT baseline and RTL integration. No reuse of a log across methods. A change to the approved source or evidence invalidates sign-off. Missing runs are `NOT_RUN`.
- **VDUT-07** [MUST] All three methods must pass for VIP-2, including change releases and externally adopted VIPs. A waiver, carried result or user decision cannot replace a method.
- **VDUT-08** [MUST] Block Gate 3 and release on incomplete or stale proof. Require qualification lint for generated layouts and project regression for external layouts. Reviewers must verify independence, simulator authenticity and the correspondence of logs to actual builds. Schema and hash checks alone cannot establish these facts.

## 16. Documentation and release

- **VDOC-01** [MUST] The README has these sections, in this order: Purpose and `spec_rev`; Quickstart (three steps, VAPI-01); Configuration table (knob, type, default, legal values, runtime-changeable); Interface and widths; Ports and transaction types; Check list (check ID, requirement, severity, owner); Coverage summary; Extension points; Error injection; Debug; Limitations; Compile and run.
- **VDOC-02** [MUST] The traceability report lists, for every requirement, its check, coverage item, sequence or injection, positive and negative tests, mutation result, and evidence state.
- **VDOC-03** [MUST] A specification change is handled by comparing `requirements.csv` between revisions; only added, changed, or affected items return to qualification.
- **VDOC-04** [MUST] A waiver carries a reason and a reviewer; a waived MUST check needs the user's explicit approval and appears in the release notes.
- **VDOC-05** [MUST] Release content: sources, README, CHANGELOG, `requirements.csv`, traceability report, qualification report, manifest with file hashes and the base version, release notes.
- **VDOC-06** [MUST NOT] Describe the VIP as "certified" or "compliant" without qualification. Standards bodies certify design IP and silicon, not VIP. State compliance as: "requirements X of `<standard>` revision Y are covered by checks and tests Z, passing on simulators S at version V".

### 16.1 Usability contract

- **VAPI-01** [MUST] Using the VIP takes three steps: (1) create `<tag>_cfg`, set `vif` and `role`; (2) set it in `uvm_config_db` for the agent path and create `<tag>_agent`; (3) optionally start a sequence. A VIP that needs more steps fails this rule.
- **VAPI-02** [MUST] `examples/quickstart` passes with no DUT-specific code; `examples/passive` shows observe-only use.
- **VAPI-03** [MUST] Every item implements `convert2string`; transactions are recorded for waveform viewing when `trace_en = 1`, and each agent instance can write its own transaction log file (one line per transfer, instance name in the file name).
- **VAPI-04** [MUST] The VIP pins `spec_rev` and a semantic version in the package and the CHANGELOG.
- **VAPI-05** [MUST] A person who has not seen the VIP runs the quickstart from the README alone before release; each question they ask is fixed in the README or the API.

## 17. Release gates

| Gate | Criteria |
|---|---|
| **VIP-0 Spec locked** | For design runs, Gate 0 research approved. Specification validated; 100% of the normative sentences of the standard classified (check, coverage, or `NONE:<reason>`); requirements reviewed by a non-implementer (VQUA-09); revision locked |
| **VIP-1 Functional** | `hdl/` lint clean without UVM; UVM tree compiles on the target simulator; quickstart passes; every MUST `SIG`/`SEQ`/`TXN` requirement has an implemented check; trace lint clean |
| **VIP-2 Qualified** | VQUA-13, VQUA-14 and VDUT-01 through VDUT-08 satisfied. All VQUA-01 to VQUA-07 tests pass; no check `UNPROVEN` (VQUA-06); coverage model of Section 10 closed except categorized exclusions; no `NOT_EXERCISED` check; no unexpected error in any log |
| **VIP-3 Release** | Multi-seed regression passes on all variants; first-time-user trial done (VAPI-05); independent review recorded; version and `spec_rev` tagged; release content complete (VDOC-05) |

## 18. Prohibited constructs

| ID | Prohibited | Use instead |
|---|---|---|
| VP-01 | `$display`, `$write`, `$finish` in UVM code outside the example top | `uvm_info`, `uvm_warning`, `uvm_error`, `uvm_fatal` |
| VP-02 | `new()` on a factory-registered type | `type_id::create` |
| VP-03 | `uvm_callback` as a VIP extension point; phase jumping. The report catcher of `vlsit_vip_expect_catcher` is self-test infrastructure and is permitted | Hook methods (VDRV-06), factory override, cfg knobs, item fields |
| VP-04 | `uvm_top.find`, `uvm_root` traversal, absolute-path `uvm_config_db` keys | TLM ports, cfg handle, relative paths |
| VP-05 | Hierarchical references into the DUT or another VIP instance | Virtual interface and cfg |
| VP-06 | Timed drive or sample outside a clocking block; a `#` delay in a driver or monitor | Clocking block events |
| VP-07 | Reading the interface in a constructor or a package-level variable | `uvm_config_db` in `build_phase` |
| VP-08 | `#` delay outside clock and reset generation in examples and self-test | Clocking blocks, event control |
| VP-09 | Magic numbers for protocol constants | Parameters, enums, cfg knobs |
| VP-10 | An always-true or empty assertion; a checker that reports nothing | VCHK-05, VCHK-12 |
| VP-11 | Demoting, catching, or ignoring errors globally | VQUA-04, VQUA-05 |
| VP-12 | `force`/`release` on DUT or interface signals | Driver through the clocking block |
| VP-13 | `$random`, manually seeded `$urandom`, randomization outside UVM seeding | `randomize()` under the simulator seed |
| VP-14 | Static or global mutable state shared between agent instances | Per-instance members |
| VP-15 | Commented-out code or TODO markers for MUST checks in a release | Remove; history stays in version control |
| VP-16 | Tab characters | Spaces |
| VP-17 | Protocol violation reported by the monitor, driver, or coverage | The owner of the rule (VARC-02, VARC-03) |
| VP-18 | A subscriber that modifies a received item without cloning it | `clone()` first (VMON-02) |

## 19. Comments

- **VCMT-01** [MUST] Every file, class, task, function, property, and covergroup has a short comment stating its purpose and the requirement IDs it implements; comment lines stay within 100 characters.
- **VCMT-02** [MUST] Interface and checker parameters carry the three parameter comment lines of RTL PAR-02.
- **VCMT-03** [MUST] Comments are kept in step with the code; a comment that contradicts the code is a defect.

## 20. Inputs and review checklist (guide Sections 13 and 14)

- **VINP-01** [MUST] The only input to VIP generation is a VIP specification in `VLSIT_ASIC_VIP_Specification_Template.md` that passes `validate_vip_spec.py`. The YAML of guide Section 13 is not an input; each of its keys maps to a template section in the table below.

| Guide Section 13 key | Template section |
|---|---|
| `vip.prefix`, `protocol_specification`, `specification_revision` | 1.1 Purpose and scope, 2.1 Normative references |
| `vip.supported_features`, `excluded_features`, `endpoint_roles`, `supported_modes` | 3.1 Roles, 3.2 Profiles, 3.3 Optional features |
| `interface.*` (signals, clocks, reset, timing) | 4.1 to 4.4 |
| `transactions.*` (fields, ordering, acceptance and completion) | 5.4 Transaction-level requirements, 6.1 Item fields, 6.4 Monitor |
| `behavior.*` (state transitions, back-pressure, reset abort, reconfiguration) | 5.3 Sequence and handshake, 5.6 Boundary analysis, 7.1 Configuration knobs |
| `behavior.fault_injection` | 6.3 Error injection |
| `checking.*` (requirements, rule IDs, coverage) | 5.2 to 5.5, 8 and 8.1 Check expressions, 9 Coverage |
| `delivery.*` (UVM version, tools, optional capabilities, examples) | 1.3 Target environment, 10 Sequences and compliance tests, 12 Deliverables (profiles of Section 14 of this file) |

- **VINP-02** [MUST] Gate 2 and Gate 4 reviews use this checklist; each line cites its rules and must be answered `PASS`, `FAIL`, `N/A` with proof, or `NOT_RUN`.

| # | Check | Rules |
|---|---|---|
| 1 | Every supported feature maps to a requirement, a check, a coverage item, and a test | VDOC-02, VQUA-01 |
| 2 | Role and active/passive are explicit and independent | VCFG-02, VAGT-01 |
| 3 | One cfg, one delivery path, documented ownership and runtime knobs | VCFG-01, VCFG-05, VCFG-06 |
| 4 | Monitor observes pins only and publishes new objects | VMON-01, VMON-02 |
| 5 | `item_done`, response, and reset behavior of the driver documented and tested | VDRV-02, VDRV-03 |
| 6 | Each rule has one owner; no duplicate reporting | VARC-02, VCHK-23 |
| 7 | Checks and coverage work in passive mode | VAGT-03, VQUA-07 |
| 8 | Every check proven by mutation and exercised (no vacuity) | VQUA-06, VCHK-07, VCHK-12 |
| 9 | Outstanding work, no traffic, and timeouts cannot pass silently | VLIF-04, VLIF-05, VCHK-22 |
| 10 | Packages compile once in the documented order | VPKG-01 to VPKG-03 |
| 11 | Quickstart and passive examples run; first-time-user trial done | VAPI-02, VAPI-05 |
| 12 | Results support every feature and tool claim | VRUL-04, VPKG-05, VQUA-10 |

## 21. Portable SystemVerilog subset (multi-simulator support)

Goal: one VIP source that compiles and runs unchanged on every common simulator (Synopsys VCS, Cadence Xcelium, Siemens Questa, Aldec Riviera-PRO, Verilator 5 with `--timing`) and passes the strict IEEE front end of slang. Simulators differ most in the newer and rarely used parts of IEEE 1800; the rules below keep the VIP inside the part that all of them implement in the same way. `sv_portability_lint.py` (run by `vip check-vip`) checks the rules marked *(lint)* and reports findings by rule ID.

### 21.1 Baseline and evidence

- **VPRT-01** [MUST] VIP source uses IEEE 1800-2017 only: no vendor language extension, no construct introduced after 1800-2017, no simulator-specific system task or option inside the source.
- **VPRT-02** [MUST] Portability gate of VIP-1: `hdl/` lints clean with Verilator `--lint-only -Wall` in simulation and `VLSIT_VIP_FORMAL` modes, the whole UVM tree type-checks clean with slang against the official UVM, and `sv_portability_lint.py` reports no MUST finding.
- **VPRT-03** [MUST] The release notes carry a tool matrix: for each simulator, its version and the status of compile, self-test, and coverage (`PASS`, `FAIL`, `NOT_RUN`). Functional coverage from a tool that does not collect covergroups is `NOT_RUN`, never `PASS`.
- **VPRT-04** [SHOULD] VIP-2 evidence comes from at least one event-driven simulator that supports UVM and functional coverage; VIP-3 from at least two simulators (VPKG-05).

### 21.2 Preprocessor, files, and scope

- **VPRT-10** [MUST] *(lint)* No simulator-detection macro (`VCS`, `INCA`, `XCELIUM`, `MODEL_TECH`, `QUESTA`, `VERILATOR`, `RIVIERA`, `ALDEC`, `SYNTHESIS`) is tested outside `base/vlsit_vip_tool_compat.svh`. Each entry in that file names the tool, the version, and the reason; it is empty when no workaround is needed.
- **VPRT-11** [MUST] *(lint)* No vendor system task or function in VIP source: `$fsdbDumpvars`, `$fsdbDumpfile`, `$vcdpluson`, `$vcdplusfile`, `$shm_open`, `$shm_probe`, `$recordvars`, `$get_initial_random_seed`, `$psprintf`, `$countbits` with non-standard arguments, or any other `$` name outside IEEE 1800-2017. Waveform dumping lives in the simulator scripts or in the example top behind a plusarg.
- **VPRT-12** [MUST] *(lint)* Nothing is declared in the compilation-unit scope (`$unit`): every `typedef`, `function`, `class`, `import`, and parameter sits inside a package, interface, or module. Class files (`.svh`) are included only inside their package (VFIL-02).
- **VPRT-13** [MUST] Every file that holds a design unit starts with `` `timescale 1ns/1ps ``; `timeunit` and `timeprecision` are not used.
- **VPRT-14** [MUST] *(lint)* No `` `pragma protect `` or encrypted region in VIP source; a VLSIT VIP ships readable source.
- **VPRT-15** [SHOULD] Macros take no default arguments and use only the `` ` `` `` `" `` `` `` `` `` operators already used by the base library; a macro body stays under 15 lines.

### 21.3 Constructs not used in VIP source

- **VPRT-20** [MUST NOT] *(lint)* Use these constructs, whose support differs between simulators or which do not belong in a VIP:

| Construct | Use instead |
|---|---|
| `program` blocks | Modules and classes; the UVM scheduler handles races through clocking blocks |
| `checker` ... `endchecker`, `let` | `interface` checker (VCHK-16), functions, macros of the base library |
| `randsequence`, `randcase` | Sequences with `rand` fields and constraints |
| `config`, `library`, `liblist`, `design`, `cell`, `instance`, `use` (configurations) | File lists |
| `alias`, `nettype`, `interconnect`, `specify`, `primitive` (UDP), `defparam` | Plain `logic` and parameters |
| `force`, `release`, `deposit`-style tasks | Drive through the clocking block (VP-12) |
| `bind` inside VIP source | Integration top or the `formal` profile wrapper binds the checker |
| `import "DPI-C"`, `export "DPI-C"`, `chandle` in core files | Pure SystemVerilog; a DPI need is a profile with its own C file and evidence |
| `interface class`, `implements` | Abstract `virtual class` with `pure virtual` methods |
| Covergroups declared in modules or interfaces | Covergroups in the coverage class (VCOV) |
| `##` cycle delay in class code | `repeat (n) @(vif.<cb>);` |
| `#0` delays, `wait (0)` | Event control on a clocking block or a named event |

### 21.4 SVA subset (pin-level checker)

- **VPRT-30** [MUST] *(lint)* A property has one clock (`@(posedge <clk>)`), one `disable iff`, and is built only from: boolean expressions, `|->`, `|=>`, `##n`, bounded `##[m:n]`, bounded consecutive repetition `[*m:n]`, `not`, `and`, `or`, and the system functions `$past` (with an explicit depth of at most 16), `$rose`, `$fell`, `$stable`, `$changed`, `$isunknown`, `$onehot`, `$onehot0`, `$countones`.
- **VPRT-31** [MUST NOT] *(lint)* Use in simulation checks: unbounded ranges (`##[n:$]`, `[*n:$]`, `[->]`, `[=]` without an upper bound), `s_eventually`, `eventually`, `s_always`, `nexttime`, `s_nexttime`, `until`, `s_until`, `until_with`, `accept_on`, `reject_on`, `sync_accept_on`, `sync_reject_on`, `strong`, `weak`, `first_match`, `intersect`, `within`, `throughout`, `.triggered`, `.matched`, `expect`, `restrict`, local variables in sequences or properties, recursive properties, or multi-clock sequences. Liveness uses a bounded check with `max_wait_cycles` (VCHK-14); unbounded forms are allowed only inside the `formal` profile.
- **VPRT-32** [MUST] Assertion action blocks contain only a counter increment and one report macro call (VCHK-02, VCHK-07); cover action blocks contain only a counter increment.
- **VPRT-33** [MUST] Immediate assertions are not used for protocol checks; they may check internal invariants of class code and report through `uvm_error`.

### 21.5 Constraints and randomization

- **VPRT-40** [MUST] `rand` members are integral scalars, enums, packed vectors, or dynamic arrays and queues of those whose size is constrained. Class handles, strings, `real`, and unpacked structs are not randomized.
- **VPRT-41** [MUST] Constraints use relational and equality operators, `inside`, implication `->`, `if`/`else`, and `foreach` over a size-constrained array. `dist` sets a distribution only; legality never depends on it. Constraints call no function.
- **VPRT-42** [SHOULD NOT] *(lint)* Use `solve ... before`, `randc` wider than 8 bits, or `soft` on a constraint that decides legality. A `soft` default for a knob is permitted.
- **VPRT-43** [MUST] Every `randomize()` and `std::randomize()` call checks its return value and reports a failure with `uvm_error`.

### 21.6 Coverage

- **VPRT-50** [MUST] Covergroups live in classes and use only: `option.per_instance`, `option.name`, `option.comment`, `option.goal`; `coverpoint` with value and range `bins`, `wildcard bins`, `illegal_bins`, `ignore_bins`; single-step transition bins `(a => b)`; `cross` with `binsof(...)` and `intersect`; and a `with function sample(...)` argument list.
- **VPRT-51** [MUST NOT] *(lint)* Use `type_option` assignments at runtime, bins with a `with` clause, transition bins with repetition (`[*n]`, `[->n]`, `[=n]`), `default sequence` bins, or a covergroup `iff` that reads a class member another thread changes in the same time step.
- **VPRT-52** [MUST] Coverage numbers are read from the simulator's coverage database or report; a VIP never computes its own coverage percentage for evidence.

### 21.7 Processes and timing

- **VPRT-60** [MUST] Concurrency uses `fork ... join`, `join_any`, and `join_none` with loops that end on a reset or a phase condition. `disable fork`, `wait fork`, and the `process` class are used only inside base library methods, so a simulator difference is fixed in one file.
- **VPRT-61** [MUST] Class code waits only on clocking-block events (`@(vif.<cb>)`), named events, `wait (<expression>)` on cfg flags maintained by the monitor, and `uvm_event` or TLM calls. A time delay appears only where VP-08 allows it and is written with a unit (`#(n * 1ns)`).
- **VPRT-62** [MUST] A clocking block declares its skews once with `default input #1step output #1` (or the protocol's own values); signals of one clocking block are driven only through it (VIFC-03).

### 21.8 Classes, types, and identifiers

- **VPRT-70** [MUST] Parameterized classes appear only in the base library. Protocol classes are not parameterized; widths come from macros (VIFC-08).
- **VPRT-71** [MUST] No class is declared inside another class, a function, or `$unit`; `typedef class` forward declarations are allowed.
- **VPRT-72** [MUST] *(lint)* No identifier is a keyword of IEEE 1800-2005, -2009, -2012, or -2017, or a configuration keyword, even where an older tool would accept it: for example `checker`, `let`, `global`, `untyped`, `soft`, `restrict`, `eventually`, `nexttime`, `until`, `strong`, `weak`, `implements`, `interconnect`, `nettype`, `config`, `library`, `cell`, `design`, `instance`, `use`, `table`.
- **VPRT-73** [SHOULD NOT] *(lint)* Format with `%p` in messages; print fields explicitly in `convert2string` (`%0d`, `%0h`, `%s`, `%0t`, `%b`).
- **VPRT-74** [MUST] Interface ports are scalar or packed 4-state `logic`; unpacked structs, unions, `real`, and `string` do not cross a module or interface port.
- **VPRT-75** [MUST] Associative arrays use `int`, `int unsigned`, or `string` keys only; `[*]` wildcard indexes are not used.

## 22. Mapping from v1

| v1 | v2 | Change |
|---|---|---|
| VFIL-01 | VFIL-02 | Same |
| VFIL-02 | VFIL-04 | Adds `spec_rev`, removes AI Flow Page |
| VFIL-03 | VFIL-01 | Layout renamed for readability: `rtl_if/` to `hdl/`, `qual/` to `selftest/`, `example/` to `examples/`, `filelist/` to `sim/`, README and CHANGELOG at the root, `doc/` removed (reports are generated) |
| VFIL-04, 05, 06 | VFIL-05, 06, 04 | Same |
| VNAM-01 to 08 | VNAM-01 to 08 | Class names shortened: `<tag>_agent_cfg` to `<tag>_cfg`, `<tag>_agent_cov` to `<tag>_coverage`; tests `qual_*` to `st_*` |
| VIFC-01 | VIFC-01, VIFC-08 | Width strategy separated; max-width added as VIFC-09 |
| VIFC-04 to 09 | VIFC-03 to 07, 10 | Same; X policy now a cfg knob |
| VCHK-01 to 11 | VCHK-01 to 16 | Adds per-check summary and `NOT_EXERCISED` (VCHK-07), X check (VCHK-13), REC severity (VCHK-04) |
| (CLASS checks in monitor) | VCHK-20 to 23 | New `<tag>_txn_checker`; monitor no longer checks |
| VUVM-01 | VLIF-02 | Adds `check_phase` |
| VUVM-02, 03 | VEXT-01, VEXT-05 | Same |
| VCFG-01 to 05 | VCFG-01 to 07 | `if_mode` renamed `role`; adds `validate()`, ownership, runtime knobs |
| VAGT, VDRV, VMON, VSEQ | Section 8 | Adds `item_done` meaning, reactive path, hook methods, ownership, outstanding count |
| VCOV-01, 02 | VCOV-01 to 06 | Minimum coverage model |
| VAPI-01 to 07 | VAPI-01 to 05, VDOC-01 | README section order fixed |
| VQUA-01 to 08 | VQUA-01 to 11 | Adds checker mutation (VQUA-06), mandatory topic tests (VQUA-07), formal (VQUA-11) |
| VDOC-01 to 04 | VDOC-01 to 05 | Adds CHANGELOG and base version |
| VP-01 to 16 | VP-01 to 18 | Adds VP-17, VP-18 |
| Section 11 gates | Section 17 | VIP-0 needs normative classification; VIP-2 needs mutation and no vacuity |
| VCMT-01 to 03 | VCMT-01 to 03 | Same |
| (none) | VPRT-01 to 75 | New: portable SystemVerilog subset for multi-simulator support, checked by `sv_portability_lint.py` |
