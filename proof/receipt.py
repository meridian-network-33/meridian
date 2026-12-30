"""Real-program receipt: run the pipeline on one deployed program.

Original to this repo. A receipt is the report card for a program
that is actually on chain, assembled from the existing checks and
nothing else:

  tie         chain.tie pins the deployed ELF hash, then a second
              live read must match it
  inventory   chain.quantum_inventory lists who can still change
              the program; qday.readiness grades that inventory
  attestation attestation.issue_receipt binds program id, ELF
              hash, upgrade authority and statement hash;
              check_staleness against the second read must say
              fresh at issue time
  elf         sbpf.parse_elf section list, a static opcode census
              of .text, and one bounded interpreter run on zeroed
              input (cubench.measure_text, labels kept)
  metadata    canonical Program Metadata accounts (seeds "idl"
              and "security") pinned by hash with their metadata
              authority and mutable flag; that authority can
              diverge from the upgrade authority, so an IDL
              change stales the receipt even when the ELF and
              upgrade authority do not move. Absence is pinned.
              Stored data is hashed, not parsed or followed.
  authority   upgrade-authority classification (on-curve
              keypair vs off-curve PDA) plus the authority's
              on-chain verified-build record pinned by hash,
              with its recorded deploy slot compared against
              the live deployment (proof/authority.py). No
              rebuild is run; source correspondence stays
              unchecked.
  native      a native/builtin program (NativeLoader owner)
              has no on-chain ELF: its account data is a
              nameplate, pinned by hash and labelled exactly
              as such. The hash does not pin the validator
              implementation; validator version and
              feature-gate state are unchecked, and behavior
              can change without the account moving.
  behavior    optional (--behavior): where a model exists for the
              program (proof/behavior.py), the pinned ELF is run
              in LiteSVM through a fixed sequence of real
              instructions, each step checked against the model's
              predicted account bytes and success/failure. The
              behavior dict is embedded only when its ELF hash
              equals the pinned hash.

What a receipt is not: it takes in no source and no IDL, so layout
intake (layout.py), fund-moving key inventory (keys.py), CPI reach
(cpireach.py) and IDL intake (idl.py) do not run and are listed
under not_run with the reason. layout_hash is therefore null.
Nothing here says the deployed bytes match any source or that the
program is safe. Without the behavior leg nothing says how it
behaves either; with it, behavior is checked on the listed cases
only, in LiteSVM, which is not a validator. The interpreter run
covers the zeroed-input path only. This is not an audit.

Read-only JSON-RPC. The behavior leg signs only with throwaway
keys inside the local LiteSVM instance; nothing is sent to a
cluster. The
receipt itself is unsigned: checker names the local tool, and any
reader can re-run verify against the chain instead of trusting it.
"""
import argparse
import base64
import hashlib
import json
import struct
import sys
from datetime import UTC, datetime
from pathlib import Path

import attestation
import authority as authority_mod
import chain
import cubench
import metadata as metadata_mod
import qday
import sbpf

SCHEMA = "meridian-receipt/1"
CHECKER = "meridian proof/receipt.py (local, unsigned)"
MAX_STEPS = 20000

NOT_RUN = [
    {"check": "layout intake (proof/layout.py)",
     "reason": "no source taken in; layout_hash is null, so this "
               "receipt binds bytes and authority only"},
    {"check": "fund-moving key inventory (proof/keys.py)",
     "reason": "needs an IDL or source account layout; neither "
               "was taken in"},
    {"check": "CPI authority reach (proof/cpireach.py)",
     "reason": "lexical source scan; no source taken in"},
    {"check": "IDL intake (proof/idl.py)",
     "reason": "no IDL taken in; no invariants were drafted, "
               "approved or modeled for this program"},
    {"check": "validator execution",
     "reason": "not run for this receipt; the local validator "
               "leg (proof/test_validator.py) deploys and "
               "executes the settlement program locally, it "
               "does not execute this mainnet program"},
]


def _not_run(behavior, metadata=None, native=False):
    entries = [dict(entry) for entry in NOT_RUN]
    if native:
        for entry in entries:
            if entry["check"].startswith("layout intake"):
                entry["reason"] = (
                    "no source taken in; layout_hash is "
                    "null, so this receipt binds the "
                    "nameplate, metadata and authority "
                    "pins only, not the native "
                    "implementation")
        entries.insert(0, {
            "check": "ELF census and interpreter run",
            "reason": "native/builtin program with no "
                      "on-chain ELF; the account data is a "
                      "nameplate, not bytecode, so there is "
                      "no .text to census or execute"})
    if metadata:
        for entry in entries:
            if entry["check"].startswith("IDL intake"):
                entry["reason"] = (
                    "canonical IDL metadata account is pinned "
                    "by hash (see metadata); its contents are "
                    "not parsed and no invariants were drafted, "
                    "approved or modeled for this program")
    if behavior:
        for entry in entries:
            if entry["check"] == "validator execution":
                entry["reason"] = (
                    "LiteSVM ran the pinned ELF locally (see "
                    "behavior); no validator consensus, block "
                    "production or mainnet state was involved")
    return entries


def census_text(text):
    """Static opcode census of .text by linear sweep.

    lddw (0x18) occupies two instruction slots; the second slot is
    immediate data and is skipped, not counted as an instruction.
    A linear sweep counts unreachable bytes too and follows no
    control flow, so this is a byte census, not a reachability or
    behavior claim. Call immediates are listed raw; naming which
    syscall or function each one is would need a symbol table this
    receipt does not take in.
    """
    mix, opcodes, calls = {}, set(), []
    pc, slots = 0, len(text) // 8
    counted = 0
    while pc < slots:
        op = text[pc * 8]
        imm = struct.unpack_from("<i", text, pc * 8 + 4)[0]
        kind = cubench.classify(op)
        mix[kind] = mix.get(kind, 0) + 1
        opcodes.add(op)
        counted += 1
        if op == 0x85:  # call imm
            calls.append(imm)
        pc += 2 if op == 0x18 else 1  # lddw is two slots wide
    return {
        "method": "linear sweep of .text, lddw second slot "
                  "skipped; unreachable bytes counted, control "
                  "flow not followed",
        "instruction_slots": slots,
        "instructions_counted": counted,
        "op_mix": dict(sorted(mix.items())),
        "distinct_opcodes": len(opcodes),
        "call_immediates": sorted(set(calls)),
        "call_sites": len(calls),
    }


