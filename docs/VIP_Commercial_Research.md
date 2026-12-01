# Nghiên cứu VIP thương mại: cấu trúc, kiểm soát check và qualification

Phiên bản 1.0 · 2026-12-01 · Bản tổng hợp tiếng Việt. Ghi chú gốc kèm URL cho từng phát biểu nằm ở [_research_commercial_vip_raw.md](_research_commercial_vip_raw.md); mọi trích dẫn dưới đây có thể tra ngược về đó.

---

## 1. Phạm vi và giới hạn của nguồn

- **Đối tượng:** Synopsys VC VIP (SVT), Cadence VIP (TripleCheck, Denali), Siemens Questa VIP (QVIP, gồm Avery), Truechip, SmartDV; checker tham chiếu Arm AXI4 SVA (DUI 0534B); VIP formal (Jasper ABVIP, Synopsys AIP); phương pháp mở từ DVCon (Veriest, VerifWorks, Synopsys AIP).
- **Giới hạn:**
  - User guide của các hãng nằm sau đăng nhập (SolvNetPlus, Cadence Support, SupportNet).
  - Mọi trang cadence.com đều trả HTTP 403, nên thông tin về Cadence chỉ lấy từ đoạn trích của kết quả tìm kiếm.
- **Chưa kiểm chứng được (UNVERIFIED), nên không dùng làm căn cứ:**
  - exception list và exception object của Synopsys SVT
  - `svt_axi_system_configuration`
  - `SVT_AXI_MAX_DATA_WIDTH`
  - "VIP Smartsearch"
  - layout thư mục giao hàng của mọi hãng
  - định dạng trace file của Cadence
  - tên API per-assertion hiện hành của QVIP
- **Thang tin cậy:**
  - Cao: Arm DUI 0534B (đọc toàn văn PDF) và các bài DVCon.
  - Trung bình: blog và fact sheet của hãng.
  - Thấp: đoạn trích tìm kiếm và diễn đàn.

---

## 2. Phát hiện theo 10 chủ đề

