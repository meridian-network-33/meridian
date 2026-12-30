"""Read a deployed Solana program and tie it to a report card.

Original to this repo. Two jobs:
  tie        fetch the program's deployed bytes, hash them, and
             compare against the hash a report card was issued for;
             a mismatch is named, never smoothed over
  inventory  list the keys that can still change the program
             (upgrade authority), the signature scheme each key
             uses today, and whether a post-quantum backup key is
             registered — targets labelled targets

Read-only JSON-RPC. No keys, no signing, no transactions.
"""
import base64
import hashlib
import json
import shutil
import struct
import subprocess
import urllib.request

RPC_DEFAULT = "https://api.mainnet-beta.solana.com"
UPGRADEABLE_LOADER = "BPFLoaderUpgradeab1e11111111111111111111111"
LOADER_V2 = "BPFLoader2111111111111111111111111111111111"
LOADER_V1 = "BPFLoader1111111111111111111111111111111111"
NATIVE_LOADER = "NativeLoader1111111111111111111111111111111"

_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58encode(raw):
    n = int.from_bytes(raw, "big")
    out = ""
    while n:
        n, r = divmod(n, 58)
        out = _B58[r] + out
    pad = len(raw) - len(raw.lstrip(b"\0"))
    return "1" * pad + out


def b58decode(text):
    n = 0
    for ch in text:
        n = n * 58 + _B58.index(ch)
    pad = len(text) - len(text.lstrip("1"))
    body = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    return b"\0" * pad + body


# ed25519 field prime and curve constant d = -121665/121666.
_P = 2 ** 255 - 19
_D = (-121665 * pow(121666, _P - 2, _P)) % _P


def is_on_curve(raw):
    """True if the 32 bytes decode to an ed25519 curve point.

    A PDA must land off the curve, and an off-curve upgrade
    authority cannot be signed for directly by a private key:
    only a program CPI can sign for it. y is the little-endian
    value with the x sign bit masked off; x^2 = (y^2-1)/(d*y^2+1)
    has a solution iff that ratio is a quadratic residue (or 0).
    """
    if len(raw) != 32:
        return False
    y = int.from_bytes(raw, "little") & ((1 << 255) - 1)
    if y >= _P:
        return False
    y2 = y * y % _P
    denom = (_D * y2 + 1) % _P
    if denom == 0:
        return False
    x2 = (y2 - 1) * pow(denom, _P - 2, _P) % _P
    if x2 == 0:
        return True
    return pow(x2, (_P - 1) // 2, _P) == 1


def find_program_address(seeds, program_id):
    """Canonical PDA for seeds under program_id, with bump."""
    program_raw = b58decode(program_id)
    if len(program_raw) != 32:
        raise ValueError(f"not a 32-byte program id: {program_id}")
    base = b"".join(seeds)
    for bump in range(255, -1, -1):
        digest = hashlib.sha256(
            base + bytes([bump]) + program_raw
            + b"ProgramDerivedAddress").digest()
        if not is_on_curve(digest):
            return b58encode(digest), bump
    raise ValueError("no off-curve bump found")  # unreachable


def rpc(method, params, url=RPC_DEFAULT, timeout=30):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                       "params": params}).encode()
    last = None
    for _ in range(3):
        try:
            # curl first when present: some proxies truncate large
            # urllib reads of program accounts; curl does not.
            curl = shutil.which("curl")
            if curl:
                r = subprocess.run(
                    [curl, "-s", "-m", str(timeout), "-X", "POST", url,
                     "-H", "Content-Type: application/json",
                     "--data-binary", "@-"],
                    input=body, capture_output=True, timeout=timeout + 5)
                out = json.loads(r.stdout)
            else:
                req = urllib.request.Request(
                    url, data=body,
                    headers={"Content-Type": "application/json",
                             "Accept-Encoding": "identity",
                             "Connection": "close"})
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    out = json.load(resp)
            if "error" in out:
                raise RuntimeError(str(out["error"]))
            return out["result"]
        except (OSError, ValueError, KeyError, TypeError,
                RuntimeError,
                subprocess.TimeoutExpired) as e:
            # truncated reads / RPC errors happen; retry
            last = e
    raise last


def _account(pubkey, url, commitment=None):
    """Account with full data, fetched in slices: program accounts
    are large and single reads truncate on some networks."""
    cfg = {"encoding": "base64",
           "dataSlice": {"offset": 0, "length": 0}}
    if commitment:
        cfg["commitment"] = commitment
    head = rpc("getAccountInfo", [pubkey, cfg], url)
    value, slot = head["value"], head["context"]["slot"]
    if value is None:
        return None, slot
    space = value.get("space", 0)
    chunks, offset = [], 0
    while offset < space:
        cfg = {"encoding": "base64",
               "dataSlice": {"offset": offset, "length": 65536}}
        if commitment:
            cfg["commitment"] = commitment
        part = rpc("getAccountInfo", [pubkey, cfg], url)
        data = base64.b64decode(part["value"]["data"][0])
        if not data:
            break
        chunks.append(data)
        offset += len(data)
    value = dict(value)
    value["data"] = [base64.b64encode(b"".join(chunks)).decode(),
                     "base64"]
    return value, slot