def fetch_elf(program_id, url=chain.RPC_DEFAULT, commitment=None):
    """Deployed ELF bytes, following the loader account layout."""
    acct, _slot = chain._account(program_id, url, commitment)
    if acct is None:
        raise ValueError(f"no account at {program_id}")
    data = base64.b64decode(acct["data"][0])
    parsed = chain.parse_program_account(acct["owner"], data)
    if parsed["loader"] == "upgradeable" and parsed.get("programdata"):
        pd_acct, _ = chain._account(
            parsed["programdata"], url, commitment)
        return chain.parse_programdata(
            base64.b64decode(pd_acct["data"][0]))["elf"]
    return data


def _metadata_claim(metadata, native=False):
    if not metadata:
        return ""
    parts = []
    for pin in metadata["pins"]:
        if pin["exists"]:
            parts.append(
                f"canonical {pin['seed']} metadata at "
                f"{pin['address']} pinned at data sha256 "
                f"{pin.get('data_sha256')} under metadata "
                f"authority {pin.get('authority') or 'none'}, "
                f"{'immutable' if pin.get('immutable') else 'mutable'}")
        else:
            parts.append(
                f"no canonical {pin['seed']} metadata account "
                f"at {pin['address']}")
    return (" Metadata pin: " + "; ".join(parts)
            + ". A metadata change stales this receipt even "
              "if the "
            + ("nameplate" if native else "ELF")
            + " does not move.")


def _authority_claim(authority):
    if not authority:
        return ""
    cls = authority["classification"]
    vb = authority["verified_build"]
    parts = [f"authority classification {cls['classification']}"]
    if vb["status"] == "present":
        rec = vb["record"]
        parts.append(
            f"verified-build record at {vb['address']} pinned "
            f"at data sha256 {vb['data_sha256']}, recorded "
            f"deploy slot {rec['recorded_deploy_slot']} vs "
            f"deployed slot {vb['deployed_slot']} "
            f"({vb['deploy_slot_relation']})")
    elif vb["status"] == "absent":
        parts.append(
            f"no verified-build record under the current "
            f"upgrade authority at {vb['address']}")
    else:
        parts.append(f"verified-build leg {vb['status']}")
    return (" Authority leg: " + "; ".join(parts)
            + ". A classification or verified-build change "
              "stales this receipt.")


def statement_for(info, behavior=None, metadata=None,
                  authority=None):
    authority_name = info.get("upgrade_authority") or "none"
    if info.get("loader") == "native":
        return (
            f"Program {info['program_id']} is a native/"
            f"builtin program under loader native (owner "
            f"{info.get('owner')}) with no on-chain ELF and "
            f"no upgrade authority. Its account data "
            f"({info['bytecode_len']} bytes, sha256 "
            f"{info['bytecode_sha256']}) is a nameplate only "
            f"and does not pin the validator implementation, "
            f"as read at slot {info['slot']}. Nothing about "
            f"program behavior is claimed."
            f"{_metadata_claim(metadata, native=True)}"
            f"{_authority_claim(authority)} "
            f"A validator software or feature-gate change "
            f"can change behavior without changing this "
            f"account, so fresh means only that the account, "
            f"metadata and authority pins still match. "
            f"Nothing about source correspondence or safety "
            f"is claimed.")
    if behavior and behavior.get("level") == "litesvm":
        behavior_claim = (
            f"Behavior was checked on "
            f"{behavior['cases_total']} modeled instruction cases "
            f"in LiteSVM ({behavior['cases_matched']} matched); "
            f"no behavior beyond those cases is claimed.")
    else:
        behavior_claim = "Nothing about program behavior is claimed."
    return (
        f"Program {info['program_id']} deployed bytes "
        f"({info['bytecode_len']} bytes, sha256 "
        f"{info['bytecode_sha256']}) under loader "
        f"{info['loader']} with upgrade authority {authority_name}, "
        f"as read at slot {info['slot']}. {behavior_claim}"
        f"{_metadata_claim(metadata)}"
        f"{_authority_claim(authority)} "
        f"Nothing about source correspondence or safety is "
        f"claimed.")


