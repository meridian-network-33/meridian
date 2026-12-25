# Proof seat

The Coding Team's seventh chair. It reads a Solana program the way
the rest of Meridian reads a model: prove it before you trust it.

What it does, in order:

1. **Intake** — paste program source; the seat drafts candidate
   invariants (conservation, authority, account derivation, CPI
   targets). Drafts only. A human approves which ones matter.
2. **Model** — the approved invariants become a small Lean model of
   the program's accounting, with statements proved sorry-free.
3. **Second reading** — the model is run against an independent
   implementation on generated inputs. If they disagree, the
   disagreement is shrunk to the smallest failing sequence and
   reported. A proof about a model that drifts from the program
   proves nothing, so the drift check is not optional.
4. **Report card** — three columns, always: proved, exercised,
   unchecked. The unchecked column is the point. This is not an
   audit and never claims to be one.

Worked example: `Vault.lean` + `proofseat.py report`. `proofseat.py bench` runs paired inputs — the same generated sequences through model and ledger — and reports timing plus account-change counts. It measures this model, not on-chain compute units, and labels itself that way.

Pricing: one check is one metered job on the voucher rail, test
price $0.25 in USDC or SOL equivalent (`proofseat.py price`).
Settlement is not live yet, so nobody can pay it today — the price
exists so the unit is defined before the rail is.

Also shipped Dec 21 (Day 21): `harness.py` runs the vault rules
in a local account harness with attack cases (a harness, not a
validator — no BPF execution); `chain.py` ties a report card to
deployed bytecode by program id (hash in, match/MISMATCH out)
and inventories upgrade authority for quantum readiness;
`settlement.py` + `settlement-program/` are the voucher
settlement mirror and program source honouring `Settlement.lean`
(compiled to sBPF, executed in LiteSVM via
`compiled_program.py`; not deployed, escrow transfer not wired); `quorum.py` tallies signed checker
receipts by distinct keys with dissent printed; `bounty.py`
releases a tab-funded bounty only on an accepted quorum bundle.
CLI: `proofseat.py harness|settlement|tie <id>|inventory <id>`.

Honest limits, current: the model covers accounting, not account
ownership inside a real program's state; the harness does not
execute bytecode; settlement holds no funds and moves none;
distinct checker keys are not distinct operators; the kernel
check runs only where a Lean toolchain is installed
(`proofseat.py audit` says which).

## Solana use cases the seat is built for

- **Vaults** — conservation, refusal over shares, other owners
  untouched (the worked example).
- **AMMs** — pool invariant never decreases across a swap after
  fees; LP shares mint/burn proportionally.
- **Perps/margin** — liquidation only below maintenance margin;
  funding cannot create money from nothing.
- **Authority surface** — who can move funds, who can upgrade,
  which PDA seeds pin which account, which CPI targets are fixed.
- **Quantum readiness** — Solana signs with Ed25519 today, which a
  large quantum computer could break; native post-quantum
  signatures (starting ML-DSA-44) are targeted for February 2027,
  not live at protocol level yet, with opt-in hash-based vaults
  available now. The seat's job in that migration is inventory and
  proof, not promises: list every classical key that can move
  funds or upgrade a program, check whether a post-quantum backup
  is registered, and prove the small statements around key
  rotation (one-time keys never reused, no classical fallback
  path). Lean is already used to prove post-quantum
  implementations match their standards; the seat applies the
  same report-card honesty to a program's migration. Speculation
  labelled as such: timelines are targets, and no proof here says
  a scheme is safe — only that code matches a stated model.

Also here: `Settlement.lean` (voucher channel invariants) and
`checker.py` (a shrine-side checker returning a re-runnable
receipt — model only, no money moves).

Quantum-migration readiness (`qday.py`, `Qday.lean`
kernel-checked): transaction fit when signers move to
post-quantum keys, with every size cap labelled live
(1,232 bytes), target (8,192, Jan 2027) or draft (12,288);
convex witness pricing where a repeated key counts once;
a two-epoch finality bar a missing epoch breaks; and a
per-program readiness grade naming exposed authorities and
missing recovery commitments. CLI: `proofseat.py txsize`,
`proofseat.py readiness <program-id>`. Native post-quantum
signing is a Feb 2027 target, not live — the tools label it
that way everywhere.

Measured compute (`cubench.py`): the sBPF interpreter meters its
own trace. Steps and op-class mix are measured from executed
bytes; CU is modeled at 1 per plain instruction; syscalls are
counted and left unpriced, so a total containing them is a floor.
`budget.cu_estimate` stays a static estimate, and `compare()`
prints both with labels instead of blending them. Benchmark
programs (sum/mem/mix loops) report measured steps per iteration
as a slope over input sizes; `regression()` flags step growth
past a tolerance. CLI: `proofseat.py cubench [file.elf]`.
Validator CU remains unchecked — no validator ran anything.

LiteSVM differential (`litesvm_bridge.py`): the bytecode bridge
run inside the runtime instead of the interpreter. Each generated
input is one transaction in a fresh LiteSVM instance (input to
instruction data, the data account, or both; accounts [data,
payer] plus fixed extras); the model returns an expected exit
code or a dict of named observables (ok, return data, account
post-state, lamports, logs, CU cap) and only named observables
are compared. Agree/diverge/inconclusive/model-error per input,
first divergence shrunk with the same error kind, coverage split
into runtime-observed (outcomes, exit codes, CU, log signatures)
and an interpreter proxy for instruction/path coverage (LiteSVM
exposes no PC trace here; the proxy stubs syscalls, so it is
labelled, not blended). Deployed bytes load at their real
program id with the chain pin; other deployed programs/accounts
are not fetched, and the receipt says so. CLI:
`proofseat.py bridge --elf prog.so --model-file m.py:expected
--runtime litesvm`. Differential testing, not a proof; proved
stays empty for the generic bridge. Memo bridge
(`Memo.lean` + `memo_bridge.py`): the first bridge receipt with
a non-empty proved list — Lean theorems about the Memo
acceptance model (signer rule, strict UTF-8), kernel-checked,
with the mirror differentially run against the pinned deployed
Memo ELF in LiteSVM (256 generated + 23 curated inputs, no
divergence, plus a 14-case signer-set matrix agreeing 14/14;
signer grouping/order/duplication and ASCII-prefix
transparency are proved in the model). Proved covers the model only; ELF equivalence
remains differential. Receipt: `bridge-receipts/`.

Validator lifecycle (`test_validator.py`): after the deploy /
execute / receipt read, the same run upgrades the program to a
same-length variant ELF (one log-string byte, standing in for a
new build), executes the upgraded bytes, rotates the upgrade
authority, and sets it to none. The first receipt's ELF pin
mismatches after the upgrade, its authority pin mismatches
after the rotation, and the program ends immutable, each read
back over RPC. Surfpool locally, Agave test-validator in CI.
