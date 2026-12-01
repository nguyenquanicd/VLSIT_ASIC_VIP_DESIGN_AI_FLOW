# Review: `VIP_STRUCTURE_GUIDE.md` — Phản biện và đề xuất cấu trúc VIP tối giản, hiệu quả

- **Đối tượng review:** `C:\HQuan\102_MyGithub\VIP_STRUCTURE_GUIDE.md` (365 dòng, 14 mục)
- **Đối chiếu với:** `VLSIT_VIP_Design_Rule.md` v1, `architecture_guide.md`, `VLSIT_ASIC_VIP_Specification_Template.md` (repo này)
- **Tiêu chí ưu tiên:** (1) khả năng phát hiện bug / cover hết case, (2) reuse, (3) human engineer dùng được ngay, (4) tối giản
- **Ngày:** 2026-12-01

---

## 1. Kết luận nhanh

| Tiêu chí | Điểm (/10) | Nhận xét một dòng |
|---|---|---|
| Tư duy kiến trúc (layering, role vs mode, monitor độc lập) | 8.5 | Đúng chuẩn công nghiệp, nhiều điểm tinh tế (ownership của object, ý nghĩa `item_done`) |
| Khả năng phát hiện bug | 5.5 | Nói *cần* check nhưng không đưa *cơ chế* bắt buộc: SVA là `[optional]`, không có vacuity, X-policy, expect-catcher, mutation |
| Reuse | 6.0 | Thiếu chiến lược tham số hóa độ rộng bus, thiếu SVA UVM-free cho formal, callback mâu thuẫn rule VLSIT |
| Dễ dùng cho human engineer | 5.0 | Cây thư mục ~45 file, 6 tài liệu, 2 lớp config; không có "3-step API" |
| Tối giản | 4.5 | Quá nhiều `[optional]`; mục 12 có nói minimum nhưng không định nghĩa file nào |
| Tính kiểm chứng được (checkable) | 3.5 | Không có MUST/SHOULD, không có rule ID → AI hay reviewer đều không "fail" được một VIP |

**Phán quyết:** Guide là một *tài liệu khái niệm tốt* nhưng **không nên dùng làm chuẩn sinh VIP** như hiện tại. Nó vừa quá rộng (nhiều optional) vừa quá mềm (không có rule kiểm được), và **xung đột ở 7 điểm** với bộ rule VLSIT v1 mà flow trong repo đang thực thi. Đề xuất: giữ guide làm phần "rationale" (lý do thiết kế), còn cấu trúc chuẩn là bản **"VLSIT VIP Core-12"** ở Mục 5 — hợp nhất ưu điểm của cả hai và bổ sung các cơ chế phát hiện bug còn thiếu.

---

## 2. Điểm mạnh nên giữ (đừng mất khi tối giản hóa)

1. **Role ≠ active/passive** (§4, §5 "A protocol role must never be inferred from active/passive mode"). Đây là lỗi kinh điển của VIP tự viết; giữ nguyên.
2. **Monitor độc lập với driver** — không đọc queue của driver, cùng một đường quan sát cho traffic của VIP và của DUT (§5 Monitor). Nền tảng để passive mode có giá trị.
3. **Object ownership trên analysis port** — subscriber giữ/sửa object thì phải clone. Rất ít guide nhắc; đây là nguồn bug "dữ liệu tự đổi" khó debug.
4. **Ngữ nghĩa `item_done()`** (accept vs complete) và tách acceptance/completion cho protocol pipeline.
5. **Reset ở mọi trạng thái** (idle, blocked, in-flight) với policy được ghi rõ.
6. **"Test không có traffic không được pass"** (§7.7) và **completion dựa trên quan sát, không dựa trên delay cố định**.
7. **Negative test chỉ pass khi đúng violation mong đợi xảy ra và không có lỗi khác** (§11).
8. **Loopback hai endpoint giống nhau là không đủ** — cần peer độc lập hoặc model cố ý lỗi.
9. **Tách scoreboard/reference model khỏi VIP** — VIP chỉ kiểm tra protocol compliance; DUT-specific để ở integration. Khớp `VCHK-09`.
10. **Khai báo limitation thay vì placeholder giả "supported"**.