def assemble_receipt(info, elf, second_info, issued_at,
                     rpc_url=chain.RPC_DEFAULT, label=None,
                     behavior=None, metadata=None,
                     authority_leg=None):
    """Pure assembly from two live reads and the ELF bytes.

    info / second_info are chain.program_bytes-shaped dicts. The
    ELF hash is cross-checked against info: bytes that do not hash
    to the pinned value stop assembly instead of being receipted.
    """
    if not info.get("found"):
        raise ValueError(f"program not found: {info.get('program_id')}")
    elf_sha = hashlib.sha256(elf).hexdigest()
    if metadata is not None and \
            metadata.get("program_id") != info["program_id"]:
        raise ValueError(
            "metadata leg names a different program than the "
            "pinned ELF; refusing to attach it to this receipt")
    if authority_leg is not None and \
            authority_leg.get("program_id") != info["program_id"]:
        raise ValueError(
            "authority leg names a different program than the "
            "pinned ELF; refusing to attach it to this receipt")
    if behavior is not None and \
            behavior.get("elf_sha256") not in (None, elf_sha):
        raise ValueError(
            "behavior leg ran on different bytes than the "
            "pinned ELF; refusing to attach it to this receipt")
    if elf_sha != info["bytecode_sha256"]:
        raise ValueError(
            "fetched ELF does not hash to the pinned bytecode "
            f"hash ({elf_sha} != {info['bytecode_sha256']}); "
            "the program may have changed mid-read — re-run")
    pid = info["program_id"]
    pinned = chain.tie(pid, fetched=info)
    inventory = chain.quantum_inventory(pid, fetched=info)
    readiness = qday.readiness(inventory)
    native = info.get("loader") == "native"
    if native:
        if behavior is not None:
            raise ValueError(
                "behavior leg needs an on-chain ELF; a "
                "native/builtin program has none")
        parsed = census = run = None
    else:
        parsed = sbpf.parse_elf(elf)
        census = census_text(parsed["text"])
        run = cubench.measure_text(parsed["text"],
                                   max_steps=MAX_STEPS)
        run["input"] = ("zeroed flat memory, r1=0; the "
                        "empty-input path only, not a real "
                        "instruction")
    att = attestation.issue_receipt(
        pid, info["bytecode_sha256"], info.get("upgrade_authority"),
        statement_for(info, behavior, metadata, authority_leg), slot=info["slot"],
        checker=CHECKER,
        layout_hash=None)
    second_tie = chain.tie(pid, info["bytecode_sha256"],
                           fetched=second_info)
    staleness = attestation.check_staleness(att, {
        "program_id": pid,
        "elf_sha256": second_info.get("bytecode_sha256"),
        "upgrade_authority": second_info.get("upgrade_authority"),
        "layout_hash": None})
    authority = info.get("upgrade_authority")
    if native:
        exercised = [
            "native/builtin program: account owner is the "
            "NativeLoader and the account data is a "
            "nameplate, not bytecode; there is no on-chain "
            "ELF to pin",
            "account-data tie: nameplate hash pinned on "
            "first read, matched on second read; this pins "
            "the nameplate only, not the validator "
            "implementation"
            if second_tie["verdict"] == "match" else
            "account-data tie: second read did not match "
            "the pinned nameplate hash — see "
            "tie.second_read",
            "upgrade-authority inventory: no upgrade "
            "authority on chain for this native program",
            "attestation issued and checked fresh against "
            "the second read" if staleness["status"] ==
            "fresh" else
            "attestation issued; staleness check against "
            "the second read did not say fresh — see "
            "staleness_at_issue",
        ]
    else:
        exercised = [
            "bytecode tie: deployed ELF hash pinned on first read, "
            "matched on second read"
            if second_tie["verdict"] == "match" else
            "bytecode tie: second read did not match the pinned "
            "hash — see tie.second_read",
            "upgrade-authority inventory read from the loader "
            "account" if authority else
            "upgrade-authority inventory: no upgrade authority "
            "on chain for this program",
            "attestation issued and checked fresh against the "
            "second read" if staleness["status"] == "fresh" else
            "attestation issued; staleness check against the "
            "second read did not say fresh — see "
            "staleness_at_issue",
            "ELF sections parsed; .text opcode census by linear "
            "sweep",
            "one bounded interpreter run on zeroed input "
            f"({run['measured_steps']} steps, halt "
            f"{run['halt']}); empty-input path only",
        ]
    unchecked = [
        "whether deployed bytes correspond to any source",
        "fund-moving authority keys inside program state",
        "account layouts (no source or IDL taken in)",
        "CPI targets and authority reach",
        "validator execution and runtime CU",
        "whether any authority key is a multisig or "
        "hardware-held",
    ]
    if native:
        unchecked = [
            item for item in unchecked
            if "multisig or" not in item
            and "deployed bytes correspond" not in item]
        unchecked += [
            "the native implementation itself: no ELF is "
            "on chain, so the nameplate hash does not pin "
            "validator code",
            "validator software version and feature-gate "
            "state selecting the native implementation; "
            "behavior can change without this account "
            "moving",
        ]
    if authority_leg:
        unchecked = [
            item for item in unchecked
            if "multisig or" not in item]
        cls = authority_leg["classification"]
        vb = authority_leg["verified_build"]
        exercised.append(
            f"upgrade authority classified "
            f"{cls['classification']}: {cls['note']}")
        if vb["status"] == "present":
            rec = vb["record"]
            exercised.append(
                f"verified-build record pinned: data sha256 "
                f"{vb['data_sha256']}, repo {rec['git_url']} "
                f"commit {rec['commit']}, recorded deploy "
                f"slot {rec['recorded_deploy_slot']} vs "
                f"deployed slot {vb['deployed_slot']} "
                f"({vb['deploy_slot_relation']}); {vb['note']}")
        elif vb["status"] == "absent":
            exercised.append(
                f"verified-build record: none under the "
                f"current upgrade authority at "
                f"{vb['address']}; absence pinned")
        else:
            exercised.append(
                f"verified-build leg {vb['status']}: "
                f"{vb.get('reason') or vb.get('note')}")
        unchecked += authority_leg["unchecked"]
    if metadata:
        for pin in metadata["pins"]:
            if pin["exists"]:
                exercised.append(
                    f"canonical {pin['seed']} metadata pinned: "
                    f"data sha256 {pin.get('data_sha256')}, "
                    f"metadata authority "
                    f"{pin.get('authority') or 'none'}"
                    + ("" if pin.get(
                        "authority_matches_upgrade", True)
                       else " (differs from upgrade authority)")
                    + f", {'immutable' if pin.get('immutable') else 'mutable'}; "
                    "contents hashed, not parsed")
            else:
                exercised.append(
                    f"canonical {pin['seed']} metadata: no "
                    "account at the derived address; absence "
                    "pinned")
        if metadata["second_read"]["verdict"] != "match":
            exercised.append(
                "metadata second read changed at issue: "
                f"{metadata['second_read']['changed_fields']}")
        unchecked.append(
            "canonical metadata contents (hashed, not parsed, "
            "decompressed, or followed to a URL/external "
            "account) and non-canonical third-party metadata")
    if behavior and behavior.get("level") == "litesvm":
        exercised.append(
            "behavior: pinned ELF run in LiteSVM through "
            f"{behavior['cases_total']} modeled instruction "
            f"cases, {behavior['cases_matched']} matched the "
            "model byte for byte (see behavior.cases)")
        # The leg covers modeled layouts and LiteSVM CU; the
        # generic lines would overstate what is unchecked.
        unchecked = behavior.get("unchecked", []) + [
            item for item in unchecked
            if "correspond to any source" not in item
            and not item.startswith("account layouts")
            and not item.startswith("validator execution")]
    elif behavior:
        exercised.append(
            "behavior leg did not run: "
            f"{behavior.get('reason')}")
        unchecked.insert(
            0, "program behavior on any real instruction")
    else:
        unchecked.insert(
            0, "program behavior on any real instruction")
    return {
        "schema": SCHEMA,
        "label": label,
        "program_id": pid,
        "issued_at": issued_at,
        "rpc_url": rpc_url,
        "read_slot": info["slot"],
        "second_read_slot": second_info.get("slot"),
        "program": {
            "owner": info.get("owner"),
            "executable": info.get("executable"),
            "loader": info.get("loader"),
            "programdata": info.get("programdata"),
            "deployed_slot": info.get("deployed_slot"),
            "upgrade_authority": authority,
            "bytecode_len": info["bytecode_len"],
            "bytecode_sha256": info["bytecode_sha256"],
            "is_elf": info.get("is_elf"),
            **({"native_nameplate": elf.decode(
                    "utf-8", "replace")}
               if native else {}),
        },
        "tie": {"pinned": pinned, "second_read": second_tie},
        "inventory": inventory,
        "readiness": readiness,
        "elf": (None if native else
                {"sections": parsed["sections"],
                 "text_len": parsed["text_len"],
                 "census": census,
                 "zeroed_input_run": run}),
        "attestation": att,
        "staleness_at_issue": staleness,
        "layout_hash": None,
        "metadata": metadata,
        "authority": authority_leg,
        "behavior": behavior,
        "proved": [],
        "exercised": exercised,
        "unchecked": unchecked,
        "not_run": _not_run(behavior, metadata,
                            native=native),
        "not_an_audit": True,
    }


