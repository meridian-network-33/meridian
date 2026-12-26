# Contributing to Meridian

Meridian issues a receipt for a deployed Solana program: program ID,
deployed ELF hash, upgrade authority, account layout, and invariants
checked against the real bytes. The receipt goes stale when the program
changes. Contributions that make a receipt check more, or make a claim
harder to overstate, are exactly what this project wants.

Small, verified, and plainly explained beats big and vague. Keep the
honest negatives honest: if a check is differential, say differential;
if a proof covers a model only, say model only.

## Setup

```bash
git clone https://github.com/meridian-network-33/meridian
cd meridian
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Python 3.12 is what CI runs. No API keys are needed for the receipt,
bridge, or test paths. Receipt issue/verify reads public Solana RPC
read-only; nothing is signed or sent.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests
.venv/bin/pip install ruff bandit
.venv/bin/ruff check .
.venv/bin/bandit -r demo provider router
PYTHONWARNINGS=error::ResourceWarning .venv/bin/python -m unittest discover -s tests
```

350 tests at last count. All of the above run in CI
(`.github/workflows/tests.yml`); the validator workflow
(`.github/workflows/validator.yml`) runs the lifecycle leg on a real
Agave test-validator when validator-path files change. Tests must pass
before a pull request, and new functionality needs tests.

Try the headline path by hand:

```bash
python3 proof/receipt.py --verify proof/receipts/squads-v4-2026-12-26.json
```

## Claiming work

- Start with the `good first issue` label. Each issue states scope and
  acceptance criteria; comment on the issue to claim it so two people
  do not build the same thing.
- One issue, one pull request. Keep the diff scoped to the issue.
- If you find a place where a claim outruns its evidence, open an issue
  with the exact sentence and what would make it true. That counts as a
  contribution here.

## Pull requests

- State what changed, what you ran, and what remains unchecked.
- Exact claims only. No "verified" without naming what was verified,
  against which bytes, and how.
- New receipt for a real program: include the JSON and Markdown pair
  under `proof/receipts/`, issued with `proof/receipt.py`, and confirm
  `--verify` returns `fresh` after issue. Behavior stays labelled
  unchecked unless a behavior leg actually ran.
- Bridge or interpreter work: report coverage numbers (instructions
  visited, branch sites both ways) and agreement counts, not just
  pass/fail. Mutants must be labelled by what they mutate.
- Update `README.md` main points and `DEVLOG.md` when a documented
  capability or limit changes.
- No personal info in code, commits, issues, or receipts. Program IDs,
  hashes, and public account addresses from chain reads are fine.

## Out of scope

Token, settlement deployment, escrow, and payment work are not open for
contribution. Earlier local-inference components remain in the repo;
current work is the Solana checking code under `proof/`.

Rules that never bend: honest negatives stay in the docs, no claiming
an equivalence proof exists until it does, tests green before merge.
