# VLSIT VIP Design Flow v2: kế hoạch

> **Cập nhật v2.1** — [Quy tắc hiện hành](../spec_template/VLSIT_VIP_Design_Rule.md) và [hợp đồng bằng chứng](../shared/references/artifact_contract.md) bổ sung R0 nghiên cứu VIP, R1 chọn RTL độc lập và Gate 0 trước thiết kế. DUT chỉ phục vụ kiểm chứng S5. Gate 3 yêu cầu đủ kiểm tra theo chuẩn, self-test và mô phỏng với RTL độc lập sau regression gốc. Counterpart tự viết chỉ phục vụ self-test. Các mốc và kết quả v2.0 dưới đây phản ánh phiên bản trước.

Phiên bản 2.0 · 2026-12-01 · Đã duyệt; trạng thái triển khai ở Mục 7 · Thay thế phần quy trình trong [VLSIT_VIP_Build_Process.md](VLSIT_VIP_Build_Process.md) (v0.2) sau khi được duyệt.
Tài liệu đi kèm: rule [VLSIT_VIP_Design_Rule.md](../spec_template/VLSIT_VIP_Design_Rule.md), cấu trúc [VLSIT_VIP_Structure_v2.md](VLSIT_VIP_Structure_v2.md), nghiên cứu VIP thương mại [VIP_Commercial_Research.md](VIP_Commercial_Research.md), review guide gốc [VIP_STRUCTURE_GUIDE_REVIEW.md](VIP_STRUCTURE_GUIDE_REVIEW.md).

---

## 0. Tóm tắt một trang

**Mục tiêu không đổi:** từ chuẩn giao thức đến VIP đúng chuẩn, có bằng chứng cho từng requirement, dùng được chỉ bằng README.

**Điều thay đổi ở v2 và vì sao**

| # | Thay đổi | Vì sao |
|---|---|---|
| 1 | **Checker mutation** bắt buộc ở S5: tắt từng check, test neg của nó phải FAIL | pos/neg chứng minh test chạy; mutation chứng minh test *phụ thuộc* vào check. Rẻ vì dùng lại waiver có sẵn |
| 2 | **Không có gì im lặng**: summary từng check, `NOT_EXERCISED`, test không traffic thì fail, pending cuối test thì fail | Vacuity và test "xanh giả" là nguồn bug lọt phổ biến nhất |
| 3 | **Phân loại 100% câu normative** ở Gate 1 | Bug lọt lớn nhất là requirement không ai viết check |
| 4 | **Bộ coverage tối thiểu** sinh từ spec (reset × state, outstanding, transition, injection) | Coverage đếm field không đo được tình huống nguy hiểm |
| 5 | **`txn_checker` tách khỏi monitor**; mỗi luật đúng một chủ | Monitor decode sai không được che lỗi; không báo trùng |
| 6 | **README viết trước code** (S3), duyệt cùng kiến trúc ở Gate 2 | API được duyệt bằng góc nhìn người dùng trước khi tốn công cài đặt |
| 7 | **Cấu trúc thư mục đọc được**: `hdl/ uvm/ selftest/ examples/ sim/`, 12 file lõi | Kỹ sư mới hiểu VIP trong vài phút; mọi VIP VLSIT giống nhau |
| 8 | **Profile** cho phần tùy chọn (`ral`, `suite`, `formal`, `env`, `trace`, `ipxact`) | Lõi nhỏ và ổn định; thêm tính năng không làm lõi phình |
| 9 | **Rút từ VIP thương mại**: ba cấp bật/tắt check, check `AUX` tự kiểm tham số, coverage lọc theo cấu hình, log riêng cho từng instance, kiểm chéo với checker tham chiếu, không bao giờ ghi "certified" | Lấy cái hãng làm tốt, tránh điểm đau người dùng đã báo ([nghiên cứu](VIP_Commercial_Research.md)) |
| 10 | **Chạy thật trên simulator là điều kiện của VIP-2** | Hiện tại hành vi lúc chạy là `NOT_RUN` (Phụ lục A của v0.2); không có simulator thì không có bằng chứng phát hiện bug |

**Tám stage, bốn gate (giữ khung cũ, đổi nội dung)**