def build_receipt(program_id, url=chain.RPC_DEFAULT, label=None,
                  with_behavior=False, commitment=None):
    """Live: two reads plus the ELF, assembled into a receipt.

    with_behavior runs the modeled behavior leg (proof/
    behavior.py) on the fetched ELF between the two reads, so
    the second read still has to match the bytes that ran.
    Asking for it on a program with no model is an error, not
    a silent skip."""
    info = chain.program_bytes(program_id, url, commitment)
    elf = fetch_elf(program_id, url, commitment)
    behavior = None
    if with_behavior:
        import behavior as behavior_mod
        dependency_elf = None
        if program_id == behavior_mod.ATA_PROGRAM_ID:
            # The ATA leg CPIs into SPL Token; fetch those
            # bytes read-only too. The leg itself refuses
            # dependency bytes that do not hash to the
            # checked-in SPL Token receipt pin.
            dependency_elf = fetch_elf(
                behavior_mod.TOKEN_PROGRAM_ID, url, commitment)
        behavior = behavior_mod.run_behavior(
            program_id, elf, dependency_elf=dependency_elf)
        if behavior is None:
            raise ValueError(
                f"no behavior model for {program_id}; modeled: "
                + ", ".join(behavior_mod.modeled_programs()))
    metadata = metadata_mod.metadata_leg(
        program_id, url,
        upgrade_authority=info.get("upgrade_authority"),
        commitment=commitment)
    authority = authority_mod.authority_leg(
        program_id, info.get("upgrade_authority"),
        info.get("deployed_slot"), url, commitment=commitment,
        loader=info.get("loader"))
    second_info = chain.program_bytes(program_id, url, commitment)
    issued_at = datetime.now(UTC).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    return assemble_receipt(info, elf, second_info, issued_at,
                            rpc_url=url, label=label,
                            behavior=behavior,
                            metadata=metadata,
                            authority_leg=authority)


