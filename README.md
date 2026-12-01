# VLSIT ASIC VIP Design AI Flow / Quy trình AI thiết kế VIP cho ASIC

Skills for Claude Code and Codex CLI that turn a protocol or standard specification into a qualified, documented, easy-to-use SystemVerilog/UVM Verification IP (VIP), and keep the VIP alive afterwards: recover a specification from existing VIP code, fix VIP bugs, and add features. Every VIP follows the **VLSIT VIP Design Rules v2**: one readable layout, checks that must prove they can fail, and portable SystemVerilog that runs on every common simulator.

Bộ skill cho Claude Code và Codex CLI, biến spec của giao thức hoặc standard thành Verification IP (VIP) SystemVerilog/UVM đã qualify, có tài liệu và dễ dùng; sau đó duy trì VIP: dựng spec từ code VIP có sẵn, sửa lỗi, thêm tính năng. Mọi VIP tuân theo **VLSIT VIP Design Rules v2**: một cấu trúc dễ đọc, mỗi check phải chứng minh bắt được lỗi, và SystemVerilog portable chạy trên mọi simulator phổ biến.

## Contents / Mục lục

1. [Why this flow](#1-why-this-flow--vì-sao-có-flow-này)
2. [Quick start: build the APB VIP step by step](#2-quick-start-build-the-apb-vip-step-by-step--hướng-dẫn-từng-bước-với-ví-dụ-apb)
3. [Ask the agent](#3-ask-the-agent--giao-việc-cho-agent)
4. [Flow and modes](#4-flow-and-modes--quy-trình-và-các-chế-độ)
5. [The generated VIP and how to use it](#5-the-generated-vip-and-how-to-use-it--vip-được-sinh-ra-và-cách-dùng)
6. [Design rules v2: guideline with examples](#6-design-rules-v2-guideline-with-examples--rule-v2-hướng-dẫn-kèm-ví-dụ)
7. [Change runs: reverse, bugfix, feature](#7-change-runs-reverse-bugfix-feature--chạy-thay-đổi)
8. [Reference](#8-reference--tra-cứu): `vip` command, skills, setup, input specification, repository layout
9. [Verification status and limitations](#9-verification-status-and-limitations--trạng-thái-kiểm-chứng-và-hạn-chế)

## 1. Why this flow / Vì sao có flow này

The process is built from published protocol-VIP and checker-IP practice and from a study of commercial VIP ([build process](docs/VLSIT_VIP_Build_Process.md), [research evidence](docs/VIP_Research_Evidence.md), [commercial VIP research](docs/VIP_Commercial_Research.md), [flow plan v2](docs/VLSIT_VIP_Flow_Plan_v2.md)).

| # | Principle / Nguyên tắc | What it prevents / Tránh được gì |
|---|---|---|
| 1 | **Protocol specification first**, every requirement with a clause reference, reviewed by someone other than the implementer. / Requirement lấy từ chuẩn, người khác review. | A missing check that nobody notices |
| 2 | **One input format**: a markdown specification in [the template](spec_template/VLSIT_ASIC_VIP_Specification_Template.md); a validator rejects anything else. / Một định dạng đầu vào. | Ambiguous, untraceable input |
| 3 | **The property is reviewed before it runs**: check expressions live in the specification and are approved at Gate 1; the generator turns them into SVA. / Biểu thức check được duyệt trước khi thành SVA. | A wrong assertion that looks right in code |
| 4 | **Traceability**: requirement → check → coverage → stimulus → positive, negative, mutation test → result. / Truy vết đầy đủ. | Claims without evidence |
| 5 | **The VIP is a design under test**, qualified against an independent counterpart. / VIP được kiểm như một DUT. | Two VIP sides sharing the same misunderstanding |
| 6 | **Every check proves it can fail**: a negative test re-run with its check waived must fail (mutation); checks never exercised are reported `NOT_EXERCISED`. / Mỗi check phải chứng minh bắt được lỗi. | A green regression that checks nothing |
| 7 | **One source, every simulator**: a portable SystemVerilog subset, checked by `sv_portability_lint.py`. / Một bộ nguồn cho mọi simulator. | Vendor lock-in, `ifdef` forests |
| 8 | **Easy to read**: one layout, one cfg, three integration steps, one README. / Dễ đọc, dễ dùng. | A VIP only its author can use |
| 9 | **Evidence, not claims**: `PASS` only with a log; a run that did not happen is `NOT_RUN`. / Chỉ PASS khi có log. | Fabricated results |
| 10 | **Four sign-off gates owned by the user**. / Bốn gate do người dùng duyệt. | The agent deciding for you |

## 2. Quick start: build the APB VIP step by step / Hướng dẫn từng bước với ví dụ APB

Every command and output below was run on 2026-12-01 with the APB example of this repository ([examples/apb/APB_VIP_Specification.md](examples/apb/APB_VIP_Specification.md)). The agent normally runs these commands for you (Section 3); running them yourself shows what each stage does. / Mọi lệnh và output dưới đây đã chạy thật với ví dụ APB. Thông thường agent chạy giúp bạn; tự chạy giúp hiểu từng stage.

### Step 0. Setup / Chuẩn bị

Python 3.11 or later is required. slang, Verilator, and the Accellera UVM library are optional but give the compile evidence of VIP-1 (details in [Section 8.3](#83-setup--cài-đặt-môi-trường)).

`vip` is short for the run-aware command `python scripts/vip.py` inside any skill folder. Define it once per shell:

```bash
# Linux / macOS (bash)
alias vip='python3 .claude/skills/vlsit-vip-flow/scripts/vip.py'
export PATH="/opt/oss-cad-suite/bin:$PATH"          # slang and Verilator, if installed there
```

```powershell
# Windows (PowerShell)
function vip { python .claude\skills\vlsit-vip-flow\scripts\vip.py @args }
$env:PATH = "C:\Tools\oss-cad-suite\bin;C:\Tools\oss-cad-suite\lib;$env:PATH"
```

Check the tools and the repository:

```text
$ python shared/scripts/check_env.py --uvm-home C:/Tools/uvm-core
python     3.12.10
slang      slang version 12.0.0+545f88b2e
verilator  Verilator 5.053 devel rev v5.052-352-gc265bd444 (mod)
uvm        Accellera:1800.2:UVM:2020.3.1 at C:\Tools\uvm-core

$ python scripts/selftest.py --uvm-home C:/Tools/uvm-core
...
47 passed, 0 failed, 0 skipped
```

No UVM yet? `python shared/scripts/check_env.py --install-uvm <DIR>` clones the pinned Accellera release.

### Step 1. Validate the specification (S0–S1) / Kiểm spec đầu vào

```text
$ vip validate examples/apb/APB_VIP_Specification.md
VIP specification validation: examples\apb\APB_VIP_Specification.md
  summary: 0 error(s), 0 warning(s)
```

Starting from a standard instead of a finished specification? `vip scaffold apb --title "APB VIP" --standard "IHI 0024C" -o apb_vip_spec.md` pre-fills every rule-driven table, and the `vlsit-vip-spec-intake` skill extracts the requirements. / Nếu chỉ có chuẩn: `vip scaffold` điền sẵn các bảng theo rule, skill spec-intake trích requirement.

### Step 2. Start a run and record the settings / Mở run và ghi cấu hình

```text
$ vip init ./runs apb examples/apb/APB_VIP_Specification.md
./runs/apb_vip_run_001

$ vip set author="Nguyen Van A" project=DemoSoC reviewer="Tran Thi B" profile=PROF-01 uvm_home=C:/Tools/uvm-core
ok

$ vip next
apb_vip_run_001  new  stage S1
next: complete the specification, validate, get Gate 1
run : vip validate ; vip query todo ; (user APPROVE) vip gate G1 APPROVED --by <NAME>
```

A run is a numbered directory (`01_spec/` … `06_release/`, `vip_state.json`); nothing is ever overwritten. Gates block the next stage until you approve:

```text
$ vip stage S2
blocked: G1 is PENDING (specification approval (VIP-0))

$ vip gate G1 APPROVED --by "Tran Thi B"
G1 APPROVED
```

### Step 3. Verification plan (S2) / Kế hoạch kiểm chứng

```text
$ vip plan
planned 15 requirement(s), 9 check(s); 0 gap(s); output in <run>/02_plan

$ vip lint plan
VIP trace lint (plan): <run>/02_plan\requirements.csv
  summary: 0 error(s), 0 warning(s)
```

`requirements.csv` is the single source of truth: each requirement gets its check ID, coverage ID, sequence or injection, and the names of its positive and negative tests.

### Step 4. Architecture (S3) and Gate 2 / Kiến trúc và Gate 2

```text
$ vip config
wrote <run>/03_arch\vip_config.json: 12 signal(s), 9 check(s), 28 test(s), 14 coverage item(s)
```

The 28 self-tests are 9 positive, 9 negative, 5 capability, and 5 topic tests (passive, two instances, X on idle payload, reset mid-transfer, double fault). Write `03_arch/vip_arch.md` (the architect skill drafts it from [the template](.claude/skills/vlsit-vip-architect/references/vip_arch_template.md)), review it together with the plan, then approve: `vip gate G2 APPROVED --by "<NAME>"`.

### Step 5. Generate and implement (S4) until VIP-1 / Sinh code và hoàn thiện đến VIP-1

```text
$ vip gen
S4 prerequisites satisfied
generated 81 file(s) in <run>/04_vip\apb_vip
  checks: 9, tests: 28, coverage items: 14
```

All 9 APB assertions are complete because the specification gives their expressions (Section 8.1). Example: the row `VREQ-APB-0001 | NEXT | psel && !(penable && pready) | !psel OR $stable(paddr)` becomes

```systemverilog
`VLSIT_VIP_CHK_ERR(APB_ERRM_PADDR_STABLE, M, "VREQ-APB-0001 REF-001 \"Operating states: SETUP and ACCESS\"", "paddr changed before the transfer completed",
  (psel && !(penable && pready)) |=> (!psel || $stable(paddr)),
  psel && !(penable && pready))
```

What is left needs protocol understanding. `vip worklist` lists only those stubs, with their context, so neither you nor the agent reads the whole tree:

```text
$ vip worklist --n 5
45 stub(s) remain; by kind: mon 1, drv 2, seq 5, cov 6, test 28, other 3
mon   MON-001  uvm/apb_monitor.svh:30
drv   apb_driver_device  uvm/apb_driver_device.svh:34
drv   apb_driver_host  uvm/apb_driver_host.svh:37
seq   CAP-004  uvm/seq/apb_strobe_seq.svh:19  | Write with any strobe pattern (role M, knobs none, requirements VREQ-APB-0013)
seq   CAP-005  uvm/seq/apb_prot_seq.svh:19  | Transfer with any protection value (role M, knobs default_prot, requirements VREQ-APB-0014)
```

Order of work: monitor → host driver → device driver → sequences → coverage (patterns in the [implementation guide](.claude/skills/vlsit-vip-generator/references/implementation_guide.md)). After each group run the VIP-1 checks:

```text
$ vip check-vip
portability    PASS    0 error(s), 0 warning(s) [sv_portability_lint]
lint sim       PASS    0 finding(s) [Verilator 5.053 devel]
lint formal    PASS    0 finding(s) [Verilator 5.053 devel]
uvm quickstart PASS    0 error(s), 0 VIP warning(s) [slang 12.0.0+545f88b2e + UVM 2020.3.1]
uvm passive    PASS    0 error(s), 0 VIP warning(s) [slang 12.0.0+545f88b2e + UVM 2020.3.1]
uvm selftest   PASS    0 error(s), 0 VIP warning(s) [slang 12.0.0+545f88b2e + UVM 2020.3.1]

$ vip lint impl
  WARN  IM-09: 45 VIP_TODO stub(s) remain: CAP-004, CAP-005, COV_APB_0004, ...
  summary: 0 error(s), 7 warning(s)
```

VIP-1 holds when `check-vip` passes, every MUST check is implemented, and `vip lint impl` has no error. `check-vip` is a lint and a type-check, not a simulation. / VIP-1 đạt khi check-vip PASS, mọi check MUST đã cài, lint impl không lỗi. Đây là lint và type-check, chưa phải mô phỏng.

### Step 6. Qualify the VIP (S5) and Gate 3 / Kiểm chứng VIP và Gate 3

```text
$ vip qual-init
wrote <run>/05_qual\qual_evidence.json: 74 entries for 2 variant(s), all NOT_RUN
```

74 entries = (9 pos + 9 neg + 5 cap + 5 topic + 9 mutation) × 2 variants of profile PROF-01 (VAR-01: 32-bit address and data; VAR-02: 12-bit address, 8-bit data). Implement the counterpart stimulus tasks (`vip worklist --kind test`), give your simulator commands once, then run:

```text
vip check-vip --record                      # portability, lint, compile evidence
vip set build_cmd="xrun -elaborate -uvm -f {vipdir}/sim/selftest.f {defines} -top apb_st_tb_top -xmlibdirname {builddir}/xm" \
        run_cmd="xrun -R -xmlibdirname {builddir}/xm +UVM_TESTNAME={test} -svseed {seed}" seeds=3
vip qual-run                                # one log per test x variant x seed
vip qual-collect                            # PASS only from logs
vip lint qual                               # must exit 0 before Gate 3
```

The simulator commands are illustrative; confirm the flags for your tool. What the runner and the collector do for you:

| Entry kind | How it runs | PASS when |
|---|---|---|
| `pos` | Legal traffic at the boundary | No error, result line `status=PASS` |
| `neg` | Exactly one violation | Exactly one error with the check ID, declared beforehand |
| `cap`, `topic` | Capability or topic scenario | As declared in `selftest/regression.list` |
| `mut` (mutation) | The `neg` test again with `+VLSIT_MUTATE=<CHECK_ID>`, which waives the check | The test now **fails** with the expected error missing. If it still passes, the check is `UNPROVEN` and Gate 3 is blocked |

Then merge coverage, triage every failure (VIP, test, counterpart, specification, or environment defect), write `qualification_report.md`, and approve Gate 3. / Mutation: chạy lại test âm với check bị tắt; nếu test vẫn PASS thì check đó chưa được chứng minh (`UNPROVEN`).

### Step 7. Package and release (S6–S7) / Đóng gói và phát hành

Complete `README.md` of the VIP (the generator writes its 12 sections in the VDOC-01 order), let a person who has not seen the VIP run the quickstart from the README alone, then `vip manifest` and `vip lint release`, write the release notes with the tool matrix (simulator, version, status of compile, self-test, coverage), and approve Gate 4. Never call the VIP "certified" (VDOC-06): state which requirements of which revision pass on which simulators.

## 3. Ask the agent / Giao việc cho agent

Invoke a skill by name: Claude Code `/vlsit-vip-flow ...`, Codex CLI `$vlsit-vip-flow ...`. The agent runs the commands of Section 2, writes the protocol-specific code, and stops at every gate for your decision.

```text
/vlsit-vip-flow Build a VIP from specs/apb_vip_spec.md. Output root: ./runs. Project: DemoSoC.
Author: Nguyen Van A. Reviewer: Tran Thi B. Simulator: Xcelium 24.03. Stop at each gate for my approval.

/vlsit-vip-spec-intake Convert docs/IHI0024C.pdf (AMBA APB, revision C) into a VIP specification.
Roles: host and device. Profile: APB4 with PPROT and PSTRB. Output: specs/apb_vip_spec.md.

/vlsit-vip-code-analyzer Analyze the VIP code in ip/axi_vip and write its specification.
Tag: axi. Standard: ARM IHI 0022E. Output root: ./runs.

/vlsit-vip-bugfix Fix this defect in runs/apb_vip_run_003: APB_ERRS_PSLVERR_LOW fires on a legal
error response in the last cycle. Write the regression test first.

/vlsit-vip-feature Add to the VIP of runs/apb_vip_run_003: flag penable while psel is low as a MUST check.
Stop at each gate for my approval.
```

At a gate the agent asks a closed question, for example: *"Do you approve the qualification evidence version 1, including variants VAR-01 and VAR-02, seeds 3, and the waivers listed? Reply APPROVE, REVISE, or STOP."* Approval is recorded only after your explicit APPROVE; a changed artifact reopens the gate.

## 4. Flow and modes / Quy trình và các chế độ

One command, `vip init`, starts a run in one of four modes; every mode uses the same run directory, the same `vip` command, the same gates, and the same evidence rules.

```mermaid
flowchart LR
    STD["Standard or<br/>VIP specification"] --> NEW["<b>new</b> run<br/>S0 to S7"]
    CODE["Existing VIP code<br/>no or stale spec"] --> REV["<b>reverse</b> run<br/>code to spec"]
    NEW -->|"Gate 4: release"| BASE[("BASE RUN<br/>spec + VIP tree<br/>+ evidence")]
    REV -->|"Gate 1 + vip adopt"| BASE
    BASE --> BUG["<b>bugfix</b> run<br/>patch release"]
    BASE --> FEAT["<b>feature</b> run<br/>minor release"]
    BUG -->|"Gate 4"| BASE
    FEAT -->|"Gate 4"| BASE
    REQ["User requirement"] --> FEAT
    DEF["Defect report"] --> BUG
```

| You have | Mode | Skill | Command | Result |
|---|---|---|---|---|
| A standard or a VIP specification | `new` | S0 to S7 stage skills | `vip init <root> <tag> <spec.md>` | A qualified, released VIP |
| VIP code, no specification | `reverse` | `vlsit-vip-code-analyzer` | `vip init <root> <tag> --mode reverse --code <dir>` | An as-built specification (Gate 1) and the code adopted as a base |
| A finished VIP and a defect | `bugfix` | `vlsit-vip-bugfix` | `vip init <root> <tag> --mode bugfix --base-run <run>` | A patch release; only touched traces re-run |
| A finished VIP and a new requirement | `feature` | `vlsit-vip-feature` | `vip init <root> <tag> --mode feature --base-run <run>` | A minor release; delta, port, selective re-qualification |

### New VIP: stages and gates / VIP mới: stage và gate

```mermaid
flowchart TD
    A["S0-S1 intake<br/>standard to spec<br/>vlsit-vip-spec-intake"] --> G1{{"Gate 1<br/>specification"}}
    G1 --> B["S2 vPlan and traceability<br/>vlsit-vip-vplan"]
    B --> C["S3 architecture and API<br/>vlsit-vip-architect"]
    C --> G2{{"Gate 2<br/>plan + architecture"}}
    G2 --> D["S4 generate and implement<br/>vlsit-vip-generator"]
    D --> V["VIP-1 automatic check<br/>portability, lint, UVM type-check"]
    V --> E["S5 self-test: pos, neg, cap,<br/>topic, mutation, coverage<br/>vlsit-vip-qualifier"]
    E --> G3{{"Gate 3<br/>evidence"}}
    G3 --> F["S6-S7 package, trial, release<br/>vlsit-vip-release"]
    F --> G4{{"Gate 4<br/>release"}}
```

| Stage | Skill | You get | Exit check |
|---|---|---|---|
| S0, S1 | `vlsit-vip-spec-intake` | validated `<tag>_vip_spec.md`, extraction report, every normative sentence classified | **Gate 1** (VIP-0) |
| S2 | `vlsit-vip-vplan` | `requirements.csv`, `vplan.md`, trace tables | `vip lint plan` |
| S3 | `vlsit-vip-architect` | `vip_config.json`, `vip_arch.md` | **Gate 2** |
| S4 | `vlsit-vip-generator` | the `<tag>_vip/` tree, implemented | **VIP-1**: `vip check-vip`, `vip lint impl` |
| S5 | `vlsit-vip-qualifier` | evidence matrix, logs, mutation results, coverage, qualification report | **Gate 3** (VIP-2) |
| S6, S7 | `vlsit-vip-release` | completed README, trial record, manifest, release notes with tool matrix | **Gate 4** (VIP-3) |
| all | `vlsit-vip-flow` | run directory and state; routes stages and modes | enforces every gate |

Gate criteria (rule Section 17):

| Gate | Criteria |
|---|---|
| VIP-0 spec locked | Specification validated; all normative sentences classified; requirements reviewed by a non-implementer |
| VIP-1 functional | `hdl/` lint clean without UVM; UVM tree compiles; quickstart builds; every MUST check implemented; portability lint clean |
| VIP-2 qualified | All pos, neg, cap, and topic tests pass; no `UNPROVEN` mutation; no `NOT_EXERCISED` check; coverage closed except categorized exclusions |
| VIP-3 release | Multi-seed regression on all variants; first-time-user trial; independent review; version and `spec_rev` tagged; tool matrix |

## 5. The generated VIP and how to use it / VIP được sinh ra và cách dùng

The full explanation with figures is in [docs/VLSIT_VIP_Structure_v2.md](docs/VLSIT_VIP_Structure_v2.md). The APB tree generated in Step 5:

```text
apb_vip/
|-- README.md, CHANGELOG.md     start here
|-- spec/                       apb_vip_spec.md, requirements.csv, vip_config.json, decisions.md
|-- hdl/                        UVM-free: apb_defines.svh, apb_chk_pkg.sv, apb_checker.sv, apb_if.sv
|-- uvm/                        apb_vip_pkg.sv, apb_cfg.svh, apb_item.svh, apb_monitor.svh,
|   |                           apb_driver_host.svh, apb_driver_device.svh, apb_coverage.svh, apb_agent.svh
|   |                           (+ apb_txn_checker.svh when the specification has CLASS checks)
|   `-- seq/                    apb_base_seq.svh, apb_error_seq.svh, one sequence per capability
|-- base/                       vlsit_vip_base_pkg 2.0.0 (shared by every VLSIT VIP)
|-- selftest/                   counterpart, base test, tests/st_*.svh (28), regression.list
|-- examples/                   quickstart/ (host to device, no DUT), passive/ (observe only)
`-- sim/                        apb_vip.f, apb_vip_lint.f, quickstart.f, passive.f, selftest.f, run.py
```

**Who checks what** (rule VARC-02): signal and handshake rules are SVA in `hdl/apb_checker.sv`; transaction rules (ordering, IDs, outstanding) are in `uvm/<tag>_txn_checker.svh`; option combinations are rejected by `cfg.validate()`; end-to-end data belongs to your scoreboard. The monitor, drivers, and coverage never report a protocol violation.

**Use it in three steps** (VAPI-01):

```systemverilog
import apb_vip_pkg::*;

apb_cfg cfg = apb_cfg::type_id::create("cfg");          // 1. cfg, interface, role
cfg.vif  = vif;
cfg.role = VIP_HOST;                                     //    VIP_DEVICE, or is_active = 0 for passive
uvm_config_db #(apb_cfg)::set(this, "agent", "cfg", cfg); // 2. set it and create the agent
agent = apb_agent::type_id::create("agent", this);
seq = apb_base_seq::type_id::create("seq");              // 3. optional: start a sequence
seq.start(agent.sequencer);
```

**Change behavior without editing VIP source:**

| You want | Do |
|---|---|
| Another bus width | `+define+APB_VIP_ADDR_W=16 +define+APB_VIP_DATA_W=16` at compile time |
| Faster debug | `cfg.zero_delays = 1` |
| Expose a DUT that samples payload too early | `cfg.idle_value = VIP_IDLE_X` (default) |
| Waive one check, with a reason | `cfg.waive("APB_RECS_PSLVERR_LOW_IDLE", "DEC-003: legacy device")` |
| Disable a group | `cfg.rec_en = 0`, `cfg.xchk_en = 0`, `cfg.eot_chk_en = 0` (a warning is printed) |
| Remove the checker entirely | `+define+APB_VIP_CHK_OFF` |
| Inject one violation | `start_item(it); void'(it.randomize() with { inj_kind == APB_INJ_<NAME>; }); finish_item(it);` or `apb_error_seq` |
| Add behavior | Subclass the driver and override `pre_drive(item)` / `post_drive(item)`, then a factory override; or subscribe to `agent.ap` |
| A transaction log | `cfg.trace_en = 1` writes `<agent path>.trace.log` |

**Reading a failure.** A violation reports with the check ID as message ID and the requirement and clause in the text (VCHK-02), for example:

```text
UVM_ERROR hdl/apb_checker.sv(71) @ 1250: reporter [APB_ERRM_PADDR_STABLE] VREQ-APB-0001 REF-001 "Operating states: SETUP and ACCESS" paddr changed before the transfer completed
```

At the end of the test each check prints one summary line (VCHK-07). A check whose antecedent never occurred did not test anything:

```text
UVM_INFO @ 9850: [VLSIT_VIP_CHK_SUMMARY] check=APB_ERRM_PADDR_STABLE fired=0 antecedent=412 state=ACTIVE
UVM_INFO @ 9850: [VLSIT_VIP_CHK_SUMMARY] check=APB_RECS_PSLVERR_LOW_IDLE fired=0 antecedent=0 state=NOT_EXERCISED
```

The two log lines show the format the generated code produces; the times and counts are illustrative, because no simulation was run in this repository (Section 9).

## 6. Design rules v2: guideline with examples / Rule v2: hướng dẫn kèm ví dụ

The rules are in [spec_template/VLSIT_VIP_Design_Rule.md](spec_template/VLSIT_VIP_Design_Rule.md): 196 rules, each **MUST**, **SHOULD**, or **MAY**. A SHOULD deviation needs a record in `spec/decisions.md`; a MUST is never waived, the specification changes instead. Read only the groups you touch:

```text
$ vip rules VPRT-10
- **VPRT-10** [MUST] *(lint)* No simulator-detection macro (`VCS`, `INCA`, `XCELIUM`, `MODEL_TECH`, `QUESTA`,
  `VERILATOR`, `RIVIERA`, `ALDEC`, `SYNTHESIS`) is tested outside `base/vlsit_vip_tool_compat.svh`. ...

$ vip rules VCHK VQUA          # whole groups
```

| Prefix | Topic / Chủ đề | Example rule |
|---|---|---|
| VRUL | How to apply the rules | VRUL-04: a missing tool or log is `NOT_RUN`, never `PASS` |
| VSCP, VARC | Scope, layers, check ownership | VARC-02: SIG/SEQ rules in SVA, TXN rules in the txn checker |
| VFIL, VNAM | Files, layout, naming | VNAM-06: `<TAG>_ERRM_PADDR_STABLE` = MUST rule, host side |
| VIFC | Interface, timing, widths | VIFC-10: payload is X while the qualifier is inactive |
| VITM, VCFG | Transaction item, configuration | VCFG-02: `role` and `is_active` are independent |
| VAGT, VDRV, VMON, VSEQ | Agent, driver, monitor, sequences | VDRV-03: reset at any cycle abandons the item and recovers |
| VCHK | Checkers | VCHK-12: every assertion has a cover of its antecedent |
| VCOV | Coverage | VCOV-03: reset × state, outstanding 0/1/max, transitions, injections |
| VEXT, VLIF, VPKG | Reuse, lifecycle, packaging | VLIF-05: a test that observes no transfer fails |
| VOPT | Optional profiles | `ral`, `env`, `suite`, `formal`, `trace`, `ipxact` |
| VQUA | Self-test | VQUA-06: checker mutation must kill every check |
| VDOC, VAPI | Documentation, usability | VAPI-01: three integration steps |
| VP | Prohibited constructs | VP-03: no `uvm_callback`; use hook methods and the factory |
| VCMT, VINP | Comments, inputs, review checklist | VINP-02: Gate 2 and Gate 4 checklist |
| VPRT | **Portable SystemVerilog subset** | VPRT-31: no unbounded SVA in simulation checks |

### Portable SystemVerilog: do and don't / Viết SystemVerilog portable

The VIP must compile and run unchanged on VCS, Xcelium, Questa, Riviera-PRO, and Verilator 5 (rule Section 21). The common cases:

| Don't (portability risk) | Do (portable) | Rule |
|---|---|---|
| `` `ifdef VCS `` ... `` `endif `` in VIP code | One documented workaround in `base/vlsit_vip_tool_compat.svh`, or none | VPRT-10 |
| `$fsdbDumpvars;` `$psprintf(...)` | Dump in the simulator script; `$sformatf(...)` | VPRT-11 |
| `program` block, `checker ... endchecker`, `let` | Module or class; `interface` checker; function or macro | VPRT-20 |
| `##2;` inside a class | `repeat (2) @(cfg.vif.host_cb);` | VPRT-20 |
| `a \|-> s_eventually b` | `a \|-> ##[1:MAX_WAIT] b` with a `max_wait_cycles` knob | VPRT-31, VCHK-14 |
| `$past(x, 32)` | `$past(x, n)` with n ≤ 16, or a counter | VPRT-30 |
| `rand my_obj o;` (randomized handle) | `rand` integral fields, enums, packed vectors, size-constrained arrays | VPRT-40 |
| Legality that depends on `dist` or `solve ... before` | `inside`, relations, `->`; `dist` only shapes the distribution | VPRT-41, VPRT-42 |
| `bins b[] = {[0:15]} with (item % 2)` | Explicit value or range bins | VPRT-51 |
| `disable fork;` in a protocol driver | Use the base class run loop; process control stays in `base/` | VPRT-60 |
| `int config;` `logic design;` | Never use a keyword of any IEEE 1800 revision as a name | VPRT-72 |
| `$sformatf("%p", item)` | Print fields explicitly in `convert2string` | VPRT-73 |

`vip check-vip` runs the portability lint first. On a deliberately bad file it reports:

```text
$ python shared/scripts/sv_portability_lint.py bad_dir --full
ERROR VPRT-10 bad_dir/hdl/bad.sv:4: simulator-detection macro outside base/vlsit_vip_tool_compat.svh
ERROR VPRT-11 bad_dir/hdl/bad.sv:3: vendor or non-standard system task $fsdbDumpvars
ERROR VPRT-20 bad_dir/hdl/bad.sv:2: program block is outside the portable subset
ERROR VPRT-31 bad_dir/hdl/bad.sv:6: SVA form 's_eventually' is not in the portable subset
portability: 1 file(s), 4 error(s), 0 warning(s)
```

The lint is lexical; it does not replace compiling on each simulator of the release tool matrix (VPRT-03).

## 7. Change runs: reverse, bugfix, feature / Chạy thay đổi

**Reverse** (existing VIP code, no specification):

```text
vip init ./runs axi --mode reverse --code ip/axi_vip
vip inventory                 # lexical scan: interface, assertions, classes by role, config, messages
vip from-code --title "AXI4 VIP" --standard "ARM IHI 0022E"
vip verify-code               # every CODE pointer still points at the code
# review each UNVERIFIED cell against the standard; Gate 1 is refused while one remains
vip adopt                     # the code becomes the base tree (layout external)
```

**Bugfix** (test first, selective re-qualification):

```text
vip init ./runs apb --mode bugfix --base-run runs/apb_vip_run_001
vip bug new --title "pstrb message" --symptom "wrong message" --severity minor --req VREQ-APB-0004
vip bug set BUG-001 class=vip status=analyzed
vip bug set BUG-001 files=hdl/apb_checker.sv status=planned
vip carry-gates --by "Tran Thi B"          # Gates 1 and 2 carried only if the files are identical
# write selftest/tests/st_bug001_msg.svh first: it must fail; then the minimal fix
vip bug set BUG-001 regression_test=st_bug001_msg fix_summary="message" status=fixed
vip impact                                 # SELECTIVE: re-run 3 of 24 traces
vip carry                                  # untouched PASS evidence carried; the mutation of the changed check is re-run
vip qual-run --impacted
vip qual-collect
```

**Feature** (specification delta, port, selective re-qualification):

```text
vip init ./runs apb --mode feature --base-run runs/apb_vip_run_001
# write 00_change/change_request.md, then add the rows to 01_spec/apb_vip_spec.md
vip validate
vip delta                     # requirements +1, checkexpr +1, injections +1; bump minor
vip gate G1 APPROVED --by "Tran Thi B"
vip plan ; vip config ; vip gate G2 APPROVED --by "Tran Thi B"
vip port                      # 3-way merge: old skeleton, new skeleton, your hand-written code
vip impact ; vip carry ; vip qual-run --impacted ; vip qual-collect
```

| Mechanism | Effect |
|---|---|
| Base run is read-only | The released VIP and its evidence are never altered |
| `vip carry-gates` | Gates 1 and 2 are carried only when the approved files are byte-identical |
| `vip delta` | You approve a table-level delta, not a whole new specification |
| `vip port` | Hand-written code survives regeneration (three-way merge; conflicts marked, HY-09 refuses them) |
| `vip impact` + `vip carry` + `vip qual-run --impacted` | Only traces the change can affect are re-run, including the mutation and topic tests of a changed check |
| Gated bug states | `fixed` needs a named regression test, `verified` a log, `closed` the test in the tree |
| `UNVERIFIED` marks and `CODE:` pointers | Everything inferred from code stays visible until a person checks it |
| Layout `external` | Code not generated by this flow gets Gates 1, 3, 4 and the project's regression; generated-layout commands are refused instead of faked |

## 8. Reference / Tra cứu

### 8.1 The `vip` command

`vip help` lists every command. The most used ones:

| Group | Commands |
|---|---|
| Run and settings | `init ROOT TAG [SPEC]`, `status`, `next`, `brief [S#]`, `set k=v ...`, `get`, `doctor` |
| Gates | `gate G# APPROVED --by NAME`, `stage S#`, `require S#`, `check [S#]` |
| Specification | `scaffold`, `validate`, `query outline\|rows\|get\|refs\|todo`, `scan`, `rules ID\|PREFIX` |
| Plan, architecture | `plan`, `lint plan\|impl\|qual\|release`, `config [--profile P]` |
| Generate, build | `gen`, `gen-profile --profile P`, `worklist [--kind K --n N --show]`, `impl-check`, `check-vip [--record]` |
| Qualify, release | `qual-init`, `qual-run [--impacted]`, `qual-collect`, `qual-item lint\|compile\|portability\|coverage`, `manifest`, `diff OLD NEW` |
| Reverse | `inventory`, `from-code`, `verify-code`, `adopt` |
| Bugfix, feature | `bug new\|list\|show\|set\|report`, `carry-gates`, `delta`, `port`, `impact`, `carry` |

Settings (`vip set key=value`): `author`, `project`, `profile`, `reviewer`, `build_cmd`, `run_cmd`, `seeds`, `uvm_home`, `version`.

### 8.2 Skills / Danh sách skill

Each skill has a Codex copy and a Claude Code copy with the same content.

| Skill | Purpose / Mục đích | Guides |
|---|---|---|
| vlsit-vip-flow | Orchestrate the flow, gates, and run state. / Điều phối flow, gate, trạng thái run. | [Codex](.agents/skills/vlsit-vip-flow/README.md) · [Claude](.claude/skills/vlsit-vip-flow/README.md) |
| vlsit-vip-spec-intake | Standard to validated VIP specification. / Từ chuẩn đến spec VIP. | [Codex](.agents/skills/vlsit-vip-spec-intake/README.md) · [Claude](.claude/skills/vlsit-vip-spec-intake/README.md) |
| vlsit-vip-vplan | Verification plan and traceability. / Kế hoạch kiểm chứng, truy vết. | [Codex](.agents/skills/vlsit-vip-vplan/README.md) · [Claude](.claude/skills/vlsit-vip-vplan/README.md) |
| vlsit-vip-architect | Architecture, API, `vip_config.json`. / Kiến trúc và API. | [Codex](.agents/skills/vlsit-vip-architect/README.md) · [Claude](.claude/skills/vlsit-vip-architect/README.md) |
| vlsit-vip-generator | Generate and implement the VIP tree. / Sinh và hoàn thiện cây VIP. | [Codex](.agents/skills/vlsit-vip-generator/README.md) · [Claude](.claude/skills/vlsit-vip-generator/README.md) |
| vlsit-vip-qualifier | Self-test, mutation, evidence from logs. / Self-test, mutation, bằng chứng từ log. | [Codex](.agents/skills/vlsit-vip-qualifier/README.md) · [Claude](.claude/skills/vlsit-vip-qualifier/README.md) |
| vlsit-vip-release | Package, trial, release, spec diff. / Đóng gói, dùng thử, phát hành. | [Codex](.agents/skills/vlsit-vip-release/README.md) · [Claude](.claude/skills/vlsit-vip-release/README.md) |
| vlsit-vip-code-analyzer | Existing code to an as-built specification. / Từ code có sẵn đến spec. | [Codex](.agents/skills/vlsit-vip-code-analyzer/README.md) · [Claude](.claude/skills/vlsit-vip-code-analyzer/README.md) |
| vlsit-vip-bugfix | Bug log, test-first fix, patch release. / Sửa lỗi test-first, bản vá. | [Codex](.agents/skills/vlsit-vip-bugfix/README.md) · [Claude](.claude/skills/vlsit-vip-bugfix/README.md) |
| vlsit-vip-feature | Spec delta, port, minor release. / Delta spec, port, bản minor. | [Codex](.agents/skills/vlsit-vip-feature/README.md) · [Claude](.claude/skills/vlsit-vip-feature/README.md) |

### 8.3 Setup / Cài đặt môi trường

| Tool | Used for | Install |
|---|---|---|
| Python 3.11+ | Every script (standard library only) | Required |
| slang | Type-check of the UVM tree against the official UVM; lint fallback | OSS CAD Suite or a slang release |
| Verilator 5 | Lint of `hdl/` without UVM, simulation and formal modes | OSS CAD Suite |
| Accellera UVM 2020.3.1 (IEEE 1800.2-2020) | Reference library for the type-check | `python shared/scripts/check_env.py --install-uvm <DIR>`, then `vip set uvm_home=<DIR>` or `VLSIT_UVM_HOME` |
| A UVM simulator with functional coverage | Running the quickstart, self-tests, mutation, coverage | Your project's simulator via `vip set build_cmd=... run_cmd=...` |

Skill locations:

| Tool | Project folder | Personal folder |
|---|---|---|
| Codex CLI | `.agents/skills/<skill>/` | `$HOME/.agents/skills/<skill>/` (some installers use `$CODEX_HOME/skills/`) |
| Claude Code | `.claude/skills/<skill>/` | `$HOME/.claude/skills/<skill>/` |

Use the repository directly, copy all ten skill folders into your project, or attach it for one session with `claude --add-dir <this repository>`. Codex from GitHub: `$skill-installer Install vlsit-vip-flow from <OWNER>/<REPOSITORY>, path .agents/skills/vlsit-vip-flow` (repeat per skill).

### 8.4 The input specification / Spec đầu vào

A markdown file in [VLSIT_ASIC_VIP_Specification_Template.md](spec_template/VLSIT_ASIC_VIP_Specification_Template.md): YAML front matter, 16 sections, and tables with stable IDs (`VREQ-<TAG>-<NNNN>`, `BND`, `CAP`, `INJ`, `DEC`, ...). Section 8.1 holds the check expressions that become the assertions. Filled example: [examples/apb/APB_VIP_Specification.md](examples/apb/APB_VIP_Specification.md).

```text
python shared/scripts/validate_vip_spec.py <SPEC.md>
python shared/scripts/validate_vip_spec.py spec_template/VLSIT_ASIC_VIP_Specification_Template.md --template
```

### 8.5 Repository layout / Cấu trúc repository

| Path | Content |
|---|---|
| `spec_template/` | Input template, design rules v2, README |
| `shared/` | Single source of the files the skills bundle: scripts (including `sv_portability_lint.py`) and reference documents |
| `.claude/skills/`, `.agents/skills/` | The ten skills for Claude Code and Codex CLI |
| `scripts/` | `sync_skills.py` (copies shared files into the skills and mirrors Claude to Codex; `--check` reports drift), `selftest.py` |
| `examples/apb/` | The filled APB specification |
| `docs/` | [Flow plan v2](docs/VLSIT_VIP_Flow_Plan_v2.md), [VIP structure v2](docs/VLSIT_VIP_Structure_v2.md), [commercial VIP research](docs/VIP_Commercial_Research.md), [review of the structure guide](docs/VIP_STRUCTURE_GUIDE_REVIEW.md), [build process](docs/VLSIT_VIP_Build_Process.md), [research evidence](docs/VIP_Research_Evidence.md) (Vietnamese) |

Edit shared files in `shared/`, `spec_template/`, or `examples/`, and skill-specific files in `.claude/skills/<skill>/`; then run `python scripts/sync_skills.py`. Never edit the bundled copies or the `.agents` folder by hand.

### 8.6 Token efficiency / Tiết kiệm token

| Feature | Effect |
|---|---|
| Short `SKILL.md`, `vip brief`, `vip rules <PREFIX>` | About 50 K characters read at the start of a stage instead of about 303 K (84 % less, measured over the six working stages) |
| Compact output (grouped findings, `<run>` shortened); `--full` on demand | A lint prints about 10 lines |
| `vip scaffold` | 12 KB of rule-driven tables written by the script; only protocol facts are written by hand |
| Check expressions in the specification | The 9 APB assertions are generated complete from 9 table rows |
| Generated self-tests | 28 test classes, the regression list, and the mutation entries are generated; only one counterpart stimulus task per test is written |
| `vip worklist`, `vip impl-check`, `vip query` | Open only the stub, row, or region needed |
| `vip check-vip` | Portability lint, Verilator lint, UVM type-check in one command; full output in a log |
| `vip impact`, `vip carry` | A change re-runs only what it touches |

The figures are measurements of this repository's files and outputs on the APB example, not model token counts.

## 9. Verification status and limitations / Trạng thái kiểm chứng và hạn chế

Measured on 2026-12-01 (rule v2, base library 2.0.0) with Python 3.12.10, Verilator 5.053, slang 12.0.0, and Accellera UVM 2020.3.1. `python scripts/selftest.py --uvm-home <UVM>` reproduces it: **47 steps PASS, 0 FAIL, 0 SKIP**.

| Item | Result |
|---|---|
| Template and APB example validation, plus deliberately broken variants | PASS; every broken variant rejected |
| Plan, configuration, generation (81 files), gates, drift detection, run-aware `vip` | Run end to end on the APB example (APB4, APB3, and a variant with a `CLASS` check) |
| Portability lint of the generated tree | PASS, 0 errors, 0 warnings over 69 source files; a non-portable file is rejected (VPRT-11, VPRT-20, VPRT-31) |
| Verilator `-Wall` lint of `hdl/`, simulation and formal modes | PASS, 0 warnings, with the 9 generated checks and their summary counters |
| slang UVM type-check: quickstart, passive, and selftest builds (28 test classes) | PASS, 0 errors, 0 VIP warnings |
| Runner and collector (pos, neg, cap, topic, mutation; 148 runs), qual and release lint, manifest, spec diff | Run against a synthetic simulator; proves the script logic only. A mutation whose negative test still passes is judged `UNPROVEN` |
| Reverse run on the generated APB tree | 9 assertions, 12 signals, 9 requirements, 9 expressions drafted; Gate 1 refused while `UNVERIFIED` remains |
| Bugfix run | Impact 3 of 24 traces; 68 PASS carried, 8 re-run (including the mutation of the changed check); 76 PASS |
| Feature run | Hand-written line kept by the port; impact 2 of 25 traces; 74 PASS carried, 6 new entries run; 80 PASS |

**Not run (`NOT_RUN`):** simulation of the UVM code (quickstart, self-tests, mutation runs) on an event-driven UVM simulator; run-time behavior of the SVA checks; functional coverage; formal use of the checkers; the clause numbers of the APB example (DEC-001). The type-check proves the code compiles against the official UVM, not that it behaves correctly.

**Limitations:**

- The code scan of reverse runs and the portability lint are lexical; neither replaces a compile on each simulator.
- `vip impact` is conservative: a change outside a check block, a sequence, a stimulus task, or a test (including a CLASS check in the txn checker) re-runs every trace.
- A VIP generated with rule v1 (`rtl_if/`, `qual/`, `<tag>_agent_cfg`) is not converted automatically; regenerate it from its specification and port the hand-written bodies.
- The template has no protocol-state table yet, so reset × state coverage is a `VIP_TODO` stub.
- One build covers one profile (`vip gen-profile` for the others); one compile supports one set of widths (VIFC-08).
- Monitor, driver, and sequence bodies are written by the agent from the worklist.
- Simulator command templates in this README and the qualification guide are illustrative.

## License / Giấy phép

Apache License 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE). Files that carry code have an `SPDX-License-Identifier: Apache-2.0` line. The Accellera UVM library is not distributed here. A VIP generated for your project carries the license your project chooses (PK-05).

## Language convention / Quy định ngôn ngữ

Skill instructions, technical references, code comments, plans, reports, and script outputs use precise engineering English. README files and user guidelines (including `docs/`) are bilingual or Vietnamese. / Nội dung skill, tài liệu kỹ thuật, comment code và đầu ra script dùng tiếng Anh kỹ thuật; README và tài liệu hướng dẫn trong `docs/` dùng song ngữ hoặc tiếng Việt.

## Official documentation / Tài liệu chính thức

- [Codex skills](https://developers.openai.com/codex/skills)
- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Claude Code plugins](https://code.claude.com/docs/en/plugins/overview)
- [Accellera UVM reference implementation](https://github.com/accellera-official/uvm-core)
