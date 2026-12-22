"""Budget + disclosure checks for Solana programs. Original.

Estimates are labelled estimates. CU figures are a static model,
not a validator measurement. PQ sizes are published parameters.
"""
import hashlib
import json
import re

CU_CAP = 1_400_000
TX_CAPS = [(1232, "live"), (4096, "proposed"), (8192, "target")]
SIG = {"ed25519": (32, 64), "ml-dsa-44": (1312, 2420),
       "slh-dsa-128s": (32, 7856), "falcon-512": (897, 666)}
# static CU model, order-of-magnitude only
CU = {"base": 5000, "account": 300, "cpi": 1000, "pda_derive": 1500,
      "sha256_per_kb": 1000, "ed25519_verify": 3000,
      "ml-dsa-44_verify": 120000, "slh-dsa-128s_verify": 250000,
      "falcon-512_verify": 60000, "loop_iter": 50}

def spec_dsl(idl):
    """IDL -> small spec text + audit-surface size. Draft only."""
    if isinstance(idl, (str, bytes)):
        idl = json.loads(idl)
    lines, surface = [], 0
    for ix in idl.get("instructions") or []:
        accts = ix.get("accounts") or []
        signers = [a["name"] for a in accts if a.get("signer") or a.get("isSigner")]
        writable = [a["name"] for a in accts if a.get("writable") or a.get("isMut")]
        args = [a.get("name", "?") for a in ix.get("args") or []]
        surface += 1 + len(accts) + len(args)
        lines.append(f"ix {ix.get('name','?')}({', '.join(args)}) "
                     f"signers=[{', '.join(signers)}] "
                     f"writable=[{', '.join(writable)}]")
        for a in accts:
            if a.get("pda"):
                lines.append(f"  pda {a['name']} seeds declared")
    return {"spec": "\n".join(lines), "audit_surface": surface,
            "instructions": len(idl.get("instructions") or []),
            "note": "smaller surface, smaller audit; drafts need review"}

def sbpf_gate(elf_bytes=None, version=None):
    """sBPF version from ELF e_flags low byte when bytes given."""
    if version is None and elf_bytes and len(elf_bytes) > 48:
        version = elf_bytes[48]  # e_flags first byte, model
    return {"sbpf_version": version, "v3": version == 3,
            "gate": "pass" if version == 3 else "flag",
            "note": "attestation should name sBPF version; "
                    "pre-v3 bytes get flagged, not silently passed"}

def cu_estimate(instructions):
    """instructions: [{name, accounts, cpi, pda, sha256_kb,
    verify:[scheme], loop_iters}] worst-case static estimate."""
    rows, total = [], 0
    for ix in instructions:
        cu = CU["base"] + CU["account"] * ix.get("accounts", 0)
        cu += CU["cpi"] * ix.get("cpi", 0)
        cu += CU["pda_derive"] * ix.get("pda", 0)
        cu += CU["sha256_per_kb"] * ix.get("sha256_kb", 0)
        cu += CU["loop_iter"] * ix.get("loop_iters", 0)
        for s in ix.get("verify") or []:
            cu += CU.get(f"{s}_verify", 0)
        rows.append({"name": ix.get("name", "?"), "cu_estimate": cu,
                     "over_cap": cu > CU_CAP})
        total += cu
    return {"per_instruction": rows, "total_cu_estimate": total,
            "cap": CU_CAP, "over_cap": total > CU_CAP,
            "note": "static estimate, not validator-measured"}

def tx_size(body_bytes, signers):
    """signers: scheme names. 1232 live vs 4096 proposed."""
    total = body_bytes + sum(sum(SIG[s]) + 2 for s in signers)
    return {"bytes": total, "signers": signers,
            "fits": {str(cap): total <= cap for cap, _ in TX_CAPS},
            "caps": TX_CAPS,
            "pq_bloat_bytes": total - body_bytes -
            len(signers) * (32 + 64 + 2),
            "note": "PQ witness bulk is per signer, dedup keys"}

PATTERNS = [
    (r"\b32\b.*(pubkey|key|signature)|(pubkey|key).*\b32\b", "hardcoded-32-key"),
    (r"\b64\b.*(signature|sig\b)|(signature|sig\b).*\b64\b", "hardcoded-64-sig"),
    (r"ed25519|Ed25519|verify_signature", "ed25519-assumption"),
    (r"\[u8;\s*32\]|\[u8;\s*64\]", "fixed-size-key-array"),
]

def pq_scan(source):
    hits = []
    for i, line in enumerate(source.splitlines(), 1):
        for pat, kind in PATTERNS:
            if re.search(pat, line, re.I):
                hits.append({"line": i, "kind": kind,
                             "text": line.strip()[:120]})
    return {"hits": hits, "count": len(hits),
            "ready": not hits,
            "note": "fixed 32/64 sizes break under PQ schemes; "
                    "scan is lexical, review each hit"}

def trust_receipt(spec_text, toolchain, runtime, proved, not_proved):
    body = {"spec_hash": hashlib.sha256(spec_text.encode()).hexdigest(),
            "toolchain": toolchain, "runtime": runtime,
            "proved": proved, "not_proved": not_proved,
            "trust": ["spec author", "toolchain", "runtime semantics"],
            "not_an_audit": True}
    body["receipt_id"] = hashlib.sha256(
        json.dumps(body, sort_keys=True).encode()).hexdigest()
    return body

def explorer_attestation(receipt, current):
    """JSON an explorer/wallet can render: fresh or stale + why."""
    import attestation
    st = attestation.check_staleness(receipt, current)
    return {"program_id": receipt.get("program_id"),
            "status": st["status"], "reasons": st["reasons"],
            "elf_sha256": receipt.get("elf_sha256"),
            "sbpf": sbpf_gate(version=current.get("sbpf_version")),
            "render": "verified" if st["status"] == "fresh"
                      else "stale-do-not-trust"}

def diff_corpus_report(trials=2000):
    import corpus
    out = corpus.run_corpus(trials_per_case=max(1, trials // 5))
    return {"ok": out["ok"], "cases": out["cases"],
            "differences": sum(c["fixed_violations"]
                               for c in out["cases"]),
            "note": "0 differences on fixed models is the bar; "
                    "buggy models must still violate"}