def audit_receipt(receipt):
    """Internal consistency of a receipt file, no chain read.

    A receipt is unsigned, so --verify must not take its fields on
    faith: an edited statement, a behavior leg pasted from other
    bytes, or census numbers that do not add up should fail even
    when the chain still matches the pinned hash. This recomputes
    the statement hash and attestation receipt_id, cross-checks
    every place program id / ELF hash / authority is repeated,
    and re-adds the census and behavior case counts. It proves
    the file is self-consistent, not that its contents are true;
    only the live re-read ties it to the chain.
    """
    problems = []

    def check(name, ok, problem):
        if not ok:
            problems.append(f"{name}: {problem}")

    prog = receipt.get("program") or {}
    att = receipt.get("attestation") or {}
    pid = receipt.get("program_id")
    elf_sha = prog.get("bytecode_sha256")
    check("schema", receipt.get("schema") == SCHEMA,
          f"expected {SCHEMA}, got {receipt.get('schema')!r}")
    check("not_an_audit", receipt.get("not_an_audit") is True,
          "missing or false")
    check("program_id", bool(pid), "missing")
    check("attestation.program_id", att.get("program_id") == pid,
          "differs from receipt program_id")
    check("attestation.elf_sha256", att.get("elf_sha256") == elf_sha,
          "differs from program.bytecode_sha256")
    check("attestation.upgrade_authority",
          att.get("upgrade_authority") == prog.get("upgrade_authority"),
          "differs from program.upgrade_authority")
    check("layout_hash",
          att.get("layout_hash") == receipt.get("layout_hash"),
          "attestation and receipt disagree")
    statement = att.get("statement") or ""
    check("statement_hash",
          att.get("statement_hash") ==
          attestation.statement_hash(statement),
          "does not hash the statement in the file")
    if pid and elf_sha and pid in statement and elf_sha in statement:
        pass
    else:
        problems.append("statement: does not name this program id "
                        "and ELF hash")
    body = {k: v for k, v in att.items() if k != "receipt_id"}
    check("receipt_id",
          att.get("receipt_id") == hashlib.sha256(
              json.dumps(body, sort_keys=True).encode()).hexdigest(),
          "does not recompute from the attestation body")
    tie = receipt.get("tie") or {}
    for leg in ("pinned", "second_read"):
        entry = tie.get(leg) or {}
        check(f"tie.{leg}.program_id",
              entry.get("program_id") == pid, "differs")
        check(f"tie.{leg}.bytecode_sha256",
              entry.get("bytecode_sha256") == elf_sha, "differs")
    check("tie.second_read.verdict",
          (tie.get("second_read") or {}).get("verdict") == "match",
          "second read at issue did not match")
    inv = receipt.get("inventory") or {}
    check("inventory.program_id", inv.get("program_id") == pid,
          "differs")
    census = (receipt.get("elf") or {}).get("census") or {}
    if census:
        check("census.op_mix",
              sum((census.get("op_mix") or {}).values()) ==
              census.get("instructions_counted"),
              "op mix does not add up to instructions_counted")
        check("census.call_sites",
              census.get("call_sites", 0) >=
              len(census.get("call_immediates") or []),
              "fewer call sites than distinct immediates")
    behavior = receipt.get("behavior")
    if behavior:
        check("behavior.program_id",
              behavior.get("program_id") in (None, pid), "differs")
        check("behavior.elf_sha256",
              behavior.get("elf_sha256") == elf_sha,
              "behavior leg ran on other bytes")
        cases = behavior.get("cases") or []
        if cases:
            check("behavior.cases_total",
                  behavior.get("cases_total") == len(cases),
                  "does not equal the number of cases in the file")
            check("behavior.cases_matched",
                  behavior.get("cases_matched") ==
                  sum(1 for c in cases if c.get("match")),
                  "does not equal matched cases in the file")
            if "all_match" in behavior:
                check("behavior.all_match",
                      behavior.get("all_match") ==
                      all(c.get("match") for c in cases),
                      "disagrees with the cases in the file")
        # A behavior leg that CPIs into another program is a
        # claim about that program's bytes too; its pin must
        # be present, well-formed, and not this program.
        for dep in behavior.get("dependencies") or []:
            digest = dep.get("elf_sha256") or ""
            check("behavior.dependencies.elf_sha256",
                  len(digest) == 64 and all(
                      c in "0123456789abcdef" for c in digest),
                  "not a sha256 hex digest")
            check("behavior.dependencies.program_id",
                  bool(dep.get("program_id"))
                  and dep.get("program_id") != pid,
                  "missing or names this program")
            check("behavior.dependencies.role",
                  bool(dep.get("role")), "missing")
    metadata = receipt.get("metadata")
    if metadata:
        check("metadata.program_id",
              metadata.get("program_id") == pid, "differs")
        check("metadata.metadata_program",
              metadata.get("metadata_program") ==
              metadata_mod.METADATA_PROGRAM, "differs")
        for pin in metadata.get("pins") or []:
            seed = pin.get("seed")
            try:
                address, bump = \
                    metadata_mod.find_canonical_pda(pid, seed)
            except (ValueError, TypeError):
                address, bump = None, None
            check(f"metadata.{seed}.address",
                  pin.get("address") == address,
                  "does not re-derive from program id and seed")
            check(f"metadata.{seed}.bump",
                  pin.get("bump") == bump, "differs")
            if pin.get("exists"):
                check(f"metadata.{seed}.immutable",
                      pin.get("immutable") ==
                      (not pin.get("mutable")),
                      "disagrees with mutable flag")
                check(f"metadata.{seed}.authority_matches_upgrade",
                      pin.get("authority_matches_upgrade") ==
                      (pin.get("authority") ==
                       prog.get("upgrade_authority")),
                      "disagrees with the authorities in file")
                digest = pin.get("data_sha256") or ""
                check(f"metadata.{seed}.data_sha256",
                      len(digest) == 64 and all(
                          c in "0123456789abcdef"
                          for c in digest),
                      "not a sha256 hex digest")
    authority = receipt.get("authority")
    if authority:
        check("authority.program_id",
              authority.get("program_id") == pid, "differs")
        cls = authority.get("classification") or {}
        check("authority.classification.authority",
              cls.get("authority") ==
              prog.get("upgrade_authority"), "differs")
        if cls.get("authority"):
            check("authority.classification.on_curve",
                  cls.get("on_curve") == chain.is_on_curve(
                      chain.b58decode(cls["authority"])),
                  "disagrees with curve check")
        expected_label = (
            "none" if not cls.get("authority") else
            "on-curve keypair" if cls.get("on_curve") else
            "off-curve PDA")
        check("authority.classification.classification",
              cls.get("classification") == expected_label,
              "label disagrees with authority/on_curve in file")
        vb = authority.get("verified_build") or {}
        if vb.get("status") in ("present", "absent",
                                "unparseable"):
            try:
                address, bump = chain.find_program_address(
                    [authority_mod.VERIFY_SEED,
                     chain.b58decode(
                         prog.get("upgrade_authority")),
                     chain.b58decode(pid)],
                    authority_mod.VERIFY_PROGRAM)
            except (ValueError, TypeError):
                address, bump = None, None
            check("authority.verified_build.address",
                  vb.get("address") == address,
                  "does not re-derive from authority and "
                  "program id")
            check("authority.verified_build.bump",
                  vb.get("bump") == bump, "differs")
        if vb.get("status") in ("present", "absent",
                                "unparseable"):
            check("authority.verified_build.deployed_slot",
                  vb.get("deployed_slot") ==
                  prog.get("deployed_slot"),
                  "differs from program.deployed_slot")
        if vb.get("status") == "present":
            rec = vb.get("record") or {}
            check("authority.verified_build.record.address",
                  rec.get("address") == pid, "differs")
            check("authority.verified_build.record.signer",
                  rec.get("signer") ==
                  prog.get("upgrade_authority"), "differs")
            # The relation is the claim a reader acts on
            # (equal vs predating the deployment), so it is
            # recomputed from the slots in the file rather
            # than trusted as written.
            check("authority.verified_build"
                  ".deploy_slot_relation",
                  vb.get("deploy_slot_relation") ==
                  authority_mod.deploy_slot_relation(
                      rec.get("recorded_deploy_slot"),
                      vb.get("deployed_slot")),
                  "disagrees with the slots in file")
            check("authority.verified_build"
                  ".address_matches_program",
                  vb.get("address_matches_program") ==
                  (rec.get("address") == pid),
                  "disagrees with record address in file")
            check("authority.verified_build"
                  ".signer_matches_authority",
                  vb.get("signer_matches_authority") ==
                  (rec.get("signer") ==
                   prog.get("upgrade_authority")),
                  "disagrees with record signer in file")
            check("authority.verified_build.record.bump",
                  rec.get("bump") == vb.get("bump"),
                  "differs from derived bump")
            check("authority.verified_build"
                  ".owner_is_verify_program",
                  vb.get("owner_is_verify_program") ==
                  (vb.get("owner") ==
                   authority_mod.VERIFY_PROGRAM),
                  "disagrees with owner in file")
            digest = vb.get("data_sha256") or ""
            check("authority.verified_build.data_sha256",
                  len(digest) == 64 and all(
                      c in "0123456789abcdef" for c in digest),
                  "not a sha256 hex digest")
    if prog.get("loader") == "native":
        check("program.native_owner",
              prog.get("owner") == chain.NATIVE_LOADER,
              "native loader without NativeLoader owner")
        check("program.native_is_elf",
              prog.get("is_elf") is False,
              "native program account data is a nameplate, "
              "not an ELF")
        check("program.native_upgrade_authority",
              prog.get("upgrade_authority") is None,
              "native program with an upgrade authority")
        check("elf.native",
              receipt.get("elf") is None,
              "native program receipt carries an ELF leg")
        nameplate = prog.get("native_nameplate")
        check("program.native_nameplate",
              isinstance(nameplate, str)
              and len(nameplate.encode()) ==
              prog.get("bytecode_len")
              and hashlib.sha256(
                  nameplate.encode()).hexdigest() == elf_sha,
              "nameplate does not hash to the pinned "
              "account-data hash")
    slots = [receipt.get("read_slot"),
             receipt.get("second_read_slot")]
    check("slots", all(isinstance(x, int) for x in slots)
          and slots[1] >= slots[0],
          "second read slot missing or before first read")
    return {"status": "inconsistent" if problems else "consistent",
            "problems": problems,
            "note": "self-consistency only; the live re-read is "
                    "what ties the receipt to the chain"}



