---
name: vlsit-vip-feature-research
description: Research commercial and open-source Verification IP features for one protocol before VIP design. Use at R0 of a new run or when reviewing the scope of a change.
---

# VIP feature research

Use `python3 scripts/vip.py` for `vip`. Read the research contract in `references/artifact_contract.md`. Write records in technical English.

1. Identify the standard, revision, errata and requested scope. Run `vip research-init` in the numbered run. Preserve existing records.
2. Search vendor documentation and open-source repositories for the requested protocol. Record sources (URLs and versions or commits), search scope and gaps, including inaccessible categories. Never invent a candidate or mark undocumented capabilities as supported.
3. Fill `00_research/vip.json`. Compare roles, features, configuration/API, checks, coverage, injection, limitations and build/reuse decision. Record one row per candidate. For no usable match, cite the closest evaluated alternative and explain the gap.
4. Resolve normative behavior only from cited standard clauses. Do not copy implementations or use any DUT as a design source. Run `vip check R0` and hand off to R1. Present unresolved scope questions for Gate 0.
