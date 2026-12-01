/*
 * Project      : VLSIT ASIC VIP Design AI Flow
 * Author       : <USER_NAME> (user)
 * AI Flow      : VLSIT ASIC VIP Design AI Flow
 * Date         : 2026-12-01
 * spec_rev     : n/a (VLSIT VIP base library 2.0.0)
 * Description  : Base driver. Reset at any cycle abandons the item in flight and returns the
 *                sequencer handshake (VDRV-03); empty hook methods are the extension points
 *                (VDRV-06); the device request FIFO never blocks the monitor (VDRV-04).
 */
// SPDX-License-Identifier: Apache-2.0

class vlsit_vip_driver_base #(type ITEM_T = uvm_sequence_item,
                              type CFG_T  = vlsit_vip_agent_cfg) extends uvm_driver #(ITEM_T);

  CFG_T cfg;

  // Requests observed by the monitor for a reactive device driver (VDRV-04). The analysis FIFO
  // is unbounded, so the monitor never waits for the driver.
  uvm_tlm_analysis_fifo #(ITEM_T) req_fifo;

  // Set by get_and_drive between get_next_item and item_done so reset can return the handshake.
  protected bit item_in_flight;

  `uvm_component_param_utils(vlsit_vip_driver_base #(ITEM_T, CFG_T))

  function new(string name, uvm_component parent);
    super.new(name, parent);
  endfunction

  virtual function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    req_fifo = new("req_fifo", this);
  endfunction

  // Hook: called before an item is driven. Override it in a factory-registered subclass.
  virtual function void pre_drive(ITEM_T item);
  endfunction

  // Hook: called after an item completes.
  virtual function void post_drive(ITEM_T item);
  endfunction

  // Drives every signal of this role to its reset value. Implemented by the protocol driver.
  virtual task reset_signals();
  endtask

  // Pulls one item, calls pre_drive, drives it through the clocking block, calls post_drive,
  // and returns the handshake. Implemented by the protocol driver; it sets item_in_flight
  // after get_next_item and clears it after item_done.
  virtual task get_and_drive();
  endtask

  // Marks the item in flight as aborted by reset; the protocol driver sets the item status.
  virtual function void abort_item();
  endfunction

  virtual task wait_reset_assert();
    wait (cfg.in_reset == 1'b1);
  endtask

  virtual task wait_reset_release();
    wait (cfg.in_reset == 1'b0);
  endtask

  virtual task run_phase(uvm_phase phase);
    forever begin
      reset_signals();
      wait_reset_release();
      fork
        begin : p_drive_loop
          forever begin
            get_and_drive();
          end
        end
        begin : p_reset_watch
          wait_reset_assert();
        end
      join_any
      // Process control stays in the base library (VPRT-60).
      disable fork;
      if (item_in_flight) begin
        abort_item();
        seq_item_port.item_done();
        item_in_flight = 1'b0;
        `uvm_info("VLSIT_VIP_DRV", "reset abandoned the transfer in flight", UVM_MEDIUM)
      end
    end
  endtask

endclass
