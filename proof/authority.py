"""Upgrade-authority classification and verified-build pin.

A receipt that names an upgrade authority says who can replace
the bytes, but not what kind of key that is. Two facts are
readable from chain state alone:

  classification  an on-curve authority is a keypair a private
                  key can sign for directly; an off-curve
                  authority is a program-derived address, so no
                  private key signs for it and only a CPI from
                  the deriving program can. That is the shape a
                  multisig vault has, but this leg does not
                  identify the deriving program, its threshold,
                  or its members, and never labels it a multisig.
  verified build  the verification record the authority itself
                  published on chain (repo, commit, build args,
                  and the deploy slot it recorded), pinned by
                  hash. Meridian does not rebuild, so source
                  correspondence stays unchecked; what is checked
                  is that the record exists under the current
                  authority, names this program and signer, and
                  whether its recorded deploy slot covers the
                  deployment that is live now. A record that
                  predates the current deployment does not, as
                  recorded, cover these bytes.

Read-only JSON-RPC. Strings read from chain are untrusted:
they are pinned and rendered escaped, never fetched or run.
"""
import base64
import hashlib
import struct

import chain

VERIFY_PROGRAM = "verifycLy8mB96wd9wqq3WDXQwM4oU6r42Th37Db9fC"
VERIFY_SEED = b"otter_verify"
MAX_STRING = 512
MAX_ARGS = 32

# Fields that stale a receipt when they move. Lamports are
# recorded for information and are never a stale condition:
# balances move without the authority changing.
PINNED_FIELDS = ("classification", "on_curve", "account_owner",
                 "account_space")


def classify_authority(authority, url=chain.RPC_DEFAULT,
                       commitment=None, fetched=None,
                       loader=None):
    """What kind of key the upgrade authority is, from chain state.

    fetched, when given, is an (account-or-None, slot) pair
    shaped like chain._account output, so tests need no network.
    """
    if not authority:
        note = ("no upgrade authority; this is a native/"
                "builtin program, so the implementation is "
                "selected by validator software and feature "
                "gates rather than by an on-chain ELF or an "
                "authority key"
                if loader == "native" else
                "no upgrade authority; the loader cannot "
                "replace these bytes")
        return {"authority": None, "classification": "none",
                "on_curve": None, "note": note}
    raw = chain.b58decode(authority)
    on_curve = chain.is_on_curve(raw)
    acct, slot = fetched if fetched is not None else \
        chain._account(authority, url, commitment)
    return {
        "authority": authority,
        "classification": ("on-curve keypair" if on_curve
                           else "off-curve PDA"),
        "on_curve": on_curve,
        "account_exists": acct is not None,
        "account_owner": acct.get("owner") if acct else None,
        "account_space": acct.get("space") if acct else None,
        "account_lamports": acct.get("lamports") if acct else None,
        "read_slot": slot,
        "note": ("a private key can sign for this authority "
                 "directly; hardware custody and key sharing "
                 "are not readable from chain state"
                 if on_curve else
                 "no private key can sign for this authority; "
                 "only a CPI from the deriving program can. "
                 "Which program derives it, and any threshold, "
                 "members or timelock behind it, are not read "
                 "by this leg"),
    }


def _read_string(data, off):
    if off + 4 > len(data):
        raise ValueError("truncated string length")
    length, = struct.unpack_from("<I", data, off)
    off += 4
    if length > MAX_STRING:
        raise ValueError(f"string length {length} over cap")
    if off + length > len(data):
        raise ValueError("truncated string body")
    return data[off:off + length].decode("utf-8", "replace"), \
        off + length


def deploy_slot_relation(recorded_slot, deployed_slot):
    """Recorded deploy slot vs the live deployment slot.

    Equal is the only relation under which the record, as
    recorded, names the deployment that is live now; one slot
    either side already does not. Equal still does not check
    the bytes against the recorded repo: no rebuild is run.
    """
    if deployed_slot is None or recorded_slot is None:
        return "unknown-deployed-slot"
    if recorded_slot == deployed_slot:
        return "equal"
    if recorded_slot < deployed_slot:
        return "recorded-before-deployment"
    return "recorded-after-deployment"


def parse_build_params(data):
    """Verification record account bytes -> fields, bounds-checked.

    Layout: 8-byte discriminator, program address, signer,
    version/git_url/commit strings (u32 length prefixed), args
    vec of strings, deploy_slot u64, bump u8. Parse failure is
    a named outcome, never a crash; the caller still pins the
    data hash.
    """
    if len(data) < 8 + 64:
        return {"valid": False,
                "reason": f"account data {len(data)} bytes, "
                          "header alone is 72"}
    out = {"discriminator": data[:8].hex(),
           "address": chain.b58encode(data[8:40]),
           "signer": chain.b58encode(data[40:72])}
    off = 72
    try:
        for name in ("version", "git_url", "commit"):
            out[name], off = _read_string(data, off)
        if off + 4 > len(data):
            raise ValueError("truncated args length")
        count, = struct.unpack_from("<I", data, off)
        off += 4
        if count > MAX_ARGS:
            raise ValueError(f"args count {count} over cap")
        args = []
        for _ in range(count):
            arg, off = _read_string(data, off)
            args.append(arg)
        out["args"] = args
        if off + 9 > len(data):
            raise ValueError("truncated deploy_slot/bump")
        out["recorded_deploy_slot"], = struct.unpack_from(
            "<Q", data, off)
        off += 8
        out["bump"] = data[off]
        off += 1
    except ValueError as e:
        out["valid"] = False
        out["reason"] = str(e)
        return out
    out["trailing_bytes"] = len(data) - off
    out["valid"] = True
    return out