---

## 3. Phản biện chi tiết

### 3.1 Vấn đề cấu trúc (structural)

**P1 — Không có tính bắt buộc → không kiểm được.**
§1: *"recommended design, not a mandatory directory standard"*. Hệ quả: hai VIP sinh từ cùng guide có thể khác hoàn toàn về layout, API, tên check. Reuse ở cấp *tổ chức* (engineer chuyển từ VIP APB sang VIP AXI mà không phải học lại) bị mất. Một guide dùng để **generate** phải có MUST/SHOULD và rule ID để script và reviewer có thể đánh FAIL.

**P2 — Quá nhiều `[optional]` ở chỗ không nên optional.**
Đáng lo nhất: `proto_assertions.sv  # [optional]`. SVA trên pin là lớp phát hiện bug **độc lập nhất** (không phụ thuộc monitor decode đúng hay sai), rẻ nhất về runtime, và tái sử dụng được trong formal. Để nó optional là ngược với mục tiêu "phát hiện bug cover tất cả case".

**P3 — Hai lớp config (`proto_config` + `proto_agent_config`).**
Với human engineer, mỗi lớp config thêm vào là thêm một chỗ có thể set sai. Rule VLSIT `VCFG-01` chọn **một cfg duy nhất chứa cả `vif`**; đúng hơn cho đa số protocol. Chỉ tách khi có cấu hình *dùng chung giữa nhiều agent* (ví dụ multi-lane có thông số link chung) — khi đó là `env_cfg` chứa mảng `agent_cfg`, không phải hai lớp song song cho một agent.

**P4 — Cây thư mục quá lớn so với giá trị.**
~45 file + 6 tài liệu (`architecture/integration/configuration/api/verification_plan/limitations.md`). Thực tế engineer đọc **một** README. `verification_plan.md` viết tay sẽ lệch khỏi code; nên **sinh** từ `requirements.csv`. `sequences/` chia theo *loại* (directed/random/error) dẫn đến trùng code; chia theo *capability* + knob `rand` + field injection gọn hơn và trace được.

**P5 — Không giải quyết tham số hóa độ rộng (width) của interface.**
Đây là vấn đề reuse số 1 của VIP SV: `virtual proto_if #(.ADDR_W(..))` làm toàn bộ class phải tham số hóa theo. Guide im lặng. Ba lựa chọn thực tế:

| Cách | Ưu | Nhược | Khuyến nghị |
|---|---|---|---|
| Macro + default (`+define+APB_VIP_ADDR_W=32`) — VLSIT `VIFC-01` | Class không tham số hóa, đơn giản | Một compile = một bộ tham số | **Mặc định** |
| Interface max-width + knob `addr_w` runtime trong cfg | Nhiều instance khác width trong một compile | Phải mask bit cao ở checker/coverage, dễ bug | Khi SoC cần 2 width cùng lúc |
| Class tham số hóa `#(type VIF)` / `#(int W)` | "Sạch" về type | Factory override và `config_db` rất đau, khó dùng | Không khuyến nghị |

**P6 — Mục 13 (YAML input) trùng và kém hơn spec template VLSIT.**
YAML không có requirement ID, strength (MUST/SHOULD/MAY), role, check type, spec clause, check expression. Spec template của repo có đủ (§8 bảng `Req ID | Strength | Role | Kind | ... | Check type | Check ID`). Nên **bỏ** mục 13 hoặc thay bằng ánh xạ sang spec template, tránh hai "nguồn sự thật".

### 3.2 Xung đột với VLSIT VIP Design Rule v1 (phải chọn một)

