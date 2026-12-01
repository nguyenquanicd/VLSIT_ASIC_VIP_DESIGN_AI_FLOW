/*
 * Project      : VLSIT ASIC VIP Design AI Flow
 * Author       : <USER_NAME> (user)
 * AI Flow      : VLSIT ASIC VIP Design AI Flow
 * Date         : 2026-12-01
 * spec_rev     : n/a (VLSIT VIP base library 2.0.0)
 * Description  : Base test of the VIP self-test (VQUA-01 to VQUA-07). It installs the
 *                expected-error catcher, reads the seed, and reads +VLSIT_MUTATE=<check ID>
 *                for checker mutation (VQUA-06): the derived test waives that check, so its
 *                negative test must then fail.
 */
// SPDX-License-Identifier: Apache-2.0

class vlsit_vip_st_test_base extends uvm_test;

  protected vlsit_vip_expect_catcher m_catcher;

  // Seed of the run, from +VLSIT_SEED=<n> (set by run_qual.py); 0 when absent.
  protected int unsigned m_seed;

  // Check disabled for checker mutation, from +VLSIT_MUTATE=<check ID>; empty otherwise.
  protected string m_mutate;

  `uvm_component_utils(vlsit_vip_st_test_base)

  function new(string name = "vlsit_vip_st_test_base", uvm_component parent = null);
    super.new(name, parent);
  endfunction

  virtual function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    m_catcher = vlsit_vip_expect_catcher::get();
    m_catcher.clear();
    if (!$value$plusargs("VLSIT_SEED=%d", m_seed)) begin
      m_seed = 0;
    end
    if (!$value$plusargs("VLSIT_MUTATE=%s", m_mutate)) begin
      m_mutate = "";
    end
    if (m_mutate != "") begin
      `uvm_info("VLSIT_VIP_MUTATION", $sformatf("VLSIT_VIP_MUTATION check=%s disabled", m_mutate), UVM_NONE)
    end
  endfunction

  // Returns true when the test name ends with the given suffix.
  protected function bit name_ends_with(string suffix);
    string n = get_type_name();
    int    nl = n.len();
    int    sl = suffix.len();
    return (nl >= sl) && (n.substr(nl - sl, nl - 1) == suffix);
  endfunction

  virtual function void report_phase(uvm_phase phase);
    super.report_phase(phase);
    if (name_ends_with("_neg") && m_catcher.num_entries() == 0) begin
      `uvm_error("VLSIT_VIP_QUAL", "negative test declared no expected error (vacuous test)")
    end
    if (name_ends_with("_pos") && m_catcher.num_entries() != 0) begin
      `uvm_error("VLSIT_VIP_QUAL", "positive test declared an expected error")
    end
    m_catcher.final_report(get_type_name(), m_seed);
  endfunction

endclass
