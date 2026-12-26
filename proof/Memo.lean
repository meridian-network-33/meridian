/-
  Meridian Memo bridge model.

  A Lean model of the Solana Memo program's acceptance rule, as
  exercised against the deployed ELF bytes in LiteSVM
  (proof/memo_bridge.py): an instruction is accepted exactly when
  every account passed to it is a signer and the instruction data
  is well-formed UTF-8. Zero accounts is accepted. On acceptance
  the program logs the memo and changes no account state; on
  rejection it fails (MissingRequiredSignature, or
  InvalidInstructionData for bad UTF-8).

  Honest scope: the theorems below are about this model. They do
  not prove the deployed ELF implements the model. That link is
  differential only: the Python mirror of `validUtf8` below runs
  against the pinned Memo ELF in LiteSVM on generated and curated
  inputs, and the receipt records agree/diverge counts. Closing
  the remaining gap needs a formal sBPF semantics and a proof
  that the ELF's execution refines this model; neither exists in
  this repo yet, and the receipt says so.

  Bytes are `Nat`; inputs are assumed byte-valued (< 256) where a
  theorem needs it. The UTF-8 table is the strict one: overlong
  forms, UTF-16 surrogates, and code points above U+10FFFF are
  rejected, matching the deployed program's observed behaviour.
-/
namespace MeridianMemo

/-- Continuation byte: 0x80..0xBF. -/
def isCont (b : Nat) : Bool := 0x80 ≤ b && b ≤ 0xBF

/-- Second byte in an explicit inclusive range, then the given
    number of plain continuation bytes. Returns the remaining
    bytes on success. -/
def tailOk : Nat → Nat → Nat → List Nat → Option (List Nat)
  | lo, hi, 0, c :: rest => if lo ≤ c && c ≤ hi then some rest else none
  | lo, hi, n + 1, c :: rest =>
      if lo ≤ c && c ≤ hi then tailOk 0x80 0xBF n rest else none
  | _, _, _, [] => none

/-- Decode one UTF-8 sequence. Returns the code point and the
    remaining bytes, or `none` if the head of the list is not a
    well-formed sequence. -/
def decodeOne : List Nat → Option (List Nat)
  | [] => none
  | b :: rest =>
      if b < 0x80 then
        some rest
      else if 0xC2 ≤ b && b ≤ 0xDF then
        match tailOk 0x80 0xBF 0 rest with
        | some r => some r
        | none => none
      else if b = 0xE0 then
        match tailOk 0xA0 0xBF 1 rest with
        | some r => some r
        | none => none
      else if (0xE1 ≤ b && b ≤ 0xEC) || b = 0xEE || b = 0xEF then
        match tailOk 0x80 0xBF 1 rest with
        | some r => some r
        | none => none
      else if b = 0xED then
        match tailOk 0x80 0x9F 1 rest with
        | some r => some r
        | none => none
      else if b = 0xF0 then
        match tailOk 0x90 0xBF 2 rest with
        | some r => some r
        | none => none
      else if 0xF1 ≤ b && b ≤ 0xF3 then
        match tailOk 0x80 0xBF 2 rest with
        | some r => some r
        | none => none
      else if b = 0xF4 then
        match tailOk 0x80 0x8F 2 rest with
        | some r => some r
        | none => none
      else
        none

/-- Well-formed UTF-8, by fuel. Fuel is the input length plus
    one; each step consumes at least one byte, so fuel never runs
    out on a well-formed prefix. -/
def validFuel : Nat → List Nat → Bool
  | _, [] => true
  | 0, _ :: _ => false
  | n + 1, b :: rest =>
      match decodeOne (b :: rest) with
      | some r => validFuel n r
      | none => false

def validUtf8 (bs : List Nat) : Bool := validFuel (bs.length + 1) bs

/-- The Memo acceptance rule: every account is a signer and the
    instruction data is well-formed UTF-8. -/
def memoAccepts (signers : List Bool) (data : List Nat) : Bool :=
  signers.all id && validUtf8 data

/-- Account state in the model is untouched either way: Memo
    logs and returns, it writes nothing. `memoStep` is the
    identity on state, stated so the receipt can name it. -/
def memoStep {α : Type} (state : α) (_signers : List Bool)
    (_data : List Nat) : α := state

theorem memo_step_identity {α : Type} (state : α)
    (signers : List Bool) (data : List Nat) :
    memoStep state signers data = state := rfl

theorem memo_accepts_iff (signers : List Bool) (data : List Nat) :
    memoAccepts signers data = true ↔
      (∀ s ∈ signers, s = true) ∧ validUtf8 data = true := by
  unfold memoAccepts
  simp [Bool.and_eq_true, List.all_eq_true]

theorem memo_no_accounts (data : List Nat) :
    memoAccepts [] data = validUtf8 data := rfl

