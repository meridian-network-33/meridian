"""Structural parser for Solana transaction wire formats.

Legacy/v0: compact signature count, 64-byte signatures, message.
v1 (0x81): message first, config mask, inline addresses, grouped
instruction headers then payloads, signatures last.
v2 (0x82): v1 message, typed signature rows last (scheme byte
fixes row length: 0x00 Ed25519 65 B, 0x01 ML-DSA-44 3,734 B).

Structural only: no signature verification, no sanitization
beyond bounds/index checks named in the output. A parse that
succeeds does not mean a cluster accepts the transaction.
"""
import base64
import binascii
import re

CAPS = {"legacy": 1232, "v0": 1232, "v1": 4096, "v2": 4096}
TYPED_ROWS = {0x00: ("ed25519", 65), 0x01: ("ml-dsa-44", 3734)}
CONFIG_FIELDS = [(0x03, "priority_fee_lamports", 8),
                 (0x04, "compute_unit_limit", 4),
                 (0x08, "loaded_accounts_data_size_limit", 4),
                 (0x10, "heap_size", 4)]


class WireError(ValueError):
    pass


class Reader:
    def __init__(self, data):
        self.data, self.pos = data, 0

    def take(self, n, what):
        if n < 0 or self.pos + n > len(self.data):
            raise WireError(f"truncated {what} at {self.pos}")
        out = self.data[self.pos:self.pos + n]
        self.pos += n
        return out

    def u8(self, what="byte"):
        return self.take(1, what)[0]

    def compact(self, what="compact length"):
        value = shift = 0
        for _ in range(3):
            b = self.u8(what)
            value |= (b & 0x7F) << shift
            if not b & 0x80:
                return value
            shift += 7
        raise WireError(f"{what} longer than 3 bytes")


def _header(r):
    return {"num_required_signatures": r.u8("header"),
            "num_readonly_signed": r.u8("header"),
            "num_readonly_unsigned": r.u8("header")}


def _check_indices(instructions, n_accounts):
    for ix in instructions:
        if ix["program_index"] >= n_accounts:
            raise WireError("program index out of range")
        if any(i >= n_accounts for i in ix["account_indexes"]):
            raise WireError("account index out of range")


def _parse_legacy_v0(data):
    r = Reader(data)
    n_sig = r.compact("signature count")
    sigs = [r.take(64, "signature").hex() for _ in range(n_sig)]
    first = data[r.pos] if r.pos < len(data) else None
    version = "legacy"
    if first is not None and first & 0x80:
        if first != 0x80:
            raise WireError(f"unsupported version byte {first:#x}")
        version = "v0"
        r.u8("version")
    header = _header(r)
    n_keys = r.compact("account key count")
    keys = [r.take(32, "account key").hex() for _ in range(n_keys)]
    blockhash = r.take(32, "recent blockhash").hex()
    instructions = []
    for _ in range(r.compact("instruction count")):
        program = r.u8("program index")
        accounts = list(r.take(r.compact("account count"),
                               "account indexes"))
        payload = r.take(r.compact("data length"), "instruction data")
        instructions.append({"program_index": program,
                             "account_indexes": accounts,
                             "data_len": len(payload)})
    lookups = []
    if version == "v0":
        for _ in range(r.compact("lookup count")):
            table = r.take(32, "lookup table").hex()
            writable = list(r.take(r.compact("writable count"),
                                   "writable indexes"))
            readonly = list(r.take(r.compact("readonly count"),
                                   "readonly indexes"))
            lookups.append({"table": table, "writable": writable,
                            "readonly": readonly})
    if r.pos != len(data):
        raise WireError(f"{len(data) - r.pos} trailing bytes")
    _check_indices(instructions, n_keys + sum(
        len(x["writable"]) + len(x["readonly"]) for x in lookups))
    warnings = []
    if n_sig != header["num_required_signatures"]:
        warnings.append("signature count differs from header "
                        "num_required_signatures")
    return {"version": version, "header": header,
            "signatures": len(sigs), "addresses": keys,
            "lifetime": blockhash, "instructions": instructions,
            "address_lookups": lookups, "warnings": warnings}