def verify_against(receipt, current_info, current_metadata=None,
                   current_authority=None):
    """Receipt vs a fresh chain read: tie verdict + staleness.

    A receipt with a metadata leg also goes stale when a
    canonical metadata pin moves, even if ELF and upgrade
    authority still match. Receipts issued before the leg
    existed verify on bytes and authority only, and say so.
    """
    pid = receipt["program_id"]
    expected = receipt["program"]["bytecode_sha256"]
    internal = audit_receipt(receipt)
    tie = chain.tie(pid, expected, fetched=current_info)
    staleness = attestation.check_staleness(
        receipt["attestation"], {
            "program_id": pid,
            "elf_sha256": current_info.get("bytecode_sha256"),
            "upgrade_authority":
                current_info.get("upgrade_authority"),
            "layout_hash": receipt.get("layout_hash")})
    metadata_changes = None
    if receipt.get("metadata") and current_metadata is not None:
        metadata_changes = metadata_mod.leg_changes(
            receipt["metadata"], current_metadata)
    authority_changes = None
    if receipt.get("authority") and current_authority is not None:
        authority_changes = authority_mod.leg_changes(
            receipt["authority"], current_authority)
    if internal["status"] != "consistent":
        verdict = "inconsistent"
    elif tie["verdict"] == "match" and \
            staleness["status"] == "fresh" and \
            not metadata_changes and not authority_changes:
        verdict = "fresh"
    else:
        verdict = "stale"
    return {
        "verdict": verdict,
        "internal": internal,
        "program_id": pid,
        "tie": tie,
        "staleness": staleness,
        "metadata_changes": metadata_changes,
        "authority_changes": authority_changes,
        "read_slot": current_info.get("slot"),
        "note": "fresh/match means the bytes and authority are "
                "still the ones this receipt names; verify "
                "re-checks bytes, authority"
                + (" and canonical metadata pins"
                   if receipt.get("metadata") else
                   " only (this receipt predates the metadata "
                   "leg)")
                + (" and authority classification / "
                   "verified-build pin"
                   if receipt.get("authority") else
                   " (this receipt predates the authority leg)")
                + ("; the behavior cases in this receipt ran "
                   "at issue on these bytes — reproduce with "
                   "--behavior" if receipt.get("behavior")
                   else "; it says nothing about behavior")
                + ", and nothing about safety",
    }


