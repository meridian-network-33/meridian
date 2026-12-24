"""Canonical program-metadata pin: the IDL clients trust, hashed.

A receipt that pins only the ELF hash and upgrade authority can
stay fresh while the interface clients trust changes underneath
it. Canonical metadata accounts (the Program Metadata program)
hold a program's IDL (seed "idl") and security file (seed
"security") at a PDA derived from [program, seed]. They are
created by the upgrade authority, but set-authority can hand the
account to a different key, and set-immutable can lock it there,
so metadata authority and upgrade authority can diverge and an
immutable IDL can outlive an upgrade.

This module derives the canonical PDA, reads the account, and
pins what is there: existence, metadata authority, mutable flag,
encoding/compression/format/data-source bytes, and the sha256 of
the stored data. Absence is pinned too: an IDL appearing later
changes the pin. The data itself is not parsed, decompressed, or
followed to a URL or external account; a URL/external data source
pins the pointer bytes, not what they point at. Non-canonical
(third-party) metadata is not read. Read-only JSON-RPC.
"""
import base64
import hashlib
import struct

import chain

METADATA_PROGRAM = "ProgM6JCCvbYkfKqJYHePx4xxSUSqJp7rh8Lyv7nk7S"
SEEDS = ("idl", "security")
HEADER_LEN = 96
DISCRIMINATOR_METADATA = 2
ENCODINGS = {0: "none", 1: "utf8", 2: "base58", 3: "base64"}
COMPRESSIONS = {0: "none", 1: "gzip", 2: "zlib"}
FORMATS = {0: "none", 1: "json", 2: "yaml", 3: "toml"}
DATA_SOURCES = {0: "direct", 1: "url", 2: "external"}

# ed25519 field prime and curve constant d = -121665/121666.
_P = 2 ** 255 - 19
_D = (-121665 * pow(121666, _P - 2, _P)) % _P


def _is_on_curve(raw):
    """True if the 32 bytes decode to an ed25519 curve point.

    A PDA must land off the curve. y is the little-endian value
    with the x sign bit masked off; x^2 = (y^2-1)/(d*y^2+1) has
    a solution iff that ratio is a quadratic residue (or zero).
    """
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


def seed_bytes(seed):
    """Seed as stored/derived: utf8 in a fixed 16-byte field."""
    raw = seed.encode()
    if len(raw) > 16:
        raise ValueError(f"metadata seed over 16 bytes: {seed!r}")
    return raw.ljust(16, b"\0")


def find_canonical_pda(program_id, seed):
    """Canonical metadata PDA for (program, seed) and its bump.

    Seeds are [program pubkey, 16-byte seed field] under the
    Program Metadata program; the bump walks 255 down to the
    first hash that lands off the ed25519 curve.
    """
    program_raw = chain.b58decode(program_id)
    if len(program_raw) != 32:
        raise ValueError(f"not a 32-byte program id: {program_id}")
    base = program_raw + seed_bytes(seed)
    program_meta_raw = chain.b58decode(METADATA_PROGRAM)
    for bump in range(255, -1, -1):
        digest = hashlib.sha256(
            base + bytes([bump]) + program_meta_raw
            + b"ProgramDerivedAddress").digest()
        if not _is_on_curve(digest):
            return chain.b58encode(digest), bump
    raise ValueError("no off-curve bump found")  # unreachable


def parse_metadata(data):
    """96-byte header plus stored data, per the account layout.

    discriminator u8, program 32, authority 32 (all zero means
    none), mutable u8, canonical u8, seed 16, encoding u8,
    compression u8, format u8, data_source u8, data_length u32
    little-endian, 5 padding bytes, then data_length bytes.
    """
    if len(data) < HEADER_LEN:
        return {"valid": False,
                "reason": f"account data {len(data)} bytes, "
                          f"header alone is {HEADER_LEN}"}
    authority_raw = data[33:65]
    data_length = struct.unpack_from("<I", data, 87)[0]
    stored = data[HEADER_LEN:HEADER_LEN + data_length]
    out = {
        "valid": data[0] == DISCRIMINATOR_METADATA
                 and len(stored) == data_length,
        "discriminator": data[0],
        "program": chain.b58encode(data[1:33]),
        "authority": (None if authority_raw == b"\0" * 32
                      else chain.b58encode(authority_raw)),
        "mutable": data[65] != 0,
        "canonical": data[66] != 0,
        "seed": data[67:83].rstrip(b"\0").decode(
            "utf8", "replace"),
        "encoding": ENCODINGS.get(data[83], f"unknown({data[83]})"),
        "compression": COMPRESSIONS.get(
            data[84], f"unknown({data[84]})"),
        "format": FORMATS.get(data[85], f"unknown({data[85]})"),
        "data_source": DATA_SOURCES.get(
            data[86], f"unknown({data[86]})"),
        "data_length": data_length,
        "data_sha256": hashlib.sha256(stored).hexdigest(),
        "account_data_len": len(data),
        "trailing_bytes": len(data) - HEADER_LEN - data_length,
    }
    if data[0] != DISCRIMINATOR_METADATA:
        out["reason"] = (f"discriminator {data[0]}, expected "
                         f"{DISCRIMINATOR_METADATA} (metadata)")
    elif len(stored) != data_length:
        out["reason"] = ("data_length runs past the account: "
                         f"{data_length} claimed, "
                         f"{len(stored)} present")
    return out