def _parse_v1_v2(data):
    version = "v1" if data[0] == 0x81 else "v2"
    r = Reader(data)
    r.u8("version")
    header = _header(r)
    mask = int.from_bytes(r.take(4, "config mask"), "little")
    lifetime = r.take(32, "lifetime specifier").hex()
    n_ix, n_addr = r.u8("instruction count"), r.u8("address count")
    if n_ix > 64 or n_addr > 64:
        raise WireError("instruction/address count over 64")
    if header["num_required_signatures"] > 12:
        raise WireError("more than 12 required signatures")
    addresses = [r.take(32, "address").hex() for _ in range(n_addr)]
    if len(set(addresses)) != len(addresses):
        raise WireError("duplicate inline address")
    config, unknown = {}, mask
    for bits, name, size in CONFIG_FIELDS:
        if mask & bits == bits:
            config[name] = int.from_bytes(
                r.take(size, name), "little")
            unknown &= ~bits
        elif mask & bits:
            raise WireError(f"partial config bits for {name}")
    if unknown:
        raise WireError(f"unknown config mask bits {unknown:#x}")
    headers = []
    for _ in range(n_ix):
        headers.append((r.u8("program index"),
                        r.u8("account count"),
                        int.from_bytes(r.take(2, "data length"),
                                       "little")))
    instructions = []
    for program, n_acct, data_len in headers:
        accounts = list(r.take(n_acct, "account indexes"))
        r.take(data_len, "instruction data")
        instructions.append({"program_index": program,
                             "account_indexes": accounts,
                             "data_len": data_len})
    _check_indices(instructions, n_addr)
    signed_len = r.pos
    rows = []
    for _ in range(header["num_required_signatures"]):
        if version == "v1":
            r.take(64, "signature")
            rows.append({"scheme": "ed25519", "bytes": 64})
        else:
            scheme = r.u8("typed signature scheme")
            if scheme not in TYPED_ROWS:
                raise WireError(f"unknown typed scheme {scheme:#x}")
            name, total = TYPED_ROWS[scheme]
            r.take(total - 1, f"{name} typed signature row")
            rows.append({"scheme": name, "bytes": total})
    if r.pos != len(data):
        raise WireError(f"{len(data) - r.pos} trailing bytes")
    warnings = []
    if "compute_unit_limit" not in config:
        warnings.append("compute_unit_limit unset: v1/v2 default "
                        "is 0, not 200k per instruction")
    if "loaded_accounts_data_size_limit" not in config:
        warnings.append("loaded_accounts_data_size_limit unset: "
                        "default is 0 (cost-model floor applies)")
    return {"version": version, "header": header, "config": config,
            "config_mask": mask, "addresses": addresses,
            "lifetime": lifetime, "instructions": instructions,
            "signatures": rows, "signed_bytes": signed_len,
            "warnings": warnings}


def parse_transaction(data):
    if not data:
        raise WireError("empty transaction")
    if data[0] in (0x81, 0x82):
        out = _parse_v1_v2(data)
    else:
        out = _parse_legacy_v0(data)
    out["bytes"] = len(data)
    out["cap_bytes"] = CAPS[out["version"]]
    out["over_cap"] = len(data) > CAPS[out["version"]]
    if out["over_cap"]:
        out["warnings"].append(
            f"{len(data)} bytes over the {CAPS[out['version']]}-byte "
            f"{out['version']} cap")
    out["note"] = ("structural parse only; signatures not "
                   "verified, cluster acceptance not established")
    return out


def decode_input(text):
    text = text.strip()
    try:
        return bytes.fromhex(text)
    except ValueError:
        pass
    try:
        return base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise WireError("input is neither hex nor base64") from exc


STALE = [
    (r"\b1232\b", "1232-byte cap assumed; v1 raises it to 4096"),
    (r"200_?000\s*(compute|cu)", "200k CU default assumed; "
     "v1/v2 unset CU limit defaults to 0"),
    (r"address.?lookup|lookup.?table", "lookup tables do not "
     "exist in v1/v2; addresses are inline"),
    (r"\[u8;\s*64\].*sign|signature.*\[u8;\s*64\]",
     "fixed 64-byte signature assumption; v2 rows are typed"),
]


def scan_stale_constants(source):
    hits = []
    for pattern, why in STALE:
        for m in re.finditer(pattern, source, re.I):
            line = source.count("\n", 0, m.start()) + 1
            hits.append({"line": line, "match": m.group(0),
                         "why": why})
    return {"hits": hits,
            "note": "lexical scan; a hit is a review prompt, "
                    "not a finding"}
