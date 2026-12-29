# Cấu trúc VIP VLSIT v2: chuyên nghiệp và dễ hiểu

> **Cập nhật v2.1** — [Quy tắc hiện hành](../spec_template/VLSIT_VIP_Design_Rule.md) và [hợp đồng bằng chứng](../shared/references/artifact_contract.md) bổ sung R0 nghiên cứu VIP, R1 chọn RTL độc lập và Gate 0 trước thiết kế. DUT chỉ phục vụ kiểm chứng S5. Gate 3 yêu cầu đủ kiểm tra theo chuẩn, self-test và mô phỏng với RTL độc lập sau regression gốc. Counterpart tự viết chỉ phục vụ self-test. Các mốc và kết quả v2.0 dưới đây phản ánh phiên bản trước.

Phiên bản 2.0 · 2026-12-01 (đã duyệt, đã hiện thực trong generator và base library 2.0.0) · Đi kèm [VLSIT_VIP_Design_Rule.md](../spec_template/VLSIT_VIP_Design_Rule.md). Rule là luật; tài liệu này giải thích luật bằng hình và ví dụ cho kỹ sư. Khi hai tài liệu khác nhau, rule thắng.

Thuật ngữ kỹ thuật giữ tiếng Anh. Ví dụ dùng APB (`<tag>` = `apb`).

---

## 1. Nhìn một lần là hiểu

Một VIP có **bốn vòng**, đọc từ trong ra ngoài. Mỗi vòng chỉ phụ thuộc vào vòng bên trong.

```text
            +------------------------------------------------------------+
            |  examples/      cách DÙNG VIP (quickstart, passive)        |
            |  +------------------------------------------------------+  |
            |  |  selftest/   bằng chứng VIP ĐÚNG (VIP là DUT)        |  |
            |  |  +------------------------------------------------+  |  |
            |  |  |  uvm/     agent UVM: cfg, item, driver,        |  |  |
            |  |  |           monitor, txn_checker, coverage       |  |  |
            |  |  |  +------------------------------------------+  |  |  |
            |  |  |  |  hdl/   dây + luật theo chu kỳ (SVA)     |  |  |  |
            |  |  |  |         KHÔNG cần UVM                    |  |  |  |
            |  |  |  +------------------------------------------+  |  |  |
            |  |  +------------------------------------------------+  |  |
            |  +------------------------------------------------------+  |
            +------------------------------------------------------------+
   spec/  = VIP kiểm CÁI GÌ (requirements.csv là nguồn sự thật duy nhất)
```

**Cây thư mục và một câu cho mỗi mục**

```text
apb_vip/
|-- README.md                 Bắt đầu ở đây. Đủ để dùng VIP mà không đọc code.
|-- CHANGELOG.md              Phiên bản nào, spec_rev nào, requirement nào đổi.
|-- spec/                     VIP kiểm CÁI GÌ
|   |-- apb_vip_spec.md         spec đã khóa
|   |-- requirements.csv        requirement -> check -> coverage -> test -> kết quả
|   `-- decisions.md            chỗ mơ hồ đã quyết, waiver, ngoại lệ
|-- hdl/                      DÂY và LUẬT THEO CHU KỲ, không cần UVM
|   |-- apb_defines.svh         độ rộng bus (macro + mặc định)
|   |-- apb_chk_pkg.sv          chỉ số check, mặt nạ REC / X, tên check
|   |-- apb_if.sv               tín hiệu, 3 clocking block, modport
|   `-- apb_checker.sv          SVA: mỗi check một ID, assert/assume/cover
|-- uvm/                      AGENT UVM
|   |-- apb_vip_pkg.sv          package duy nhất người dùng import
|   |-- apb_cfg.svh             object cấu hình duy nhất
|   |-- apb_item.svh            transaction
|   |-- apb_driver_host.svh     phát traffic phía host
|   |-- apb_driver_device.svh   trả lời phía device (reactive)
|   |-- apb_monitor.svh         pin -> item; không check, không drive
|   |-- apb_txn_checker.svh     luật cấp transaction (nếu spec có)
|   |-- apb_coverage.svh        functional coverage
|   |-- apb_agent.svh           lắp ráp mọi thứ ở trên
|   `-- seq/                    apb_base_seq + một sequence cho mỗi capability
|-- base/                     vlsit_vip_base_pkg (dùng chung mọi VIP VLSIT, có version)
|-- selftest/                 BẰNG CHỨNG VIP ĐÚNG
|   |-- apb_counterpart.svh     model giao thức độc lập, phát được cả lỗi
|   |-- apb_st_test_base.svh    test nền: agent VIP + counterpart, đọc +VLSIT_MUTATE
|   |-- tests/                  pos/neg cho mỗi check, reset, passive, 2 instance...
|   `-- regression.list         test x variant x seed -> kết quả mong đợi
|-- examples/
|   |-- quickstart/             host nối device, chạy không cần DUT
|   `-- passive/                chỉ quan sát
`-- sim/
    |-- apb_vip.f               file list cho người dùng (base, hdl, uvm)
    |-- apb_vip_lint.f          chỉ hdl/, không cần UVM
    |-- quickstart.f, passive.f, selftest.f   mỗi file là một build đầy đủ
    `-- run.py                  một lệnh: build, chạy, gom kết quả