def pin_seed(program_id, seed, url=chain.RPC_DEFAULT,
             fetched=None):
    """Pin one canonical metadata account as read right now.

    fetched, when given, is a (account-or-None, slot) pair shaped
    like chain._account output, so tests need no network.
    """
    address, bump = find_canonical_pda(program_id, seed)
    acct, slot = fetched if fetched is not None else \
        chain._account(address, url)
    pin = {"seed": seed, "address": address, "bump": bump,
           "exists": acct is not None, "read_slot": slot}
    if acct is None:
        pin["note"] = ("no canonical metadata account at this "
                       "address; absence is pinned, so one "
                       "appearing later changes the receipt")
        return pin
    data = base64.b64decode(acct["data"][0])
    parsed = parse_metadata(data)
    pin.update(parsed)
    pin["owner"] = acct["owner"]
    pin["owner_is_metadata_program"] = \
        acct["owner"] == METADATA_PROGRAM
    pin["header_program_matches"] = \
        parsed.get("program") == program_id
    pin["header_seed_matches"] = parsed.get("seed") == seed
    pin["immutable"] = not parsed.get("mutable", True)
    if not (pin["owner_is_metadata_program"]
            and pin["header_program_matches"]
            and pin["header_seed_matches"]
            and parsed.get("canonical")):
        pin["valid"] = False
        pin.setdefault(
            "reason",
            "account at the canonical address does not check "
            "out as canonical metadata for this program and seed")
    return pin


# Fields that make a receipt stale when they move. read_slot and
# bump/address are derivation facts, checked separately.
PINNED_FIELDS = ("exists", "valid", "authority", "mutable",
                 "immutable", "canonical", "encoding",
                 "compression", "format", "data_source",
                 "data_length", "data_sha256", "owner")


def compare_pins(pinned, current):
    """Changed pinned fields between two reads of the same seed."""
    return [f for f in PINNED_FIELDS
            if pinned.get(f) != current.get(f)]


def metadata_leg(program_id, url=chain.RPC_DEFAULT,
                 seeds=SEEDS, upgrade_authority=None,
                 fetcher=None):
    """Pin every seed, then re-read and require the same pins.

    fetcher(seed) -> (account-or-None, slot) replaces the RPC
    read in tests. Divergence is named per seed: a metadata
    authority that is not the upgrade authority (including none
    while an upgrade authority exists, or one existing while the
    program is immutable) is the surface this leg exists for.
    """
    def read(seed):
        if fetcher is not None:
            return pin_seed(program_id, seed,
                            fetched=fetcher(seed))
        return pin_seed(program_id, seed, url)

    pins = [read(seed) for seed in seeds]
    second = [read(seed) for seed in seeds]
    changed = {p["seed"]: compare_pins(p, s)
               for p, s in zip(pins, second, strict=True)}
    changed = {k: v for k, v in changed.items() if v}
    for pin in pins:
        if pin["exists"]:
            pin["authority_matches_upgrade"] = \
                pin.get("authority") == upgrade_authority
    return {
        "program_id": program_id,
        "metadata_program": METADATA_PROGRAM,
        "canonical_only": True,
        "pins": pins,
        "second_read": {
            "verdict": "changed" if changed else "match",
            "changed_fields": changed,
        },
        "note": "canonical metadata only (seeds idl, security); "
                "stored data is hashed, not parsed, "
                "decompressed, or followed to a URL or external "
                "account; non-canonical third-party metadata "
                "is not read",
    }


def leg_changes(pinned_leg, current_leg):
    """Seed -> changed fields, for verify against a fresh leg."""
    current = {p["seed"]: p for p in current_leg["pins"]}
    out = {}
    for pin in pinned_leg["pins"]:
        now = current.get(pin["seed"])
        if now is None:
            out[pin["seed"]] = ["seed not re-read"]
            continue
        diff = compare_pins(pin, now)
        if diff:
            out[pin["seed"]] = diff
    return out
