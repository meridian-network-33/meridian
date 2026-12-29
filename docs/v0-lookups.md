# v0 transaction account lookups (Address Lookup Tables)

This explainer is for contributors and readers who want to understand how
Solana versioned (`v0`) transactions resolve Address Lookup Tables (ALTs)
into a flat account list in Meridian, and how lookup failures interact with
Meridian's receipt and badge verdicts.

For a full glossary of receipt JSON fields see
[`docs/receipt-fields.md`](receipt-fields.md). For general verification errors
see [`docs/troubleshooting.md`](troubleshooting.md). For contribution rules
see [`CONTRIBUTING.md`](../CONTRIBUTING.md).

## Legacy vs. v0 transactions

At the level Meridian parses and exercises them (`proof/txwire.py` and
`proof/test_validator.py`), both legacy and `v0` transactions carry compact
signatures, a 3-byte message header (`num_required_signatures`,
`num_readonly_signed`, `num_readonly_unsigned`), a recent blockhash, and
compiled instructions that refer to accounts by 1-byte index. Both share the
1,232-byte transaction wire cap (`CAPS` in `proof/txwire.py`).

The difference is how the full account list is assembled:

- **Legacy transactions** put every 32-byte account public key inline in the
  message's static `addresses` list. There is no version prefix byte (the
  first byte of the message has its high bit `0x80` clear) and no lookup
  section.
- **v0 transactions** prefix the message with `0x80` (version `0` with the
  high bit set) and append an `address_lookups` section after the compiled
  instructions. Each lookup entry names a 32-byte on-chain lookup table
  account plus two lists of 1-byte table indexes: `writable` and `readonly`.
  Instructions can then reference both static keys and table-loaded accounts
  by index without paying 32 bytes per loaded key on the wire.

Note that `v1` (`0x81`) and `v2` (`0x82`) transactions in `proof/txwire.py`
return to inline addresses with a 4,096-byte cap and do not use lookup tables.

## Account ordering and sanitization rules

Before instructions execute (or before instruction account indexes are
interpreted), the static keys and all resolved lookup entries are combined
into one flat account list.

1. **Static keys come first**, ordered in standard Solana rank order
   (`build_v0_transaction` in `proof/test_validator.py`):
   1. Fee payer (always index `0`, signer and writable)
   2. Other writable signers
   3. Readonly signers
   4. Static writable non-signers
   5. Static readonly non-signers
2. **Loaded writable addresses come next**, concatenated in the order the
   lookup entries appear in `address_lookups` and in the order each entry
   lists its `writable` indexes.
3. **Loaded readonly addresses come last**, concatenated in lookup-entry order
   across each entry's `readonly` indexes.

In short:

```text
resolved_accounts = static_keys + all_loaded_writable + all_loaded_readonly
```

Two sanitization rules constrain what can live in a lookup table
(`build_v0_transaction` in `proof/test_validator.py`):

- **Signers, the fee payer, and program IDs must stay static keys.** A `v0`
  transaction cannot resolve a signer or a called program ID through an ALT;
  `build_v0_transaction` raises `ValueError` rather than emitting a
  transaction that validator sanitization would reject.
- **No duplicate loaded accounts across lookups.** Listing the same account
  more than once across lookup entries is rejected.

In `proof/txwire.py`, structural parsing verifies that every instruction's
`program_index` and `account_indexes` fall within:

```text
len(static_keys) + sum(len(entry["writable"]) + len(entry["readonly"]) for entry in address_lookups)
```

Because `proof/txwire.py` is a structural wire parser only, it checks index
bounds against the *declared* lookup counts without fetching any on-chain
table bytes.

## Worked example

Consider a `v0` transaction modeled on `_v0_lookup_leg` in
`proof/test_validator.py` (all addresses below are fictional placeholders):

### On-chain lookup table `TableAddr111...`

| Table index | Stored account address |
| --- | --- |
| `0` | `SrcTokenAcct111...` |
| `1` | `DstTokenAcct222...` |
| `2` | `MintAccount333...` |

### Transaction message inputs

- **Static keys** (3 keys — fee payer/signer and both program IDs must be
  static):
  - `0`: `PayerKey000...` (signer, writable)
  - `1`: `TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA` (readonly program ID)
  - `2`: `MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr` (readonly program ID)
