# Meridian settlement program

Native Solana program source honouring `../Settlement.lean`:
open_channel (deposit cap), settle (cumulative total, replay
nonce, never over cap, closed refused), close_channel (refund
remainder). Amounts are USDC base units = micro-USD.

Status: compiled to sBPF and executed in LiteSVM; not deployed,
holds no funds, escrow token transfer not wired. The executable
mirror is `../settlement.py`. Deploy only on the owner's
explicit word.

## Compiled artifact

`deploy/meridian_settlement.so` is the checked-in build so the
LiteSVM tests run without a Solana toolchain:

- size: 21,000 bytes
- SHA-256:
  `6472bfd3604e4aef2ab166d4a757962663c790f1e1fb3651b868a68f56eff39d`
- built with cargo-build-sbf 4.6.0 (platform-tools v1.58,
  Rust 1.95.0), solana-program 2.3.0 per `Cargo.lock`
- rebuild: install the Solana toolchain (or
  `cargo install cargo-build-sbf`), then run `cargo-build-sbf`
  here, or `python3 ../compiled_program.py --build` with
  `MERIDIAN_SOLANA_BIN` pointing at the toolchain bin directory.
  Compare `sha256sum target/deploy/meridian_settlement.so`
  against the pin above before trusting the checked-in copy;
  the pin was verified stable across a rebuild in the same
  tree, and a different toolchain version may produce different
  bytes from the same source. `cargo-build-sbf` also writes a
  program keypair JSON next to the `.so` — that file is a
  private key, is not checked in, and must not be committed.

## Execution check

`../compiled_program.py` runs the ELF in LiteSVM against real
account state: system-program createAccount, open_channel,
settle, an over-cap settle (refused), a replayed settle (no-op),
close_channel, a settle after close (refused), and an
open_channel without the payer signature (refused). Run it with
`python3 proof/proofseat.py validator compiled` from the repo
root (needs `npm install` in `proof/` for LiteSVM).

LiteSVM is the Solana runtime in-process, not a validator: no
consensus, networking, block production, or mainnet state, and
solana-test-validator was not run for this leg. The program
records spent against the cap; it moves no lamports and no
tokens, so this proves the accounting checks execute, not that
anyone got paid.