| # | Chủ đề | Hãng làm gì (có nguồn) | Bài học cho VLSIT |
|---|---|---|---|
| 1 | Kiến trúc lớp | Synopsys: package base `svt_uvm_pkg` nằm dưới package giao thức `svt_axi_uvm_pkg`; agent `svt_axi_master_agent`. QVIP: BFM và SVA nằm chung một module, có lớp UVM ở trên. Synopsys từng tách **port monitor** (chỉ check cổng, mọi topology) khỏi **bus monitor** (check xuyên cổng, memory map, ID). | Base package dùng chung cho mọi VIP là chuẩn công nghiệp → giữ `vlsit_vip_base_pkg`. Tách check cấp cổng (agent) khỏi check cấp hệ thống (profile `env`). |
| 2 | Cấu hình | Synopsys: một object cấu hình cho mỗi cổng (`svt_axi_port_configuration`), trong đó `data_width` là field chạy, đưa qua `config_db`. Arm: độ rộng và giới hạn là parameter, có assert `AUX` tự kiểm tham số. Cadence (cũ): macro `VR_AXI_MAX_DATA_WIDTH=512` làm vỡ một cover item, phải thêm macro thứ hai. Denali: hàng nghìn file SOMA, bài DVCon India 2024 thay bằng một file metadata cộng randomization. | Một cfg cho mỗi agent, có kiểm tra hợp lệ. Tham số chỉ dùng cho độ rộng. Nếu dùng max-width thì coverage phải co giãn theo độ rộng đang dùng. Checker tự kiểm tham số của mình. |
| 3 | Tiêm lỗi | Cả 4 hãng dùng **callback**: Synopsys, Cadence (callback có sẵn và callback người dùng), QVIP (`do_callback`), Truechip. Veriest (DVCon): enum lỗi trong item, mỗi giá trị trùng với ID của checker; driver tiêm lỗi; mọi checker được test. DVCon "Embrace Errors": các hãng chưa có cách chuẩn để testbench xử lý lỗi được tiêm. | Thống nhất tiêm lỗi với self-test: `inj` + `exp_chk_id` trong item, kỳ vọng lỗi suy ra tự động. Toàn bộ logic tiêm nằm trong driver, sequence chỉ chọn giá trị `inj`. |
| 4 | Check: ID, bật/tắt, mức độ | Arm: `AXI4_{ERRM,ERRS,RECM,RECS,AUX}_*` kèm mục spec. Công tắc theo nhiều cấp: `RecommendOn`, `RecMaxWaitOn`, `AXI4_XCHECK_OFF`, `AXI4PC_EOS_OFF`, `AXI4PC_OFF` (tắt cả module mà không sửa bench); in cảnh báo một lần khi tắt cả nhóm. Mentor: bật/tắt từng assertion qua `set_config`. Cadence: `has_checks` toàn cục và bỏ qua theo ID; nhân viên Cadence khuyên tắt check thay vì che message; có người hỏi cách hạ severity nhưng không ai trả lời. | Ba cấp kiểm soát (theo ID, theo nhóm REC/X/EOT, cả checker bằng define), cảnh báo khi tắt nhóm, không che message. Hạ severity được ghi log. |
| 5 | Coverage và vPlan | Synopsys: vPlan và coverage dựng sẵn, coverage của test suite ánh xạ vào plan. Cadence TripleCheck: vPlan chạy được bám theo spec; coverage và test suite lọc theo file cấu hình của người dùng. QVIP: test plan, test và coverage giao dạng source SV và XML. OpenTitan: testplan Hjson ánh xạ kết quả regression. | Coverage lọc theo cấu hình (tính năng không hỗ trợ không hiện ra như lỗ hổng). Plan đọc được bằng máy (`requirements.csv`). |
| 6 | Debug | Synopsys: Verdi Protocol Analyzer. Cadence: Indago Protocol Debug, xem được FSM. QVIP: nhiều file log theo từng mức (transaction, tín hiệu), mỗi instance một logger riêng. Truechip TruEYE: xem FSM và gợi ý nguyên nhân lỗi. | Không làm GUI. Thay vào đó: log transaction riêng cho từng instance, message mang ID, bảng tổng kết check cuối test (fired, antecedent, `NOT_EXERCISED`). |
| 7 | Dễ dùng và giao hàng | Ví dụ AXI công khai của Synopsys cần khoảng **8 bước**; Arm khoảng 7 bước. QVIP Configurator đọc netlist và sinh testbench cùng script cho mọi simulator lớn. Mã hóa source (encrypted) phổ biến. | Hợp đồng **3 bước** là lợi thế cạnh tranh thật sự của VIP nội bộ. Source đọc được, không mã hóa. |
| 8 | Qualification và compliance | PCI-SIG và USB-IF chứng nhận **design IP và silicon**; **không tìm thấy** tổ chức nào chứng nhận VIP. "Compliance" của VIP là lời tự công bố của hãng, dựa vào test suite. Veriest: master và slave nối lưng, thêm agent passive; scoreboard so monitor với stimulus; test cho từng checker; reset giữa transaction. Synopsys AIP: hai bench kiểm chứng (nối lưng và so với một AIP tham chiếu có sẵn), tìm ra 16 lỗi trước khi phát hành. | Không bao giờ viết "certified". Ghi claim dạng "requirement X của chuẩn Y được phủ bởi check và test Z, đạt trên simulator S". Kiểm chéo với checker tham chiếu (Arm SVA) khi có. |
| 9 | Mở rộng | Callback là điểm mở rộng chủ đạo của hãng. Factory dùng để thay thế component. Sequence library giao dạng source. | VLSIT giao source đọc được nên dùng subclass + factory + hook method. Lý do được ghi ngay trong rule VDRV-06. |
| 10 | Tái dùng từ block lên SoC | Check chạy được ở cả active và passive. Synopsys AIP dùng bind, dùng lại từ formal của IP đến simulation và emulation ở SoC. Checker nên là `interface` (module không đặt được trong interface; construct `checker` được tool hỗ trợ không đều). Một property viết một lần, assert hay assume tùy role. Bảng role của Synopsys tránh ràng buộc quá chặt khi dùng làm assume. ABVIP formal tìm ra lỗi corner case mà simulation bỏ sót. | Checker là `interface` bind được; role table được duyệt khi dùng formal; profile `formal` ở mức SHOULD. |

---

## 3. Điểm đau của người dùng VIP thương mại