| # | Guide nói | Rule VLSIT v1 nói | Đề xuất |
|---|---|---|---|
| C1 | Layout `src/common, interface, agent, checkers, coverage, sequences, ...` | `spec/ rtl_if/ base/ uvm/ qual/ example/ doc/ filelist/` (VFIL-03) | Theo **VLSIT** — tách được phần UVM-free (`rtl_if/`) để lint/formal riêng |
| C2 | Callback driver/monitor `[optional]` (§8, `extensions/`) | Cấm `uvm_callback` (VP-03) | Theo **VLSIT** — factory override + analysis port + cfg knob là đủ, ít bẫy thứ tự callback |
| C3 | Assertions `[optional]` | Checker SVA là cốt lõi, UVM-free, assert/assume/cover theo role (VCHK-01/02, VIFC-08) | Theo **VLSIT** |
| C4 | `proto_config` + `proto_agent_config` | Một `<tag>_agent_cfg` (VCFG-01/04) | Theo **VLSIT** |
| C5 | `proto_checker.svh` là một component riêng | Check `CLASS` nằm **trong monitor** (spec template dòng 179) | Theo **Guide** — xem P7 bên dưới |
| C6 | Dùng `check_phase` | Subset phase: build/connect/run/report (VUVM-01) | Bổ sung `check_phase` vào subset — đó là chỗ đúng cho "pending transaction at EOT" |
| C7 | Có `env/`, virtual sequencer, `ral/` | Không đề cập | Giữ như optional profile, ngoài lõi |

**P7 — Ở điểm C5, guide đúng hơn rule VLSIT.**
Đặt check transaction-level (ordering, outstanding, ID, timeout) *trong monitor* gây hai vấn đề:
- **Lỗi chung nguyên nhân (common-mode):** nếu monitor decode sai, check trên kết quả decode đó cũng sai theo — bug bị che. Tách `txn_checker` (subscriber) không loại hết vấn đề này nhưng buộc monitor chỉ làm *một việc*, dễ review và dễ test monitor riêng.
- **Monitor phình to**, khó override chỉ phần decode hoặc chỉ phần check.

→ Đề xuất sửa rule VLSIT: thêm `<tag>_txn_checker` (subscriber, bắt buộc khi spec có requirement `Check type = CLASS`), monitor chỉ decode + publish + đếm outstanding.

### 3.3 Lỗ hổng về phát hiện bug (quan trọng nhất)

Guide nói đúng *mục tiêu* nhưng thiếu *cơ chế*. Bảng dưới liệt kê từng lỗ hổng, loại bug bị lọt, và cơ chế cần bắt buộc.