def verify_receipt(receipt, url=chain.RPC_DEFAULT,
                   commitment=None):
    current_metadata = None
    if receipt.get("metadata"):
        current_metadata = metadata_mod.metadata_leg(
            receipt["program_id"], url,
            upgrade_authority=receipt["program"].get(
                "upgrade_authority"), commitment=commitment)
    current_info = chain.program_bytes(
        receipt["program_id"], url, commitment)
    current_authority = None
    if receipt.get("authority"):
        current_authority = authority_mod.authority_leg(
            receipt["program_id"],
            current_info.get("upgrade_authority"),
            current_info.get("deployed_slot"), url,
            commitment=commitment,
            loader=current_info.get("loader"))
    return verify_against(
        receipt, current_info,
        current_metadata=current_metadata,
        current_authority=current_authority)


def render_summary(receipt):
    """Markdown summary generated from the receipt dict, so the
    numbers in the doc are the numbers in the JSON."""
    p, elf = receipt["program"], receipt.get("elf")
    native = p.get("loader") == "native"
    census = elf["census"] if elf else None
    run = elf["zeroed_input_run"] if elf else None
    title = receipt.get("label") or receipt["program_id"]
    lines = [
        f"# Receipt — {title}",
        "",
        f"Program `{receipt['program_id']}`, read live over "
        f"JSON-RPC (`{receipt['rpc_url']}`) at slot "
        f"{receipt['read_slot']}, second read at slot "
        f"{receipt['second_read_slot']}. Issued "
        f"{receipt['issued_at']}. Schema `{receipt['schema']}`. "
        "Unsigned; re-verify against the chain instead of "
        "trusting this file:",
        "",
        "```bash",
        "python3 proof/receipt.py --verify "
        "<this-receipt.json>",
        "```",
        "",
        "## What was checked",
        "",
        f"- Loader: `{p['loader']}` (owner `{p['owner']}`), "
        f"executable: {p['executable']}"
        + ("; native/builtin program with no on-chain ELF "
           "and no upgrade authority — the implementation "
           "is selected by validator software and feature "
           "gates, which this receipt does not pin."
           if native else
           "; upgrade authority is none, so the loader cannot "
           "replace these bytes." if not p["upgrade_authority"]
           else "."),
        (f"- Account data (nameplate only, not bytecode): "
         f"`{p.get('native_nameplate')}`, "
         f"{p['bytecode_len']} bytes, ELF: {p['is_elf']}, "
         f"sha256 `{p['bytecode_sha256']}`. The hash pins "
         f"the nameplate, not the validator implementation."
         if native else
         f"- Deployed bytes: {p['bytecode_len']} bytes, ELF: "
         f"{p['is_elf']}, sha256 `{p['bytecode_sha256']}`."),
        f"- Tie: pinned on first read, second read verdict "
        f"`{receipt['tie']['second_read']['verdict']}`.",
        f"- Upgrade authority: "
        f"`{p['upgrade_authority'] or 'none'}`. Inventory keys: "
        f"{len(receipt['inventory']['keys'])}. Readiness grade: "
        f"`{receipt['readiness']['grade']}` (grade is about "
        "authority-key migration exposure, not safety).",
        f"- Attestation `{receipt['attestation']['receipt_id']}` "
        + ("binds program id, nameplate hash, upgrade "
           "authority and statement hash; " if native else
           "binds program id, ELF hash, upgrade authority "
           "and statement hash; ")
        + f"staleness at issue: "
        f"`{receipt['staleness_at_issue']['status']}`. "
        "layout_hash is null — no source or IDL was taken in.",
    ]
    if native:
        lines += [
            "- ELF: none on chain. No ELF sections, opcode "
            "census or interpreter run exist for this "
            "receipt; behavior is unchecked and a validator "
            "or feature-gate change can change it without "
            "this account moving.",
            "",
            "## Exercised",
            "",
        ]
    else:
        lines += [
            f"- ELF sections: "
            f"{', '.join(s for s in elf['sections'] if s)}. "
            f".text is {elf['text_len']} bytes.",
            f"- Opcode census (linear sweep, unreachable "
            f"bytes counted): "
            f"{census['instructions_counted']} instructions "
            f"in {census['instruction_slots']} slots, "
            f"{census['distinct_opcodes']} distinct opcodes, "
            f"mix {census['op_mix']}, "
            f"{census['call_sites']} call sites to "
            f"{len(census['call_immediates'])} distinct "
            "immediates (listed raw in the JSON; not named).",
            f"- Interpreter run on zeroed input: "
            f"{run['measured_steps']} steps, halt "
            f"`{run['halt']}`, r0={run['r0']}, modeled CU "
            f"{run['modeled_cu']} ({run['unpriced_calls']} "
            "unpriced calls). Empty-input path only; not a "
            "validator run, not a real instruction.",
            "",
            "## Exercised",
            "",
        ]
    metadata = receipt.get("metadata")
    if metadata:
        meta_lines = ["## Canonical metadata pin", ""]
        for pin in metadata["pins"]:
            if pin["exists"]:
                meta_lines.append(
                    f"- {pin['seed']}: `{pin['address']}` "
                    f"data sha256 `{pin.get('data_sha256')}` "
                    f"({pin.get('data_length')} bytes, "
                    f"{pin.get('encoding')}/"
                    f"{pin.get('compression')}/"
                    f"{pin.get('format')}, "
                    f"{pin.get('data_source')}), metadata "
                    f"authority `{pin.get('authority') or 'none'}`"
                    + ("" if pin.get(
                        "authority_matches_upgrade", True)
                       else " — differs from the upgrade "
                            "authority")
                    + f", {'immutable' if pin.get('immutable') else 'mutable'}. "
                    "Contents hashed, not parsed.")
            else:
                meta_lines.append(
                    f"- {pin['seed']}: no canonical account at "
                    f"`{pin['address']}`; absence pinned, so "
                    "one appearing stales this receipt.")
        meta_lines.append(
            "- A metadata authority, mutable flag, or data "
            "hash change stales this receipt even when the "
            + ("nameplate" if native else "ELF")
            + " and upgrade authority do not move. "
            "Non-canonical third-party metadata is not read.")
        meta_lines.append("")
        at = lines.index("## Exercised")
        lines[at:at] = meta_lines
    authority = receipt.get("authority")
    if authority:
        cls = authority["classification"]
        vb = authority["verified_build"]
        auth_lines = ["## Authority leg", "",
                      f"- Classification: "
                      f"`{cls['classification']}`. "
                      f"{cls['note']}."]
        if vb["status"] == "present":
            rec = vb["record"]
            auth_lines.append(
                f"- Verified-build record `{vb['address']}` "
                f"data sha256 `{vb['data_sha256']}`: repo "
                f"`{rec['git_url']}`, commit "
                f"`{rec['commit']}`, args `{rec['args']}`, "
                f"recorded deploy slot "
                f"{rec['recorded_deploy_slot']} vs deployed "
                f"slot {vb['deployed_slot']} "
                f"(`{vb['deploy_slot_relation']}`). "
                f"{vb['note']}.")
        elif vb["status"] == "absent":
            auth_lines.append(
                f"- No verified-build record under the "
                f"current upgrade authority at "
                f"`{vb['address']}`; absence pinned.")
        else:
            auth_lines.append(
                f"- Verified-build leg `{vb['status']}`: "
                f"{vb.get('reason') or vb.get('note')}.")
        auth_lines.append(
            "- Strings above are read from chain and pinned; "
            "they are not fetched or run, and no rebuild "
            "checks them against the deployed bytes.")
        auth_lines.append("")
        at = lines.index("## Exercised")
        lines[at:at] = auth_lines
    behavior = receipt.get("behavior")
    if behavior and behavior.get("level") == "litesvm":
        lines[lines.index("## Exercised"):lines.index("## Exercised")] = \
            _behavior_lines(behavior)
    lines += [f"- {item}" for item in receipt["exercised"]]
    lines += ["", "## Unchecked", ""]
    lines += [f"- {item}" for item in receipt["unchecked"]]
    lines += ["", "## Not run", ""]
    lines += [f"- {n['check']}: {n['reason']}."
              for n in receipt["not_run"]]
    if behavior and behavior.get("level") == "litesvm":
        lines += [
            "",
            "Proved: nothing in the proof sense. No invariants "
            "were drafted or modeled for this program; the "
            "behavior cases above are executed examples checked "
            "against a model, not a proof over all inputs, and "
            "the hash identifies bytes without connecting them "
            "to any source. This is not an audit.",
            "",
        ]
    else:
        lines += [
            "",
            "Proved: nothing. No invariants were drafted or "
            "modeled for this program, and the hash identifies "
            "bytes without connecting them to any source or "
            "model. This is not an audit.",
            "",
        ]
    return "\n".join(lines)


