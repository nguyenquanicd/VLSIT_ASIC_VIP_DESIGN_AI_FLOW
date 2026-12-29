# SPDX-License-Identifier: Apache-2.0
"""Research records and independent evidence. No design generator reads these files."""
from __future__ import annotations

import hashlib
import json
import os
import uuid
import re
import subprocess
from pathlib import Path

import vip_common as vc

R0 = "00_research/vip.json"
R1 = "00_research/dut.json"
PROOF = "05_qual/proof.json"
VIP_FIELDS = "name source features api checks coverage gaps decision"
DUT_FIELDS = "id repository revision license rtl top protocol configuration provenance baseline_suite"
RUN_FIELDS = "simulator command log sha256"


def blank(fields):
    return dict.fromkeys(fields.split(), "")


def create(run, rel, data):
    path = run / rel
    path.parent.mkdir(exist_ok=True, parents=True)
    if not path.exists():
        with path.open("x", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.write("\n")


def init_research(run, tag):
    create(run, R0, dict(tag=tag, standard="", search="", candidates=[blank(VIP_FIELDS)]))
    create(run, R1, dict(tag=tag, search="", purpose="verification_only",
                         duts=[dict(blank(DUT_FIELDS), kind="independent_rtl", ai_generated=None,
                                    independent=None, roles=[])]))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def fields(row, keys):
    for key in keys.split():
        v = row.get(key)
        require(isinstance(v, str) and v.strip() and v == v.strip()
                and not re.fullmatch(r"(?i)unknown|none|n/a|tbd|todo|not_run|<.*>|-+", v),
                f"missing or placeholder field: {key}")


def read(path):
    obj = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(obj, dict), f"{path.name}: expected an object")
    return obj


def records(obj, key):
    rows = obj.get(key)
    require(isinstance(rows, list) and rows and all(isinstance(r, dict) for r in rows),
            f"missing {key} records")
    return rows


def research(run, tag, first_only=False):
    vip = read(run / R0)
    require(vip.get("tag") == tag, "R0 tag mismatch")
    fields(vip, "standard search")
    for row in records(vip, "candidates"):
        fields(row, VIP_FIELDS)
    if first_only:
        return {}
    data = read(run / R1)
    require(data.get("tag") == tag and data.get("purpose") == "verification_only", "R1 verification use only")
    fields(data, "search")
    selected = {}
    for d in records(data, "duts"):
        fields(d, DUT_FIELDS)
        key = d["id"]
        require(re.fullmatch(r"[a-zA-Z0-9_-]+", key) and key not in selected, "invalid or duplicate DUT id")
        require(d.get("kind") == "independent_rtl" and d.get("independent") is True
                and d.get("ai_generated") is False, f"{key}: only pre-existing independent RTL is accepted")
        require(re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", d["revision"])
                and len(set(d["revision"])) > 1, f"{key}: pin a full Git commit")
        require(Path(d["rtl"]).suffix.lower() in (".sv", ".v", ".vhd", ".vhdl")
                and not Path(d["rtl"]).is_absolute() and ".." not in Path(d["rtl"]).parts,
                f"{key}: expected a repository-relative RTL source")
        require(isinstance(d.get("roles"), list) and d["roles"]
                and all(re.fullmatch(r"ROLE-\d{2}", r) for r in d["roles"]), f"{key}: specify VIP role IDs")
        selected[key] = d
    return selected


def git(root, *args):
    cmd = ["git", "--no-optional-locks", "-C", str(root), *args]
    return subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30).stdout.strip()


def check_checkout(run, path, d):
    root = Path(path).resolve(strict=True)
    require(not root.is_relative_to(run.resolve()) and not run.resolve().is_relative_to(root),
            "DUT checkout must be outside the run")
    require(Path(git(root, "rev-parse", "--show-toplevel")).resolve() == root
            and git(root, "remote", "get-url", "origin") == d["repository"]
            and git(root, "rev-parse", "HEAD") == d["revision"], f"{d['id']}: checkout origin or revision mismatch")
    rtl = (root / d["rtl"]).resolve(strict=True)
    require(rtl.is_relative_to(root) and rtl.is_file() and rtl.stat().st_size, "invalid RTL path")
    git(root, "ls-files", "--error-unmatch", "--", d["rtl"])
    require(not git(root, "status", "--porcelain", "--untracked-files=no"), "tracked DUT changes")