```text
 S0 Scope + buy/build ─▶ S1 Spec intake ══▶ GATE 1 (spec + 100% normative)
                                              │
 S2 vPlan + coverage model ◀──────────────────┘
   │
 S3 Kiến trúc + README-first ══▶ GATE 2 (plan + kiến trúc + API)
   │
 S4 Sinh + cài đặt ──▶ VIP-1 (tự động: lint, compile, quickstart)
   │
 S5 Self-test: pos/neg + chủ đề + MUTATION + coverage (+ formal) ══▶ GATE 3 (bằng chứng)
   │
 S6 Đóng gói + người mới dùng thử ──▶ S7 Release + bảo trì ══▶ GATE 4
```

---

## 1. Tiêu chí thành công đo được

Mỗi tiêu chí có nguồn số liệu tự động. Ngưỡng là mặc định, spec có thể siết thêm.

| # | Chỉ số | Ngưỡng VIP-2 | Ngưỡng VIP-3 | Lấy từ |
|---|---|---|---|---|
| K1 | Câu normative của chuẩn đã phân loại | 100% | 100% | báo cáo S1 (`scan_normative`) |
| K2 | Requirement MUST có check đã cài | 100% | 100% | `trace_lint` |
| K3 | Check MUST có pos + neg PASS | 100% | 100% | evidence matrix |
| K4 | Check bị mutation phát hiện (không `UNPROVEN`) | 100% | 100% | mutation report |
| K5 | Check `NOT_EXERCISED` trong regression | 0 | 0 | summary cuối test |
| K6 | Coverage model (trừ exclusion có phân loại) | 100% | 100% | coverage DB |
| K7 | Lỗi ngoài mong đợi trong mọi log | 0 | 0 | collector |
| K8 | Số bước tích hợp | 3 | 3 | README, quickstart |
| K9 | Người mới chạy quickstart chỉ bằng README | — | đạt, không hỏi | biên bản trial |
| K10 | Simulator đã chạy regression | ≥ 1 | ≥ 2 (hoặc `NOT_RUN` ghi rõ) | release notes |

---

## 2. Chi tiết từng stage

Ký hiệu: **[MỚI]** chưa có ở v0.2, **[ĐỔI]** có nhưng thay đổi, còn lại giữ nguyên.
Cột "Ai": **M** = máy (script xác định), **AI** = soạn nháp, **N** = người duyệt hoặc quyết định.

### S0. Scope và buy/build

| | |
|---|---|
| Đầu vào | Chuẩn + revision, vai trò cần mô hình hóa, simulator, UVM version |
| Việc | Chốt profile, vai trò, tính năng optional; **[ĐỔI]** so sánh với VIP có sẵn (thương mại, mã nguồn mở, VIP nội bộ) theo bảng: % requirement đã có, chi phí license, khả năng sửa, tiến độ; chọn build/reuse/extend |
| Đầu ra | Spec skeleton (template mục 1, 3), bản ghi quyết định build/reuse |
| Ai | AI lập bảng so sánh; N quyết định |
| DoD | Revision khóa; profile và vai trò chọn xong; quyết định build/reuse có lý do |

### S1. Spec intake

| | |
|---|---|
| Việc | Trích mọi câu shall/should/may thành requirement có ID; **[MỚI]** phân loại 100% câu normative (check / COV / `NONE:<lý do>`), không còn câu mồ côi; bảng biên hợp lệ/vi phạm; biểu thức check (mục 8.1); **[MỚI]** danh sách trạng thái giao thức (để sinh coverage reset × state) và ngữ nghĩa acceptance/completion (để định nghĩa `item_done`) |
| Đầu ra | `<tag>_vip_spec.md` hợp lệ, báo cáo trích xuất |
| Ai | M quét câu; AI soạn dòng; N (không phải người cài đặt) review |
| Gate 1 | Spec validate sạch; K1 = 100%; không còn quyết định mở chặn việc |

### S2. vPlan và coverage model

