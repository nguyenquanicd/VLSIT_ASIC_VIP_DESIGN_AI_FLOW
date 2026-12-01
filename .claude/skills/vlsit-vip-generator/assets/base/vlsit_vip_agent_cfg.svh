/*
 * Project      : VLSIT ASIC VIP Design AI Flow
 * Author       : <USER_NAME> (user)
 * AI Flow      : VLSIT ASIC VIP Design AI Flow
 * Date         : 2026-12-01
 * spec_rev     : n/a (VLSIT VIP base library 2.0.0)
 * Description  : Base configuration of every VLSIT VIP agent (VCFG-01 to VCFG-07). The protocol
 *                cfg extends it with the virtual interface and the protocol knobs.
 */
// SPDX-License-Identifier: Apache-2.0

class vlsit_vip_agent_cfg extends uvm_object;

  // True builds the sequencer and the driver; false makes a passive agent (VAGT-01, VAGT-03).
  bit is_active = 1'b1;

  // Role on the bus; selects the host or the device driver. Independent of is_active (VCFG-02).
  vlsit_vip_role_e role = VIP_HOST;

  // True publishes observed items on the agent analysis port. The monitor always exists.
  bit en_monitor_ap = 1'b1;

  // True builds the functional coverage collector.
  bit en_cov = 1'b1;

  // True builds the transaction-level checker when the protocol has CLASS checks.
  bit en_txn_chk = 1'b1;

  // True sets every random delay to zero for fast debug (VCFG-03).
  bit zero_delays;

  // Payload value while the qualifying signal is inactive (VIFC-10).
  vlsit_vip_idle_e idle_value = VIP_IDLE_X;

  // Time in ns the monitor keeps its objection after a transfer ends (VMON-05).
  int unsigned drain_time_ns = 100;

  // True records transactions and writes a per-instance transaction log (VAPI-03).
  bit trace_en;

  // Group switches of the checks (VCHK-03): recommendations, X checks, end-of-test checks.
  bit rec_en     = 1'b1;
  bit xchk_en    = 1'b1;
  bit eot_chk_en = 1'b1;

  // False declares that the test expects no transfer, so an empty run is no error (VLIF-05).
  bit expect_traffic = 1'b1;

  // Maintained by the monitor: protocol reset asserted; transfers started and not yet ended.
  bit          in_reset;
  int unsigned outstanding;

  // Specification revision implemented by the VIP; set by the protocol cfg.
  string spec_rev;

  protected string m_waiver[string];

  `uvm_object_utils(vlsit_vip_agent_cfg)

  function new(string name = "vlsit_vip_agent_cfg");
    super.new(name);
  endfunction

  // Waives one check by ID; a waiver without a reason is fatal (VCHK-03, VDOC-04).
  function void waive(string chk_id, string reason);
    if (reason == "") begin
      `uvm_fatal("VLSIT_VIP_CFG", $sformatf("waiver of check %s needs a reason", chk_id))
    end
    m_waiver[chk_id] = reason;
  endfunction

  function bit is_waived(string chk_id);
    return m_waiver.exists(chk_id);
  endfunction

  function string waiver_reason(string chk_id);
    return m_waiver.exists(chk_id) ? m_waiver[chk_id] : "";
  endfunction

  // Returns the IDs of all waived checks.
  function void get_waived(ref string ids[$]);
    foreach (m_waiver[k]) begin
      ids.push_back(k);
    end
  endfunction

  // Rejects an unusable configuration before traffic starts (VCFG-04). The protocol cfg
  // extends it (virtual interface, knob ranges) and calls super.validate().
  virtual function void validate();
    if (drain_time_ns == 0) begin
      `uvm_fatal("VLSIT_VIP_CFG", "drain_time_ns must be greater than 0")
    end
  endfunction

  virtual function string convert2string();
    return $sformatf({"is_active=%0b role=%s en_monitor_ap=%0b en_cov=%0b en_txn_chk=%0b ",
                      "zero_delays=%0b idle_value=%s rec_en=%0b xchk_en=%0b eot_chk_en=%0b spec_rev=%s"},
                     is_active, role.name(), en_monitor_ap, en_cov, en_txn_chk, zero_delays,
                     idle_value.name(), rec_en, xchk_en, eot_chk_en, spec_rev);
  endfunction

endclass