```

**Tìm nhanh: tôi muốn ... thì mở ...**

| Tôi muốn | Mở |
|---|---|
| Dùng VIP lần đầu | `README.md` mục Quickstart, rồi `examples/quickstart/` |
| Biết VIP kiểm luật nào, ở mục nào của chuẩn | `README.md` mục Check list, hoặc `spec/requirements.csv` |
| Hiểu một lỗi `[APB_ERRM_PADDR_STABLE]` | Tìm ID đó trong `requirements.csv` → cột spec clause; code ở `hdl/apb_checker.sv` |
| Đổi độ rộng bus | `+define+APB_VIP_ADDR_W=16` khi compile (không sửa source) |
| Đổi hành vi lúc chạy (delay, response, X) | Knob trong `apb_cfg` (bảng trong README) |
| Tắt một check có lý do | Waiver trong cfg + ghi `spec/decisions.md` |
| Tạo lỗi có chủ đích | `item.inj = ...` hoặc `apb_error_seq` |
| Thêm hành vi riêng | Subclass + factory override, hoặc hook method |
| Biết VIP đã được kiểm chứng tới đâu | Traceability report và qualification report của release |
| Gắn checker vào DUT ở SoC, không dùng UVM | `hdl/apb_checker.sv` (bind được) |

---

## 2. Dữ liệu chạy như thế nào

```mermaid
flowchart LR
    T["Test / virtual seq"] --> S["Sequence (seq/)"]
    S --> Q["Sequencer"]
    Q --> D["Driver host/device"]
    D -->|host_cb / device_cb| I["apb_if"]
    I <--> U["DUT hoặc counterpart"]
    I -->|mon_cb| M["Monitor"]
    I --> K["apb_checker (SVA)<br/>luật SIG/SEQ"]
    M -->|"ap (item mới mỗi transfer)"| X["txn_checker<br/>luật TXN"]
    M --> C["Coverage"]
    M --> B["Scoreboard của dự án<br/>(ngoài VIP)"]
    M -.->|"đường request riêng<br/>(chỉ device reactive)"| D