| Điểm đau | Bằng chứng | VLSIT v2 xử lý thế nào |
|---|---|---|
| Khó debug, nhất là khi source bị mã hóa | Veriest: không nên để người dùng phải debug VIP | Source đọc được; message có ID kèm mục spec; summary cuối test |
| Cấu hình phình to | Hàng nghìn file SOMA; cần macro thứ hai để sửa coverage | Một cfg, `validate()`, mặc định chạy được ngay |
| Bật/tắt check thô (tắt hết hoặc không) | Diễn đàn Cadence | Ba cấp kiểm soát (VCHK-03) |
| Không đổi được severity | Câu hỏi không được trả lời | VCHK-04: REC hạ được, ERR chỉ qua waiver có log |
| Checker tham chiếu cũng có false positive | Diễn đàn Arm về `ERRM_WDATA_NUM` | Waiver có lý do và người review; kiểm chéo VQUA-12 |
| Testbench không có cách chuẩn để xử lý lỗi được tiêm | DVCon "Embrace Errors" | `exp_chk_id` cộng expect catcher (VQUA-04) |

---

## 4. So sánh từng hãng (tóm tắt)

| Khía cạnh | Synopsys | Cadence | Siemens QVIP | Arm AXI SVA | VLSIT v2 |
|---|---|---|---|---|---|
| Base package dùng chung | Có (`svt_uvm_pkg`) | Không rõ | Không rõ | — | Có (`vlsit_vip_base_pkg`) |
| Cấu hình | Cfg theo cổng, độ rộng là field chạy | Agent cfg, PureView, SOMA | GUI Configurator | Parameter | Một cfg, macro cho độ rộng |
| Tiêm lỗi | Callback | Callback | Callback | — | Field `inj` của item |
| ID của check | UNVERIFIED | Có (định dạng UNVERIFIED) | UNVERIFIED | `AXI4_ERRM_*`... kèm mục spec | `<TAG>_ERRM_*`... kèm VREQ và mục spec |
| Kiểm soát check | Toàn cục hoặc chọn lọc | `has_checks`, theo ID | Theo từng assertion | Nhiều cấp | Ba cấp |
| Coverage và plan | Dựng sẵn | Lọc theo cấu hình | SV và XML | Không có | Sinh từ spec, lọc theo cấu hình |
| Debug | Protocol Analyzer | Indago | Log nhiều mức | Message | Log theo instance, summary |
| Bằng chứng | Test suite | TripleCheck | Compliance test | Mục spec | pos/neg, mutation, trace report |

---

## 5. Tác động lên flow và rule v2

| Phát hiện | Thay đổi trong rule v2 |
|---|---|
| Arm phân loại AUX, check tự kiểm tham số | VNAM-06 (lớp `AUX`), VCHK-17 |
| Kiểm soát nhiều cấp, cảnh báo khi tắt nhóm, không che message | VCHK-03 |
| Hạ severity là nhu cầu thật | VCHK-04 |
| Checker là `interface`, không dùng module hay `checker` | VCHK-16 |
| Ràng buộc quá chặt khi dùng làm assume | VCHK-18 |
| Coverage lọc theo cấu hình | VCOV-07 |
| Bẫy của max-width (Cadence) | VIFC-09, VCOV-05 |
| Tiêm lỗi thống nhất với self-test (Veriest) | VDRV-05, VITM-03, VQUA-04 |
| Tách check cổng và check hệ thống (Synopsys) | VOPT-01, profile `env` có `system_checker` |
| Log riêng cho từng instance (QVIP) | VAPI-03 |
| Không ai chứng nhận VIP | VDOC-06 |
| Kiểm chéo với checker tham chiếu (Synopsys AIP) | VQUA-12 |
| Hãng dùng callback | Giữ quyết định cấm `uvm_callback`, lý do ghi ở VDRV-06 |

**Chỗ VLSIT cố ý khác hãng:**
- **Không dùng callback.** Source đọc được, nên subclass cộng factory đủ dùng.
- **Không làm GUI debug.** Thay bằng log và summary.
- **Có checker mutation.** Không thấy hãng nào công bố bước này.
- **Hợp đồng 3 bước,** thay vì khoảng 8 bước như ví dụ công khai của Synopsys.

---

## 6. Việc nên làm tiếp để nâng độ tin cậy

1. Đối chiếu các mục UNVERIFIED với tài liệu có license nếu dự án có quyền truy cập SolvNetPlus, Cadence Support hoặc SupportNet.
2. Đọc toàn văn bài DVCon của Veriest ("Methodology for checking UVM VIPs") và bài Synopsys AIP best practice. Hiện mới đọc qua slide hoặc tóm tắt.
3. Tải Arm protocol assertions (nếu license cho phép) để làm checker tham chiếu cho VQUA-12 khi build VIP AXI.
