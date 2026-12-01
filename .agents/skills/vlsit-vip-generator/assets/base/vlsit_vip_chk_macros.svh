/*
 * Project      : VLSIT ASIC VIP Design AI Flow
 * Author       : <USER_NAME> (user)
 * AI Flow      : VLSIT ASIC VIP Design AI Flow
 * Date         : 2026-12-01
 * spec_rev     : n/a (VLSIT VIP base library 2.0.0)
 * Description  : Checker macros shared by every generated VIP checker. UVM-free (VIFC-06).
 *                Define VLSIT_VIP_UVM to report through UVM; define VLSIT_VIP_FORMAL to remove
 *                reporting and counters and to map the checks of the non-DUT role to assume.
 *                Only the SVA subset of VPRT-30 is used.
 */
// SPDX-License-Identifier: Apache-2.0
`ifndef VLSIT_VIP_CHK_MACROS_SVH
`define VLSIT_VIP_CHK_MACROS_SVH

// Reporting actions (VCHK-02). UVM calls are guarded so formal and lint tools never see them.
`ifdef VLSIT_VIP_UVM
  `define VLSIT_VIP_REPORT_ERR(ID, MSG) \
    uvm_pkg::uvm_report_error(ID, MSG, uvm_pkg::UVM_NONE, `__FILE__, `__LINE__)
  `define VLSIT_VIP_REPORT_WARN(ID, MSG) \
    uvm_pkg::uvm_report_warning(ID, MSG, uvm_pkg::UVM_NONE, `__FILE__, `__LINE__)
`else
  `define VLSIT_VIP_REPORT_ERR(ID, MSG) $error("[%s] %s", ID, MSG)
  `define VLSIT_VIP_REPORT_WARN(ID, MSG) $warning("[%s] %s", ID, MSG)
`endif

// Unimplemented check stub (VCHK-05): announces itself at time 0 and at the end of simulation.
// Remove the stub and the VIP_TODO marker comment only when the check is implemented.
`ifdef VLSIT_VIP_FORMAL
  `define VLSIT_VIP_CHK_TODO(ID, REQ)
`else
  `define VLSIT_VIP_CHK_TODO(ID, REQ) \
    initial begin : g_todo_start_``ID \
      `VLSIT_VIP_REPORT_WARN(`"ID`", {REQ, " VIP_TODO check is not implemented"}); \
    end \
    final begin : g_todo_end_``ID \
      `VLSIT_VIP_REPORT_WARN(`"ID`", {REQ, " VIP_TODO check is not implemented"}); \
    end
`endif

// ERR / REC check macros. Arguments:
//   ID    check ID without quotes, also the suffix of the enable index CHK_IDX_<ID>
//   ROLE  M, S, or B: the role that must obey the requirement (selects assert or assume in formal)
//   REQ   requirement ID string, MSG message string (spec reference and short text)
//   PROP  property expression without clock and disable condition
//   ANTE  antecedent expression for the paired cover (VCHK-12)
// The enclosing checker defines w_clk, w_rst_active, i_chk_en, LPARA_ASSUME_M/S/B, and in
// simulation the counters r_fire_cnt and r_ante_cnt (VCHK-07). Action blocks hold only a counter
// increment and one report call (VPRT-32).
`ifdef VLSIT_VIP_FORMAL
  `define VLSIT_VIP_CHK_ERR(ID, ROLE, REQ, MSG, PROP, ANTE) \
    if (LPARA_ASSUME_``ROLE) begin : g_chk_``ID \
      m_``ID : assume property (@(posedge w_clk) disable iff (w_rst_active || !i_chk_en[CHK_IDX_``ID]) PROP); \
    end else begin : g_chk_``ID``_a \
      a_``ID : assert property (@(posedge w_clk) disable iff (w_rst_active || !i_chk_en[CHK_IDX_``ID]) PROP); \
    end \
    c_``ID : cover property (@(posedge w_clk) disable iff (w_rst_active) ANTE);
  `define VLSIT_VIP_CHK_REC(ID, ROLE, REQ, MSG, PROP, ANTE) \
    `VLSIT_VIP_CHK_ERR(ID, ROLE, REQ, MSG, PROP, ANTE)
`else
  `define VLSIT_VIP_CHK_ERR(ID, ROLE, REQ, MSG, PROP, ANTE) \
    a_``ID : assert property (@(posedge w_clk) disable iff (w_rst_active || !i_chk_en[CHK_IDX_``ID]) PROP) \
      else begin r_fire_cnt[CHK_IDX_``ID]++; `VLSIT_VIP_REPORT_ERR(`"ID`", {REQ, " ", MSG}); end \
    c_``ID : cover property (@(posedge w_clk) disable iff (w_rst_active) ANTE) r_ante_cnt[CHK_IDX_``ID]++;
  `define VLSIT_VIP_CHK_REC(ID, ROLE, REQ, MSG, PROP, ANTE) \
    a_``ID : assert property (@(posedge w_clk) disable iff (w_rst_active || !i_chk_en[CHK_IDX_``ID]) PROP) \
      else begin r_fire_cnt[CHK_IDX_``ID]++; `VLSIT_VIP_REPORT_WARN(`"ID`", {REQ, " ", MSG}); end \
    c_``ID : cover property (@(posedge w_clk) disable iff (w_rst_active) ANTE) r_ante_cnt[CHK_IDX_``ID]++;
`endif

`endif