| | |
|---|---|
| Việc | Sinh `requirements.csv`, `vplan.md`, bảng truy vết; **[MỚI]** sinh khung coverage model tối thiểu (rule VCOV-03 a đến g) từ bảng biên, danh sách trạng thái, injection; **[MỚI]** mỗi check có dòng mutation dự kiến; tên test `st_*` |
| Đầu ra | `requirements.csv`, `vplan.md`, `coverage_plan.md` |
| Ai | M |
| DoD | `vip lint plan` sạch: mọi MUST có check, coverage, injection, pos, neg, mutation |

### S3. Kiến trúc và README-first

| | |
|---|---|
| Việc | Chọn chiến lược độ rộng (macro mặc định / max-width), có `txn_checker` hay không, ngữ nghĩa `item_done`, đường request của device reactive, profile; **[MỚI]** viết README mục Quickstart, bảng cfg, check list, extension points, limitations **trước khi có code** |
| Đầu ra | `vip_config.json`, `vip_arch.md`, `README.md` (bản API) |
| Ai | M sinh config; AI soạn arch và README; N duyệt |
| Gate 2 | Duyệt cùng lúc vplan + config + arch + README; checklist VINP-02 dòng 2 đến 6 trả lời xong |

### S4. Sinh và cài đặt

| | |
|---|---|
| Việc | **[ĐỔI]** sinh cây v2 (12 file lõi + seq + selftest + examples + sim); checker sinh hoàn chỉnh từ biểu thức; **[MỚI]** `txn_checker`, hook method, `validate()`, knob `idle_value`, summary từng check; AI chỉ điền phần còn stub theo worklist |
| Thứ tự cài | interface + checker → monitor → driver host → driver device → txn checker → sequence → coverage |
| Đầu ra | `<tag>_vip/` |
| VIP-1 (tự động) | `hdl/` lint sạch không UVM; cây UVM compile với UVM chính thức; quickstart chạy; không còn stub MUST; `vip lint impl` sạch |

### S5. Self-test (VIP là DUT)

| | |
|---|---|
| Việc | pos/neg mọi check với counterpart độc lập; **[MỚI]** bộ test chủ đề bắt buộc (capability, reset từng pha, passive, 2 instance, X khi idle, 2 lỗi đồng thời); **[MỚI]** checker mutation tự động; đóng coverage; **[MỚI]** formal (profile `formal`) cho assert/cover; chạy mọi variant × seed |
| Đầu ra | Evidence matrix, mutation report, coverage report, qualification report |
| Ai | M chạy và gom từ log; AI viết stimulus của counterpart; N phân loại lỗi |
| Gate 3 | K3 đến K7 đạt; mọi lỗi được phân loại (lỗi VIP / lỗi counterpart / spec mơ hồ) |

### S6. Đóng gói và dùng thử

| | |
|---|---|
| Việc | Hoàn thiện README theo thứ tự cố định (VDOC-01); traceability report; **[MỚI]** profile `suite` nếu giao cho đội DUT; người chưa biết VIP chạy quickstart chỉ bằng README |
| DoD | K9 đạt; mọi câu hỏi của người dùng thử đã được sửa vào README hoặc API |

### S7. Release và bảo trì

| | |
|---|---|
| Việc | CHANGELOG, release notes, manifest (hash + version base), tag version và `spec_rev`; khi chuẩn đổi: diff `requirements.csv`, chỉ phần bị ảnh hưởng đi lại S1 đến S5 |
| Gate 4 | Rule mục 17 VIP-3; K10 ghi rõ |

---

## 3. Bốn chế độ của vòng đời

Khung `new / reverse / bugfix / feature` giữ nguyên. Thay đổi:

| Chế độ | Thay đổi ở v2 |
|---|---|
| `new` | Như Mục 2 |
| `reverse` | **[MỚI]** thêm báo cáo phù hợp cấu trúc v2: file nào thiếu, luật nào báo ở sai chủ (monitor check, driver check), callback, cfg nhiều lớp. Báo cáo là dữ liệu cho run `feature` di trú |
| `bugfix` | Test hồi quy viết trước và phải FAIL; **[MỚI]** chạy lại mutation cho các check bị đụng; một bug "missed violation" luôn sinh thêm một test neg mới |
| `feature` | **[MỚI]** requirement mới phải qua K1 (phân loại câu normative của phần chuẩn liên quan) và mutation |
| **[MỚI]** `migrate` | Chuyển một VIP v1 sang cấu trúc v2: đổi tên thư mục và class theo bảng ánh xạ của rule mục 22, tách check `CLASS` khỏi monitor sang `txn_checker`, giữ bằng chứng của trace không bị đụng (`vip carry`) |