def build_id(run):
    digest = hashlib.sha256()
    files = sorted(p for tree in run.glob("04_vip*") for p in tree.rglob("*")
                   if p.is_file() and p.suffix.lower() != ".md")
    require(files, "missing VIP tree")
    for p in files:
        digest.update(p.relative_to(run).as_posix().encode() + b"\0" + vc.sha256_file(p).encode())
    return digest.hexdigest()


def scope(run, tag):
    spec = vc.load_spec(run / "01_spec" / f"{tag}_vip_spec.md")
    roles = {r["role_id"] for r in spec.rows("roles")}
    variants = {r["variant_id"] for r in spec.rows("variants")} or {"default"}
    reqs = {r["req_id"] for r in spec.rows("requirements") if r["strength"] in ("MUST", "SHOULD")}
    require(spec.tag == tag and roles and reqs, "missing roles or normative requirements in the locked specification")
    return roles, variants, reqs


def init_proof(run, tag):
    duts = research(run, tag)
    roles, variants, reqs = scope(run, tag)
    runs = []
    for key, d in duts.items():
        runs.append(dict(kind="baseline", dut=key, checkout="", **blank(RUN_FIELDS)))
        for role in d["roles"]:
            runs.append(dict(kind="rtl", dut=key, role=role, variant="", **blank(RUN_FIELDS)))
    for variant in sorted(variants):
        for kind in ("standard", "selftest"):
            runs.append(dict(kind=kind, variant=variant, **blank(RUN_FIELDS)))
    create(run, PROOF, dict(build=build_id(run), reviewer="", oracle="", requirements=sorted(reqs), runs=runs))
    print(f"{PROOF} (existing files preserved). VIP build: {build_id(run)}")


def capture(run, st, args):
    """Launch only the explicit command following -- and preserve every attempt."""
    require(len(args) >= 3 and args[1] == "--", "usage: vip proof-run INDEX -- executable [args...]")
    data = read(run / PROOF)
    rows = records(data, "runs")
    i = int(args[0]) - 1
    require(0 <= i < len(rows), "proof index starts at 1")
    row = rows[i]
    fields(row, "kind simulator")
    require(data["build"] == build_id(run), "stale proof plan, archive and reinitialize")
    env = dict(os.environ, VIP_PROOF_KIND=row["kind"], VIP_BUILD=data["build"],
               VIP_RUN_DIR=str(run), VIP_ROLE=row.get("role", ""), VIP_VARIANT=row.get("variant", ""))
    if row["kind"] in ("baseline", "rtl"):
        d = research(run, st["tag"])[row["dut"]]
        baseline = next((b for b in rows[:i + 1] if b["kind"] == "baseline" and b["dut"] == row["dut"]), None)
        require(baseline is not None, "missing earlier DUT baseline")
        fields(baseline, "checkout")
        check_checkout(run, baseline["checkout"], d)
        if row["kind"] == "rtl":
            require(baseline.get("exit_code") == 0, "run the original DUT regression first")
            check_log(run, baseline, f"VLSIT_PROOF baseline {d['id']} {d['revision']} {d['top']}")
        env.update(DUT_ID=d["id"], DUT_COMMIT=d["revision"], DUT_TOP=d["top"], DUT_ROOT=baseline["checkout"])
    rel = "05_qual/" + row["kind"] + "-" + uuid.uuid4().hex + ".log"
    with (run / rel).open("xb") as out:
        result = subprocess.run(args[2:], stdout=out, stderr=subprocess.STDOUT, env=env)
    row.update(command=json.dumps(args[2:]), exit_code=result.returncode, log=rel,
               sha256=vc.sha256_file(run / rel))
    vc.write_json(run / PROOF, data)
    print(f"Captured {rel}, exit {result.returncode}. Run vip check S5 to validate evidence.")
    return int(result.returncode != 0)


