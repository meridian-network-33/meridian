"""Behavior leg for a receipt: real instructions, model-checked.

Original to this repo. A receipt on its own pins deployed bytes
and names who can replace them; it says nothing about what the
program does. This module closes part of that gap for one
program at a time: the exact ELF bytes the receipt pinned are
loaded into LiteSVM (proof/validator.py) and driven through a
fixed sequence of real instructions, while a small independent
model of the expected state predicts, after every step, the
exact account bytes and whether the instruction succeeds. A
case matches only if the runtime outcome and every modeled
account's raw bytes agree with the model. Failure cases are
part of the sequence: an instruction the model says must fail
has to fail and leave the modeled bytes untouched.

What this is not: not a validator (no consensus, networking or
mainnet state), not a proof over all inputs (one fixed sequence
of amounts, accounts and authorities), and not source
correspondence (the model is written from the instruction
formats and account layouts, not read from the program's
source; agreement shows the deployed bytes behave as modeled
on these cases, nothing wider). Each run lists what it did
not check. This is not an audit.

Signers and state accounts are deterministic throwaway keys
derived from labeled seeds below. They exist only inside the
local LiteSVM instance, are funded by its airdrop, and must
never be funded on a real cluster: anyone can re-derive them.
"""
import base64
import hashlib
import struct
from functools import cache

import chain
import validator

TOKEN_PROGRAM_ID = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
MINT_LEN = 82
ACCOUNT_LEN = 165
DECIMALS = 6


def _seed(label):
    return hashlib.sha256(
        f"meridian token behavior throwaway {label} v1"
        .encode()).digest()


# --- ed25519 public key from a 32-byte seed (RFC 8032 math) -----------
# Only key derivation, no signing: the JS driver signs. Python
# needs the pubkeys up front because instruction data names the
# mint authority and account owner before the run starts.

_Q = 2 ** 255 - 19
_D = -121665 * pow(121666, _Q - 2, _Q) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)


def _xrecover(y):
    xx = (y * y - 1) * pow(_D * y * y + 1, _Q - 2, _Q) % _Q
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q:
        x = x * _I % _Q
    return _Q - x if x % 2 else x


_BY = 4 * pow(5, _Q - 2, _Q) % _Q
_BASE = (_xrecover(_BY), _BY)


def _edwards(p, q):
    x1, y1 = p
    x2, y2 = q
    t = _D * x1 * x2 * y1 * y2 % _Q
    return ((x1 * y2 + x2 * y1) * pow(1 + t, _Q - 2, _Q) % _Q,
            (y1 * y2 + x1 * x2) * pow(1 - t, _Q - 2, _Q) % _Q)


def _scalarmult(p, e):
    result = (0, 1)
    while e:
        if e & 1:
            result = _edwards(result, p)
        p = _edwards(p, p)
        e >>= 1
    return result


@cache
def ed25519_pubkey(seed):
    """32-byte ed25519 public key for a 32-byte seed."""
    if len(seed) != 32:
        raise ValueError("seed must be 32 bytes")
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a = (a & ((1 << 254) - 8)) | (1 << 254)
    x, y = _scalarmult(_BASE, a)
    bits = [(y >> i) & 1 for i in range(255)] + [x & 1]
    return bytes(sum(bits[i * 8 + j] << j for j in range(8))
                 for i in range(32))


# --- token account layouts (the model) --------------------------------
# Mint (82 bytes): COption mint authority (u32 tag + 32), supply
# u64, decimals u8, is_initialized u8, COption freeze authority.
# Account (165 bytes): mint, owner, amount u64, COption delegate,
# state u8 (0 uninitialized, 1 initialized, 2 frozen),
# COption<u64> is_native, delegated_amount u64, COption close
# authority. COption none is a zero tag plus 32 zero bytes.

def _ix_coption(pubkey):
    """COption as packed in instruction data: a one-byte tag,
    plus the pubkey when present. (Account data uses a u32 tag;
    see _coption. Mixing the two up shifts the pubkey.)"""
    return b"\x00" if pubkey is None else b"\x01" + pubkey


