/*
 * Project      : VLSIT ASIC VIP Design AI Flow
 * Author       : <USER_NAME> (user)
 * AI Flow      : VLSIT ASIC VIP Design AI Flow
 * Date         : 2026-12-01
 * spec_rev     : n/a (VLSIT VIP base library 2.0.0)
 * Description  : Base of the transaction-level checker (VCHK-20 to VCHK-23). It subscribes to
 *                the monitor, owns the TXN checks, and reports pending work in check_phase.
 */
// SPDX-License-Identifier: Apache-2.0

class vlsit_vip_txn_checker_base #(type ITEM_T = uvm_sequence_item,
                                   type CFG_T  = vlsit_vip_agent_cfg) extends uvm_subscriber #(ITEM_T);

  CFG_T cfg;

  `uvm_component_param_utils(vlsit_vip_txn_checker_base #(ITEM_T, CFG_T))

  function new(string name, uvm_component parent);
    super.new(name, parent);
  endfunction

  // The protocol txn checker overrides write to run its CLASS checks on each observed item.
  virtual function void write(ITEM_T t);
  endfunction

  // Reports requests still waiting for a response at the end of the test (VCHK-22).
  virtual function void check_pending();
  endfunction

  virtual function void check_phase(uvm_phase phase);
    super.check_phase(phase);
    if (cfg.eot_chk_en) begin
      check_pending();
    end
  endfunction

endclass
