/*
 * Project      : VLSIT ASIC VIP Design AI Flow
 * Author       : <USER_NAME> (user)
 * AI Flow      : VLSIT ASIC VIP Design AI Flow
 * Date         : 2026-12-01
 * spec_rev     : n/a (VLSIT VIP base library 2.0.0)
 * Description  : VLSIT VIP base package 2.0.0, shared by every VLSIT VIP (VEXT-05). Compile it
 *                after uvm_pkg and before any protocol VIP package.
 */
// SPDX-License-Identifier: Apache-2.0
`timescale 1ns/1ps

`include "uvm_macros.svh"
`include "vlsit_vip_tool_compat.svh"

package vlsit_vip_base_pkg;

  import uvm_pkg::*;

  `include "vlsit_vip_defs.svh"
  `include "vlsit_vip_agent_cfg.svh"
  `include "vlsit_vip_driver_base.svh"
  `include "vlsit_vip_monitor_base.svh"
  `include "vlsit_vip_sequencer_base.svh"
  `include "vlsit_vip_cov_base.svh"
  `include "vlsit_vip_txn_checker_base.svh"
  `include "vlsit_vip_agent_base.svh"
  `include "vlsit_vip_expect_catcher.svh"
  `include "vlsit_vip_st_test_base.svh"

endpackage
