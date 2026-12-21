/-
  Meridian Proof seat — worked example, written for this repo.

  A minimal vault ledger: one pooled balance, per-owner shares.
  The point is the shape of a Meridian report card, not a product:
  small statements, each either proved here, exercised by the
  differential runner in proofseat.py, or listed as unchecked.

  No imports: core Lean 4 only, so the file checks with a bare
  toolchain and the axiom audit has nothing to hide behind.
-/

namespace MeridianProof

structure Vault where
  pooled : Nat
  shares : Nat → Nat

/-- Deposit adds to the pool and to exactly one owner's shares. -/
def deposit (v : Vault) (owner amount : Nat) : Vault :=
  { pooled := v.pooled + amount
    shares := fun o => if o = owner then v.shares o + amount else v.shares o }

/-- Withdrawal is refused (returns the vault unchanged) when the
    owner asks for more than their shares or more than the pool. -/
def withdraw (v : Vault) (owner amount : Nat) : Vault :=
  if amount ≤ v.shares owner ∧ amount ≤ v.pooled then
    { pooled := v.pooled - amount
      shares := fun o => if o = owner then v.shares o - amount else v.shares o }
  else
    v

theorem deposit_pool (v : Vault) (owner amount : Nat) :
    (deposit v owner amount).pooled = v.pooled + amount := rfl

theorem deposit_other_owner (v : Vault) (owner other amount : Nat)
    (h : other ≠ owner) :
    (deposit v owner amount).shares other = v.shares other := by
  simp [deposit, h]

theorem withdraw_refused_over_shares (v : Vault) (owner amount : Nat)
    (h : v.shares owner < amount) :
    withdraw v owner amount = v := by
  simp [withdraw, Nat.not_le.mpr h]

theorem withdraw_pool_never_grows (v : Vault) (owner amount : Nat) :
    (withdraw v owner amount).pooled ≤ v.pooled := by
  unfold withdraw
  split
  · exact Nat.sub_le _ _
  · exact Nat.le_refl _

theorem withdraw_other_owner (v : Vault) (owner other amount : Nat)
    (h : other ≠ owner) :
    (withdraw v owner amount).shares other = v.shares other := by
  unfold withdraw
  split
  · simp [h]
  · rfl

/-- Non-vacuity witness: the statements above are about a vault
    that can actually hold and release funds, not an empty model. -/
example : ∃ v : Vault, 0 < v.pooled ∧ 0 < v.shares 7 :=
  ⟨deposit ⟨0, fun _ => 0⟩ 7 100, by decide, by decide⟩

end MeridianProof