theorem memo_unsigned_rejected (signers : List Bool) (data : List Nat)
    (h : false ∈ signers) : memoAccepts signers data = false := by
  unfold memoAccepts
  have : signers.all id = false := by
    rw [List.all_eq_false]
    exact ⟨false, h, by decide⟩
  simp [this]

theorem valid_empty : validUtf8 [] = true := rfl

/-- A lead byte that can never start a sequence (continuation
    byte, overlong lead 0xC0/0xC1, or 0xF5 and above) rejects the
    whole input, whatever follows. -/
theorem invalid_lead_rejected (b : Nat) (rest : List Nat)
    (h : (0x80 ≤ b ∧ b < 0xC2) ∨ 0xF5 ≤ b) :
    validUtf8 (b :: rest) = false := by
  have hdec : decodeOne (b :: rest) = none := by
    have c1 : ¬ b < 0x80 := by omega
    have c2 : ¬ (0xC2 ≤ b ∧ b ≤ 0xDF) := by omega
    have c3 : b ≠ 0xE0 := by omega
    have c4 : ¬ ((0xE1 ≤ b ∧ b ≤ 0xEC) ∨ b = 0xEE ∨ b = 0xEF) := by
      omega
    have c5 : b ≠ 0xED := by omega
    have c6 : b ≠ 0xF0 := by omega
    have c7 : ¬ (0xF1 ≤ b ∧ b ≤ 0xF3) := by omega
    have c8 : b ≠ 0xF4 := by omega
    simp [decodeOne, c1, c2, c3, c5, c6, c7, c8]
    intro hc
    omega
  show validFuel ((b :: rest).length + 1) (b :: rest) = false
  rw [List.length_cons]
  unfold validFuel
  rw [hdec]

private theorem ascii_valid_aux (bs : List Nat) :
    ∀ n : Nat, bs.length < n →
      (∀ b ∈ bs, b < 0x80) → validFuel n bs = true := by
  induction bs with
  | nil =>
      intro n _ _
      cases n <;> rfl
  | cons b rest ih =>
      intro n hlen hall
      have hb : b < 0x80 := hall b (by simp)
      have hrest : ∀ x ∈ rest, x < 0x80 :=
        fun x hx => hall x (List.mem_cons_of_mem b hx)
      cases n with
      | zero => simp at hlen
      | succ n =>
          simp only [List.length_cons] at hlen
          unfold validFuel decodeOne
          simp [hb]
          exact ih n (by omega) hrest

/-- Pure ASCII is always well-formed UTF-8, so a memo of ASCII
    bytes with all-signer accounts is always accepted. -/
theorem ascii_valid (bs : List Nat) (hall : ∀ b ∈ bs, b < 0x80) :
    validUtf8 bs = true :=
  ascii_valid_aux bs (bs.length + 1) (by omega) hall

theorem ascii_memo_accepted (signers : List Bool) (data : List Nat)
    (hs : ∀ s ∈ signers, s = true) (hall : ∀ b ∈ data, b < 0x80) :
    memoAccepts signers data = true := by
  rw [memo_accepts_iff]
  exact ⟨hs, ascii_valid data hall⟩

/-- Signer-set algebra: acceptance over concatenated account
    lists is acceptance over each part. Order and grouping of
    accounts cannot change the verdict. -/
theorem memo_accepts_append (a b : List Bool) (data : List Nat) :
    memoAccepts (a ++ b) data =
      (memoAccepts a data && memoAccepts b data) := by
  by_cases h : validUtf8 data = true
  · simp [memoAccepts, h, List.all_append]
  · simp [memoAccepts, h]

/-- A duplicated signer account changes nothing. -/
theorem memo_accepts_duplicate (s : Bool) (rest : List Bool)
    (data : List Nat) :
    memoAccepts (s :: s :: rest) data =
      memoAccepts (s :: rest) data := by
  simp [memoAccepts, Bool.and_assoc]

/-- Reversing the account list changes nothing. -/
theorem memo_accepts_reverse (signers : List Bool)
    (data : List Nat) :
    memoAccepts signers.reverse data =
      memoAccepts signers data := by
  unfold memoAccepts
  rw [List.all_reverse]

/-- An ASCII head byte is consumed and the verdict is the
    verdict on the rest: ASCII prefixes are transparent. -/
theorem valid_utf8_cons_ascii (b : Nat) (rest : List Nat)
    (hb : b < 0x80) :
    validUtf8 (b :: rest) = validUtf8 rest := by
  have hdec : decodeOne (b :: rest) = some rest := by
    unfold decodeOne
    simp [hb]
  show validFuel ((b :: rest).length + 1) (b :: rest) =
    validFuel (rest.length + 1) rest
  rw [List.length_cons]
  simp only [validFuel, hdec]

/-- Any ASCII prefix can be prepended without changing the
    verdict on the remaining bytes. -/
