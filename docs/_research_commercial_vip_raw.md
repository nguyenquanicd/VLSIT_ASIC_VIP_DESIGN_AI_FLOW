# Commercial SystemVerilog/UVM VIP: how it is structured and qualified (raw research notes)

Date of research: 2026-12-01. Scope: public sources only (vendor product pages, blogs, fact sheets, DVCon proceedings, public user guides, forums).

**Read this first: how reliable these notes are.**
- The detailed vendor user guides are not public. Synopsys SolvNetPlus, Cadence Support and Siemens SupportNet all need a login.
- Several Cadence pages returned HTTP 403 when fetched: cadence.com product pages, community.cadence.com, and the Cadence "VIP getting started" PDF. Facts about Cadence below therefore come from search-engine snippets of those URLs and are marked as such.
- Anything I could not confirm from a source is marked **UNVERIFIED**. This includes several Synopsys SVT details named in the task brief: the exception-list objects, `svt_axi_system_configuration`, `SVT_AXI_MAX_DATA_WIDTH` and "VIP Smartsearch".
- No class name below is invented. Every class name quoted was seen in a cited source.

---

## 1. Layered architecture

**Synopsys VC VIP (SVT)**
- **Seen in a source:** the VIP is described as "100% Native SystemVerilog/UVM" with "Built-In Verification Plans & Coverage" and "Source Code Test Suites" ([Synopsys VIP overview](https://www.synopsys.com/verification/verification-ip.html)).
- **Seen in a source:** a public Synopsys AXI example names these elements ([Synopsys blog, Mastering UVM for AXI VIP](https://www.synopsys.com/blogs/chip-design/mastering-uvm-axi-vip-usage.html)):
  - interface `svt_axi_if`
  - agent `svt_axi_master_agent`
  - configuration `svt_axi_port_configuration`
  - transactions `svt_axi_master_transaction` and `svt_axi_transaction`
  - packages `svt_uvm_pkg` and `svt_axi_uvm_pkg`
  - files `svt_axi_if.svi` and `svt_axi.uvm.pkg`
- **What that shows:** a common base package (`svt_uvm_pkg`) sits under a per-protocol package. The layering is: a protocol-neutral SVT base, then the protocol package, then agent, configuration and transaction classes.
- **Seen in a source:** Synopsys describes the VIP as "driver, monitor, and scoreboard", "primarily behavioral and non-synthesizable", with native Verdi Protocol/Performance Analyzer integration ([Synopsys AIP+VIP blog](https://www.synopsys.com/blogs/chip-design/aip-vip-technology-benefits.html)).
- **Seen in a source:** the CXS VIP page shows the environment pattern: "SVT CXS Env with a configurable number of CXS TX and RX agents", active and passive modes, callbacks, functional coverage, protocol checks, and "error injection for specific scenarios" ([Synopsys CXS VIP](https://www.synopsys.com/verification/verification-ip/amba/amba-cxs.html)).
- **Historical, seen in a source:** Synopsys had both a *bus monitor* and a separate *port monitor*. The port monitor is topology-independent, supports only port-level checks, and has no cross-port checks, no memory map and no alias tracking. The bus monitor does the cross-port checks, memory map and master/slave ID tracking ([Synopsys DWTB, AXI Port Monitor, 2007](https://www.synopsys.com/dw/dwtb.php?a=vip_port_monitor)). This is the origin of the split between port-level and system-level checking.
- **UNVERIFIED (not found publicly):**
  - separate configuration, status and exception objects per transaction
  - an "exception list" (`*_exception_list`) for error injection
  - `svt_axi_system_configuration` / `svt_axi_system_env`
  - The Synopsys blog explicitly shows only the port configuration. These items are widely reported by engineers, but I found no public source for them.

**Siemens Questa VIP (QVIP, formerly Mentor)**
- **Seen in a source:** "The QVIP code, including the bus functional model and SystemVerilog Assertions are inside a single module, which reduces the number of connections." It integrates into UVM benches and also into SystemVerilog and VHDL designs ([Siemens Verification Horizons, Getting started with QVIP](https://blogs.sw.siemens.com/verificationhorizons/2021/02/18/getting-started-with-questa-verification-ip-for-protocols/)).
- **What that shows:** the architecture is a module-based BFM plus SVA, with a UVM class layer (agent, sequences, analysis components) on top.
- **Seen in a source:** the flash QVIP lists "protocol checkers, transaction loggers, functional coverage", "listeners to print transactions in UVM format", and an "independent logger for each instance" ([QVIP Flash fact sheet PDF](https://static.sw.cdn.siemens.com/siemens-disw-assets/public/78814/en-US/Siemens-SW-QVIP-Flash-FS-83680-C1.pdf)).
- **Seen in a source:** the older Mentor VIP (Altera Edition) used module BFMs (`mgc_axi4stream_monitor`) configured through `set_config(<NAME>, value)` ([Mentor VIP AE AXI4-Stream manual p.60](https://manualsdir.com/manuals/746281/altera-mentor-verification-ip-altera-edition-amba-axi4-stream.html?page=60)).

**Cadence VIP**
- **From search snippets, pages blocked:**
  - "highly configurable and flexible simulation models of all protocol layers, devices and transaction types"
  - runs on Xcelium and third-party simulators
  - testbench interfaces for SystemVerilog, UVM, OVM, e and SystemC
  - Sources: [Cadence VIP](https://www.cadence.com/en_US/home/tools/system-design-and-verification/verification-ip.html); CXL page via [newstaging](https://newstaging.cadence.com/p_r_e_view/home/tools/system-design-and-verification/verification-ip/simulation-vip/pcie/cxl.html).
- The multi-language support suggests a language-neutral core model with thin per-language API wrappers. **UNVERIFIED:** the internal core implementation language.

**Truechip** (vendor claim, via SemiWiki)
- BFMs per layer, a "layered monitor and scoreboard", and a test environment ([SemiWiki DP2.0 VIP](https://semiwiki.com/ip/311822-truechips-displayport-2-0-verification-ip-vip-solution)).
- A "user API based on callbacks" for CXL ([SemiWiki](https://semiwiki.com/?p=293741)).

**SmartDV**
- "Configurable BFMs, protocol monitor, and library of integrated protocol checks", with UVM, SystemC and OVL support ([Embedded Computing](https://embeddedcomputing.com/technology/processing/semiconductor-ip/smart-dv-releases-verification-ip-suite-for-arm-amba-protocol)).
- Coverage through "cover properties and covergroups implemented in protocol monitors" ([Design & Reuse](https://design-reuse.com/news/47154/smartdv-platform-independent-vip-coverage-driven-verification-flow.html)).

**Open reference: the UVM agent pattern**
- The configuration object carries `is_active`, the virtual interface and a `has_functional_coverage` switch.
- The monitor is always built. The driver and sequencer are built only when the agent is active.
- The agent exports the monitor's analysis port.
- These are community and Verification Academy forum sources; the Cookbook pages are behind a members-only wall ([VA forum](https://verificationacademy.com/forums/t/uvm-ovm-agent-active-passive/28026), [APB agent config API doc](https://brabect1.github.io/hdl_api_doc_test/natural_docs/generated/api/files/apb_agent/apb_agent_config-svh.html), [VA forum on vif in config](https://verificationacademy.com/forums/uvm/uvm-agent-connect-phase-error-connecting-driver-sequencer)).

## 2. Configuration model

- **Synopsys:** a per-port configuration object (`svt_axi_port_configuration`) holds `data_width` (set to 256 in the example). It is bound to the interface with `set_master_if()` and published through `uvm_config_db` ([Synopsys blog](https://www.synopsys.com/blogs/chip-design/mastering-uvm-axi-vip-usage.html)).
  - **What that shows:** the data width is a *runtime configuration field*, not a class parameter. That needs a maximum-width interface underneath.
  - **UNVERIFIED:** `SVT_AXI_MAX_DATA_WIDTH`-style defines. No public hit was found.
- **Cadence (legacy evidence):** the AXI eVC used a compile-time macro, `VR_AXI_MAX_DATA_WIDTH` ([Cadence forum via search](https://community.cadence.com/cadence_technology_forums/f/functional-verification/16576/axi-evc-for-512-bit-data-width)).
  - Setting it to 512 broke a wide-strobe cover item. A second define (`VR_AXI_LARGE_STROBE`) was needed to drop that coverage.
  - This is concrete public evidence of the "max-width macro" pattern **and** of its pitfall.
- **Cadence agent configuration** contains `has_checks` (`vr_axi_master_agent_config`, `vr_axi_slave_agent_config`) ([forum via search](https://community.cadence.com/cadence_technology_forums/f/functional-verification/28129/how-to-disable-vr_axi-checks)).
- **Cadence "PureView automated configuration"** is bundled with all Cadence VIP. Timing for memory models is set through "SOMA timing attributes through Pureview" (search snippets of [TripleCheck page](https://www.cadence.com/en_US/home/tools/system-design-and-verification/verification-ip/simulation-vip/vip-tools/triplecheck-test-suite.html) and [Cadence community](https://community.cadence.com/cadence_blogs_8/b/fv/posts/indago-protocol-debug-and-ip-verification)).
- **Cadence memory models (Denali heritage):** each device is described by a SOMA file ("Specification Of Memory Architecture").
  - SOMA files can be reloaded and reconfigured at runtime ([Cadence memory blog](https://community.cadence.com/cadence_blogs_8/b/fv/posts/cadence-memory-models-the-gold-standard)).
  - A DVCon India 2024 paper reports the burden: "many thousands of configuration files", replaced by one metadata file plus SV randomization ([DVCon India 2024](https://dvcon-proceedings.org/wp-content/uploads/3A2-DVCon_India_2024_Final_Paper_7056.pdf)).
- **Siemens QVIP Configurator** ([Siemens blog](https://blogs.sw.siemens.com/verificationhorizons/2021/02/18/getting-started-with-questa-verification-ip-for-protocols/)):
  - reads the top-level netlist and shows it as a schematic symbol
  - the user wires QVIP blocks, clock and reset
  - the user sets RTL bus widths and protocol feature behaviour (e.g. AXI RLAST)
  - it generates a UVM testbench, netlist, scripts and support files "for all major simulators"
  - The older Mentor BFMs took widths as *module parameters* (`mgc_axi4stream_monitor` parameter list) ([manual p.56](https://manualsdir.com/manuals/746281/altera-mentor-verification-ip-altera-edition-amba-axi4-stream.html?page=56)).
- **ARM AXI4 SVA checker:**
  - Widths and limits are module parameters: `DATA_WIDTH`, `ADDR_WIDTH`, `MAXRBURSTS`, `MAXWBURSTS`, `EXMON_WIDTH`, `MAXWAITS` (default 16).
  - Illegal parameter values are caught by self-check assertions `AXI4_AUX_DATA_WIDTH` (allowed 32 to 1024) and `AXI4_AUX_ADDR_WIDTH` (32 to 64).
  - Source: ARM DUI 0534B, *AMBA 4 AXI4, AXI4-Lite, AXI4-Stream Protocol Assertions User Guide* §3, §4.1.8 ([PDF](https://documentation-service.arm.com/static/5f106bd90daa596235e808ed)).
- **Synopsys AIP:** configured "through parameters", with assertions and coverage enabled "globally or selectively" ([Synopsys AIP+VIP blog](https://www.synopsys.com/blogs/chip-design/aip-vip-technology-benefits.html)).

## 3. Error injection

- **Synopsys:**
  - "Error injection for specific scenarios" and callbacks are listed features ([CXS](https://www.synopsys.com/verification/verification-ip/amba/amba-cxs.html)).
  - A 2015 Synopsys video covers programming AXI-ACE VIP for error scenarios; it has no transcript ([Design & Reuse](https://www.design-reuse.com/blog/53585-programming-axi-ace-vip-to-generate-error-scenarios/)).
  - Callbacks are historically "the primary means of gaining access to transaction objects" ([DesignWare VIP + RVM article](https://www.design-reuse.com/article/58437-advanced-techniques-for-building-robust-testbenches-with-designware-verification-ip-and-reference-verification-methodology-rvm-)).
  - **UNVERIFIED:** exception objects and exception lists attached to transactions.
- **Cadence:**
  - Whiteboard Wednesdays: "Error Injection: Predefined and Callbacks" (2016). Predefined callback functions in Cadence VIP agents are used for "error injection, logging, event triggering and scoreboarding".
  - Training includes "User Defined Error Injection using Callbacks".
  - Source: search snippets of the [Cadence blog](https://community.cadence.com/cadence_blogs_8/b/whiteboardwednesdays/posts/whiteboard-wednesdays-error-injection-predefined-and-callbacks) and [D&R video](https://design-reuse.com/video/view/381/error-injection-predefined-and-callbacks.html).
- **Siemens QVIP:**
  - Error injection is done through UVM callbacks. The user extends a callback class and overrides `do_callback(...)`, which runs when the BFM executes an item.
  - PCIe examples corrupt the Last Byte Enable field (TLP), the LCRC (DLL) and an ordered-set substitution (PHY) to confirm that the assertions fire ([SemiEngineering, How UVM callbacks simplify assertion validation](https://semiengineering.com/how-uvm-callbacks-simplify-assertion-validation)).
  - The flash QVIP offers "error injection in responses" ([fact sheet](https://static.sw.cdn.siemens.com/siemens-disw-assets/public/78814/en-US/Siemens-SW-QVIP-Flash-FS-83680-C1.pdf)).
- **Industry observation:**
  - "VIP vendors do provide good error injection strategy but there is lack of standardized approach on handling those errors in the testbench" ([DVCon, Embrace Errors (Cadence)](https://dvcon-proceedings.org/wp-content/uploads/Embrace-Errors-Architecting-UVM-Testbenches-for-Dynamic-Error-Injection-Handling.pdf)).
  - An injected exception must be excluded from the VIP's own checks, and the VIP must recover ([VA forum](https://verificationacademy.com/forums/t/erroneous-scenario-test-case/42112/4)).
  - Error injection in the item, sequence or driver scales badly if it is scattered ([DVCon, Error injection: when good input goes bad](https://dvcon-proceedings.org/wp-content/uploads/error-injection-when-good-input-goes-bad.pdf)).
  - A callback-based "injection service" pattern exists ([DVCon](https://dvcon-proceedings.org/wp-content/uploads/error-injection-in-a-subsystem-level-constrained-random-uvm-testbench.pdf)).
- **Open pattern (Veriest, DVCon):**
  - an extended item with an enum value per protocol violation, where the enum value doubles as the error ID
  - an extended driver that injects the error
  - an extended monitor that turns checker hits into error transactions, which a scoreboard compares ([DVCon, Methodology for checking UVM VIPs](https://dvcon-proceedings.org/wp-content/uploads/methodology-for-checking-uvm-vips-presentation.pdf))

## 4. Protocol checks: organization, IDs, control, severity, reporting

**ARM AXI4 SVA checker (the clearest public reference)** ([ARM DUI 0534B](https://documentation-service.arm.com/static/5f106bd90daa596235e808ed))
- **IDs.** The format is `AXI4_<CLASS>_<SIGNAL/RULE>`, where the class says who is responsible and how serious it is:
  - `ERRM` = master error, e.g. `AXI4_ERRM_AWADDR_BOUNDARY`, `AXI4_ERRM_WDATA_NUM`, `AXI4_ERRM_AWVALID_RESET`
  - `ERRS` = slave error, e.g. `AXI4_ERRS_BRESP_WLAST`, `AXI4_ERRS_RID`
  - `RECM` / `RECS` = master or slave recommendation, e.g. `AXI4_RECS_AWREADY_MAX_WAIT`, `AXI4_RECM_BREADY_MAX_WAIT`
  - `AUX` = checker-internal or parameter sanity, e.g. `AXI4_AUX_RCAM_OVERFLOW`
- **Traceability.** Each assertion row gives a description, a *specification reference* (e.g. "Section A3.2.1", "Table A3-3") and AXI4-Lite applicability.
- **Rule families.** Recurring suffixes are `_STABLE` (hold while VALID and !READY), `_X` (no X while VALID), `_RESET`, `_TIEOFF` and `_EOS` (end of simulation).
- **Enable and disable** come in levels:
  - parameters `RecommendOn` and `RecMaxWaitOn` (`RecMaxWaitOn` is a subset); turning one off prints a one-time warning, e.g. "AXI4_WARN: All recommended AXI rules have been disabled by the RecommendOn parameter"
  - defines `AXI4PC_EOS_OFF` (end-of-simulation rules), `AXI4_XCHECK_OFF` (X rules), and `AXI4PC_OFF` / `AXI4LITEPC_OFF` / `AXI4STREAMPC_OFF` (the whole module, "without editing the testbench")
- **Files.** `Axi4PC.sv`, `Axi4PC_defs.v`, `Axi4PC_undefs.v`, `Axi4PC_message_defs.v`, `Axi4PC_message_undefs.v`. Message text is kept in separate def/undef include files.
- **Integration.** You instantiate the module at the interface, tie unused sideband signals low and low-power signals high, and override parameters if needed.
- **Field reality.** Users report suspected false positives on `ERRM_WDATA_NUM` and `ERRM_WLAST_STABLE` ([ARM community](https://community.arm.com/support-forums/f/soc-design-and-simulation-forum/9136/arm-axi4-protocol-assertions-trigger-errm_wdata_num_prop5-and-errm_wlast_stable-quesitons)). Even reference checkers need a waiver/disable path.

**Mentor/Siemens VIP**
- Per-assertion control: `AXI4STREAM_CONFIG_ENABLE_ALL_ASSERTIONS` and `AXI4STREAM_CONFIG_ENABLE_ASSERTION` through `set_config()` ([Mentor VIP AE manual p.60](https://manualsdir.com/manuals/746281/altera-mentor-verification-ip-altera-edition-amba-axi4-stream.html?page=60)).
- A timing-check limit is also a configuration item: `AXI4STREAM_CONFIG_MAX_LATENCY_TVALID_ASSERTION_TO_TREADY`.
- **UNVERIFIED:** the exact indexing scheme and the current QVIP API names.

**Cadence**
- Global `has_checks` in the agent configuration.
- Per-check control by check ID through a VIP "set check … IGNORE"-style command.
- Cadence staff advised disabling the check rather than masking its message.
- Source: search snippets of [Cadence forum](https://community.cadence.com/cadence_technology_forums/f/functional-verification/28129/how-to-disable-vr_axi-checks).
- A user's request to *downgrade* a VIP error's severity went unanswered ([forum](https://community.cadence.com/cadence_technology_forums/f/verification-ip/48478/changing-error-severity-of-a-vip-error)). Severity control is a recurring user need.

**Synopsys**
- Protocol checks run in both active and passive modes, with a "verbosity-controlled log file" ([CXS](https://www.synopsys.com/verification/verification-ip/amba/amba-cxs.html)).
- AIP assertions can be enabled "globally or selectively" ([AIP+VIP](https://www.synopsys.com/blogs/chip-design/aip-vip-technology-benefits.html)).
- **UNVERIFIED:** the per-check API names.

**Assertions vs class checks**
- In the open qualification method, assertion checkers live in the interface and procedural checkers in the monitor. Both report through one error function keyed by error ID, and a self-check bit redirects the report into a flag for testing ([Veriest DVCon](https://dvcon-proceedings.org/wp-content/uploads/methodology-for-checking-uvm-vips-presentation.pdf)).
- In the CIP paper, the assertion action block calls UVM reporting so messages can be controlled and parsed. It is guarded by a macro (`VW_CIP_SIM`) so formal tools skip the UVM code ([DVCon, Architecting Checker IP for AMBA](https://dvcon-proceedings.org/wp-content/uploads/architecting-checker-ip-for-amba-protocols.pdf)).

## 5. Coverage and verification plan

- **Synopsys:**
  - "Built-In Verification Plans & Coverage" ([overview](https://www.synopsys.com/verification/verification-ip.html)).
  - The AXI test suite's coverage is "mapped to the test plan", tracking pass/fail status against the AMBA specification. This was seen in the search snippet of the Japanese page, so it may be a translation ([AXI test suites](https://synopsys.com/verification/verification-ip/amba/axi-test-suites.html)).
  - AIP coverage merges into the verification planner ([AIP+VIP](https://www.synopsys.com/blogs/chip-design/aip-vip-technology-benefits.html)).
- **Cadence TripleCheck** (search snippets of [TripleCheck page](https://www.cadence.com/en_US/home/tools/system-design-and-verification/verification-ip/simulation-vip/vip-tools/triplecheck-test-suite.html); history in [Design & Reuse 2012](https://design-reuse.com/news/29136/cadence-triplecheck-ip-validator-ip-compliance-testing.html)):
  - an executable vPlan "layered on the protocol specification", linked to the SV coverage database
  - an SV coverage model "filtered to the configured features"
  - a test suite "automatically filtered and customized from the user's configuration file", described as a "superset of post-silicon compliance tests"
  - a claim of 100% vPlan coverage out of the box (a vendor claim)
  - history: TripleCheck (2012) grew out of PureSuite and the Compliance Management System (CMS)
- **Siemens QVIP:**
  - "Test plans, compliance tests, test sequences, and protocol coverage are all included as SystemVerilog and XML source code" and "100+ protocols" ([QVIP fact sheet via search](https://resources.sw.siemens.com/en-US/fact-sheet-questa-verification-ip)).
  - The DRAM covergroups follow JEDEC.
  - Questa Verification Management imports test plans into UCDB and merges them with coverage for traceability.
- **ARM SVA:** no coverage is shipped. It is assertions only, but each rule carries its specification reference.
- **CIP / AIP papers:** a reusable checker IP should contain **assert + assume + cover** at every interface ([VerifWorks DVCon](https://dvcon-proceedings.org/wp-content/uploads/architecting-checker-ip-for-amba-protocols.pdf)).
- **Open reference (OpenTitan):**
  - an Hjson testplan per DUT, parsed by a tool, rendered in the DV document, with nightly regression results mapped back onto it
  - `uvmdvgen` generates the initial environment and the testplan ([OpenTitan DV methodology](https://opensecura.googlesource.com/3p/lowrisc/opentitan/+/e7bc9e2fbbda697cb190ca166e331799ce1c1d01/doc/ug/dv_methodology/index.md))

## 6. Debug

- **Synopsys:**
  - Verdi Protocol Analyzer is "natively integrated" with VC VIP. It shows transfers, transactions and packets with parent/child highlighting, and annotates errors and warnings ([VIP Central blog](https://blogs.synopsys.com/vip-central/2015/09/29/protocol-debug-for-complex-socs/), [Synopsys serial-protocol debug blog](https://www.synopsys.com/blogs/chip-design/boost-debug-productivity-serial-protocols.html)).
  - The transaction relationships are stored in FSDB; the source is a Japanese Synopsys article ([TT112](https://www.synopsys.com/ja-jp/japan/today-tomorrow/tt112-art2-debug-iip-based-designs_using-verdi.html)).
  - The CXS VIP has "debug signals at the VIP interface" ([CXS](https://www.synopsys.com/verification/verification-ip/amba/amba-cxs.html)).
- **Cadence:**
  - Indago Protocol Debug gives a channel viewer across all VIP instances and a state-machine viewer of the protocol FSM as it ran ([Cadence blog via search](https://community.cadence.com/cadence_blogs_8/b/fv/posts/indago-protocol-debug-and-ip-verification)).
  - An app note covers VIP trace files ([Cadence blog title](https://community.cadence.com/cadence_blogs_8/b/fv/posts/cadence-verification-ip-appnotes-demonstrate-the-usage-of-trace-files-in-debugging)). **UNVERIFIED:** their content (page blocked).
- **Siemens:**
  - multiple log files: one for high-level transactions, others for low-level protocol signals
  - interactive and post-simulation debug with Visualizer ([Siemens blog](https://blogs.sw.siemens.com/verificationhorizons/2021/02/18/getting-started-with-questa-verification-ip-for-protocols/))
  - "transaction viewing and tracker files at various levels", with an independent logger per instance ([flash fact sheet](https://static.sw.cdn.siemens.com/siemens-disw-assets/public/78814/en-US/Siemens-SW-QVIP-Flash-FS-83680-C1.pdf))
- **Truechip TruEYE:** a GUI that moves debug from signal level to transaction level. It stitches transactions together, shows FSM state and key configuration, and suggests likely error causes ([Design & Reuse](https://design-reuse.com/news/45669/truechip-trueye-debug-gui.html)). The "up to 50%" saving is a vendor claim.
- **Avery:** "protocol-aware analyzer for debug" ([Siemens/Avery PCIe page](https://www.siemens.com/en-us/products/ic/questa-one/verification-ip/pcie/)).
- **AIP:** the "important indicators" (named internal events) are coded as debug key points ([Synopsys DVCon AIP best practice](https://dvcon-proceedings.org/wp-content/uploads/paper-session-7-best-practice-coding-assertion-ip-aip-to-get-more-predictable-results.pdf)).

## 7. Usability, documentation and delivery

- **Synopsys integration** in the public AXI example takes about 8 steps ([blog](https://www.synopsys.com/blogs/chip-design/mastering-uvm-axi-vip-usage.html)):
  1. Import/include the packages.
  2. Instantiate the interface and connect it to the DUT.
  3. Write the test.
  4. Create the agent and port configuration, set the interface and width, and call `config_db::set`.
  5. Call `run_test`.
  6. Drive reset.
  7. Build a transaction and `execute_item()`.
  8. Signal the end of test.
  - VIPs are delivered as SV packages.
  - HTML documentation is listed on the OCP VIP page ([Synopsys OCP VIP](https://origin-www.synopsys.com/verification/verification-ip/bus-interface/ocp.html)).
  - **UNVERIFIED:** the delivery directory layout (`include/`, `src/`, `examples/`).
- **Siemens:**
  - per-protocol User Guide plus reference manuals for the BFM and SVA (classes, properties, methods)
  - "extensive library of ready-to-run examples" including flows for adding QVIP to an existing bench
  - Configurator generates scripts for "all major simulators"
  - video tutorials and a 1-day class with 3 labs ([Siemens blog](https://blogs.sw.siemens.com/verificationhorizons/2021/02/18/getting-started-with-questa-verification-ip-for-protocols/), [course](https://blogs.sw.siemens.com/xcelerator-academy/2021/05/07/questa-verification-ip-qvip-course/))
- **ARM SVA:** a 7-step integration flowchart (download, copy, instantiate, optionally define `*_OFF`, define `SVA_*`, compile, configure the simulator) and a flat `sva/` directory ([ARM DUI 0534B §2](https://documentation-service.arm.com/static/5f106bd90daa596235e808ed)).
- **Multi-simulator and encryption:**
  - Avery is described as "simulation-independent" ([Siemens press release](https://news.siemens.com/de-de/siemens-avery-design-systems/)).
  - Cadence runs on "third-party simulators".
  - Encrypted VIP is common enough that IDEs ship dedicated support ([AMIQ DVT, Encrypted VIP support](https://eda.amiq.com/documentation/sv/Encrypted_VIP_Support.html)).
  - **UNVERIFIED:** each vendor's per-simulator packaging details.

## 8. Qualification and compliance claims

- **Who certifies what.** Official certification programs (PCI-SIG workshops, USB-IF) certify *design IP and silicon*, not VIP. Examples:
  - a Cadence PCIe 6.0 PHY/controller passed a PCI-SIG workshop ([EEJournal](https://www.eejournal.com/industry_news/cadence-subsystem-for-pcie-6-0-architecture-achieves-first-pass-pci-express-specification-compliance/))
  - Synopsys USB4 *device IP* gained USB-IF certification ([Synopsys blog](https://www.synopsys.com/blogs/chip-design/usb4-device-ip-edge-ai.html))
  - I found **no public evidence of a standards body certifying a VIP**. VIP "compliance" is a vendor claim backed by test suites.
- **How vendors back the claim:**
  - **Synopsys:** source-code test suites "providing tests for items in the specification" ([overview](https://www.synopsys.com/verification/verification-ip.html)); "deployed across thousands of projects" (marketing).
  - **Cadence:** TripleCheck test suite, a "superset of post-silicon compliance tests"; in the USB4 VIP, "TripleCheck … links a verification plan to the specification" ([Design & Reuse USB4](https://www.design-reuse.com/news/45788/cadence-verification-ip-for-usb4.html)).
  - **Avery:** "PCI-SIG based and Avery-built compliance testsuites", including tests "used in compliance workshops", plus random DUT configuration for interop ([D&R](https://design-reuse.com/news/50024/avery-design-pci-express-6-0-verification-ip.html), [Siemens/Avery](https://www.siemens.com/en-us/products/ic/questa-one/verification-ip/pcie/)).
  - **Truechip:** compliance suite, regression suite and error-scenario tests ([SemiWiki](https://semiwiki.com/ip/311822-truechips-displayport-2-0-verification-ip-vip-solution)).
- **How the VIP itself is qualified** (open method, Veriest, [DVCon](https://dvcon-proceedings.org/wp-content/uploads/methodology-for-checking-uvm-vips-presentation.pdf)):
  - The bench has active master and slave agents connected back to back, plus a passive agent.
  - The scoreboard compares monitor output against the transactions the test sent. This checks the drivers and the monitor.
  - An injection test checks every checker. Each error enum value must be detected.
  - A mid-transaction reset test.
  - Coverage of the injected error types and of reset timing.
  - The authors' motivation: "debugging VIPs by user should be avoided … VIP's files can be encrypted … user isn't protocol expert".
- **Synopsys AIP qualification:**
  - two validation benches: back-to-back, and against an existing high-quality AIP
  - a fault-analysis flow
  - 16 issues found on a new internal AIP before release ([Synopsys DVCon AIP](https://dvcon-proceedings.org/wp-content/uploads/paper-session-7-best-practice-coding-assertion-ip-aip-to-get-more-predictable-results.pdf))
- **UNVERIFIED:** the published cross-simulator regression matrices of any vendor.

## 9. Extensibility

- **Callbacks** are the dominant vendor extension point:
  - Synopsys: listed feature, historical "primary means" of access
  - Cadence: predefined agent callbacks used for injection, logging and scoreboarding
  - Siemens: `do_callback` override
  - Truechip: callback-based API
  - Sources are under §3.
- **UVM factory:** the Synopsys agent is created through `type_id::create` and registered with `` `uvm_component_utils `` ([blog](https://www.synopsys.com/blogs/chip-design/mastering-uvm-axi-vip-usage.html)). The Veriest method overrides the item, driver and monitor with factory-extended types for checker tests.
- **Sequence libraries:**
  - Synopsys: "sequence library source code" ([search snippet, Synopsys VIP page](https://origin-www.synopsys.com/verification/verification-ip.html))
  - Siemens: "library of randomizable sequences" plus a generic read/write API
  - Siemens: test sequences shipped as SV/XML source
- **Virtual sequences:** mentioned only as a later topic in the Synopsys blog. **UNVERIFIED:** vendor-supplied virtual-sequence libraries.

## 10. Reuse from block to SoC: passive monitoring and bind

- **Port vs system:** Synopsys historically split the *port monitor* (any topology, many instances, port checks only) from the *bus monitor* (cross-port, memory map, ID tracking) ([DWTB](https://www.synopsys.com/dw/dwtb.php?a=vip_port_monitor)).
- **Passive mode:** protocol checks work in active and passive modes ([Synopsys CXS](https://www.synopsys.com/verification/verification-ip/amba/amba-cxs.html)); Siemens offers master, slave and *monitor* topologies ([Siemens blog](https://blogs.sw.siemens.com/verificationhorizons/2021/02/18/getting-started-with-questa-verification-ip-for-protocols/)).
- **Bind:**
  - Synopsys AIP uses "SVA and bind constructs"; an AHB-bound AIP attaches to every design instance of that interface; the same AIPs move from IP formal to SoC simulation and emulation ([AIP+VIP](https://www.synopsys.com/blogs/chip-design/aip-vip-technology-benefits.html)).
  - The ARM SVA module has a whole-module `*_OFF` define so an auto-inserted checker can be disabled without editing the bench.
- **Container choice:**
  - A checker in a `module` cannot be instantiated inside an `interface`. To bind to a VIP interface, the checker IP should itself be an `interface`.
  - The SV `checker` construct is "not well supported across tools" for complex CIP.
  - Source: [VerifWorks DVCon](https://dvcon-proceedings.org/wp-content/uploads/architecting-checker-ip-for-amba-protocols.pdf).
- **Role-based assert/assume:**
  - The same property is an *assert* on the side that drives the signal and an *assume* on the side that receives it. Declare each property once and select its role.
  - An AXI3 CIP size: 102 master asserts, 20 master assumes, 43 slave asserts, 67 slave assumes ([VerifWorks](https://dvcon-proceedings.org/wp-content/uploads/architecting-checker-ip-for-amba-protocols.pdf)).
  - Synopsys uses a role table (MASTER / SLAVE / CONSTRAINT / CHECKER) to avoid unintentional over-constraint ([Synopsys DVCon AIP](https://dvcon-proceedings.org/wp-content/uploads/paper-session-7-best-practice-coding-assertion-ip-aip-to-get-more-predictable-results.pdf)).
- **Formal VIP:**
  - Cadence Jasper ABVIP: SVA constraints generate stimulus in formal, and in simulation the same properties "are used as checkers" ([Cadence formal VIP via search](https://www.cadence.com/en_US/home/tools/system-design-and-verification/verification-ip/formal-vip/amba-arm.html)).
  - The user instantiates "master, slave or monitor" and the constraints configure automatically (2012 blog via search, [Cadence](https://community.cadence.com/cadence_blogs_8/b/fv/posts/product-update-new-assertion-based-verification-ip-abvip-available-now)).
  - Full-formal AXI3 compliance found a corner-case bug missed by simulation ([DVCon ST-Ericsson/Cadence](https://dvcon-proceedings.org/wp-content/uploads/overcoming-axi-asynchronous-bridge-verification-challenges-with-axi-assertion-based-verification-ip-abvip-and-formal-datapath-scoreboards.pdf)).
- **Subsystem VIP:** Truechip announced a "sub-system VIP" ([New Electronics](https://newelectronics.co.uk/content/news/truechip-announces-early-adopter-version-of-sub-system-verification-ip)).

## Pain points reported with commercial VIP

| Pain point | Evidence |
|---|---|
| Hard to debug, especially when encrypted | "Debugging VIPs by user should be avoided … files can be encrypted … user isn't protocol expert" ([Veriest DVCon](https://dvcon-proceedings.org/wp-content/uploads/methodology-for-checking-uvm-vips-presentation.pdf)). Encrypted models prevent tracing signals inside the model (USPTO 10216877, via search). A common complaint is how hard VIP results are to analyse ([Electronic Design, 11 myths about VIP](https://electronicdesign.com/test-measurement/11-myths-about-verification-ip), via search snippet; page blocked). |
| Configuration explosion | Thousands of SOMA files ([DVCon India 2024](https://dvcon-proceedings.org/wp-content/uploads/3A2-DVCon_India_2024_Final_Paper_7056.pdf)). A max-width macro broke coverage compile and needed a second macro ([Cadence forum](https://community.cadence.com/cadence_technology_forums/f/functional-verification/16576/axi-evc-for-512-bit-data-width)). "The more configurability … the harder" ([SemiEngineering](https://semiengineering.com/3-challenges-of-delivering-configurable-semiconductor-ip)). |
| Coarse or opaque check control | The user wanted to disable one check; the documented answer was all-or-nothing `has_checks` or a per-ID command ([Cadence forum](https://community.cadence.com/cadence_technology_forums/f/functional-verification/28129/how-to-disable-vr_axi-checks)). A severity-downgrade question went unanswered ([forum](https://community.cadence.com/cadence_technology_forums/f/verification-ip/48478/changing-error-severity-of-a-vip-error)). |
| False positives in reference checkers | ARM `ERRM_WDATA_NUM` / `ERRM_WLAST_STABLE` threads ([ARM community](https://community.arm.com/support-forums/f/soc-design-and-simulation-forum/9136/arm-axi4-protocol-assertions-trigger-errm_wdata_num_prop5-and-errm_wlast_stable-quesitons)). |
| No standard way to handle injected errors in the testbench | [Embrace Errors DVCon](https://dvcon-proceedings.org/wp-content/uploads/Embrace-Errors-Architecting-UVM-Testbenches-for-Dynamic-Error-Injection-Handling.pdf) |
| Simulation slowdown with encrypted IP | A 3.5x slowdown was reported for an encrypted controller ([Design & Reuse](https://design-reuse.com/articles/18205/encrypted-netlist.html)). This is design IP, not VIP, but the effect is analogous. |
| Licensing / cost | "Pricing is available upon request" (SmartDV, via search). **UNVERIFIED:** quantitative licensing complaints; no public source found. |

---

## Vendor-by-vendor table

| Aspect | Synopsys VC VIP | Cadence VIP | Siemens QVIP (incl. Avery) | Truechip / SmartDV | ARM AXI SVA (open ref.) | Formal VIP (Jasper ABVIP / Synopsys AIP) |
|---|---|---|---|---|---|---|
| Implementation | Native SV/UVM; `svt_uvm_pkg` base plus protocol package | Multi-language API (SV, UVM, e, SystemC); core UNVERIFIED | Module BFM + SVA in one module, UVM layer on top | UVM BFMs, monitors, scoreboards | SV module of assertions | Synthesizable SVA (assert/assume/cover) |
| Configuration | Per-port configuration object (`svt_axi_port_configuration`, `data_width`); system cfg and MAX defines UNVERIFIED | Agent config (`has_checks`), PureView, SOMA files for memory; legacy `VR_AXI_MAX_DATA_WIDTH` | Configurator GUI from netlist; legacy module params and `set_config()` | Configurable BFMs | Module parameters plus self-checking `AUX` asserts | Parameters; role selection (master/slave/monitor) |
| Error injection | Callbacks, "specific scenarios"; exception objects UNVERIFIED | Predefined plus user callbacks | UVM callbacks (`do_callback`) | Error-scenario tests; callbacks (CXL) | n/a | n/a |
| Check control | Active and passive checks; AIP global or selective enable | `has_checks`; per-ID ignore | Per-assertion enable (legacy `CONFIG_ENABLE_ASSERTION`) | "library of integrated protocol checks" | `RecommendOn`, `RecMaxWaitOn`, `*_XCHECK_OFF`, `*_EOS_OFF`, `*_PC_OFF` | Global or selective |
| Check IDs | UNVERIFIED | Check IDs exist (format UNVERIFIED) | UNVERIFIED | UNVERIFIED | `AXI4_{ERRM,ERRS,RECM,RECS,AUX}_*` with spec section | UNVERIFIED |
| Coverage / plan | Built-in plan and coverage; test-suite coverage mapped to plan | TripleCheck vPlan on spec, config-filtered coverage | Plans, tests and coverage as SV + XML source; UCDB plan merge | Built-in coverage | None | Cover properties; merge into planner |
| Debug | Verdi Protocol Analyzer (FSDB) | Indago Protocol Debug, trace files | Multiple logs per level, Visualizer, tracker files | TruEYE GUI | Assertion messages | Waveform (Verdi) |
| Compliance claim | Source-code test suites | TripleCheck "superset of post-silicon compliance tests" | Compliance tests; Avery PCI-SIG-based CTS | Compliance and regression suites | Spec references per rule | Formal proofs of protocol rules |

---

## Best practices to adopt (for a house VIP standard)

1. **Give every check a permanent, structured ID that includes the responsible side and a severity class**, modelled on ARM `AXI4_ERRM_*` / `ERRS_*` / `RECM_*` / `RECS_*` / `AUX_*`. Carry a specification-clause reference in the check table ([ARM DUI 0534B](https://documentation-service.arm.com/static/5f106bd90daa596235e808ed)).
2. **Separate errors from recommendations, and give them separate switches.** A recommendation such as a MAX_WAIT rule defaults on but has its own disable. Print a one-time warning whenever a whole class of checks is disabled (ARM `RecommendOn` / `RecMaxWaitOn`).
3. **Provide control at several levels** (ARM, Mentor `CONFIG_ENABLE_ASSERTION`, Cadence `has_checks` and per-ID; Synopsys AIP "globally or selectively"):
   - per check (runtime)
   - per class: X-checks and end-of-simulation checks
   - whole checker, by define, without editing the bench
4. **Make the checker self-check its own parameters**, as ARM `AXI4_AUX_DATA_WIDTH` and `AUX_*_CAM_OVERFLOW` do.
5. **Ship the checker as a standalone SVA unit, separate from the UVM agent:**
   - container is an `interface`, so it can be bound into a VIP interface or a DUT
   - UVM reporting in action blocks sits behind a `*_SIM` macro
   - each property is written once, with a role switch: assert for the driving side, assume for the receiving side
   - include covers
   - Sources: [VerifWorks](https://dvcon-proceedings.org/wp-content/uploads/architecting-checker-ip-for-amba-protocols.pdf), [Synopsys AIP](https://dvcon-proceedings.org/wp-content/uploads/paper-session-7-best-practice-coding-assertion-ip-aip-to-get-more-predictable-results.pdf), [Synopsys AIP+VIP](https://www.synopsys.com/blogs/chip-design/aip-vip-technology-benefits.html).
6. **Keep port-level and system-level checking apart.** The port monitor or passive agent needs no address map and works in any topology. Cross-port checks belong in a separate optional component ([Synopsys DWTB](https://www.synopsys.com/dw/dwtb.php?a=vip_port_monitor)).
7. **Use a per-port configuration object for runtime knobs, published through `config_db`** ([Synopsys blog](https://www.synopsys.com/blogs/chip-design/mastering-uvm-axi-vip-usage.html)). Use parameters only for real widths. Keep the configuration small and validated.
8. **Unify error injection and checker self-test** (Veriest DVCon):
   - an error enum in the item, where each value equals a checker ID
   - the driver applies the error
   - a single error-reporting function serves both assertions and procedural checks, and can be redirected for self-test
   - the monitor and scoreboard confirm that each injected error was detected exactly once
9. **Qualify the VIP as a DUT** (Veriest; Synopsys AIP validation):
   - active master and slave back to back plus a passive agent
   - a scoreboard comparing the monitor against the stimulus
   - a test for every checker
   - mid-transaction reset tests
   - coverage of injected errors and reset timing
   - a second, independent reference checker where one exists, e.g. the ARM SVA
10. **Ship the plan and coverage as machine-readable source linked to specification clauses.** Filter the coverage to the configured features, so unsupported options do not show as holes (QVIP SV/XML plans; Cadence TripleCheck config-filtered vPlan; OpenTitan Hjson testplan mapped to regression results).
11. **Log at transaction level and at signal level, separately and per instance**, with verbosity control and FSM/state visibility (QVIP multiple logs; Synopsys verbosity-controlled log; TruEYE FSM view; AIP "important indicators").
12. **Keep a short, numbered integration recipe and runnable examples for every topology**: master, slave, monitor, and adding the agent to an existing bench. The Synopsys example takes about 8 steps and ARM's flow 7 (Siemens blog; ARM §2).
13. **Use callbacks for observation and corruption hooks and the factory for replacement.** Document both.

## Anti-patterns to avoid

1. **A compile-time maximum-width macro that silently drives coverage or check structure.** The Cadence `VR_AXI_MAX_DATA_WIDTH=512` case broke a strobe covergroup and needed a second macro ([forum](https://community.cadence.com/cadence_technology_forums/f/functional-verification/16576/axi-evc-for-512-bit-data-width)). If you use a maximum width, make coverage scale or be bounded by the configured width.
2. **Exploding configuration files.** Thousands of SOMA files had to be replaced by metadata plus randomization ([DVCon India 2024](https://dvcon-proceedings.org/wp-content/uploads/3A2-DVCon_India_2024_Final_Paper_7056.pdf)). Prefer one schema-validated configuration.
3. **All-or-nothing check control, or control by message masking.** Cadence staff themselves advised disabling the check rather than masking its message ([forum](https://community.cadence.com/cadence_technology_forums/f/functional-verification/28129/how-to-disable-vr_axi-checks)). Provide per-ID disable and severity override that are logged.
4. **Error injection with no matching check exclusion or recovery.** An injected error must suppress only its own expected check and leave the VIP able to recover ([VA forum](https://verificationacademy.com/forums/t/erroneous-scenario-test-case/42112/4); [Embrace Errors](https://dvcon-proceedings.org/wp-content/uploads/Embrace-Errors-Architecting-UVM-Testbenches-for-Dynamic-Error-Injection-Handling.pdf)).
5. **Error-injection logic scattered across item, sequence and driver**, which "is more difficult to scale" ([DVCon](https://dvcon-proceedings.org/wp-content/uploads/error-injection-when-good-input-goes-bad.pdf)).
6. **Checker IP in a `module`** when it must be bound into a SystemVerilog `interface`. Also avoid the SV `checker` construct for large CIP, because tool support is uneven ([VerifWorks](https://dvcon-proceedings.org/wp-content/uploads/architecting-checker-ip-for-amba-protocols.pdf)).
7. **Unintentional over-constraint when properties are reused as assumes.** It hides bugs. Review a role table ([Synopsys AIP](https://dvcon-proceedings.org/wp-content/uploads/paper-session-7-best-practice-coding-assertion-ip-aip-to-get-more-predictable-results.pdf)).
8. **A VIP the user has to debug.** Encrypted or opaque internals combined with weak qualification push protocol expertise onto the user ([Veriest](https://dvcon-proceedings.org/wp-content/uploads/methodology-for-checking-uvm-vips-presentation.pdf)). For a house VIP: unencrypted source, documented check table, and qualification evidence.
9. **Claiming "compliance" or "certification" without an evidence trail.** No standards body certifies VIP. State compliance as "rules X of spec rev Y covered by checks and tests Z, passing on simulators S", not as certification ([PCI-SIG/USB-IF examples certify design IP](https://www.eejournal.com/industry_news/cadence-subsystem-for-pcie-6-0-architecture-achieves-first-pass-pci-express-specification-compliance/)).
10. **Treating reference checkers as infallible.** Even the ARM SVA draws false-positive reports. Keep a reviewed waiver path for every check ([ARM community](https://community.arm.com/support-forums/f/soc-design-and-simulation-forum/9136/arm-axi4-protocol-assertions-trigger-errm_wdata_num_prop5-and-errm_wlast_stable-quesitons)).

## Explicitly UNVERIFIED items from the brief

- Synopsys SVT separate configuration/status/exception objects and the "exception list".
- `svt_axi_system_configuration` / `svt_axi_system_env`.
- `SVT_AXI_MAX_DATA_WIDTH`.
- "VIP Smartsearch".
- The delivery directory layout of any vendor.
- Cadence trace-file format.
- Current QVIP per-assertion API names.
- QVIP Configurator check options.
- Per-simulator encrypted packaging details.
- Vendor cross-simulator regression matrices.

Confirm all of these against licensed documentation before citing them in the house standard.

Side note: Siemens announced the acquisition of Avery Design Systems in 2022 ([Siemens press release](https://news.siemens.com/de-de/siemens-avery-design-systems/)). Avery VIP pages are now hosted on siemens.com.