def _coption(pubkey, stale=None):
    # A cleared COption is a zero tag over whatever bytes were
    # there before: the program does not zero the pubkey slot
    # when it clears a delegate, so the model carries the stale
    # bytes explicitly and the byte comparison stays exact
    # instead of masking the field out.
    if pubkey is None:
        return struct.pack("<I", 0) + (stale or bytes(32))
    return struct.pack("<I", 1) + pubkey


def encode_mint(mint):
    if not mint["initialized"]:
        return bytes(MINT_LEN)
    return (_coption(mint["mint_authority"])
            + struct.pack("<Q", mint["supply"])
            + bytes([mint["decimals"], 1])
            + _coption(mint["freeze_authority"]))


def encode_account(acct):
    if not acct["initialized"]:
        return bytes(ACCOUNT_LEN)
    native = (struct.pack("<I", 0) + bytes(8)
              if acct["is_native"] is None else
              struct.pack("<IQ", 1, acct["is_native"]))
    return (acct["mint"] + acct["owner"]
            + struct.pack("<Q", acct["amount"])
            + _coption(acct["delegate"],
                       acct.get("delegate_stale"))
            + bytes([acct["state"]]) + native
            + struct.pack("<Q", acct["delegated_amount"])
            + _coption(acct["close_authority"]))


def decode_mint(data):
    def opt(off):
        tag, = struct.unpack_from("<I", data, off)
        return chain.b58encode(data[off + 4:off + 36]) \
            if tag else None
    supply, = struct.unpack_from("<Q", data, 36)
    return {"mint_authority": opt(0), "supply": supply,
            "decimals": data[44], "initialized": bool(data[45]),
            "freeze_authority": opt(46)}


def decode_account(data):
    def opt(off):
        tag, = struct.unpack_from("<I", data, off)
        return chain.b58encode(data[off + 4:off + 36]) \
            if tag else None
    amount, = struct.unpack_from("<Q", data, 64)
    delegated, = struct.unpack_from("<Q", data, 121)
    return {"mint": chain.b58encode(data[:32]),
            "owner": chain.b58encode(data[32:64]),
            "amount": amount, "delegate": opt(72),
            "state": data[108], "delegated_amount": delegated,
            "close_authority": opt(129)}


def _blank_account():
    return {"initialized": False, "mint": bytes(32),
            "owner": bytes(32), "amount": 0, "delegate": None,
            "state": 0, "is_native": None, "delegated_amount": 0,
            "close_authority": None}