def _behavior_lines(behavior):
    lines = [
        "## Behavior (LiteSVM, model-checked)",
        "",
        f"Method: {behavior['method']}. ELF sha256 "
        f"`{behavior['elf_sha256']}` — the pinned bytes. "
        f"{behavior['cases_matched']}/{behavior['cases_total']} "
        "cases matched the model (outcome plus exact modeled "
        "account bytes after each step; a closed or absent "
        "account is checked absent-or-zero-lamports). Keys are "
        "deterministic "
        "throwaways funded only inside LiteSVM. `--verify` "
        "re-checks bytes and authority only; reproduce behavior "
        "by re-issuing with `--behavior`.",
        "",
    ]
    for dep in behavior.get("dependencies") or []:
        lines.append(
            f"Dependency: {dep['role']} — program "
            f"`{dep['program_id']}`, ELF sha256 "
            f"`{dep['elf_sha256']}` ({dep.get('pin_source')}).")
    if behavior.get("dependencies"):
        lines.append("")
    for case in behavior["cases"]:
        verdict = "match" if case["match"] else "MISMATCH"
        outcome = "ok" if case["observed_ok"] else "failed"
        reason = (f" ({case['expect_reason']})"
                  if case["expect_reason"] else "")
        lines.append(
            f"- `{case['name']}` ({case['instruction']}): "
            f"{outcome}{reason}, {case['compute_units']} CU, "
            f"{verdict}.")
    lines += [f"- Note: {note}" for note in behavior.get("notes", [])]
    lines.append("")
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Issue or verify a real-program receipt.")
    ap.add_argument("program_id", nargs="?")
    ap.add_argument("--label", default=None)
    ap.add_argument("--rpc", default=chain.RPC_DEFAULT)
    ap.add_argument("--out", default=None,
                    help="write receipt JSON here (default stdout)")
    ap.add_argument("--summary", default=None,
                    help="also write the Markdown summary here")
    ap.add_argument("--behavior", action="store_true",
                    help="also run the modeled behavior leg "
                         "(proof/behavior.py) on the pinned ELF")
    ap.add_argument("--verify", default=None, metavar="FILE",
                    help="verify an existing receipt JSON live")
    args = ap.parse_args(argv)
    if args.verify:
        receipt = json.loads(Path(args.verify).read_text())
        result = verify_receipt(receipt, args.rpc)
        print(json.dumps(result, indent=2))
        return 0 if result["verdict"] == "fresh" else 1
    if not args.program_id:
        ap.error("program_id required unless --verify is given")
    receipt = build_receipt(args.program_id, url=args.rpc,
                            label=args.label,
                            with_behavior=args.behavior)
    text = json.dumps(receipt, indent=2) + "\n"
    if args.out:
        Path(args.out).write_text(text)
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        print(text, end="")
    if args.summary:
        Path(args.summary).write_text(render_summary(receipt))
        print(f"wrote {args.summary}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