def parse_program_account(owner, data):
    """Loader account layout -> where the bytes and authority live."""
    if owner == UPGRADEABLE_LOADER:
        # u32 discriminant 2 = Program, then programdata pubkey
        disc = struct.unpack("<I", data[:4])[0]
        if disc != 2:
            return {"loader": "upgradeable", "kind": "not-a-program",
                    "discriminant": disc}
        return {"loader": "upgradeable", "kind": "program",
                "programdata": b58encode(data[4:36])}
    if owner in (LOADER_V2, LOADER_V1):
        return {"loader": "immutable", "kind": "program",
                "programdata": None}
    if owner == NATIVE_LOADER:
        # Native/builtin program: the account data is a
        # nameplate (e.g. b"zk_elgamal_proof_program"), not
        # bytecode. The implementation lives in validator
        # software, so there is no on-chain ELF to pin and
        # no upgrade authority; a validator or feature-gate
        # change can change behavior without moving this
        # account.
        return {"loader": "native", "kind": "program",
                "programdata": None}
    return {"loader": "unknown", "kind": "unknown", "owner": owner}


def parse_programdata(data):
    """ProgramData: u32 disc 3, u64 slot, option<authority>, ELF."""
    disc = struct.unpack("<I", data[:4])[0]
    if disc != 3:
        return {"kind": "not-programdata", "discriminant": disc}
    slot = struct.unpack("<Q", data[4:12])[0]
    has_authority = data[12] == 1
    authority = b58encode(data[13:45]) if has_authority else None
    elf = data[45:]
    return {"kind": "programdata", "deployed_slot": slot,
            "upgrade_authority": authority, "elf": elf}


def program_bytes(program_id, url=RPC_DEFAULT, commitment=None):
    """Deployed bytes + authority for one program id, read live."""
    acct, slot = _account(program_id, url, commitment)
    if acct is None:
        return {"program_id": program_id, "found": False, "slot": slot}
    data = base64.b64decode(acct["data"][0])
    parsed = parse_program_account(acct["owner"], data)
    out = {"program_id": program_id, "found": True, "slot": slot,
           "owner": acct["owner"], "executable": acct["executable"],
           "loader": parsed["loader"], "upgrade_authority": None,
           "deployed_slot": None}
    if parsed["loader"] == "upgradeable" and parsed.get("programdata"):
        pd_acct, _ = _account(parsed["programdata"], url, commitment)
        pd = parse_programdata(base64.b64decode(pd_acct["data"][0]))
        elf = pd["elf"]
        out["programdata"] = parsed["programdata"]
        out["upgrade_authority"] = pd["upgrade_authority"]
        out["deployed_slot"] = pd["deployed_slot"]
    else:
        elf = data
    out["bytecode_len"] = len(elf)
    out["bytecode_sha256"] = hashlib.sha256(elf).hexdigest()
    out["is_elf"] = elf[:4] == b"\x7fELF"
    return out


def tie(program_id, expected_sha256=None, url=RPC_DEFAULT, fetched=None):
    """Pin deployed bytes to the hash a report card names."""
    info = fetched if fetched is not None else program_bytes(program_id, url)
    if not info.get("found"):
        return {"program_id": program_id, "verdict": "not-found",
                "note": "no account at this id; nothing to tie"}
    if expected_sha256 is None:
        verdict = "pinned"
        note = ("hash recorded; a later report card must name this "
                "exact hash or say the program changed")
    elif expected_sha256 == info["bytecode_sha256"]:
        verdict = "match"
        note = "deployed bytes are the bytes the report card names"
    else:
        verdict = "MISMATCH"
        note = ("deployed bytes differ from the report card — the "
                "program was upgraded or the card names another "
                "build; the card does not cover what is live")
    return {"program_id": program_id, "verdict": verdict, "note": note,
            "bytecode_sha256": info["bytecode_sha256"],
            "expected_sha256": expected_sha256,
            "bytecode_len": info["bytecode_len"],
            "upgrade_authority": info["upgrade_authority"],
            "slot": info["slot"]}


def quantum_inventory(program_id, url=RPC_DEFAULT, fetched=None):
    """Keys that can change this program, scheme per key, backup status.

    Solana authority keys are Ed25519 today. Native post-quantum
    signatures are a stated target (Feb 2027), not protocol-live;
    this inventory labels that a target and never claims a backup
    key exists when the chain shows none.
    """
    info = fetched if fetched is not None else program_bytes(program_id, url)
    keys = []
    if info.get("found") and info.get("upgrade_authority"):
        keys.append({
            "role": "upgrade authority — can replace the program",
            "pubkey": info["upgrade_authority"],
            "scheme_today": "Ed25519 (classical)",
            "post_quantum_backup": "none registered on chain",
            "rotation": "authority can be reassigned or burned by "
                        "the current authority key",
        })
    # A native/builtin program has no upgrade authority but
    # is not immutable: validator software and feature gates
    # select its implementation, and neither is on chain in
    # the program account.
    immutable = (info.get("found")
                 and not info.get("upgrade_authority")
                 and info.get("loader") != "native")
    unchecked = [
        "fund-moving authority keys inside program state "
        "(needs the program's own account layout)",
        "whether any listed key is a multisig or "
        "hardware-held",
        "post-quantum backup keys held off chain",
    ]
    if info.get("loader") == "native":
        unchecked.append(
            "validator software version and feature-gate "
            "state selecting the native implementation "
            "(no ELF is on chain to pin)")
    return {
        "program_id": program_id,
        "found": bool(info.get("found")),
        "loader": info.get("loader"),
        "immutable": immutable,
        "keys": keys,
        "unchecked": unchecked,
        "target_note": "native post-quantum signatures targeted "
                       "Feb 2027, not live at protocol level — a "
                       "target, not a promise",
        "not_an_audit": True,
    }
