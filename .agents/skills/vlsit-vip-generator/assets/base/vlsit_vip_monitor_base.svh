/*
 * Project      : VLSIT ASIC VIP Design AI Flow
 * Author       : <USER_NAME> (user)
 * AI Flow      : VLSIT ASIC VIP Design AI Flow
 * Date         : 2026-12-01
 * spec_rev     : n/a (VLSIT VIP base library 2.0.0)
 * Description  : Base monitor. Publishes a new item per transfer (VMON-02), keeps the
 *                outstanding count (VMON-04), holds an objection during a transfer (VMON-05),
 *                writes the per-instance transaction log (VAPI-03), and fails an empty run or
 *                pending transfers at the end of the test (VLIF-05, VCHK-22).
 */
// SPDX-License-Identifier: Apache-2.0

class vlsit_vip_monitor_base #(type ITEM_T = uvm_sequence_item,
                               type CFG_T  = vlsit_vip_agent_cfg) extends uvm_monitor;

  CFG_T cfg;

  // Observed items for subscribers (txn checker, coverage, scoreboard).
  uvm_analysis_port #(ITEM_T) ap;

  // Observed requests for a reactive device driver only (VDRV-04).
  uvm_analysis_port #(ITEM_T) req_ap;

  protected uvm_phase    m_run_phase;
  protected int unsigned m_num_observed;
  protected int          m_trace_fd;

  `uvm_component_param_utils(vlsit_vip_monitor_base #(ITEM_T, CFG_T))

  function new(string name, uvm_component parent);
    super.new(name, parent);
  endfunction

  virtual function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    ap     = new("ap", this);
    req_ap = new("req_ap", this);
  endfunction

  virtual function void start_of_simulation_phase(uvm_phase phase);
    super.start_of_simulation_phase(phase);
    if (cfg.trace_en) begin
      m_trace_fd = $fopen({get_full_name(), ".trace.log"}, "w");
    end
  endfunction

  // Hook: called for every observed item before it is published (VDRV-06).
  virtual function void post_observe(ITEM_T item);
  endfunction

  // Maintains cfg.in_reset from the protocol reset. Implemented by the protocol monitor.
  virtual task track_reset();
  endtask

  // Observes the pins through the monitor clocking block, builds one new item per transfer,
  // calls transfer_started and transfer_ended around it, and calls publish. Implemented by
  // the protocol monitor.
  virtual task collect_trans();
  endtask

  // Publishes a completed transfer. Each call passes a new object (VMON-02).
  function void publish(ITEM_T item);
    m_num_observed++;
    post_observe(item);
    if (m_trace_fd != 0) begin
      $fdisplay(m_trace_fd, "%0t %s", $time, item.convert2string());
    end
    if (cfg.en_monitor_ap) begin
      ap.write(item);
    end
  endfunction

  // Publishes an observed request to a reactive device driver.
  function void publish_request(ITEM_T item);
    req_ap.write(item);
  endfunction

  // Call when a transfer begins.
  function void transfer_started();
    cfg.outstanding++;
    if (m_run_phase != null) begin
      m_run_phase.raise_objection(this, "transfer in flight");
    end
  endfunction

  // Call when a transfer completes or is aborted. The objection drops after drain_time_ns.
  function void transfer_ended();
    if (cfg.outstanding > 0) begin
      cfg.outstanding--;
    end
    if (m_run_phase != null) begin
      fork
        begin
          #(cfg.drain_time_ns * 1ns);
          m_run_phase.drop_objection(this, "transfer done");
        end
      join_none
    end
  endfunction

  virtual task run_phase(uvm_phase phase);
    m_run_phase = phase;
    fork
      track_reset();
      collect_trans();
    join
  endtask

  virtual function void check_phase(uvm_phase phase);
    super.check_phase(phase);
    if (cfg.expect_traffic && m_num_observed == 0) begin
      `uvm_error("VLSIT_VIP_NO_TRAFFIC",
                 "the monitor observed no transfer (VLIF-05); set cfg.expect_traffic = 0 if intended")
    end
    if (cfg.eot_chk_en && cfg.outstanding != 0) begin
      `uvm_error("VLSIT_VIP_PENDING_AT_EOT",
                 $sformatf("%0d transfer(s) started and never ended (VCHK-22)", cfg.outstanding))
    end
  endfunction

  virtual function void final_phase(uvm_phase phase);
    super.final_phase(phase);
    if (m_trace_fd != 0) begin
      $fclose(m_trace_fd);
    end
  endfunction

endclass
