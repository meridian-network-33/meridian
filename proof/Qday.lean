/- Quantum-migration arithmetic, original to this repo.

   Small statements about the models in qday.py: witness bulk
   pricing is convex, a repeated key adds nothing, the two-epoch
   finality bar needs both epochs, and a bigger cap never makes
   a fitting transaction stop fitting. These prove properties of
   the model, not that any scheme is safe or live. -/

/-- Fee units for `blocks` of excess witness bytes: quadratic. -/
def feeUnits (blocks : Nat) : Nat := blocks * blocks

/-- Convex: each extra block costs strictly more than the last. -/
theorem fee_convex (n : Nat) :
    feeUnits (n + 2) - feeUnits (n + 1) >
    feeUnits (n + 1) - feeUnits n := by
  unfold feeUnits
  have h1 : (n + 2) * (n + 2) = n * n + 4 * n + 4 := by
    simp [Nat.add_mul, Nat.mul_add]; omega
  have h2 : (n + 1) * (n + 1) = n * n + 2 * n + 1 := by
    simp [Nat.add_mul, Nat.mul_add]; omega
  omega

/-- No excess, no fee: classical witnesses are the baseline. -/
theorem fee_zero : feeUnits 0 = 0 := rfl

/-- Dedup: counting a key twice is counting it once. The model
    charges for the set of distinct keys, so repetition is free
    of effect — it buys nothing. -/
def distinctCount : List Nat → Nat
  | [] => 0
  | k :: keys => if k ∈ keys then distinctCount keys
                 else distinctCount keys + 1

theorem dedup_repeat (k : Nat) (keys : List Nat) (h : k ∈ keys) :
    distinctCount (k :: keys) = distinctCount keys := by
  simp [distinctCount, h]

/-- Two-epoch bar: finality needs both epochs over threshold.
    One strong epoch alone never finalizes. -/
def finalized (epoch nextEpoch threshold : Nat) : Bool :=
  decide (epoch ≥ threshold ∧ nextEpoch ≥ threshold)

theorem one_epoch_never_finalizes (epoch threshold : Nat)
    (_h : epoch ≥ threshold) (hpos : 0 < threshold) :
    finalized epoch 0 threshold = false := by
  unfold finalized
  simp [Nat.not_le.mpr hpos]

theorem both_epochs_finalize (epoch nextEpoch threshold : Nat)
    (h1 : epoch ≥ threshold) (h2 : nextEpoch ≥ threshold) :
    finalized epoch nextEpoch threshold = true := by
  unfold finalized
  simp [h1, h2]

/-- Size honesty: fitting a smaller cap implies fitting every
    larger one — and the converse is exactly what must not be
    claimed for draft caps. -/
theorem fits_monotone (total small large : Nat)
    (hfit : total ≤ small) (hle : small ≤ large) :
    total ≤ large :=
  Nat.le_trans hfit hle

/-- A post-quantum witness alone busts the live packet cap:
    3,734 bytes of witness do not fit 1,232 bytes of packet,
    whatever the body is. -/
theorem pq_witness_busts_live_cap (body : Nat) :
    ¬ (body + 3734 ≤ 1232) := by omega

/-- Non-vacuity witness: the fee model actually charges. -/
example : feeUnits 58 = 3364 := rfl
