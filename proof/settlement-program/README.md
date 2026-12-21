# Meridian settlement program

Native Solana program source honouring `../Settlement.lean`:
open_channel (deposit cap), settle (cumulative total, replay
nonce, never over cap, closed refused), close_channel (refund
remainder). Amounts are USDC base units = micro-USD.

Status: not deployed, holds no funds, not yet compiled with the
Solana toolchain in this repo, escrow token transfer not wired.
The executable mirror the tests exercise is `../settlement.py`.
Deploy only on the owner's explicit word.
