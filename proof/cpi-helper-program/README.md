# Meridian CPI helper program

Native Solana program whose only job is forwarding one named
Token-2022 instruction as a cross-program invocation, so the
validator legs in `../test_validator.py`
(`token_2022_multisig_cpi_guard_helper`,
`token_2022_multisig_cpi_guard_ops`,
`token_2022_multisig_cpi_guard_revoke`,
`token_2022_multisig_cpi_guard_permanent_delegate`,
`token_2022_multisig_cpi_guard_scaled_ui_amount`, and
`token_2022_multisig_cpi_guard_transfer_fee`) can exercise outgoing
CpiGuard blocking in the pinned Token-2022 bytes. No pinned program
CPIs a token operation out of an arbitrary account — the Associated
Token program's RecoverNested source and destination are ATAs with
no room for a CpiGuard extension — which is why this caller exists.

Status: a test fixture. Compiled to sBPF, deployed by the legs to a
local validator under a throwaway key, and never deployed anywhere
else. It holds no funds and no authority of its own: signer and
writable flags are forwarded exactly as the calling transaction
granted them (the runtime refuses any escalation), the token program
account is checked against the canonical Token-2022 id, and the
token program still validates owner, delegate, close authority, and
multisig threshold exactly as for a direct instruction. The one
thing that changes is the call depth, which is what the guard
reads. There is no arbitrary-CPI path: each tag constructs exactly
one Token-2022 instruction, with the interface's discriminant and
account order, and unknown tags refuse.

Instructions (first byte is the tag):

- `0` = TransferChecked CPI, `1` = Transfer CPI,
  `2` = Approve CPI, `3` = ApproveChecked CPI,
  `4` = Burn CPI, `5` = BurnChecked CPI — each then a u64
  little-endian amount and a decimals byte (decimals carried for a
  uniform shape and ignored by the plain forms)
- `6` = CloseAccount CPI — tag alone
- `7` = SetAuthority CPI — then an authority-type byte (restricted
  to `2` account owner or `3` close account) and the new authority
  as a COption (a one-byte tag, `0` alone or `1` plus the 32-byte
  pubkey)
- `8` = Revoke CPI — tag alone
- `9` = TransferCheckedWithFee CPI — then a u64
  little-endian amount, a decimals byte, and a u64
  little-endian stated fee

Accounts: Token-2022 program first, then the forwarded
instruction's accounts in its own order (source, mint where the
instruction carries one, destination/delegate/rent destination
where it carries one, authority), then any multisig signer
accounts.

## Compiled artifact

`deploy/meridian_cpi_helper.so` is the checked-in build so the
validator legs run without a Solana toolchain:

- size: 26,016 bytes
- SHA-256:
  `ec599eb1ff22a665e97356d339e8643ed2a5c6c377c041f8f87b52288c9090be`
- built with cargo-build-sbf 4.5.0 (platform-tools v1.58),
  solana-program 2.3.0 per `Cargo.lock`; the legs re-assert the
  sha256 pin in `../test_validator.py` before deploying, so a
  swapped ELF fails instead of executing
- rebuild: install the Solana toolchain (or
  `cargo install cargo-build-sbf`), then run
  `cargo-build-sbf --tools-version v1.58` here and compare
  `sha256sum target/deploy/meridian_cpi_helper.so` against the pin
  above before trusting the checked-in copy; a different toolchain
  version may produce different bytes from the same source, in which
  case the pin in `../test_validator.py`, the leg gates, and this
  file move together. `cargo-build-sbf` also writes a program
  keypair JSON next to the `.so` — that file is a private key, is
  not checked in, and must not be committed.