---

## 4. Kế hoạch triển khai trong repository

Các gói việc để đưa flow v2 vào skill và script. Cỡ việc: **S** nhỏ (vài file, chủ yếu text), **M** vừa (một script lớn hoặc nhiều script nhỏ), **L** lớn (bộ sinh code hoặc thư viện base).

| WP | Nội dung | File chính | Cỡ | Phụ thuộc |
|---|---|---|---|---|
| WP1 | Duyệt và áp dụng rule v2: thay `VLSIT_VIP_Design_Rule.md`, mirror sang `references/` của 10 skill, cập nhật `BUNDLED_SHA256.txt`; `rule_lookup.py` giữ nguyên định dạng | `spec_template/`, `.claude/skills/*/references`, `.agents/skills/*/references` | S | Duyệt rule |
| WP2 | Template spec: thêm danh sách trạng thái giao thức, ngữ nghĩa acceptance/completion, `idle_value`, field so sánh, cột "runtime-changeable" của knob, profile v2; cập nhật validator | `VLSIT_ASIC_VIP_Specification_Template.md`, `validate_vip_spec.py`, `spec_scaffold.py` | M | WP1 |
| WP3 | Thư viện base: summary từng check, `NOT_EXERCISED`, test base no-traffic, timeout, pending ở `check_phase`, knob mới (`role`, `idle_value`, `en_txn_chk`, `trace_en`), hook method | `vlsit-vip-generator/assets/base/` | M | WP1 |
| WP4 | Bộ sinh: cây v2, đổi tên class, `txn_checker`, `validate()`, X khi idle, README theo thứ tự cố định, `sim/run.py` | `gen_vip_skeleton.py`, `derive_vip_config.py`, `vip_worklist.py`, `impl_check.py` | L | WP2, WP3 |
| WP5 | vPlan và trace: cột mutation, coverage plan tối thiểu, tên `st_*` | `extract_requirements.py`, `trace_lint.py` | M | WP2 |
| WP6 | Qualifier: `vip qual-run --mutate` (tắt từng check qua waiver, chạy test neg, kỳ vọng FAIL), sinh test chủ đề, đọc summary để bắt `NOT_EXERCISED`, kết quả `UNPROVEN` | `run_qual.py`, `collect_qual_results.py`, `create_qual_matrix.py` | M | WP3, WP4 |
| WP7 | Release: CHANGELOG, version base trong manifest, kiểm thứ tự mục README, simulator `NOT_RUN` | `make_manifest.py`, release lint | S | WP4 |
| WP8 | Chế độ `migrate` và báo cáo phù hợp cấu trúc cho `reverse` | `vip.py`, `vip_change.py`, code-analyzer | M | WP4 |
| WP9 | Sinh lại ví dụ APB theo v2, chạy `scripts/selftest.py`, cập nhật README repo và `VLSIT_VIP_Build_Process.md` | `examples/apb`, `docs/` | S | WP4 đến WP7 |
| WP10 | **Chạy thật trên simulator**: chọn simulator có UVM, chạy quickstart và self-test APB, gỡ mọi lỗi lúc chạy | môi trường | M | WP9, có simulator |

**Thứ tự đề xuất:** WP1 → (WP2 ∥ WP3) → WP4 → (WP5 ∥ WP6 ∥ WP7) → WP8 → WP9 → WP10. WP10 là điều kiện để nói VIP "phát hiện được bug"; không có nó, mọi kết quả hành vi vẫn là `NOT_RUN`.

---

## 5. Rủi ro và cách giảm