- **Address lookup entry** (`address_lookups[0]`):
  - `table`: `TableAddr111...`
  - `writable`: `[0, 1]` -> resolves to `SrcTokenAcct111...`, `DstTokenAcct222...`
  - `readonly`: `[2]` -> resolves to `MintAccount333...`

### Resolved flat account list

| Flat index | Address | Source | Permissions |
| --- | --- | --- | --- |
| `0` | `PayerKey000...` | Static key `0` | Signer, writable |
| `1` | `TokenkegQfeZ...` | Static key `1` | Readonly (program) |
| `2` | `MemoSq4gqABA...` | Static key `2` | Readonly (program) |
| `3` | `SrcTokenAcct111...` | `TableAddr111...[0]` | Writable (loaded) |
| `4` | `DstTokenAcct222...` | `TableAddr111...[1]` | Writable (loaded) |
| `5` | `MintAccount333...` | `TableAddr111...[2]` | Readonly (loaded) |

A `TransferChecked` instruction targeting SPL Token then encodes
`program_index = 1` and `account_indexes = [3, 5, 4, 0]` (`src`, `mint`,
`dst`, `payer`), followed by a Memo instruction with `program_index = 2` and
`account_indexes = [0]`. Notice that even though the instruction lists `mint`
between `src` and `dst`, the flat account list still places all loaded
writable accounts (`3`, `4`) before all loaded readonly accounts (`5`).

## Failure modes and verdict impact

| Failure mode | What happens at lookup / execution | Effect on receipt or badge verdict |
| --- | --- | --- |
| **Missing, closed, or post-cooldown deactivated table** | The validator refuses the `v0` transaction at send time (no fee charged, account state unchanged). Note that a deactivated table still resolves while its deactivation slot remains in the 512-entry `SlotHashes` sysvar; refusal starts once the cooldown expires and continues after close (`_v0_lookup_deactivate_close_leg` in `proof/test_validator.py`). | Not a program change. A transaction failing to resolve its ALT does **not** make a program receipt stale. |
| **Out-of-range table index** (or newly extended entry not yet active) | `proof/txwire.py` only checks instruction indexes against declared lookup counts, and `build_v0_transaction` intentionally allows encoding an out-of-range table index so the validator's refusal can be tested. The validator rejects the transaction before landing with state unchanged. Addresses appended via `ExtendLookupTable` become usable starting in the slot *after* `last_extended_slot`. | Not a program change; does **not** mark a receipt stale. |
| **Table or account cannot be fetched (RPC error / timeout)** | Chain read raises a transport or RPC error before evidence can be compared. | `proof/badge.py` maps any verification or fetch error to grey **`unknown`**, never red **`stale`**. `proof/receipt.py` only reports `stale` when a live read succeeds and disagrees with the pinned ELF hash, upgrade authority, or metadata/authority leg, and `inconsistent` when `audit_receipt` finds the receipt file itself fails self-consistency. |

Keeping **`unknown`** distinct from **`stale`** is intentional: an
unresolvable lookup or transient RPC failure means Meridian lacks evidence,
not that the deployed program changed.

## Where this lives in the repository

- `proof/txwire.py` — structural wire parser for legacy, `v0`, `v1`, and `v2`
  transactions (`_parse_legacy_v0`, `_check_indices`, `parse_transaction`).
- `proof/test_validator.py` — `build_v0_transaction`, ALT encoding/decoding
  helpers, `_v0_lookup_leg`, and `_v0_lookup_deactivate_close_leg`.
- `proof/receipts/address-lookup-table-2026-12-26.json` — checked-in Meridian
  receipt pinning the Address Lookup Table program
  (`AddressLookupTab1e1111111111111111111111111`).
- `proof/receipt.py` and `proof/badge.py` — receipt verification verdicts
  (`fresh`, `stale`, `inconsistent`) and badge fallback to `unknown` on fetch
  or verification errors.
- `tests/test_proof_test_validator.py` and `tests/test_proof_badge.py` — unit
  tests covering `v0` transaction construction, sanitization refusals, and
  badge `unknown` handling.
