/*
 * Project      : VLSIT ASIC VIP Design AI Flow
 * Author       : <USER_NAME> (user)
 * AI Flow      : VLSIT ASIC VIP Design AI Flow
 * Date         : 2026-12-01
 * spec_rev     : n/a (VLSIT VIP base library 2.0.0)
 * Description  : Common types of the VLSIT VIP base package. Included inside the package.
 */
// SPDX-License-Identifier: Apache-2.0

// Role of an agent on the bus (VCFG-02): the host starts transfers, the device answers them.
// The role is independent of is_active: a passive agent keeps its role for messages and coverage.
typedef enum bit {
  VIP_HOST   = 1'b0,
  VIP_DEVICE = 1'b1
} vlsit_vip_role_e;

// Value a VIP driver puts on payload signals while their qualifying signal is inactive (VIFC-10).
typedef enum bit [1:0] {
  VIP_IDLE_X      = 2'd0,
  VIP_IDLE_ZERO   = 2'd1,
  VIP_IDLE_RANDOM = 2'd2,
  VIP_IDLE_HOLD   = 2'd3
} vlsit_vip_idle_e;

// Completion status of an item (VITM-01).
typedef enum bit [1:0] {
  VIP_STATUS_OK               = 2'd0,
  VIP_STATUS_ERROR            = 2'd1,
  VIP_STATUS_ABORTED_BY_RESET = 2'd2,
  VIP_STATUS_TIMEOUT          = 2'd3
} vlsit_vip_status_e;

// Version of the base library; the manifest records it (VEXT-05).
localparam string VLSIT_VIP_BASE_VERSION = "2.0.0";