```

Ba điều cần nhớ:

1. **Hai đường kiểm độc lập.** SVA đọc thẳng pin; txn checker đọc item của monitor. Nếu monitor decode sai, SVA vẫn bắt được lỗi ở pin.
2. **Monitor không biết driver tồn tại.** Nó thấy traffic của VIP và của DUT theo cùng một cách, nên passive mode có giá trị như active.
3. **Device reactive nhận request qua đường riêng**, không qua analysis port, để việc quan sát không bao giờ phải chờ việc trả lời (tránh deadlock).

---

## 3. Ai kiểm cái gì (mỗi luật đúng một chủ)

| Loại luật (cột `Kind` của spec) | Ví dụ APB | Chủ sở hữu | Không được kiểm ở |
|---|---|---|---|
| `SIG`: ổn định, X, giá trị, thời gian | PADDR giữ nguyên trong ACCESS | `apb_checker` (SVA) | monitor, driver |
| `SEQ`: handshake, thứ tự vài chu kỳ | PENABLE lên đúng 1 chu kỳ sau PSEL | `apb_checker` (SVA) | monitor |
| `TXN`: thứ tự giữa transfer, ID, outstanding | (AXI) response khớp ID, không vượt outstanding | `apb_txn_checker` | SVA |
| `CFG`: tổ hợp option | Bật PPROT khi profile APB3 | `apb_cfg::validate()` | lúc chạy |
| Đúng dữ liệu end-to-end | Ghi rồi đọc lại đúng giá trị | Scoreboard của dự án | VIP |

Vì sao tách: một lỗi bị báo **hai lần** làm người debug nghi ngờ cả hai; một lỗi **không ai** báo vì mỗi bên nghĩ bên kia lo là bug lọt. Bảng này loại cả hai trường hợp.

---

## 4. Từng file: làm gì, không làm gì, người dùng có sửa không

| File | Làm | Không làm | Người dùng sửa? |
|---|---|---|---|
| `apb_defines.svh` | Macro độ rộng có mặc định | Logic | Không; dùng `+define+` |
| `apb_if.sv` | Tín hiệu, `host_cb` / `device_cb` / `mon_cb`, modport, chứa checker | Phụ thuộc UVM | Không |
| `apb_checker.sv` | Mỗi check: 1 property, assert/assume theo role, cover antecedent, check X, enable theo ID | Gọi UVM trực tiếp (bọc macro) | Không; waiver qua cfg |
| `apb_vip_pkg.sv` | Include class theo thứ tự, `typedef` virtual interface, `spec_rev`, version | Code logic | Không |
| `apb_cfg.svh` | Mọi knob + `vif` + waiver + `validate()` | Đổi knob lúc có traffic | Có: set knob trong test |
| `apb_item.svh` | Field giao thức, `inj` + `exp_chk_id`, status, timestamp, `convert2string` | Ghi lỗi phát hiện được vào `inj` | Có thể subclass |
| `apb_driver_host.svh` | Phát item qua clocking block, X khi idle, xử lý reset bất kỳ lúc nào | Kiểm luật giao thức | Override hook nếu cần |
| `apb_driver_device.svh` | Trả lời theo knob latency/back-pressure/response | Chặn monitor | Override hook nếu cần |
| `apb_monitor.svh` | Pin → item mới, đếm outstanding, `in_reset`, objection khi đang transfer | Check, drive, đọc queue của driver | Hiếm khi |
| `apb_txn_checker.svh` | Luật TXN, queue có giới hạn, báo pending ở `check_phase` | Lặp lại luật của SVA | Không |
| `apb_coverage.svh` | Bộ coverage tối thiểu (Mục 8) | Lấy mẫu từ stimulus | Có thể subclass thêm cross |
| `apb_agent.svh` | Tạo monitor luôn; driver/sequencer khi active; txn checker, coverage theo enable | Logic giao thức | Không |
| `seq/` | Một sequence cho mỗi capability, field `rand` | Hard-code giá trị test, drive reset | Có: viết sequence mới từ base |

---

## 5. Dùng VIP trong ba bước

```systemverilog
// tb_top.sv: nối interface và đưa nó vào cfg trước run_test()
module tb_top;
  import uvm_pkg::*;
  import apb_vip_pkg::*;
  logic pclk = 0, presetn = 0;
  always #5 pclk = ~pclk;
  apb_if u_apb_if (.pclk(pclk), .presetn(presetn));
  // ... DUT nối vào u_apb_if ...
  initial begin
    uvm_config_db#(apb_vif_t)::set(null, "uvm_test_top", "apb_vif", u_apb_if);
    #100 presetn = 1;
  end
  initial run_test();
endmodule

// my_test.sv
class my_test extends uvm_test;
  `uvm_component_utils(my_test)
  apb_agent m_apb;

  function new(string name, uvm_component parent);
    super.new(name, parent);
  endfunction

  function void build_phase(uvm_phase phase);
    apb_cfg cfg = apb_cfg::type_id::create("cfg");          // Bước 1: cfg + vif + role
    if (!uvm_config_db#(apb_vif_t)::get(this, "", "apb_vif", cfg.vif))
      `uvm_fatal("APB_VIP_CFG", "apb_vif not set")
    cfg.role      = VIP_HOST;
    cfg.is_active = 1;
    uvm_config_db#(apb_cfg)::set(this, "m_apb", "cfg", cfg);  // Bước 2: set + tạo agent
    m_apb = apb_agent::type_id::create("m_apb", this);
  endfunction

  task run_phase(uvm_phase phase);
    apb_rw_seq seq = apb_rw_seq::type_id::create("seq");     // Bước 3 (tùy chọn)
    phase.raise_objection(this);
    seq.start(m_apb.sequencer);
    phase.drop_objection(this);
  endtask
