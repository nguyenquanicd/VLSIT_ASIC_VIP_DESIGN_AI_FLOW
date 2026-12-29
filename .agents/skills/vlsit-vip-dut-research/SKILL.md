---
name: vlsit-vip-dut-research
description: Select independently developed RTL for VIP verification only. Use during R1 after VIP feature research and before Gate 0, including when rechecking a change run.
---

# Verification-only RTL selection

Use `python3 scripts/vip.py` for `vip`. Read the research contract in `references/artifact_contract.md`. Write records in technical English.

1. Run `vip check R0`. Use the requested roles and standard revision to search existing RTL IP catalogs and upstream repositories, including third-party implementations. Inspect provenance, integration documentation, licensing, supported configurations and existing regression instructions. Do not derive VIP features, checks, vectors, timing or implementation from DUT code.
2. Fill `00_research/dut.json` with the selected Git origin, full commit, paths, configuration, original regression suite and VIP role IDs exercised by each DUT. Require pre-existing RTL independent of this VIP. Reject AI-built substitutes, behavioral stand-ins, VIP loopback and any source of unknown independence. Record rejected candidates and reasons in search notes.
3. Run `vip check R1`. Request explicit user approval for both records and independence at Gate 0. If no suitable RTL exists, record the gap and seek an independent source. Never fabricate a replacement.
4. Keep DUT source, pin mapping and integration assets isolated until S5. Pass only the approval status to design. Recheck baseline and provenance in S5 as specified in `references/artifact_contract.md`.
