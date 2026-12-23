"""Native/Pinocchio account-layout intake.

Anchor IDL describes layouts; native programs often do not.
This parses repr(C) structs from Rust source, computes field
offsets with C alignment, names padding gaps, and hashes the
canonical layout so an attestation receipt can bind to it: if
the layout changes, receipts issued against the old layout are
stale even when the ELF hash check is skipped.

Lexical and type-table based. Unknown types are reported, not
guessed; generic/heap types make the layout unhashable here.
"""
import hashlib
import json
import re

TYPES = {  # name: (size, align)
    "u8": (1, 1), "i8": (1, 1), "bool": (1, 1),
    "u16": (2, 2), "i16": (2, 2),
    "u32": (4, 4), "i32": (4, 4), "f32": (4, 4),
    "u64": (8, 8), "i64": (8, 8), "f64": (8, 8),
    "u128": (16, 16), "i128": (16, 16),
    "Pubkey": (32, 1), "Address": (32, 1),
}
STRUCT_RE = re.compile(
    r"#\[repr\(C(?:\s*,\s*packed)?\)\][^{]*?"
    r"(?:pub\s+)?struct\s+(\w+)\s*\{(.*?)\}", re.S)
FIELD_RE = re.compile(
    r"(?:pub\s+)?(\w+)\s*:\s*(\[[\w\s;]+\]|[\w:<>]+)\s*(?:,|$)")


def _type_size(ty):
    ty = ty.strip()
    m = re.fullmatch(r"\[\s*(\w+)\s*;\s*(\d+)\s*\]", ty)
    if m and m.group(1) in TYPES:
        size, align = TYPES[m.group(1)]
        return size * int(m.group(2)), align
    base = ty.split("::")[-1]
    return TYPES.get(base)


def parse_layouts(source):
    layouts = []
    for m in STRUCT_RE.finditer(source):
        packed = "packed" in m.group(0).split("struct")[0]
        fields, offset, max_align, unknown = [], 0, 1, []
        for name, ty in FIELD_RE.findall(m.group(2)):
            sized = _type_size(ty)
            if sized is None:
                unknown.append(f"{name}: {ty}")
                continue
            size, align = sized
            if packed:
                align = 1
            max_align = max(max_align, align)
            pad = (-offset) % align
            if pad:
                fields.append({"name": "<padding>", "offset": offset,
                               "size": pad})
                offset += pad
            fields.append({"name": name, "type": ty.strip(),
                           "offset": offset, "size": size})
            offset += size
        total = offset + ((-offset) % max_align)
        layout = {"struct": m.group(1), "packed": packed,
                  "fields": fields, "size": total,
                  "align": max_align, "unknown_types": unknown,
                  "pod": bool(re.search(
                      r"derive\([^)]*(Pod|Zeroable)", source))}
        layout["layout_hash"] = (None if unknown else
                                 layout_hash(layout))
        layouts.append(layout)
    return {"layouts": layouts,
            "note": "offsets computed from the type table; "
                    "unknown types are named, never sized by "
                    "guesswork"}


def layout_hash(layout):
    canonical = {"struct": layout["struct"],
                 "packed": layout["packed"],
                 "size": layout["size"],
                 "fields": [(f["name"], f.get("type"),
                             f["offset"], f["size"])
                            for f in layout["fields"]]}
    return hashlib.sha256(json.dumps(
        canonical, sort_keys=True).encode()).hexdigest()