endclass
```

Không có bước thứ tư. Nếu một VIP cần thêm bước (set thêm key, tạo thêm object, gọi hàm init), VIP đó vi phạm VAPI-01.

---

## 6. Một lỗi trông như thế nào

Thông báo khi vi phạm (định dạng cố định, VCHK-02):

```text
UVM_ERROR @ 1250ns [APB_ERRM_PADDR_STABLE] VREQ-APB-0002 IHI0024C §3.1:
  PADDR changed in ACCESS: was 0x0000_1000, now 0x0000_1004 (psel=1 penable=1)
```

(Số mục của chuẩn ở ví dụ này chỉ để minh họa định dạng, chưa đối chiếu với IHI0024.)

Từ một dòng log: biết luật (check ID), requirement, mục của chuẩn, cái đã thấy và thời điểm.

Bảng tổng kết cuối test (VCHK-07, VLIF-06):

```text
---- APB VIP check summary (u_apb_if) ----------------------------------
check_id                       fired  antecedent  state
APB_ERRM_PADDR_STABLE              1         412  ACTIVE
APB_ERRM_PENABLE_SETUP             0         412  ACTIVE
APB_RECS_PSLVERR_LOW               0           0  NOT_EXERCISED   <- test chưa chạm tới
APB_ERRS_PREADY_X                  0         824  WAIVED (DEC-003)
------------------------------------------------------------------------
```

Dòng `NOT_EXERCISED` là cảnh báo vacuity: check "pass" chỉ vì tình huống chưa từng xảy ra.

**Bật/tắt check có ba cấp (VCHK-03), không bao giờ sửa source:**

| Cấp | Cách làm | Ví dụ |
|---|---|---|
| Một check | Waiver theo ID trong cfg, kèm lý do | `cfg.waive("APB_ERRS_PREADY_X", "DEC-003")` |
| Một nhóm | `rec_en`, `xchk_en`, `eot_chk_en` | `cfg.rec_en = 0` (in cảnh báo một lần) |
| Cả checker | Define khi compile | `+define+APB_VIP_CHK_OFF` |

Checker còn tự kiểm tham số của chính nó lúc time 0 (`APB_AUX_*`), ví dụ báo lỗi khi độ rộng địa chỉ nằm ngoài miền chuẩn cho phép.

---

## 7. Tạo lỗi có chủ đích và mở rộng

**Tạo lỗi (error injection)** bằng field của item, không cần callback:

```systemverilog
apb_item it = apb_item::type_id::create("it");
start_item(it);
if (!it.randomize() with { inj == APB_INJ_PADDR_CHANGE_IN_ACCESS; })
  `uvm_error("APB_VIP_SEQ", "randomize failed")
finish_item(it);   // driver tạo đúng một vi phạm; exp_chk_id = APB_ERRM_PADDR_STABLE
```

**Bốn cách mở rộng** (VEXT-02), từ nhẹ đến nặng:

| Cách | Khi nào | Ví dụ |
|---|---|---|
| Knob cfg | Hành vi đã được dự tính | `cfg.device_latency_max = 8` |
| Subclass item/sequence | Thêm constraint, field | `my_apb_item extends apb_item` + factory override |
| Hook method | Chèn hành vi quanh lúc drive/observe | override `pre_drive(item)` trong subclass driver |
| Subscribe `ap` | Thêm scoreboard, logger, coverage riêng | `m_apb.ap.connect(my_sb.analysis_export)` |

Vì sao không dùng `uvm_callback`: hook method + factory làm được cùng việc, ít code nền, không có bẫy thứ tự đăng ký callback, và debug được bằng cách đọc một class.

---

## 8. Coverage tối thiểu (VCOV-03)