def token_cases():
    """The fixed instruction sequence plus model predictions.

    Returns (keys, cases). keys maps role -> 32-byte pubkey for
    payer, mallory (a second signer who starts with no authority
    over anything), mint, src and dst. Each case carries the
    instruction data, account metas, the expected outcome and
    the modeled mint/src/dst bytes after the step (dst is the
    string "closed" once the model says the account is closed:
    the runtime purges a zero-lamport account, so there are no
    bytes left to compare, only absence or zero lamports).
    Amounts are raw base units at 6 decimals.
    """
    keys = {role: ed25519_pubkey(_seed(role))
            for role in ("payer", "mallory", "mint", "src", "dst")}
    payer, mallory = keys["payer"], keys["mallory"]
    mint = {"initialized": False, "decimals": 0, "supply": 0,
            "mint_authority": None, "freeze_authority": None}
    src, dst = _blank_account(), _blank_account()
    cases = []

    def case(name, instruction, data, accounts, ok, reason=None):
        cases.append({
            "name": name, "instruction": instruction,
            "data": data, "accounts": accounts,
            "expect_ok": ok, "expect_reason": reason,
            "model": {"mint": encode_mint(mint),
                      "src": encode_account(src),
                      "dst": ("closed" if dst.get("closed")
                              else encode_account(dst))}})

    def meta(role, signer=False, writable=False):
        return {"role": role, "signer": signer,
                "writable": writable}

    u64 = lambda n: struct.pack("<Q", n)  # noqa: E731

    mint.update(initialized=True, decimals=DECIMALS,
                mint_authority=payer, freeze_authority=None)
    case("initialize_mint", "InitializeMint2",
         bytes([20, DECIMALS]) + payer + _ix_coption(None),
         [meta("mint", writable=True)], True)
    for role, acct in (("src", src), ("dst", dst)):
        acct.update(initialized=True, mint=keys["mint"],
                    owner=payer, state=1)
        case(f"initialize_{role}", "InitializeAccount3",
             bytes([18]) + payer,
             [meta(role, writable=True), meta("mint")], True)
    mint["supply"] += 1_000_000
    src["amount"] += 1_000_000
    case("mint_to_src", "MintTo", bytes([7]) + u64(1_000_000),
         [meta("mint", writable=True),
          meta("src", writable=True),
          meta("payer", signer=True)], True)
    src["amount"] -= 250_000
    dst["amount"] += 250_000
    case("transfer", "Transfer", bytes([3]) + u64(250_000),
         [meta("src", writable=True), meta("dst", writable=True),
          meta("payer", signer=True)], True)
    case("transfer_over_balance", "Transfer",
         bytes([3]) + u64(750_001),
         [meta("src", writable=True), meta("dst", writable=True),
          meta("payer", signer=True)], False,
         "amount exceeds the source balance")
    case("mint_to_wrong_authority", "MintTo", bytes([7]) + u64(1),
         [meta("mint", writable=True),
          meta("src", writable=True),
          meta("mallory", signer=True)], False,
         "signer is not the mint authority")
    case("transfer_checked_wrong_decimals", "TransferChecked",
         bytes([12]) + u64(1) + bytes([DECIMALS - 1]),
         [meta("src", writable=True), meta("mint"),
          meta("dst", writable=True),
          meta("payer", signer=True)], False,
         "decimals argument does not match the mint")
    src["amount"] -= 50_000
    dst["amount"] += 50_000
    case("transfer_checked", "TransferChecked",
         bytes([12]) + u64(50_000) + bytes([DECIMALS]),
         [meta("src", writable=True), meta("mint"),
          meta("dst", writable=True),
          meta("payer", signer=True)], True)
    src.update(delegate=mallory, delegated_amount=60_000)
    case("approve_delegate", "Approve", bytes([4]) + u64(60_000),
         [meta("src", writable=True), meta("mallory"),
          meta("payer", signer=True)], True)
    src["amount"] -= 60_000
    # Spending the full delegated amount clears the delegate
    # (zero tag, stale pubkey bytes left in the slot).
    src.update(delegate=None, delegate_stale=mallory,
               delegated_amount=0)
    dst["amount"] += 60_000
    case("transfer_by_delegate", "Transfer",
         bytes([3]) + u64(60_000),
         [meta("src", writable=True), meta("dst", writable=True),
          meta("mallory", signer=True)], True)
    src.update(delegate=None, delegate_stale=mallory,
               delegated_amount=0)
    case("revoke_delegate", "Revoke", bytes([5]),
         [meta("src", writable=True),
          meta("payer", signer=True)], True)
    dst["amount"] -= 60_000
    mint["supply"] -= 60_000
    case("burn", "Burn", bytes([8]) + u64(60_000),
         [meta("dst", writable=True),
          meta("mint", writable=True),
          meta("payer", signer=True)], True)
    case("freeze_without_freeze_authority", "FreezeAccount",
         bytes([10]),
         [meta("src", writable=True), meta("mint"),
          meta("payer", signer=True)], False,
         "mint has no freeze authority")
    case("mint_to_overflow", "MintTo",
         bytes([7]) + u64(2 ** 64 - 1),
         [meta("mint", writable=True),
          meta("src", writable=True),
          meta("payer", signer=True)], False,
         "supply plus amount overflows u64")
    mint["mint_authority"] = mallory
    case("set_mint_authority", "SetAuthority",
         bytes([6, 0]) + _ix_coption(mallory),
         [meta("mint", writable=True),
          meta("payer", signer=True)], True)
    case("mint_to_old_authority", "MintTo", bytes([7]) + u64(1),
         [meta("mint", writable=True),
          meta("src", writable=True),
          meta("payer", signer=True)], False,
         "authority moved; the old authority can no longer mint")
    mint["supply"] += 60_000
    dst["amount"] += 60_000
    case("mint_to_new_authority", "MintTo",
         bytes([7]) + u64(60_000),
         [meta("mint", writable=True),
          meta("dst", writable=True),
          meta("mallory", signer=True)], True)
    case("reinitialize_mint", "InitializeMint2",
         bytes([20, DECIMALS]) + payer + _ix_coption(None),
         [meta("mint", writable=True)], False,
         "mint is already initialized")
    case("close_nonempty_account", "CloseAccount", bytes([9]),
         [meta("dst", writable=True),
          meta("payer", writable=True),
          meta("payer", signer=True)], False,
         "account still holds a balance")
    src["amount"] += dst["amount"]
    dst["amount"] = 0
    case("transfer_all_back", "Transfer",
         bytes([3]) + u64(360_000),
         [meta("dst", writable=True), meta("src", writable=True),
          meta("payer", signer=True)], True)
    dst["closed"] = True
    case("close_empty_account", "CloseAccount", bytes([9]),
         [meta("dst", writable=True),
          meta("payer", writable=True),
          meta("payer", signer=True)], True)
    return keys, cases


