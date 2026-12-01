/*
 * Project      : VLSIT ASIC VIP Design AI Flow
 * Author       : <USER_NAME> (user)
 * AI Flow      : VLSIT ASIC VIP Design AI Flow
 * Date         : 2026-12-01
 * spec_rev     : n/a (VLSIT VIP base library 2.0.0)
 * Description  : Base agent (VAGT-01 to VAGT-04). It validates the cfg, builds the monitor
 *                always, the sequencer and the role's driver when active, the txn checker and
 *                the coverage when enabled; it exposes ap and prints waivers and the check
 *                summary at the end of the test.
 */
// SPDX-License-Identifier: Apache-2.0

class vlsit_vip_agent_base #(type CFG_T      = vlsit_vip_agent_cfg,
                             type ITEM_T     = uvm_sequence_item,
                             type DRV_HOST_T = vlsit_vip_driver_base #(ITEM_T, CFG_T),
                             type DRV_DEV_T  = DRV_HOST_T,
                             type SQR_T      = vlsit_vip_sequencer_base #(ITEM_T, CFG_T),
                             type MON_T      = vlsit_vip_monitor_base #(ITEM_T, CFG_T),
                             type COV_T      = vlsit_vip_cov_base #(ITEM_T, CFG_T),
                             type TXN_T      = vlsit_vip_txn_checker_base #(ITEM_T, CFG_T))
  extends uvm_agent;

  CFG_T       cfg;
  MON_T       monitor;
  SQR_T       sequencer;
  DRV_HOST_T  drv_host;
  DRV_DEV_T   drv_dev;
  COV_T       cov;
  TXN_T       txn_chk;

  // Analysis port of the monitor, exposed at agent level (VAGT-02).
  uvm_analysis_port #(ITEM_T) ap;

  `uvm_component_param_utils(vlsit_vip_agent_base #(CFG_T, ITEM_T, DRV_HOST_T, DRV_DEV_T, SQR_T,
                                                    MON_T, COV_T, TXN_T))

  function new(string name, uvm_component parent);
    super.new(name, parent);
  endfunction

  // True when the protocol has transaction-level checks; the protocol agent overrides it.
  virtual function bit has_txn_checker();
    return 1'b0;
  endfunction

  // Applies waivers and group switches to the checker enable vector; the protocol agent
  // overrides it because it knows the interface type.
  virtual function void apply_check_controls();
  endfunction

  // Prints one summary line per check (VCHK-07); the protocol agent overrides it.
  virtual function void report_check_summary();
  endfunction

  virtual function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db #(CFG_T)::get(this, "", "cfg", cfg)) begin
      `uvm_fatal("VLSIT_VIP_CFG", "no agent cfg in uvm_config_db with key cfg (VCFG-05)")
    end
    cfg.validate();
    `uvm_info("VLSIT_VIP_AGT", {"cfg: ", cfg.convert2string()}, UVM_HIGH)
    monitor = MON_T::type_id::create("monitor", this);
    monitor.cfg = cfg;
    if (cfg.en_cov) begin
      cov = COV_T::type_id::create("cov", this);
      cov.cfg = cfg;
    end
    if (cfg.en_txn_chk && has_txn_checker()) begin
      txn_chk = TXN_T::type_id::create("txn_chk", this);
      txn_chk.cfg = cfg;
    end
    if (cfg.is_active) begin
      sequencer = SQR_T::type_id::create("sequencer", this);
      sequencer.cfg = cfg;
      if (cfg.role == VIP_HOST) begin
        drv_host = DRV_HOST_T::type_id::create("driver", this);
        drv_host.cfg = cfg;
      end else begin
        drv_dev = DRV_DEV_T::type_id::create("driver", this);
        drv_dev.cfg = cfg;
      end
    end
  endfunction

  virtual function void connect_phase(uvm_phase phase);
    super.connect_phase(phase);
    ap = monitor.ap;
    if (cov != null) begin
      monitor.ap.connect(cov.analysis_export);
    end
    if (txn_chk != null) begin
      monitor.ap.connect(txn_chk.analysis_export);
    end
    if (cfg.is_active) begin
      if (cfg.role == VIP_HOST) begin
        drv_host.seq_item_port.connect(sequencer.seq_item_export);
      end else begin
        drv_dev.seq_item_port.connect(sequencer.seq_item_export);
        monitor.req_ap.connect(drv_dev.req_fifo.analysis_export);
      end
    end
  endfunction

  virtual function void start_of_simulation_phase(uvm_phase phase);
    super.start_of_simulation_phase(phase);
    apply_check_controls();
  endfunction

  virtual function void report_phase(uvm_phase phase);
    string ids[$];
    super.report_phase(phase);
    cfg.get_waived(ids);
    foreach (ids[i]) begin
      `uvm_info("VLSIT_VIP_AGT", $sformatf("check %s is waived: %s", ids[i], cfg.waiver_reason(ids[i])),
                UVM_LOW)
    end
    report_check_summary();
  endfunction

endclass