def check_log(run, row, marker):
    fields(row, RUN_FIELDS)
    require(row.get("exit_code") == 0, "missing or failed simulation")
    path = (run / row["log"]).resolve(strict=True)
    require(path.is_relative_to((run / "05_qual").resolve()) and path.is_relative_to(run.resolve())
            and path.suffix.lower() == ".log", "raw log must be under 05_qual")
    digest = vc.sha256_file(path)
    require(row["sha256"].lower() == digest.lower(), "log hash mismatch")
    marks = []
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("VLSIT_PROOF "):
                marks.append(line.strip())
            require(not re.search(r"UVM_(ERROR|FATAL)\s*:\s*[1-9]|status=FAIL|^FATAL[: ]", line),
                    f"failure in {path.name}")
    require(marks == [marker + " PASS"], f"{path.name}: expected exactly one {marker} PASS")
    return path, digest


def verify(run, st):
    """Return the evidence files for approval. Never execute commands supplied in a report."""
    tag = st["tag"]
    duts = research(run, tag)
    roles, variants, reqs = scope(run, tag)
    proof = read(run / PROOF)
    fields(proof, "reviewer oracle build")
    fields(st["settings"], "author")
    require(proof["reviewer"].casefold() != st["settings"].get("author", "").strip().casefold(),
            "the standard reviewer must be independent of the implementer")
    require(proof["build"] == build_id(run), "VIP build changed, rerun qualification")
    require(set(proof["requirements"]) == reqs, "standard review must cover all MUST and SHOULD requirements")
    pairs = {(k, role) for k, d in duts.items() for role in d["roles"]}
    require({r for _, r in pairs} == roles, "R1 must cover all declared VIP roles")
    needed = {(k, v) for k in ("standard", "selftest") for v in variants}
    pending = set(duts)
    paths, hashes = [PROOF], set()
    for row in records(proof, "runs"):
        fields(row, RUN_FIELDS + " kind")
        kind = row["kind"]
        require(kind in ("baseline", "rtl", "standard", "selftest"), "invalid evidence kind")
        require(not re.search(r"synthetic|mock|fake|dry.run", row["simulator"], re.I), "real simulator required")
        variant, key, role = row.get("variant"), row.get("dut"), row.get("role")
        if kind != "baseline":
            require(variant in variants, "missing or unexpected variant")
        marker = f"VLSIT_PROOF {kind}"
        if kind in ("baseline", "rtl"):
            require(key in duts, "DUT not in approved R1")
            d = duts[key]
            marker += f" {key} {d['revision']} {d['top']}"
            if kind == "baseline":
                fields(row, "checkout")
                check_checkout(run, row["checkout"], d)
                pending.discard(key)
            else:
                require(key not in pending and role in d["roles"], "run the original DUT regression first and match R1")
                pairs.discard((key, role))
                marker += f" {role}"
        else:
            needed.discard((kind, variant))
        if kind != "baseline":
            marker += f" {variant} {proof['build']}"
        path, digest = check_log(run, row, marker)
        require(digest not in hashes, "reused log")
        hashes.add(digest)
        paths.append(path.relative_to(run.resolve()).as_posix())
    require(not (pending or pairs or needed), f"incomplete verification: baseline {pending}, RTL {pairs}, checks {needed}")
    if st.get("layout") != "external":
        # Require real matrix entries. Removing every mutation/topic row must not silence lint.
        for ev_path in (run / "05_qual").glob("qual_evidence*.json"):
            matrix = read(ev_path)
            entries = records(matrix, "entries")
            for v in matrix.get("variants", []):
                group = [e for e in entries if e.get("variant") == v]
                require(any(e.get("kind") == "topic" for e in group), f"{v}: missing self-test topics")
                mutated = {e.get("base_test") for e in group if e.get("kind") == "mut" and e.get("status") == "PASS"}
                for e in group:
                    if e.get("kind") == "neg":
                        require(e["test"] in mutated, f"{v}: missing mutation for {e['test']}")
            db = matrix.get("coverage", {}).get("database")
            require(db and (run / db).exists(), "missing coverage database")
    return paths


def checked(fn, *args):
    try:
        return fn(*args)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"blocked: {exc}") from None