| Nhóm | Câu hỏi nó trả lời |
|---|---|
| (a) field và enum | Mọi loại transfer, mọi giá trị response đã xảy ra chưa? |
| (b) biên | Delay/length/latency ở min và max hợp lệ chưa? Giá trị vi phạm (qua injection) đã thấy chưa? |
| (c) reset × state | Reset đã đến ở mọi pha của transfer (idle, setup, access, wait) chưa? |
| (d) outstanding và back-pressure | Đã có lúc 0, 1, tối đa chưa? |
| (e) transition | Write rồi read, read rồi write, back-to-back đã có chưa? |
| (f) injection | Mỗi loại lỗi tiêm vào đã được monitor quan sát chưa? |
| (g) antecedent | Mỗi assertion đã có cơ hội fire chưa? |

---

## 9. Self-test: bằng chứng VIP đúng

```text
selftest/tests/
  st_<check_id>_pos      đúng tại biên         -> 0 lỗi
  st_<check_id>_neg      vượt biên 1 đơn vị    -> đúng 1 lỗi, đúng ID
  st_<cap>_cap           mỗi capability        -> monitor thu lại khớp
  st_reset_<state>       reset ở mỗi pha       -> phục hồi, không treo
  st_passive             VIP passive + counterpart -> VIP không drive pin
  st_two_instances       2 agent, lỗi ở 1 bên  -> bên kia sạch
  st_x_idle              counterpart đọc sớm   -> lộ lỗi X
  st_double_fault        2 lỗi độc lập         -> đủ 2 ID
+ checker mutation (tự động): tắt từng check -> test neg của nó phải FAIL
```

**Checker mutation** là bước mới của v2 và rẻ nhất: dùng lại waiver có sẵn để tắt từng check, chạy lại test neg của nó. Nếu tắt check mà test vẫn PASS thì test đó không thật sự phụ thuộc vào check, nghĩa là check chưa được chứng minh (`UNPROVEN`).

Không dùng host nối device của chính VIP làm bằng chứng: hai bên có thể hiểu sai chuẩn giống nhau. Counterpart phải độc lập.

---

## 10. Profile tùy chọn

Lõi luôn giống nhau. Tính năng thêm nằm trong thư mục riêng, chỉ có khi spec chọn profile:

| Profile | Thư mục | Khi nào |
|---|---|---|
| `ral` | `ral/` | Bus thanh ghi (APB, AXI-Lite, AHB): nên có |
| `suite` | `suite/` | Giao VIP cho đội DUT khác: bộ test compliance cho DUT |
| `formal` | `formal/` | Có tool formal; giao thức handshake nhỏ: nên có |
| `env` | `env/` | Nhiều agent cùng giao thức cần phối hợp |
| `trace` | `trace/` | Cần log transaction dạng text |
| `ipxact` | `ipxact/` | Lắp ráp tự động |

VIP chỉ-monitor: bỏ driver, sequence, sequencer; giữ monitor, hai checker, coverage và self-test passive.

---

## 11. Lộ trình từ tối thiểu đến đầy đủ

| Mốc | Có gì | Dùng được cho |
|---|---|---|
| VIP-1 Functional | `hdl/` + agent + quickstart; mọi check MUST đã cài | Bắt đầu tích hợp với DUT (chưa phải bằng chứng) |
| VIP-2 Qualified | Self-test đủ, mutation không còn `UNPROVEN`, coverage đóng | Tin được kết quả pass/fail |
| VIP-3 Release | Nhiều seed, mọi variant, người mới dùng thử, review độc lập | Giao cho đội khác, dùng lại ở dự án khác |

---

## 12. So với guide gốc và với v1

| Chủ đề | Guide gốc | v1 | v2 |
|---|---|---|---|
| Thư mục | `src/common, interface, agent, checkers, ...` (~45 file) | `rtl_if/ uvm/ qual/ example/ doc/ filelist/` | `hdl/ uvm/ selftest/ examples/ sim/` + README ở gốc (12 file lõi) |
| SVA | `[optional]` | Bắt buộc | Bắt buộc, kèm check X, summary, `NOT_EXERCISED` |
| Check cấp transaction | `proto_checker` riêng | Trong monitor | `txn_checker` riêng; monitor không check |
| Config | 2 class | 1 class | 1 class + `validate()` + quy định ownership |
| Mở rộng | Callback tùy chọn | Cấm callback | Cấm callback, thêm hook method |
| Kiểm chứng VIP | Nêu nguyên tắc | pos/neg + expect catcher | + checker mutation + bộ test chủ đề bắt buộc |
| Đầu vào | YAML | Spec template | Spec template; YAML ánh xạ vào template |