| # | Lỗ hổng trong guide | Bug bị lọt | Cơ chế đề xuất (bắt buộc) |
|---|---|---|---|
| G1 | Không có chính sách vacuity | Assertion "pass" vì antecedent không bao giờ xảy ra | Mỗi `assert` có `cover` antecedent đi kèm; report vacuous = fail ở gate (VCHK-07) |
| G2 | Không có chính sách X | DUT đọc payload khi valid=0 vẫn "đúng" vì giá trị cũ còn hợp lệ | Driver phát `'x` (hoặc random) trên payload khi qualifier inactive (VIFC-07); checker có `!$isunknown` cho control khi ngoài reset |
| G3 | Không có cơ chế expected-error | Negative test pass vì *một* lỗi bất kỳ, hoặc lỗi bị demote toàn cục | `expect_catcher`: khai báo check ID + min/max count + cửa sổ thời gian trước khi tiêm lỗi; lỗi ngoài danh sách = fail (VQUA-04/05) |
| G4 | Không đo chất lượng của chính checker | Checker viết sai/yếu nhưng regression vẫn xanh | **Checker mutation**: tắt từng check ID (qua enable vector) → ít nhất một negative test phải chuyển sang FAIL. Check nào tắt mà không test nào fail = check chưa được kiểm chứng. Rẻ, tự động hóa được |
| G5 | Không có phương pháp boundary | Lỗi off-by-one ở latency/length/timeout | Mỗi MUST check: 1 positive *ngay tại biên* + 1 negative *vượt biên đúng 1 đơn vị*, kỳ vọng đúng 1 lỗi (VQUA-01) |
| G6 | Stub im lặng | Check "chưa viết" nhưng release báo đủ | Stub phải báo ở time 0 kèm check ID; release cấm stub cho MUST (VCHK-06) |
| G7 | Không dùng formal | Corner case do tổ hợp handshake mà random sim không chạm | SVA UVM-free + swap `assert/assume` theo role → chạy formal trên checker với một model đối tác tối thiểu; ít nhất `cover` reachability cho mọi check |
| G8 | Timeout chỉ ở mức test | Handshake treo (valid chờ ready mãi) chỉ bị phát hiện bởi global timeout, không biết ở đâu | Liveness check `REC` có knob `max_wait_cycles` trong checker, check ID riêng (VCHK-10) |
| G9 | Coverage mô tả chung chung | "100% coverage" nhưng chưa từng reset giữa transfer, chưa từng full outstanding | Coverage bắt buộc tối thiểu: (a) mỗi field/enum, (b) biên hợp lệ + bin invalid đánh dấu riêng, (c) **reset × state FSM protocol**, (d) **độ sâu outstanding/backpressure** (0, 1, max), (e) **transition/sequence** giữa các loại transfer liên tiếp, (f) **mỗi loại injection đã được quan sát**, (g) `cover property` mỗi antecedent |
| G10 | Không có phân loại câu normative | Requirement trong spec bị bỏ sót, không ai biết | Mỗi câu `shall/should/may` của chuẩn được phân loại: có check / COV / NONE:<lý do>. Không có câu "mồ côi" |
| G11 | Không kiểm passive thật sự | Passive mode lén drive pin | Test passive: VIP passive + counterpart độc lập; assertion "VIP không drive" (so sánh với giá trị `'z`/không có driver trên clocking block) |
| G12 | Multi-instance chỉ là một dòng | Static/global state chia sẻ giữa 2 agent | Test 2 instance khác cfg trên 2 interface, tiêm lỗi chỉ ở một bên → bên kia phải sạch; cấm static mutable (VP-14) |
| G13 | Không xử lý lỗi kép / masking | Lỗi thứ hai bị che bởi lỗi thứ nhất | Negative test kỳ vọng **đúng một** check ID; thêm vài test "2 lỗi độc lập cùng lúc" kỳ vọng cả hai |
| G14 | Không có seed/regression policy định lượng | Pass ở seed 1, fail ở seed khác | Danh sách seed cố định + seed random mỗi đêm; log seed, build hash |

### 3.4 Lỗ hổng về khả năng dùng (usability)

- **Không có "contract 3 bước"**: tạo cfg + set `vif` → tạo agent → (tuỳ chọn) start sequence. Đây là thước đo đơn giản nhất cho VIP "dễ dùng" (VAPI-01).
- **Không có knob debug nhanh** như `zero_delays`, `rec_on` (transaction recording cho waveform), `convert2string` chuẩn.
- **Message ID không chuẩn hóa**: guide nói "stable diagnostics" nhưng không định nghĩa format. Format VLSIT `[<CHECK_ID>] <VREQ-ID> <spec §>: <text>` cho phép grep log → requirement → mục chuẩn trong một bước — giá trị rất lớn khi debug ở SoC.
- **Waiver không có cơ chế**: engineer tích hợp cần tắt một check có lý do mà không sửa source (VCHK-05).

---

## 4. Nguyên tắc thiết kế đề xuất (7 nguyên tắc, mỗi cái kiểm được)

1. **Một nguồn sự thật:** `requirements.csv` (sinh từ spec) → mọi check ID, coverage ID, sequence, test đều trace về một `VREQ-*`.
2. **Hai lớp check độc lập:** SVA UVM-free trên pin (SIG/SEQ) + `txn_checker` trên transaction (TXN). Không lớp nào phụ thuộc driver.
3. **Mọi check đều phải chứng minh nó bắt được lỗi:** positive tại biên, negative vượt biên, checker-mutation.
4. **Không có gì im lặng:** stub báo, vacuity báo, test không traffic fail, pending EOT fail, `NOT_RUN ≠ PASS`.
5. **Một cfg, ba bước, một README.**
6. **Mở rộng bằng factory + analysis port + cfg knob**, không callback.
7. **Phần UVM-free tách riêng** (`rtl_if/`) để lint, formal, bind vào DUT ở SoC mà không kéo UVM.

---

## 5. Cấu trúc đề xuất: "VLSIT VIP Core-12"

