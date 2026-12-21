/-
  Meridian voucher settlement — invariant spec, published before
  any program code. A channel is a deposit cap, a spent total, and
  the two parties. The statements below are the contract a future
  program must satisfy; they prove nothing about a program that
  does not exist yet, and the report card says so.
-/
namespace MeridianProof

structure Channel where
  cap : Nat
  spent : Nat
  open_ : Bool

/-- A voucher is honoured only inside an open channel and only
    up to the cap; otherwise the channel is unchanged. -/
def settle (c : Channel) (amount : Nat) : Channel :=
  if c.open_ ∧ c.spent + amount ≤ c.cap then
    { c with spent := c.spent + amount }
  else
    c

def close (c : Channel) : Channel := { c with open_ := false }

theorem settle_never_over_cap (c : Channel) (amount : Nat)
    (h : c.spent ≤ c.cap) : (settle c amount).spent ≤ c.cap := by
  unfold settle
  by_cases hc : c.open_ ∧ c.spent + amount ≤ c.cap
  · simp [hc]
  · simp [hc, h]

theorem settle_closed_refused (c : Channel) (amount : Nat)
    (h : c.open_ = false) : settle c amount = c := by
  simp [settle, h]

theorem close_then_settle_refused (c : Channel) (amount : Nat) :
    settle (close c) amount = close c :=
  settle_closed_refused _ _ rfl

theorem settle_spent_monotone (c : Channel) (amount : Nat) :
    c.spent ≤ (settle c amount).spent := by
  unfold settle
  by_cases hc : c.open_ ∧ c.spent + amount ≤ c.cap
  · simp [hc]
  · simp [hc]

example : ∃ c : Channel, c.open_ ∧ 0 < c.cap :=
  ⟨⟨1000, 0, true⟩, rfl, by decide⟩

end MeridianProof