def verified_build_leg(program_id, authority, deployed_slot,
                       url=chain.RPC_DEFAULT, commitment=None,
                       fetched=None, loader=None):
    """Pin the authority's on-chain verification record, if any.

    Without an upgrade authority there is no signer to derive
    the record address from; a whitelisted signer may exist and
    is not read, so absence is not claimed in that case.
    """
    if not authority:
        reason = ("native/builtin program: no on-chain ELF "
                  "and no upgrade authority, so no "
                  "verified-build record is derivable; the "
                  "validator implementation and its source "
                  "correspondence are not checked by this "
                  "leg and absence of a record is not "
                  "claimed"
                  if loader == "native" else
                  "no upgrade authority to derive the "
                  "verification record address from; a "
                  "whitelisted signer may exist and is "
                  "not read, so absence is not claimed")
        return {"status": "not-derivable", "reason": reason}
    address, bump = chain.find_program_address(
        [VERIFY_SEED, chain.b58decode(authority),
         chain.b58decode(program_id)], VERIFY_PROGRAM)
    acct, slot = fetched if fetched is not None else \
        chain._account(address, url, commitment)
    leg = {"status": "absent", "address": address, "bump": bump,
           "verify_program": VERIFY_PROGRAM, "read_slot": slot,
           "deployed_slot": deployed_slot}
    if acct is None:
        leg["note"] = ("no verification record under the "
                       "current upgrade authority; absence is "
                       "pinned, so one appearing later changes "
                       "the receipt. A record under a different "
                       "signer is not read")
        return leg
    data = base64.b64decode(acct["data"][0])
    leg.update({
        "status": "present",
        "owner": acct.get("owner"),
        "owner_is_verify_program":
            acct.get("owner") == VERIFY_PROGRAM,
        "data_len": len(data),
        "data_sha256": hashlib.sha256(data).hexdigest(),
    })
    parsed = parse_build_params(data)
    leg["record"] = parsed
    if not parsed.get("valid"):
        leg["status"] = "unparseable"
        leg["note"] = ("record account present but does not "
                       "parse as a verification record; its "
                       "bytes are pinned by hash")
        return leg
    leg["address_matches_program"] = \
        parsed["address"] == program_id
    leg["signer_matches_authority"] = \
        parsed["signer"] == authority
    relation = deploy_slot_relation(
        parsed["recorded_deploy_slot"], deployed_slot)
    leg["deploy_slot_relation"] = relation
    leg["note"] = {
        "equal": "the record's deploy slot is the live "
                 "deployment slot; the claim at least names "
                 "this deployment. Meridian does not rebuild, "
                 "so source correspondence is still unchecked",
        "recorded-before-deployment":
            "the verification record predates the current "
            "deployment; as recorded it does not cover these "
            "bytes",
        "recorded-after-deployment":
            "the verification record names a deploy slot after "
            "the live deployment; as recorded it does not "
            "describe these bytes",
        "unknown-deployed-slot":
            "deployed slot unknown, so the record cannot be "
            "tied to this deployment by slot",
    }[relation]
    return leg


def authority_leg(program_id, authority, deployed_slot,
                  url=chain.RPC_DEFAULT, commitment=None,
                  loader=None):
    """Classification plus verified-build pin, one receipt leg."""
    return {
        "program_id": program_id,
        "classification": classify_authority(
            authority, url, commitment=commitment,
            loader=loader),
        "verified_build": verified_build_leg(
            program_id, authority, deployed_slot, url,
            commitment=commitment, loader=loader),
        "unchecked": ([
            "validator software version and feature-gate "
            "state selecting the native implementation",
            "whether the validator implementation "
            "corresponds to any recorded repo and commit "
            "(no rebuild is run and no ELF is on chain)",
            "verification records under any signer (none "
            "is derivable without an upgrade authority)",
        ] if loader == "native" else [
            "which program derives an off-curve authority, and "
            "any threshold, members or timelock behind it",
            "hardware custody or key sharing for an on-curve "
            "authority",
            "whether deployed bytes correspond to the recorded "
            "repo and commit (no rebuild is run)",
            "verification records under signers other than the "
            "current upgrade authority",
        ]),
    }


def leg_changes(pinned, current):
    """Named stale reasons between two authority legs."""
    reasons = []
    old_c = (pinned or {}).get("classification") or {}
    new_c = (current or {}).get("classification") or {}
    for field in PINNED_FIELDS:
        if old_c.get(field) != new_c.get(field):
            kind = ("authority-classification-changed"
                    if field in ("classification", "on_curve")
                    else "authority-account-changed")
            reasons.append(f"{kind}:{field}")
    old_v = (pinned or {}).get("verified_build") or {}
    new_v = (current or {}).get("verified_build") or {}
    if old_v.get("status") != new_v.get("status") or \
            old_v.get("data_sha256") != new_v.get("data_sha256"):
        reasons.append("verified-build-changed")
    old_slot = (old_v.get("record") or {}).get(
        "recorded_deploy_slot")
    new_slot = (new_v.get("record") or {}).get(
        "recorded_deploy_slot")
    if old_slot != new_slot:
        reasons.append("verified-build-deploy-slot-moved")
    # A redeploy under the same authority with the same record
    # (even of identical bytes) moves the deployment the
    # receipt names: an equal relation can become
    # recorded-before-deployment without the record changing.
    if old_v.get("deployed_slot") != new_v.get("deployed_slot"):
        reasons.append("deployment-slot-moved")
    if old_v.get("deploy_slot_relation") != \
            new_v.get("deploy_slot_relation"):
        reasons.append("verified-build-relation-changed")
    return reasons