| Rủi ro | Ảnh hưởng | Giảm thiểu |
|---|---|---|
| Không có simulator UVM trên máy (đúng như hiện tại) | Không có bằng chứng hành vi; K3 đến K7 là `NOT_RUN` | WP10; trong lúc chờ, formal cho `hdl/` (không cần UVM) để có bằng chứng cho các check SVA |
| Đổi tên thư mục và class làm vỡ VIP v1 đang dùng | Người dùng cũ phải sửa testbench | Chế độ `migrate`; giữ `typedef` tên cũ (`<tag>_agent_cfg`) một phiên bản kèm cảnh báo deprecated |
| Mutation làm regression chậm gấp đôi | Thời gian S5 tăng | Chỉ chạy test neg của chính check đó (một test cho mỗi check), không chạy cả regression |
| Bộ coverage tối thiểu khó đóng với giao thức lớn (AXI) | Gate 3 bị chặn lâu | Exclusion có phân loại (VCOV-06); spec được giảm phạm vi theo profile |
| Counterpart độc lập tốn công | S5 chậm | Counterpart chỉ cần phát stimulus theo task, không cần check; sinh khung tự động |
| AI viết check sai nhưng test cũng sai theo | Bug lọt | Biểu thức check được duyệt ở Gate 1 trước khi có code; mutation; review độc lập |

---

## 6. Quyết định cần người dùng chốt

1. Duyệt rule v2 (đặc biệt: đổi tên thư mục, `txn_checker` tách riêng, cấm callback nhưng có hook method, mutation bắt buộc).
2. Simulator nào sẽ dùng cho WP10, và có tool formal không.
3. Có giữ tương thích tên v1 một phiên bản (typedef deprecated) hay chuyển hẳn.

---

## 7. Trạng thái triển khai (2026-12-01)

Kiểm bằng `python scripts/selftest.py --uvm-home <UVM>`: 47 bước PASS, 0 FAIL, 0 SKIP (Python 3.12.10, Verilator 5.053, slang 12.0.0, Accellera UVM 2020.3.1).

| WP | Trạng thái | Ghi chú |
|---|---|---|
| WP1 Rule v2 | Xong | `spec_template/VLSIT_VIP_Design_Rule.md` là v2 (196 rule, gồm 31 rule VPRT về SystemVerilog portable); đã mirror sang 10 skill |
| WP2 Template | Một phần | Knob, ID rule và mục usability contract đã theo v2. Bảng trạng thái giao thức (để sinh coverage reset × state tự động) **chưa** thêm: coverage đó là stub `VIP_TODO(cov-minimum)` |
| WP3 Base library 2.0.0 | Xong | `role`, `idle_value`, `en_txn_chk`, `rec_en` / `xchk_en` / `eot_chk_en`, `waive`, `validate`, hook method, `req_fifo`, no-traffic và pending ở `check_phase`, log transaction theo instance, `vlsit_vip_st_test_base` với `+VLSIT_MUTATE` |
| WP4 Generator | Xong | Cây v2: 81 file cho APB; `txn_checker`, error sequence, bộ đếm check và summary, `<TAG>_VIP_CHK_OFF`, 5 topic test, ví dụ passive, `sim/run.py`, README theo VDOC-01, CHANGELOG, `decisions.md` |
| WP5 vPlan và trace | Xong | Tên test `st_*`; qual lint đòi mutation (QU-07), topic test (QU-08) và evidence portability |
| WP6 Qualifier | Xong | Matrix có mục `topic` và `mut`; runner thêm `+VLSIT_MUTATE`; collector đánh giá `UNPROVEN`; carry chạy lại mutation của check bị sửa |
| WP7 Release | Xong | Manifest ghi base version; checklist có tool matrix (VPRT-03) và cách ghi compliance (VDOC-06) |
| WP8 `migrate` | **Chưa làm** | VIP v1 hiện được sinh lại từ spec rồi port phần viết tay; reverse đã bỏ qua biến nội bộ của VIP khi dựng spec |
| WP9 Ví dụ APB và tài liệu | Xong | Spec APB, README, flow overview, stage checklist, các guide của skill |
| WP10 Chạy thật trên simulator | **Chưa làm** | Cần simulator UVM có functional coverage; đến lúc đó mọi kết quả hành vi là `NOT_RUN` |
| Portability lint | Xong | `shared/scripts/sv_portability_lint.py`, chạy trong `vip check-vip` |