def _scenario(elf, keys, cases):
    b64 = lambda raw: base64.b64encode(raw).decode()  # noqa: E731
    return {
        "payer_lamports": 2_000_000_000,
        "signer_seeds": {role: b64(_seed(role))
                         for role in ("payer", "mallory")},
        "programs": {"token": {
            "address": TOKEN_PROGRAM_ID, "elf_b64": b64(elf)}},
        "accounts": {
            "mint": {"address": chain.b58encode(keys["mint"]),
                     "owner": TOKEN_PROGRAM_ID,
                     "lamports": 10_000_000,
                     "data_b64": b64(bytes(MINT_LEN))},
            "src": {"address": chain.b58encode(keys["src"]),
                    "owner": TOKEN_PROGRAM_ID,
                    "lamports": 10_000_000,
                    "data_b64": b64(bytes(ACCOUNT_LEN))},
            "dst": {"address": chain.b58encode(keys["dst"]),
                    "owner": TOKEN_PROGRAM_ID,
                    "lamports": 10_000_000,
                    "data_b64": b64(bytes(ACCOUNT_LEN))},
            "mallory": {"address": chain.b58encode(keys["mallory"]),
                        "owner": validator.SYSTEM_PROGRAM,
                        "lamports": 1_000_000, "data_b64": ""},
        },
        "instructions": [{
            "program_role": "token",
            "accounts": c["accounts"],
            "data_b64": b64(c["data"]),
        } for c in cases],
    }