Lõi gồm **12 file nguồn bắt buộc** (+ seq_lib theo capability). Mọi thứ khác là *profile* chỉ thêm khi spec yêu cầu.

```text
<tag>_vip/
|-- README.md                     # DUY NHẤT: quickstart 3 bước, bảng cfg, ports, danh sách check ID,
|                                 #   waiver, limitations, compile order. (sinh một phần từ config)
|-- spec/
|   |-- <tag>_vip_spec.md         # spec đã khóa (Gate 1)
|   `-- requirements.csv          # NGUỒN SỰ THẬT: VREQ -> CHECK -> COV -> SEQ/INJ -> TEST -> RESULT
|-- rtl_if/                       # UVM-free: lint, formal, bind vào DUT
|   |-- <tag>_defines.svh       1 # macro width + default
|   |-- <tag>_if.sv             2 # pins, host_cb/device_cb/mon_cb, modport, X-drive khi idle
|   `-- <tag>_checker.sv        3 # SVA: assert/assume/cover theo role, enable vector theo check ID,
|                                 #   cover antecedent, liveness REC, stub tự báo
|-- uvm/
|   |-- <tag>_vip_pkg.sv        4 # typedef virtual if, include theo thứ tự
|   |-- <tag>_agent_cfg.svh     5 # MỘT cfg: vif, is_active, if_mode(role), en_cov, en_txn_chk,
|   |                             #   zero_delays, delay/backpressure knobs, waivers, validate()
|   |-- <tag>_item.svh          6 # field protocol, inj (enum) + expected_check_id, timestamps,
|   |                             #   convert2string, do_compare có field-mask
|   |-- <tag>_monitor.svh       7 # chỉ decode + publish + đếm outstanding + in_reset; không check
|   |-- <tag>_txn_checker.svh   8 # subscriber: ordering/ID/outstanding/timeout, pending ở check_phase
|   |-- <tag>_driver_host.svh   9 # chủ động; reset bất kỳ lúc nào -> bỏ item, trả handshake
|   |-- <tag>_driver_device.svh 10# phản ứng; response policy qua cfg/responder seq
|   |-- <tag>_agent_cov.svh     11# covergroup có ID: field, biên, reset×state, outstanding, transition,
|   |                             #   injection quan sát được
|   |-- <tag>_agent.svh         12# build theo mode, áp waiver, expose ap; sequencer = typedef
|   `-- seq_lib/                  # <tag>_base_seq + MỘT seq / capability (rand knobs, không hard-code)
|-- base/ -> vlsit_vip_base_pkg   # dùng chung mọi VIP, version riêng: base agent/cfg, expect_catcher,
|                                 #   test_base có "no-traffic = fail", EOT pending check
|-- qual/                         # VIP là DUT
|   |-- <tag>_counterpart.sv      # model độc lập (không dùng chung code checker/driver)
|   |-- tests/                    # qual_<check_id>_pos / _neg ; qual_<cap>_cap ; multi-instance; passive
|   `-- regression.list           # test × variant × seed, kỳ vọng
|-- example/
|   |-- quickstart/               # host<->device, chạy được không cần DUT
|   `-- passive/                  # chỉ quan sát
`-- filelist/<tag>_vip.f          # + ghi chú theo simulator
```

**Profile tùy chọn** (thêm thư mục/file *chỉ khi* spec có requirement tương ứng):

| Profile | Thêm gì | Điều kiện kích hoạt |
|---|---|---|
| `multi_agent` | `<tag>_env_cfg`, `<tag>_env` | Protocol có nhiều lane/port phối hợp |
| `ral` | `<tag>_reg_adapter` (+ predictor) | Protocol mang truy cập thanh ghi |
| `formal` | Wrapper formal + script tool | Dự án có kế hoạch formal (khuyến nghị cho protocol handshake nhỏ: APB, AXI-Lite, I2C) |
| `trace_export` | Subscriber xuất trace | Cần phân tích ngoài |
| `ipxact` | `component.xml` | Lắp ráp tự động |

