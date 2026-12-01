/*
 * Project      : VLSIT ASIC VIP Design AI Flow
 * Author       : <USER_NAME> (user)
 * AI Flow      : VLSIT ASIC VIP Design AI Flow
 * Date         : 2026-12-01
 * spec_rev     : n/a (VLSIT VIP base library 2.0.0)
 * Description  : Base sequencer. It carries the cfg handle so sequences can read the knobs
 *                through p_sequencer or m_sequencer.
 */
// SPDX-License-Identifier: Apache-2.0

class vlsit_vip_sequencer_base #(type ITEM_T = uvm_sequence_item,
                                 type CFG_T  = vlsit_vip_agent_cfg) extends uvm_sequencer #(ITEM_T);

  CFG_T cfg;

  `uvm_component_param_utils(vlsit_vip_sequencer_base #(ITEM_T, CFG_T))

  function new(string name, uvm_component parent);
    super.new(name, parent);
  endfunction

endclass