def compare_cases(cases, results):
    """Model vs runtime, step by step. Pure; results are the
    driver-shaped dicts (ok, err, logs, compute_units,
    accounts_after). A case matches when the outcome agrees and
    every modeled account's observed raw bytes equal the model
    bytes (a closed account: absent or zero lamports)."""
    compared = []
    for case, result in zip(cases, results, strict=True):
        observed, fields, match = {}, {}, result["ok"] == \
            case["expect_ok"]
        for role in ("mint", "src", "dst"):
            acct = result["accounts_after"].get(role)
            expected = case["model"][role]
            if expected == "closed":
                closed = acct is None or acct["lamports"] == 0
                observed[role] = "closed" if closed else "open"
                match = match and closed
                continue
            raw = base64.b64decode(acct["data_b64"]) \
                if acct else b""
            observed[role] = hashlib.sha256(raw).hexdigest()
            fields[role] = decode_mint(raw) if role == "mint" \
                else decode_account(raw)
            match = match and raw == expected
        compared.append({
            "name": case["name"],
            "instruction": case["instruction"],
            "instruction_data_hex": case["data"].hex(),
            "accounts": [a["role"] + ("(signer)" if a["signer"]
                                      else "")
                         + ("(writable)" if a["writable"] else "")
                         for a in case["accounts"]],
            "expect_ok": case["expect_ok"],
            "expect_reason": case["expect_reason"],
            "observed_ok": result["ok"],
            "observed_err": result["err"],
            "compute_units": result["compute_units"],
            "logs": result["logs"],
            "model_sha256": {
                role: ("closed" if case["model"][role] == "closed"
                       else hashlib.sha256(
                           case["model"][role]).hexdigest())
                for role in ("mint", "src", "dst")},
            "observed_sha256": observed,
            "observed_fields": fields,
            "match": bool(match),
        })
    return compared


UNCHECKED = [
    "instructions outside the case list (SyncNative, "
    "GetAccountDataSize, InitializeImmutableOwner, multisig "
    "authority paths, freeze/thaw with a set freeze authority)",
    "amounts, decimals and account shapes outside the fixed "
    "case sequence; agreement is per case, not over all inputs",
    "CPI into or out of the program, and behavior under a "
    "validator (consensus, block production, mainnet state)",
    "whether the deployed bytes correspond to any source; the "
    "model is written from instruction formats and layouts, "
    "not from the program's source",
    "lamport movements beyond the closed account reaching zero "
    "(fees and rent are the runtime's, not modeled)",
]


def run_token_behavior(elf):
    """Execute the pinned ELF in LiteSVM against the model."""
    keys, cases = token_cases()
    out = validator.run_scenario(_scenario(elf, keys, cases))
    if out["level"] != "litesvm":
        return {"level": "not-run", "reason": out.get("reason"),
                "stderr": out.get("stderr")}
    # The driver must have derived the same signer addresses the
    # model named in instruction data, or the run proves nothing.
    for role in ("payer", "mallory", "mint", "src", "dst"):
        if out["addresses"].get(role) != chain.b58encode(keys[role]):
            return {"level": "not-run",
                    "reason": f"driver address for {role} does "
                              "not match the model key"}
    compared = compare_cases(cases, out["results"])
    return {
        "level": "litesvm",
        "method": "deployed ELF loaded into LiteSVM (Solana "
                  "runtime in-process, no consensus or mainnet "
                  "state); fixed instruction sequence checked "
                  "step by step against an independent state "
                  "model predicting exact account bytes and "
                  "success/failure",
        "program_id": TOKEN_PROGRAM_ID,
        "elf_sha256": hashlib.sha256(elf).hexdigest(),
        "keys": {role: chain.b58encode(keys[role])
                 for role in keys},
        "key_note": "deterministic throwaway keys, funded only "
                    "inside the local LiteSVM instance; never "
                    "fund them on a real cluster",
        "decimals": DECIMALS,
        "cases": compared,
        "cases_matched": sum(c["match"] for c in compared),
        "cases_total": len(compared),
        "all_match": all(c["match"] for c in compared),
        "notes": [
            "clearing a delegate (full delegated spend, then "
            "Revoke) zeroes the COption tag but leaves the "
            "delegate pubkey bytes in the account data; the "
            "model predicts that residue byte for byte",
        ],
        "unchecked": UNCHECKED,
        "not": ["validator consensus", "block production",
                "mainnet state", "a proof over all inputs",
                "source correspondence", "an audit"],
    }


def run_behavior(program_id, elf):
    """Behavior leg for a program, or None if none is modeled."""
    if program_id == TOKEN_PROGRAM_ID:
        return run_token_behavior(elf)
    return None


def modeled_programs():
    return [TOKEN_PROGRAM_ID]