**Vì sao đây là "tối giản nhưng hiệu quả nhất":**
- 12 file — engineer mở một lần là thấy hết; mỗi file một trách nhiệm.
- Không có file nào chỉ để "đẹp": docs gộp vào README, vplan sinh từ CSV.
- Hai lớp check độc lập (file 3 và 8) + bằng chứng mỗi check bắt được lỗi (qual/) — đây là phần guide gốc thiếu nhiều nhất.
- `base/` gánh phần chung (expect_catcher, EOT, no-traffic) nên mỗi VIP mới chỉ viết phần riêng của protocol → reuse ở cấp tổ chức.

---

## 6. Ma trận "cover tất cả case" — tối thiểu cho mỗi VIP

Mỗi requirement MUST phải có đủ cột; ô trống = gap, chặn Gate 3.

| Hạng mục | Kỹ thuật | Bằng chứng |
|---|---|---|
| Mỗi MUST/SHOULD check | pos tại biên + neg vượt biên 1 đơn vị | log có/không có đúng 1 message `[CHECK_ID]` |
| Chất lượng checker | checker-mutation (tắt từng ID) | ≥1 test fail cho mỗi ID bị tắt |
| Vacuity | cover antecedent | cover hit > 0 cho mọi assert |
| Reset | reset ở mỗi state protocol (idle/addr/data/resp/backpressure), sync & async | coverage reset×state 100% |
| Backpressure / outstanding | 0, 1, max, max+1 (neg) | coverage outstanding depth |
| Passive | VIP passive + counterpart | không có drive; check + cov vẫn chạy |
| Multi-instance | 2 agent khác cfg, lỗi chỉ ở 1 bên | bên kia sạch |
| X-propagation | payload `'x` khi idle; control không X ngoài reset | DUT đọc sai → mismatch/X-check fire |
| Liveness | `max_wait_cycles` | REC warning có ID khi vượt |
| Lỗi kép | 2 injection độc lập | đúng 2 check ID |
| Câu normative | phân loại 100% câu shall/should/may | không có câu "mồ côi" |
| Seed | seed cố định + random hằng đêm | seed + build hash trong log |
| Formal (khuyến nghị) | assume đối tác, prove assert, cover reachability | proof/bounded depth ghi lại |

---

## 7. Đề xuất hành động

| Ưu tiên | Hành động | Tác động |
|---|---|---|
| **P0** | Quyết định một chuẩn duy nhất: dùng rule VLSIT v1 làm chuẩn, guide này làm phụ lục "rationale". Xóa mục 3 (layout) và mục 13 (YAML) của guide, hoặc đổi thành ánh xạ sang VFIL-03 / spec template | Hết xung đột C1–C4, C7 |
| **P0** | Sửa rule VLSIT: thêm `<tag>_txn_checker` tách khỏi monitor; thêm `check_phase` vào subset UVM (C5, C6) | Giảm lỗi common-mode, EOT check đúng chỗ |
| **P0** | Thêm **checker-mutation** vào stage qualifier (tự động: chạy lại neg test với từng ID bị tắt) | Đo trực tiếp "check có thật sự bắt bug không" |
| **P1** | Bắt buộc bộ coverage tối thiểu G9 (reset×state, outstanding, transition, injection) trong generator | Coverage có nghĩa, không chỉ đếm field |
| **P1** | Đưa phân loại câu normative (G10) thành bước validate ở spec intake | Không sót requirement |
| **P1** | Mặc định width = macro (P5), ghi rõ khi nào dùng max-width | Reuse đa SoC |
| **P2** | Profile `formal` cho protocol handshake nhỏ | Bắt corner case random không chạm |
| **P2** | Rút gọn guide còn ~120 dòng: giữ §2 (layers), §5 (contracts — phần rationale), §6 (flow), §11 (validation areas) | Dễ đọc cho engineer mới |

---

## 8. Những gì review này KHÔNG làm

- Không chạy simulator hay lint; đây là review tài liệu, không phải review code VIP.
- Điểm số ở Mục 1 là đánh giá định tính của reviewer, không phải kết quả đo.
- Không kiểm tra `examples/apb` có tuân theo Core-12 hay không — nên làm như bước tiếp theo để xác nhận cấu trúc đề xuất khả thi với generator hiện tại.