theorem valid_utf8_ascii_prefix (a b : List Nat)
    (hall : ∀ x ∈ a, x < 0x80) :
    validUtf8 (a ++ b) = validUtf8 b := by
  induction a with
  | nil => rfl
  | cons x rest ih =>
      have hx : x < 0x80 := hall x (by simp)
      have hrest : ∀ y ∈ rest, y < 0x80 :=
        fun y hy => hall y (List.mem_cons_of_mem x hy)
      simp only [List.cons_append]
      rw [valid_utf8_cons_ascii x (rest ++ b) hx, ih hrest]

/-- A lone lead byte of a multi-byte sequence is truncated
    input and always rejects. -/
theorem lone_lead_rejected (b : Nat)
    (h : 0xC2 ≤ b ∧ b ≤ 0xF4) :
    validUtf8 [b] = false := by
  have hdec : decodeOne [b] = none := by
    simp [decodeOne, tailOk, show ¬ b < 0x80 by omega]
  show validFuel ([b].length + 1) [b] = false
  simp [validFuel, hdec]

/-- Invalid data rejects whatever the account list is. -/
theorem memo_invalid_data_rejected (signers : List Bool)
    (data : List Nat) (h : validUtf8 data = false) :
    memoAccepts signers data = false := by
  simp [memoAccepts, h]

/-- The restricted second-byte ranges, as general rejection
    rules rather than single witnesses. 0xE0 with a second byte
    below 0xA0 is an overlong three-byte form; above 0xBF it is
    not a continuation byte at all. Either way the whole input
    rejects, whatever follows. -/
theorem e0_second_byte_rejected (c : Nat) (rest : List Nat)
    (h : ¬ (0xA0 ≤ c ∧ c ≤ 0xBF)) :
    validUtf8 (0xE0 :: c :: rest) = false := by
  have hdec : decodeOne (0xE0 :: c :: rest) = none := by
    simp [decodeOne, tailOk, h]
  show validFuel ((0xE0 :: c :: rest).length + 1)
      (0xE0 :: c :: rest) = false
  rw [List.length_cons]
  unfold validFuel
  rw [hdec]

/-- 0xED with a second byte above 0x9F encodes a UTF-16
    surrogate (or is not a continuation byte); it rejects. -/
theorem ed_second_byte_rejected (c : Nat) (rest : List Nat)
    (h : ¬ (0x80 ≤ c ∧ c ≤ 0x9F)) :
    validUtf8 (0xED :: c :: rest) = false := by
  have hdec : decodeOne (0xED :: c :: rest) = none := by
    simp [decodeOne, tailOk, h]
  show validFuel ((0xED :: c :: rest).length + 1)
      (0xED :: c :: rest) = false
  rw [List.length_cons]
  unfold validFuel
  rw [hdec]

/-- 0xF0 with a second byte below 0x90 is an overlong
    four-byte form; it rejects. -/
theorem f0_second_byte_rejected (c : Nat) (rest : List Nat)
    (h : ¬ (0x90 ≤ c ∧ c ≤ 0xBF)) :
    validUtf8 (0xF0 :: c :: rest) = false := by
  have hdec : decodeOne (0xF0 :: c :: rest) = none := by
    simp [decodeOne, tailOk, h]
  show validFuel ((0xF0 :: c :: rest).length + 1)
      (0xF0 :: c :: rest) = false
  rw [List.length_cons]
  unfold validFuel
  rw [hdec]

/-- 0xF4 with a second byte above 0x8F is above U+10FFFF
    (or not a continuation byte); it rejects. -/
theorem f4_second_byte_rejected (c : Nat) (rest : List Nat)
    (h : ¬ (0x80 ≤ c ∧ c ≤ 0x8F)) :
    validUtf8 (0xF4 :: c :: rest) = false := by
  have hdec : decodeOne (0xF4 :: c :: rest) = none := by
    simp [decodeOne, tailOk, h]
  show validFuel ((0xF4 :: c :: rest).length + 1)
      (0xF4 :: c :: rest) = false
  rw [List.length_cons]
  unfold validFuel
  rw [hdec]

/-- Strictness witnesses, checked by the kernel: overlong,
    surrogate, above U+10FFFF, and truncated sequences reject;
    boundary code points accept. -/
example : validUtf8 [0xC0, 0x80] = false := by decide
example : validUtf8 [0xED, 0xA0, 0x80] = false := by decide
example : validUtf8 [0xF4, 0x90, 0x80, 0x80] = false := by decide
example : validUtf8 [0xE2, 0x82] = false := by decide
example : validUtf8 [0xC2, 0x80] = true := by decide
example : validUtf8 [0xE0, 0xA0, 0x80] = true := by decide
example : validUtf8 [0xED, 0x9F, 0xBF] = true := by decide
example : validUtf8 [0xF4, 0x8F, 0xBF, 0xBF] = true := by decide
example : validUtf8 [0xF0, 0x9F, 0xA6, 0x91] = true := by decide

end MeridianMemo
