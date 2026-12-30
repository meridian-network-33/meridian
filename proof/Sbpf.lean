/-
  Meridian sBPF v0 core semantics (model).

  A Lean model of the sBPF instruction subset the deployed Memo
  program actually executes, as censused by running the pinned
  ELF in the in-repo interpreter (proof/sbpf.py run_program) over
  the bridge's curated inputs: ALU64 add/sub/mul/or/and/lsh/rsh/
  xor/mov/arsh/neg (register and immediate forms), conditional
  jumps (eq/gt/ge/ne/sgt/sge and register forms) plus ja,
  ldx/stx at 1/2/4/8 bytes, lddw, call (internal, and syscall
  call sites resolved by relocation), callx, and exit. The only
  syscall reached on that path is sol_log_; the other log /
  memory / return-data syscalls the interpreter performs are
  modelled with the same stated effects, and anything else is a
  named fault, never a stubbed success. ALU32 and store-immediate
  share the ALU/store definitions (width / operand source) so
  the subset is closed under the interpreter's encoding, but no
  claim is made that Memo executes them.

  State mirrors the interpreter: 11 registers, pc as an
  instruction-slot index into .text, a call stack of frames
  (return pc, saved r6-r9, saved r10), byte-addressed region
  memory (bytecode+rodata read-only at 0x100000000, stack at
  0x200000000 with 4 KiB frames and gaps, heap at 0x300000000,
  input at 0x400000000), logs, and return data. A program is a
  pc-indexed instruction lookup plus a pc-indexed syscall table,
  which is exactly the shape proof/sbpf.py load_program produces
  after v0 relocations; a trace is a list of pcs, which is
  exactly the interpreter's trace format (run_program trace=True).

  Honest scope: the theorems are about this model. Determinism,
  fuel composition, trace-replay soundness, memory isolation,
  and frame restore are proved for the model. Agreement between
  this semantics and the interpreter / LiteSVM / Agave is
  exercised (proof/sbpf_trace.py), not proved. Model-to-ELF
  equivalence for the Memo acceptance rule is not proved: that
  still needs a refinement proof over the reachable slice under
  this semantics. This file is the object that proof would be
  stated against. The byte-level slice checker at the end
  (decodeSlot / decodeSlots / allSupportedSlots / progOfSlice,
  with decode classification and the runFuel_congr restriction
  lemma) is the first step of that refinement: real relocated
  ELF slots decode into this model, kernel-checked on the
  entrypoint slice (proof/sbpf_slice.py), which is still not
  whole-program equivalence. The packed whole-text form
  (progOfPacked / decodePacked / packedMem) and traceFuel,
  with replayTrace_traceFuel tying the generated trace to
  the replay checker, extend that to a whole .text and a
  complete bounded execution kernel-decided against the
  interpreter trace (proof/sbpf_whole_text.py); one input's
  execution agreeing is still not equivalence for all inputs.
  runTraceFuel / packTrace extend the decided executions to
  the signed valid and invalid-data paths, sol_log_ reached
  in both, outcome and exact pc trace decided in one pass
  each (proof/sbpf_signed.py); two more inputs agreeing
  exactly is still not equivalence. The abort / sol_log_
  step lemmas at the end of this file characterize those
  two syscall steps in both layers (abort faults in place,
  log appends exactly the r1/r2 byte snapshot or faults
  unmappedRead in place), and proof/sbpf_abort_log.py
  kernel-decides malformed-serialization executions that
  reach sol_log_ (panic line) then abort; characterizing
  the steps and deciding those executions still does not
  prove that every reachable abort/log site in the ELF
  behaves as modelled, so equivalence is not proved.
  RunningCheckpoints generalizes the concrete one- to
  six-checkpoint trace-length composition to an
  arbitrary list of checkpoint segments by induction
  (outcome, trace length and packed trace across the
  whole chain); proof/sbpf_checkpoint_induction.py
  kernel-decides three further malformed-serialization
  abort executions, including the allocation-failure
  abort site. Arbitrary checkpoint composition is a
  model theorem about chunk chaining; it does not
  prove model-to-ELF equivalence for any input.
  The sol_log_ characterization at the end of this file
  closes the outcome classification the abort/log step
  lemmas left open: exact step equations in both layers,
  running iff the r1/r2 range is readable, the
  unmappedRead fault iff it is not, never halted, log
  count / prefix / last-entry and snapshot byte bounds,
  the zero-length snapshot, two successive log steps
  appending the same snapshot twice, readable and
  unreadable log calls under fuel and trace in both
  layers, a readable log step as a one-fuel
  RunningCheckpoints segment composing with an arbitrary
  checkpoint chain, and the abstraction tie between the
  two layers. proof/sbpf_sol_log.py kernel-decides three
  further malformed-serialization executions that log one
  line via sol_log_ then abort. Characterizing the
  sol_log_ outcome in the model and deciding those
  executions still does not prove that every reachable
  log site in the ELF behaves as modelled, so
  equivalence is not proved.
  The abstract/fast simulation relation at the end of
  this file (AbsSim / AbsOutcomeSim) packages the
  layer agreement as a preserved relation: field
  characterization both ways, entry states related,
  one-step and fuel simulation by induction through
  the relation (running successors stay related),
  two-way running/halted/fault outcome transfer, an
  arbitrary RunningCheckpoints chain and a readable
  sol_log_ segment prepended to one transferring to
  the semantics execution (boundary state, trace
  prefix of exactly the chain fuel, packed trace),
  and the sol_log_ / abort steps as related outcomes
  with their classifications. proof/sbpf_simulation.py
  kernel-decides three further malformed-serialization
  executions that log one line via sol_log_ then
  abort. The simulation is between the two Lean
  layers under the destination bound; it does not
  prove that either layer matches the ELF, the
  interpreter or Agave on any input, so equivalence
  is not proved.
  The reachable-site census at the end of this file
  (distinctSites / traceEdges / sitesBitmap,
  decodePackedSites, branchOutcome, siteCensus) states
  what a visited-site census over the whole text means:
  distinct-site membership, trace-edge adjacency, the
  bitmap encoding of a visited list, the pc-paired
  decode projecting to the whole-text decode with
  distinct start pcs below the slot count, branch
  outcome classes (both successors / taken only /
  fallthrough only / no successor / unvisited) tied to
  the observed edges, and outcome-count sums.
  proof/sbpf_site_census.py kernel-decides that census
  for the visited bitmap and jump-edge list of the
  sixty-five kernel-decided Memo executions, plus three
  further executions that reach previously unvisited
  sites. Census monotonicity and reachable-site
  restriction (takenObserved_append /
  fallObserved_append, testBit_sitesBitmap_append_left /
  _right, branchOutcome_both_append_edges,
  branchOutcome_unvisited_append_edges,
  branchOutcome_ne_unvisited_append_visited,
  distinctSites_subset_visited,
  branchOutcome_fall_successor /
  branchOutcome_taken_successor,
  trace_fallthrough_outcome) state that appending more
  executions never un-visits a site or loses a
  both-successors outcome and that a trace inside a
  visited list contributes only sites from that list;
  they do not bound the reachable set from above.
  proof/sbpf_census_push.py kernel-decides the census
  over seventy-one executions, three of them new
  invalid-UTF-8 shapes reaching previously unvisited
  conditional-jump successors. A census of visited
  sites is not a proof that unvisited sites are
  unreachable or that the model matches the ELF on
  other inputs, so equivalence is not proved.
  The serialized-input deserialization correspondence at
  the end of this file (serializeInput / deserializeInput,
  SerEntriesWF) models the runtime input buffer layout the
  bridge feeds the ELF: deserialize after serialize is the
  identity on well-formed entries, a successful parse of a
  byte buffer is sound in the stated ways (entry count,
  consumed length, duplicate indices in range, field
  widths, exact total length), truncation and
  out-of-range duplicate markers parse to none, and the
  entry state's input memory reads back the serialized
  buffer and its account count. proof/sbpf_deserialize.py
  kernel-decides that model against the exact bytes
  validator.serialize_input writes for three further
  executions (one-byte and seven-byte account data, a
  duplicate slot after a signer) and kernel-decides those
  executions. The correspondence is between the Lean
  serializer/deserializer pair, the Python serializer's
  concrete bytes, and the model's input memory; it does
  not prove the ELF's own deserializer agrees with the
  model on any input, so equivalence is not proved.
  No CPI, no CU metering, stack-gap
  accesses are not faulted (matching the interpreter's stated
  limits).
-/
namespace MeridianSbpf

def mask64 : Nat := 2 ^ 64 - 1
def mask32 : Nat := 2 ^ 32 - 1

def programBase : Nat := 0x100000000
def stackBase : Nat := 0x200000000
def heapBase : Nat := 0x300000000
def inputBase : Nat := 0x400000000
def stackFrame : Nat := 4096
def stackGap : Nat := 4096
def heapSize : Nat := 32 * 1024
def maxCallDepth : Nat := 64

/-- Immediate operand as an unsigned 64-bit value. -/
def u64 (i : Int) : Nat := (i % 2 ^ 64).toNat

/-- Signed reading of a 64-bit register value. -/
def toSigned (a : Nat) : Int :=
  if a < 2 ^ 63 then (a : Int) else (a : Int) - 2 ^ 64

/-- Syscalls with stated effects. `unknown` carries the
    relocation symbol hash the interpreter could not name; it
    faults, it does not return 0. -/
inductive Syscall where
  | abort
  | log
  | log64
  | logPubkey
  | memcpy
  | memmove
  | memset
  | memcmp
  | setReturnData
  | getReturnData
  | unknown (hash : Nat)
deriving DecidableEq

/-- Instruction subset. `alu wide code dst src imm useReg`:
    code is the sBPF ALU operation nibble (0 add, 1 sub, 2 mul,
    3 div, 4 or, 5 and, 6 lsh, 7 rsh, 8 neg, 9 mod, 10 xor,
    11 mov, 12 arsh). `jump code dst src imm off useReg`: code
    0 ja, 1 jeq, 2 jgt, 3 jge, 4 jset, 5 jne, 6 jsgt, 7 jsge,
    10 jlt, 11 jle, 12 jslt, 13 jsle. Memory sizes are bytes. -/
inductive Insn where
  | alu (wide : Bool) (code dst src : Nat) (imm : Int)
      (useReg : Bool)
  | jump (code dst src : Nat) (imm : Int) (off : Int)
      (useReg : Bool)
  | load (size dst src : Nat) (off : Int)
  | storeImm (size dst : Nat) (off : Int) (imm : Int)
  | storeReg (size dst src : Nat) (off : Int)
  | lddw (dst : Nat) (imm64 : Nat)
  | callImm (imm : Int)
  | callx (reg : Nat)
  | exit
  | unsupported (op : Nat)
deriving DecidableEq

/-- Memory access size in bytes from the opcode size bits. -/
def memSize (op : Nat) : Nat :=
  match op / 8 % 4 with
  | 0 => 4 | 1 => 2 | 2 => 1 | _ => 8

/-- Decode one instruction from its fields (opcode byte,
    dst/src nibbles, i16 offset, i32 immediate, and the second
    slot's immediate for lddw). Total: opcodes outside the
    subset decode to `unsupported`, which faults by name.
    Endian conversion (0xD4/0xDC) is outside the executed
    subset and decodes to `unsupported`. -/
def decode (op dst src : Nat) (off imm nextImm : Int) : Insn :=
  if op = 0x95 then .exit
  else if op = 0x85 then .callImm imm
  else if op = 0x8D then
    .callx (if 0 ≤ imm ∧ imm ≤ 10 then imm.toNat else src)
  else if op = 0x18 then
    .lddw dst ((u64 nextImm % 2 ^ 32) * 2 ^ 32 + u64 imm % 2 ^ 32)
  else if op % 8 = 7 ∨ op % 8 = 4 then
    -- ALU64 (class 7) / ALU32 (class 4); bit 3 selects register
    -- operand, high nibble is the operation code.
    if op / 16 = 13 then .unsupported op
    else .alu (op % 8 = 7) (op / 16) dst src imm (op / 8 % 2 = 1)
  else if op % 8 = 5 then
    .jump (op / 16) dst src imm off (op / 8 % 2 = 1)
  else if op % 8 = 1 ∨ op % 8 = 2 ∨ op % 8 = 3 then
    if op % 8 = 1 then .load (memSize op) dst src off
    else if op % 8 = 2 then .storeImm (memSize op) dst off imm
    else .storeReg (memSize op) dst src off
  else .unsupported op

structure Frame where
  retPc : Nat
  saved6 : Nat
  saved7 : Nat
  saved8 : Nat
  saved9 : Nat
  saved10 : Nat
deriving DecidableEq

/-- Region: base, size, writable. -/
abbrev Region := Nat × Nat × Bool

structure State where
  regs : Nat → Nat
  pc : Nat
  stack : List Frame
  mem : Nat → Nat
  regions : List Region
  logs : List (List Nat)
  returnData : List Nat

/-- A loaded program: instruction and syscall lookups by pc
    (the interpreter's relocated text + syscall table), plus
    the image geometry callx needs. -/
structure Prog where
  insnAt : Nat → Option Insn
  syscallAt : Nat → Option Syscall
  textOffset : Nat
  imageLen : Nat
  textLen : Nat

inductive Fault where
  | pcOutOfText (pc : Nat)
  | unsupportedOpcode (op : Nat)
  | unsupportedAlu (code : Nat)
  | unsupportedJump (code : Nat)
  | unknownSyscall (hash : Nat)
  | abort
  | callDepth
  | badJump
  | badCallx (target : Nat)
  | unmappedRead (addr size : Nat)
  | unmappedWrite (addr size : Nat)
  | roWrite (addr : Nat)
deriving DecidableEq

inductive Outcome where
  | running (s : State)
  | halted (r0 : Nat) (s : State)
  | fault (f : Fault) (s : State)

/-- Entry state matching the interpreter: r1 = input base,
    r10 = first stack frame top, other registers 0. -/
def initState (imageLen inputLen : Nat) (mem : Nat → Nat) :
    State where
  regs := fun i =>
    if i = 1 then inputBase
    else if i = 10 then stackBase + stackFrame
    else 0
  pc := 0
  stack := []
  mem := mem
  regions := [
    (programBase, imageLen, false),
    (stackBase,
      stackFrame + maxCallDepth * (stackFrame + stackGap), true),
    (heapBase, heapSize, true),
    (inputBase, inputLen, true)]
  logs := []
  returnData := []

def setReg (s : State) (i v : Nat) : State :=
  { s with regs := fun j => if j = i then v else s.regs j }

theorem setReg_self (s : State) (i v : Nat) :
    (setReg s i v).regs i = v := by simp [setReg]

theorem setReg_other (s : State) {i j : Nat} (h : j ≠ i)
    (v : Nat) : (setReg s i v).regs j = s.regs j := by
  simp [setReg, h]

/-- Whole access inside one region; writes need writable. -/
def accessOk : List Region → Nat → Nat → Bool → Bool
  | [], _, _, _ => false
  | (base, size, writable) :: rest, addr, len, write =>
      (base ≤ addr && addr + len ≤ base + size
        && (!write || writable))
      || accessOk rest addr len write

/-- Little-endian byte list of a value, `size` bytes. -/
def toBytes : Nat → Nat → List Nat
  | 0, _ => []
  | n + 1, v => v % 256 :: toBytes n (v / 256)

theorem toBytes_length (n v : Nat) :
    (toBytes n v).length = n := by
  induction n generalizing v with
  | zero => rfl
  | succ n ih => simp [toBytes, ih]

/-- Read `size` bytes little-endian. -/
def readBytes (mem : Nat → Nat) (addr : Nat) : Nat → Nat
  | 0 => 0
  | n + 1 => mem addr % 256 + 256 * readBytes mem (addr + 1) n

/-- Read a byte list (syscall log / copy source snapshot). -/
def readList (mem : Nat → Nat) (addr : Nat) : Nat → List Nat
  | 0 => []
  | n + 1 => mem addr % 256 :: readList mem (addr + 1) n

theorem readList_length (mem : Nat → Nat) (addr n : Nat) :
    (readList mem addr n).length = n := by
  induction n generalizing addr with
  | zero => rfl
  | succ n ih => simp [readList, ih]

/-- Write a byte list at addr, returning the new memory
    function. Bytes outside the written range are unchanged
    (writeBytes_other below): that is the isolation fact a
    no-account-writes argument would build on. -/
def writeBytes (mem : Nat → Nat) : Nat → List Nat → Nat → Nat
  | _, [], a => mem a
  | addr, b :: rest, a =>
      if a = addr then b % 256
      else writeBytes mem (addr + 1) rest a

theorem writeBytes_other (mem : Nat → Nat) (addr : Nat)
    (bytes : List Nat) {a : Nat}
    (h : a < addr ∨ addr + bytes.length ≤ a) :
    writeBytes mem addr bytes a = mem a := by
  induction bytes generalizing addr with
  | nil => rfl
  | cons b rest ih =>
      simp only [writeBytes]
      have hne : a ≠ addr := by
        simp only [List.length_cons] at h
        rcases h with h | h <;> omega
      simp only [hne, ↓reduceIte]
      apply ih
      simp only [List.length_cons] at h
      rcases h with h | h
      · left; omega
      · right; omega

/-- ALU operation on width-masked operands. Division and
    modulo by zero keep the classic eBPF result (0 / dividend),
    shifts mask to the operand width, arithmetic shift sign
    extends. Result is not yet width-truncated. -/
def aluOp (wide : Bool) (code a b : Nat) : Option Nat :=
  let bits := if wide then 64 else 32
  let mask := if wide then mask64 else mask32
  let a := a % (mask + 1)
  let b := b % (mask + 1)
  match code with
  | 0 => some (a + b)
  | 1 => some (a + (mask + 1) - b)
  | 2 => some (a * b)
  | 3 => some (if b = 0 then 0 else a / b)
  | 4 => some (Nat.lor a b)
  | 5 => some (Nat.land a b)
  | 6 => some (a <<< (b % bits))
  | 7 => some (a >>> (b % bits))
  | 9 => some (if b = 0 then a else a % b)
  | 10 => some (Nat.xor a b)
  | 11 => some b
  | 12 =>
      some (if a < 2 ^ (bits - 1) then a >>> (b % bits)
            else mask - ((mask - a) >>> (b % bits)))
  | _ => none

theorem aluOp_add_wrap (a b : Nat) :
    aluOp true 0 a b = some (a % 2 ^ 64 + b % 2 ^ 64) := by
  simp [aluOp, mask64]

theorem aluOp_div_zero (a : Nat) :
    aluOp true 3 a 0 = some 0 := by simp [aluOp, mask64]

theorem aluOp_mod_zero (a : Nat) :
    aluOp true 9 a 0 = some (a % 2 ^ 64) := by
  simp [aluOp, mask64]

theorem aluOp_shift_masked (a b : Nat) :
    aluOp true 6 a b
      = some ((a % 2 ^ 64) <<< (b % 2 ^ 64 % 64)) := by
  simp [aluOp, mask64]

theorem aluOp_mov (a b : Nat) :
    aluOp true 11 a b = some (b % 2 ^ 64) := by
  simp [aluOp, mask64]

/-- Jump condition. `none` is an unsupported code. -/
def jumpTaken (code a b : Nat) : Option Bool :=
  match code with
  | 0 => some true
  | 1 => some (a = b)
  | 2 => some (b < a)
  | 3 => some (b ≤ a)
  | 4 => some (Nat.land a b ≠ 0)
  | 5 => some (a ≠ b)
  | 6 => some (toSigned b < toSigned a)
  | 7 => some (toSigned b ≤ toSigned a)
  | 10 => some (a < b)
  | 11 => some (a ≤ b)
  | 12 => some (toSigned a < toSigned b)
  | 13 => some (toSigned a ≤ toSigned b)
  | _ => none

/-- Relative pc arithmetic: fault rather than wrap. -/
def relPc (pc : Nat) (delta : Int) : Option Nat :=
  let target : Int := (pc : Int) + 1 + delta
  if 0 ≤ target then some target.toNat else none

def loadStep (s : State) (size dst addr : Nat) : Outcome :=
  if accessOk s.regions addr size false then
    .running { setReg s dst (readBytes s.mem addr size) with
      pc := s.pc + 1 }
  else .fault (.unmappedRead addr size) s

def storeStep (s : State) (size addr value : Nat) : Outcome :=
  if accessOk s.regions addr size true then
    .running { s with
      mem := writeBytes s.mem addr (toBytes size value)
      pc := s.pc + 1 }
  else if accessOk s.regions addr size false then
    .fault (.roWrite addr) s
  else .fault (.unmappedWrite addr size) s

/-- A store step changes no byte outside the stored range.
    In particular a store into stack/heap/input leaves every
    bytecode/rodata byte as it was. -/
theorem storeStep_isolation {s : State} {size addr value : Nat}
    {s' : State} (h : storeStep s size addr value = .running s')
    {a : Nat} (ha : a < addr ∨ addr + size ≤ a) :
    s'.mem a = s.mem a := by
  unfold storeStep at h
  split at h
  · injection h with h'
    subst h'
    show writeBytes s.mem addr (toBytes size value) a = s.mem a
    apply writeBytes_other
    rwa [toBytes_length]
  · split at h <;> simp at h

/-- Syscall step with stated effects, mirroring the
    interpreter. Log bytes are recorded as byte lists; the
    interpreter decodes them as UTF-8 with replacement, which
    is a rendering choice, not semantics. -/
def syscallStep (s : State) (sys : Syscall) : Outcome :=
  let next (s' : State) : Outcome :=
    .running { s' with pc := s.pc + 1 }
  match sys with
  | .abort => .fault .abort s
  | .unknown hash => .fault (.unknownSyscall hash) s
  | .log =>
      if accessOk s.regions (s.regs 1) (s.regs 2) false then
        next (setReg { s with
          logs := s.logs ++ [readList s.mem (s.regs 1)
            (s.regs 2)] } 0 0)
      else .fault (.unmappedRead (s.regs 1) (s.regs 2)) s
  | .log64 =>
      next (setReg { s with
        logs := s.logs ++ [[s.regs 1, s.regs 2, s.regs 3,
          s.regs 4, s.regs 5]] } 0 0)
  | .logPubkey =>
      if accessOk s.regions (s.regs 1) 32 false then
        next (setReg { s with
          logs := s.logs ++ [readList s.mem (s.regs 1) 32] } 0 0)
      else .fault (.unmappedRead (s.regs 1) 32) s
  | .memcpy | .memmove =>
      if accessOk s.regions (s.regs 2) (s.regs 3) false
          && accessOk s.regions (s.regs 1) (s.regs 3) true then
        next (setReg { s with
          mem := writeBytes s.mem (s.regs 1)
            (readList s.mem (s.regs 2) (s.regs 3)) }
          0 (s.regs 1))
      else .fault (.unmappedWrite (s.regs 1) (s.regs 3)) s
  | .memset =>
      if accessOk s.regions (s.regs 1) (s.regs 3) true then
        next (setReg { s with
          mem := writeBytes s.mem (s.regs 1)
            (List.replicate (s.regs 3) (s.regs 2 % 256)) }
          0 (s.regs 1))
      else .fault (.unmappedWrite (s.regs 1) (s.regs 3)) s
  | .memcmp =>
      if accessOk s.regions (s.regs 1) (s.regs 3) false
          && accessOk s.regions (s.regs 2) (s.regs 3) false then
        let a := readList s.mem (s.regs 1) (s.regs 3)
        let b := readList s.mem (s.regs 2) (s.regs 3)
        next (setReg s 0
          (if a = b then 0 else if b < a then 1 else mask64))
      else .fault (.unmappedRead (s.regs 1) (s.regs 3)) s
  | .setReturnData =>
      if accessOk s.regions (s.regs 1) (s.regs 2) false then
        next (setReg { s with
          returnData := readList s.mem (s.regs 1) (s.regs 2) }
          0 0)
      else .fault (.unmappedRead (s.regs 1) (s.regs 2)) s
  | .getReturnData =>
      let take := min (s.regs 2) s.returnData.length
      if accessOk s.regions (s.regs 1) take true then
        next (setReg { s with
          mem := writeBytes s.mem (s.regs 1)
            (s.returnData.take take) }
          0 s.returnData.length)
      else .fault (.unmappedWrite (s.regs 1) take) s

/-- Push a call frame: return pc, callee-saved r6-r9 and r10
    saved, r10 advanced one gapped frame. -/
def callTo (s : State) (target : Nat) : Outcome :=
  if maxCallDepth ≤ s.stack.length then .fault .callDepth s
  else
    let frame : Frame := {
      retPc := s.pc + 1
      saved6 := s.regs 6
      saved7 := s.regs 7
      saved8 := s.regs 8
      saved9 := s.regs 9
      saved10 := s.regs 10 }
    .running { setReg s 10
        (s.regs 10 + stackFrame + stackGap) with
      pc := target
      stack := frame :: s.stack }

/-- One instruction step. Total and deterministic by
    construction; step_deterministic states it for the receipt. -/
def step (prog : Prog) (s : State) : Outcome :=
  match prog.insnAt s.pc with
  | none => .fault (.pcOutOfText s.pc) s
  | some insn =>
    match insn with
    | .unsupported op => .fault (.unsupportedOpcode op) s
    | .exit =>
        match s.stack with
        | [] => .halted (s.regs 0) s
        | frame :: rest =>
            let s1 := setReg s 6 frame.saved6
            let s2 := setReg s1 7 frame.saved7
            let s3 := setReg s2 8 frame.saved8
            let s4 := setReg s3 9 frame.saved9
            let s5 := setReg s4 10 frame.saved10
            .running { s5 with pc := frame.retPc, stack := rest }
    | .alu wide code dst src imm useReg =>
        if code = 8 then
          let mask := if wide then mask64 else mask32
          .running { setReg s dst
              ((mask + 1 - s.regs dst % (mask + 1))
                % (mask + 1)) with pc := s.pc + 1 }
        else
          let operand := if useReg then s.regs src else u64 imm
          match aluOp wide code (s.regs dst) operand with
          | none => .fault (.unsupportedAlu code) s
          | some value =>
              let mask := if wide then mask64 else mask32
              .running { setReg s dst (value % (mask + 1)) with
                pc := s.pc + 1 }
    | .jump code dst src imm off useReg =>
        let operand := if useReg then s.regs src else u64 imm
        match jumpTaken code (s.regs dst) operand with
        | none => .fault (.unsupportedJump code) s
        | some false => .running { s with pc := s.pc + 1 }
        | some true =>
            match relPc s.pc off with
            | none => .fault .badJump s
            | some target => .running { s with pc := target }
    | .load size dst src off =>
        loadStep s size dst
          ((s.regs src : Int) + off).toNat
    | .storeImm size dst off imm =>
        storeStep s size ((s.regs dst : Int) + off).toNat
          (u64 imm)
    | .storeReg size dst src off =>
        storeStep s size ((s.regs dst : Int) + off).toNat
          (s.regs src)
    | .lddw dst imm64 =>
        .running { setReg s dst (imm64 % 2 ^ 64) with
          pc := s.pc + 2 }
    | .callImm imm =>
        match prog.syscallAt s.pc with
        | some sys => syscallStep s sys
        | none =>
            match relPc s.pc imm with
            | none => .fault .badJump s
            | some target => callTo s target
    | .callx reg =>
        let target := s.regs reg
        if programBase ≤ target
            ∧ target < programBase + prog.imageLen then
          callTo s ((target - programBase - prog.textOffset) / 8)
        else if target < prog.textLen then
          callTo s (target / 8)
        else .fault (.badCallx target) s

theorem step_deterministic (prog : Prog) (s : State)
    {o1 o2 : Outcome}
    (h1 : step prog s = o1) (h2 : step prog s = o2) :
    o1 = o2 := by rw [← h1, h2]

/-- Exit with a frame on the stack restores the return pc and
    the callee-saved registers r6-r9 and r10. -/
theorem exit_restores_frame (prog : Prog) (s : State)
    (frame : Frame) (rest : List Frame)
    (hinsn : prog.insnAt s.pc = some .exit)
    (hstack : s.stack = frame :: rest) :
    ∃ s', step prog s = .running s'
      ∧ s'.pc = frame.retPc
      ∧ s'.stack = rest
      ∧ s'.regs 6 = frame.saved6
      ∧ s'.regs 7 = frame.saved7
      ∧ s'.regs 8 = frame.saved8
      ∧ s'.regs 9 = frame.saved9
      ∧ s'.regs 10 = frame.saved10 := by
  unfold step
  rw [hinsn, hstack]
  refine ⟨_, rfl, rfl, rfl, ?_, ?_, ?_, ?_, ?_⟩ <;>
    simp [setReg]

/-- Fuel-bounded execution. `running` at fuel 0 means fuel
    exhausted before halt or fault, not success. -/
def runFuel (prog : Prog) : Nat → State → Outcome
  | 0, s => .running s
  | n + 1, s =>
      match step prog s with
      | .running s' => runFuel prog n s'
      | o => o

theorem runFuel_deterministic (prog : Prog) (n : Nat)
    (s : State) {o1 o2 : Outcome}
    (h1 : runFuel prog n s = o1)
    (h2 : runFuel prog n s = o2) : o1 = o2 := by
  rw [← h1, h2]

/-- Fuel composition: running m steps then n more is running
    m + n steps, and a halt or fault inside the first m is
    final. -/
theorem runFuel_append (prog : Prog) :
    ∀ (m n : Nat) (s : State),
      runFuel prog (m + n) s =
        match runFuel prog m s with
        | .running s' => runFuel prog n s'
        | o => o := by
  intro m
  induction m with
  | zero => intro n s; simp [runFuel]
  | succ m ih =>
      intro n s
      have h : m + 1 + n = (m + n) + 1 := by omega
      rw [h]
      show (match step prog s with
            | .running s' => runFuel prog (m + n) s'
            | o => o) = _
      show _ = (match (match step prog s with
            | .running s' => runFuel prog m s'
            | o => o) with
            | .running s' => runFuel prog n s'
            | o => o)
      cases hstep : step prog s with
      | running s' => exact ih n s'
      | halted r0 s' => rfl
      | fault f s' => rfl

/-- Replay a pc trace (the interpreter's trace format) against
    the semantics. The trace lists the pc of every executed
    instruction in order; replay checks each pc against the
    state the semantics is actually in, and refuses a trace
    that continues past a halt or fault. `some o` is the
    outcome after exactly the traced instructions. -/
def replayTrace (prog : Prog) (s : State) :
    List Nat → Option Outcome
  | [] => some (.running s)
  | [p] =>
      if s.pc = p then some (step prog s) else none
  | p :: q :: ps =>
      if s.pc = p then
        match step prog s with
        | .running s' => replayTrace prog s' (q :: ps)
        | _ => none
      else none

/-- Trace-checker soundness: an accepted trace is a real
    execution prefix of exactly its length under the semantics,
    ending in the outcome replay reports. -/
theorem replayTrace_sound (prog : Prog) :
    ∀ (pcs : List Nat) (s : State) (o : Outcome),
      replayTrace prog s pcs = some o →
      runFuel prog pcs.length s = o := by
  intro pcs
  induction pcs with
  | nil =>
      intro s o h
      simp [replayTrace] at h
      subst h
      rfl
  | cons p ps ih =>
      intro s o h
      cases ps with
      | nil =>
          simp only [replayTrace] at h
          split at h
          · injection h with h'
            subst h'
            show runFuel prog 1 s = step prog s
            unfold runFuel
            cases step prog s <;> rfl
          · simp at h
      | cons q ps =>
          simp only [replayTrace] at h
          split at h
          · rename_i hpc
            cases hstep : step prog s with
            | running s' =>
                rw [hstep] at h
                have := ih s' o h
                show runFuel prog (ps.length + 2) s = o
                have hlen : ps.length + 2 = (ps.length + 1) + 1 := by
                  omega
                rw [hlen]
                show (match step prog s with
                      | .running s'' =>
                          runFuel prog (ps.length + 1) s''
                      | o' => o') = o
                rw [hstep]
                exact this
            | halted r0 s' =>
                rw [hstep] at h
                simp at h
            | fault f s' =>
                rw [hstep] at h
                simp at h
          · simp at h

/-- An accepted non-empty trace starts at the state's pc. -/
theorem replayTrace_head (prog : Prog) (p : Nat)
    (ps : List Nat) (s : State) (o : Outcome)
    (h : replayTrace prog s (p :: ps) = some o) :
    s.pc = p := by
  cases ps with
  | nil =>
      simp only [replayTrace] at h
      split at h
      · assumption
      · simp at h
  | cons q ps =>
      simp only [replayTrace] at h
      split at h
      · assumption
      · simp at h

/-- Whether a decoded instruction is inside the modelled
    subset (anything but `unsupported`). -/
def isSupported : Insn → Bool
  | .alu _ _ _ _ _ _ => true
  | .jump _ _ _ _ _ _ => true
  | .load _ _ _ _ => true
  | .storeImm _ _ _ _ => true
  | .storeReg _ _ _ _ => true
  | .lddw _ _ => true
  | .callImm _ => true
  | .callx _ => true
  | .exit => true
  | .unsupported _ => false

/-- Opcode bytes that decode inside the subset, stated on the
    byte alone: exit / call / callx / lddw, ALU classes except
    the endian code 13, jumps, and the load/store classes.
    Everything else (including endian 0xD4/0xDC and the 0x00
    second slot of an lddw, if execution ever lands on it)
    decodes to `unsupported` and faults by name. -/
def supportedOpcode (op : Nat) : Bool :=
  op = 0x95 || op = 0x85 || op = 0x8D || op = 0x18
    || ((op % 8 = 7 || op % 8 = 4) && !(op / 16 = 13))
    || op % 8 = 5 || op % 8 = 1 || op % 8 = 2 || op % 8 = 3

/-- Decode classification is exact: for every opcode byte and
    every field assignment, the decoded instruction is inside
    the subset exactly when the byte is a supported opcode.
    This is the statement a slice checker over real ELF bytes
    relies on; it is about `decode`, not about any ELF. -/
theorem decode_supported_iff (op dst src : Nat)
    (off imm nextImm : Int) :
    isSupported (decode op dst src off imm nextImm)
      = supportedOpcode op := by
  unfold decode supportedOpcode
  split
  · simp_all [isSupported]
  · split
    · simp_all [isSupported]
    · split
      · simp_all [isSupported]
      · split
        · simp_all [isSupported]
        · split
          · split <;> simp_all [isSupported] <;> omega
          · split
            · simp_all [isSupported] <;> omega
            · split
              · split
                · simp only [isSupported]
                  simp_all
                · split <;> simp only [isSupported] <;> simp_all
              · simp_all [isSupported] <;> omega

/-- Byte at index `i` of an instruction slot, 0 past the end,
    reduced to a byte. Slots from a real ELF are 8 bytes; the
    total definition keeps the checker decidable on any input
    list, short slots included. -/
def byteAt (slot : List Nat) (i : Nat) : Nat :=
  (slot[i]?).getD 0 % 256

/-- Sign-extend a 16-bit field value. -/
def s16 (v : Nat) : Int :=
  if v % 65536 < 32768 then (v % 65536 : Int)
  else (v % 65536 : Int) - 65536

/-- Sign-extend a 32-bit field value. -/
def s32 (v : Nat) : Int :=
  if v % 4294967296 < 2147483648 then (v % 4294967296 : Int)
  else (v % 4294967296 : Int) - 4294967296

/-- The i16 offset field (bytes 2-3, little-endian). -/
def slotOff (slot : List Nat) : Int :=
  s16 (byteAt slot 2 + 256 * byteAt slot 3)

/-- The i32 immediate field (bytes 4-7, little-endian). -/
def slotImm (slot : List Nat) : Int :=
  s32 (byteAt slot 4 + 256 * byteAt slot 5
    + 65536 * byteAt slot 6 + 16777216 * byteAt slot 7)

/-- Decode one raw 8-byte slot (plus the following slot, whose
    immediate completes an lddw) exactly as the interpreter
    reads it: opcode byte, dst/src nibbles, i16 offset, i32
    immediate. This is the byte-level entry point the slice
    checker runs over relocated ELF text. -/
def decodeSlot (slot next : List Nat) : Insn :=
  decode (byteAt slot 0) (byteAt slot 1 % 16)
    (byteAt slot 1 / 16) (slotOff slot) (slotImm slot)
    (slotImm next)

theorem decodeSlot_eq_decode (slot next : List Nat) :
    decodeSlot slot next
      = decode (byteAt slot 0) (byteAt slot 1 % 16)
          (byteAt slot 1 / 16) (slotOff slot) (slotImm slot)
          (slotImm next) := rfl

/-- A slot decodes inside the subset exactly when its opcode
    byte is a supported opcode, whatever the other bytes are. -/
theorem decodeSlot_supported_iff (slot next : List Nat) :
    isSupported (decodeSlot slot next)
      = supportedOpcode (byteAt slot 0) :=
  decode_supported_iff _ _ _ _ _ _

/-- Decode a slot list at instruction starts: an lddw consumes
    the following slot as its second half, so that slot is not
    decoded as an instruction (its opcode byte is usually
    0x00, which is unsupported if execution lands on it; the
    pc-indexed `progOfSlice` below still decodes it that way,
    matching the interpreter). Fuel is the slot count. -/
def decodeSlotsFuel : Nat → List (List Nat) → List Insn
  | 0, _ => []
  | _ + 1, [] => []
  | n + 1, slot :: rest =>
      decodeSlot slot (rest.head?.getD [])
        :: decodeSlotsFuel n
            (if byteAt slot 0 = 0x18 then rest.drop 1 else rest)

def decodeSlots (slots : List (List Nat)) : List Insn :=
  decodeSlotsFuel slots.length slots

/-- Slice checker: every instruction start in the slot list
    decodes inside the modelled subset. -/
def allSupportedSlots (slots : List (List Nat)) : Bool :=
  (decodeSlots slots).all isSupported

/-- Checker soundness: an accepted slot list has no
    unsupported instruction at any instruction start. The
    converse is not needed by the receipt and not stated. -/
theorem allSupportedSlots_sound {slots : List (List Nat)}
    (h : allSupportedSlots slots = true)
    {insn : Insn} (hmem : insn ∈ decodeSlots slots) :
    isSupported insn = true := by
  unfold allSupportedSlots at h
  rw [List.all_eq_true] at h
  exact h insn hmem

/-- A program built from a contiguous slice of relocated ELF
    text: `slots` are the raw 8-byte slots starting at
    `basePc`, `syscalls` the relocation-bound call sites by
    absolute pc. Outside the slice there is no instruction, so
    stepping out of the slice faults `pcOutOfText` rather than
    silently continuing; agreement with the full program while
    execution stays inside is `runFuel_congr` below. -/
def progOfSlice (basePc : Nat) (slots : List (List Nat))
    (syscalls : List (Nat × Syscall))
    (textOffset imageLen textLen : Nat) : Prog where
  insnAt := fun pc =>
    if basePc ≤ pc then
      (slots[pc - basePc]?).map (fun slot =>
        decodeSlot slot ((slots[pc - basePc + 1]?).getD []))
    else none
  syscallAt := fun pc => syscalls.lookup pc
  textOffset := textOffset
  imageLen := imageLen
  textLen := textLen

/-- The slice program's instruction at `basePc + i` is the
    decode of slot `i` (with slot `i + 1` completing an lddw). -/
theorem progOfSlice_insnAt (basePc i : Nat)
    (slots : List (List Nat)) (syscalls : List (Nat × Syscall))
    (textOffset imageLen textLen : Nat) (slot : List Nat)
    (h : slots[i]? = some slot) :
    (progOfSlice basePc slots syscalls textOffset imageLen
        textLen).insnAt (basePc + i)
      = some (decodeSlot slot ((slots[i + 1]?).getD [])) := by
  simp [progOfSlice, h]

/-- Step congruence: two programs that agree on the instruction
    and syscall at the current pc, and on image geometry, take
    the same step. -/
theorem step_congr {p q : Prog} {s : State}
    (hinsn : p.insnAt s.pc = q.insnAt s.pc)
    (hsys : p.syscallAt s.pc = q.syscallAt s.pc)
    (htext : p.textOffset = q.textOffset)
    (himage : p.imageLen = q.imageLen)
    (hlen : p.textLen = q.textLen) :
    step p s = step q s := by
  unfold step
  rw [hinsn, hsys, htext, himage, hlen]

/-- Restriction lemma: if two programs agree at every pc of
    every state satisfying `P`, and `P` is preserved by running
    steps of `p`, then fuel-bounded execution agrees for any
    fuel from a `P` state. Instantiated with `p` the full
    program, `q` a `progOfSlice`, and `P` "pc inside the slice
    and the slice decodes the full text there", this is the
    statement that slice execution refines full execution
    while it stays in the slice. The instantiation for a
    concrete ELF slice is exercised (trace pcs, kernel decide
    prefix), not proved for all inputs. -/
theorem runFuel_congr {p q : Prog} (P : State → Prop)
    (htext : p.textOffset = q.textOffset)
    (himage : p.imageLen = q.imageLen)
    (hlen : p.textLen = q.textLen)
    (hagree : ∀ s, P s →
      p.insnAt s.pc = q.insnAt s.pc
        ∧ p.syscallAt s.pc = q.syscallAt s.pc)
    (hpres : ∀ s, P s → ∀ s',
      step p s = .running s' → P s') :
    ∀ (n : Nat) (s : State), P s →
      runFuel p n s = runFuel q n s := by
  intro n
  induction n with
  | zero => intro s _; rfl
  | succ n ih =>
      intro s hs
      have hstep : step p s = step q s :=
        step_congr (hagree s hs).1 (hagree s hs).2
          htext himage hlen
      show (match step p s with
            | .running s' => runFuel p n s'
            | o => o)
          = (match step q s with
            | .running s' => runFuel q n s'
            | o => o)
      rw [hstep]
      cases hq : step q s with
      | running s' =>
          exact ih s' (hpres s hs s' (by rw [hstep]; exact hq))
      | halted r0 s' => rfl
      | fault f s' => rfl

/-- The pc trace of a fuel-bounded execution, in the
    interpreter's trace format: the pc of every executed
    instruction, stopping early at a halt or fault. -/
def traceFuel (prog : Prog) : Nat → State → List Nat
  | 0, _ => []
  | n + 1, s =>
      s.pc :: match step prog s with
        | .running s' => traceFuel prog n s'
        | _ => []

theorem traceFuel_length_le (prog : Prog) :
    ∀ (n : Nat) (s : State),
      (traceFuel prog n s).length ≤ n := by
  intro n
  induction n with
  | zero => intro s; simp [traceFuel]
  | succ n ih =>
      intro s
      show (s.pc :: match step prog s with
          | .running s' => traceFuel prog n s'
          | _ => []).length ≤ n + 1
      cases hstep : step prog s with
      | running s' =>
          simp only [List.length_cons]
          have := ih s'
          omega
      | halted r0 s' => simp
      | fault f s' => simp

/-- The generated trace replays to exactly the fuel-bounded
    outcome: `traceFuel` and `replayTrace` agree, so a pc
    trace the replay checker accepts (the interpreter's trace
    format) and the trace this semantics generates are the
    same object, not two conventions. -/
theorem traceFuel_succ (prog : Prog) (n : Nat) (s : State) :
    traceFuel prog (n + 1) s
      = s.pc :: match step prog s with
          | .running s' => traceFuel prog n s'
          | _ => [] := rfl

theorem replayTrace_traceFuel (prog : Prog) :
    ∀ (n : Nat) (s : State),
      replayTrace prog s (traceFuel prog n s)
        = some (runFuel prog n s) := by
  intro n
  induction n with
  | zero => intro s; rfl
  | succ n ih =>
      intro s
      rw [traceFuel_succ]
      cases hstep : step prog s with
      | halted r0 s' =>
          have hrun : runFuel prog (n + 1) s
              = .halted r0 s' := by
            show (match step prog s with
                | .running s'' => runFuel prog n s''
                | o => o) = _
            rw [hstep]
          rw [hrun]
          simp [replayTrace, hstep]
      | fault f s' =>
          have hrun : runFuel prog (n + 1) s
              = .fault f s' := by
            show (match step prog s with
                | .running s'' => runFuel prog n s''
                | o => o) = _
            rw [hstep]
          rw [hrun]
          simp [replayTrace, hstep]
      | running s' =>
          cases n with
          | zero =>
              have hrun : runFuel prog (0 + 1) s
                  = .running s' := by
                show (match step prog s with
                    | .running s'' => runFuel prog 0 s''
                    | o => o) = _
                rw [hstep]
                rfl
              rw [hrun]
              simp [replayTrace, hstep, traceFuel]
          | succ m =>
              obtain ⟨qs, htf⟩ :
                  ∃ qs, traceFuel prog (m + 1) s'
                    = s'.pc :: qs :=
                ⟨_, traceFuel_succ prog m s'⟩
              show replayTrace prog s
                  (s.pc :: traceFuel prog (m + 1) s') = _
              rw [htf]
              simp only [replayTrace]
              show (match step prog s with
                  | .running s'' =>
                      replayTrace prog s'' (s'.pc :: qs)
                  | _ => none) = _
              rw [hstep]
              have hrun : runFuel prog (m + 1 + 1) s
                  = runFuel prog (m + 1) s' := by
                show (match step prog s with
                    | .running s'' =>
                        runFuel prog (m + 1) s''
                    | o => o) = _
                rw [hstep]
              rw [hrun]
              have := ih s'
              rw [htf] at this
              exact this

/-- One-pass execution returning the outcome and the pc
    trace together. The signed Memo paths run to roughly
    fifteen thousand steps, so kernel-deciding the outcome
    and the trace as two executions (`runFuel` and
    `traceFuel` separately, let alone a replay) pays the
    step cost two or three times; this is the same
    execution once, and the two theorems below tie its
    projections to `runFuel` and `traceFuel` exactly, so
    nothing about the convention changes. -/
def runTraceFuel (prog : Prog) :
    Nat → State → Outcome × List Nat
  | 0, s => (.running s, [])
  | n + 1, s =>
      match step prog s with
      | .running s' =>
          let r := runTraceFuel prog n s'
          (r.1, s.pc :: r.2)
      | o => (o, [s.pc])

theorem runTraceFuel_fst (prog : Prog) :
    ∀ (n : Nat) (s : State),
      (runTraceFuel prog n s).1 = runFuel prog n s := by
  intro n
  induction n with
  | zero => intro s; rfl
  | succ n ih =>
      intro s
      cases hstep : step prog s with
      | running s' =>
          simp [runTraceFuel, runFuel, hstep, ih s']
      | halted r0 s' =>
          simp [runTraceFuel, runFuel, hstep]
      | fault f s' =>
          simp [runTraceFuel, runFuel, hstep]

theorem runTraceFuel_snd (prog : Prog) :
    ∀ (n : Nat) (s : State),
      (runTraceFuel prog n s).2 = traceFuel prog n s := by
  intro n
  induction n with
  | zero => intro s; rfl
  | succ n ih =>
      intro s
      cases hstep : step prog s with
      | running s' =>
          simp [runTraceFuel, traceFuel, hstep, ih s']
      | halted r0 s' =>
          simp [runTraceFuel, traceFuel, hstep]
      | fault f s' =>
          simp [runTraceFuel, traceFuel, hstep]

/-- Pack a pc trace into one natural, least significant
    digit first: `p :: ps` packs to `p + base * pack ps`.
    A fifteen-thousand-pc trace as a list literal is fine
    for the elaborator but comparing it kernel-side walks
    the list; the packed form is one bignum literal, the
    same representation choice as the packed text. With
    every pc below `base` and the length pinned separately,
    packing is injective (`packTrace_inj`), so a decided
    packed equality plus a decided length and pc bound is
    exact trace equality, not a hash: no collision case
    exists to label. -/
def packTrace (base : Nat) : List Nat → Nat
  | [] => 0
  | p :: ps => p + base * packTrace base ps

theorem packTrace_inj {base : Nat} (hbase : 0 < base) :
    ∀ {l1 l2 : List Nat}, l1.length = l2.length →
      (∀ p ∈ l1, p < base) → (∀ p ∈ l2, p < base) →
      packTrace base l1 = packTrace base l2 → l1 = l2 := by
  intro l1
  induction l1 with
  | nil =>
      intro l2 hlen _ _ _
      cases l2 with
      | nil => rfl
      | cons q qs => simp at hlen
  | cons p ps ih =>
      intro l2 hlen hb1 hb2 hpack
      cases l2 with
      | nil => simp at hlen
      | cons q qs =>
          have hp : p < base := hb1 p (by simp)
          have hq : q < base := hb2 q (by simp)
          have hlen' : ps.length = qs.length := by
            simpa using hlen
          have hmod : p = q := by
            have h := congrArg (· % base) hpack
            simp only [packTrace] at h
            rw [Nat.add_mul_mod_self_left,
              Nat.add_mul_mod_self_left,
              Nat.mod_eq_of_lt hp, Nat.mod_eq_of_lt hq] at h
            exact h
          have hdiv :
              packTrace base ps = packTrace base qs := by
            have h := congrArg (· / base) hpack
            simp only [packTrace] at h
            rw [Nat.add_mul_div_left _ _ hbase,
              Nat.add_mul_div_left _ _ hbase,
              Nat.div_eq_of_lt hp, Nat.div_eq_of_lt hq] at h
            simpa using h
          have htail : ps = qs := ih hlen'
            (fun x hx => hb1 x (List.mem_cons_of_mem p hx))
            (fun x hx => hb2 x (List.mem_cons_of_mem q hx))
            hdiv
          rw [hmod, htail]

/-- Byte `off` of a little-endian packed byte string held as
    one natural number. Packing is a representation choice
    for kernel checking over a whole .text / image / input:
    a list literal of that size exhausts elaborator recursion,
    a hex natural does not, and shift-extract is exact. The
    theorems below state what the representation means; that
    a concrete packed literal is the pinned ELF's bytes is
    cross-checked by the decode census and trace agreement
    the receipt kernel-decides from the same literal, plus
    the Python-side hash pin. -/
def packedByte (packed off : Nat) : Nat :=
  (packed >>> (8 * off)) % 256

/-- The 8-byte slot at `pc` of packed .text. -/
def packedSlot (packed pc : Nat) : List Nat :=
  toBytes 8 ((packed >>> (64 * pc)) % 2 ^ 64)

theorem packedSlot_length (packed pc : Nat) :
    (packedSlot packed pc).length = 8 :=
  toBytes_length 8 _

/-- A program over a whole packed .text: `slotCount` slots
    from pc 0, syscall table by absolute pc. Outside the
    text there is no instruction, so execution faults
    `pcOutOfText` rather than continuing. This is the
    whole-text counterpart of `progOfSlice` (which starts at
    a base pc); the entrypoint is a state pc, not a base. -/
def progOfPacked (packed slotCount : Nat)
    (syscalls : List (Nat × Syscall))
    (textOffset imageLen textLen : Nat) : Prog where
  insnAt := fun pc =>
    if pc < slotCount then
      some (decodeSlot (packedSlot packed pc)
        (packedSlot packed (pc + 1)))
    else none
  syscallAt := fun pc => syscalls.lookup pc
  textOffset := textOffset
  imageLen := imageLen
  textLen := textLen

theorem progOfPacked_insnAt {packed slotCount pc : Nat}
    (syscalls : List (Nat × Syscall))
    (textOffset imageLen textLen : Nat) (h : pc < slotCount) :
    (progOfPacked packed slotCount syscalls textOffset
        imageLen textLen).insnAt pc
      = some (decodeSlot (packedSlot packed pc)
          (packedSlot packed (pc + 1))) := by
  simp [progOfPacked, h]

theorem progOfPacked_insnAt_none {packed slotCount pc : Nat}
    (syscalls : List (Nat × Syscall))
    (textOffset imageLen textLen : Nat)
    (h : slotCount ≤ pc) :
    (progOfPacked packed slotCount syscalls textOffset
        imageLen textLen).insnAt pc = none := by
  simp [progOfPacked, Nat.not_lt.mpr h]

theorem progOfPacked_syscallAt (packed slotCount : Nat)
    (syscalls : List (Nat × Syscall))
    (textOffset imageLen textLen pc : Nat) :
    (progOfPacked packed slotCount syscalls textOffset
        imageLen textLen).syscallAt pc
      = syscalls.lookup pc := rfl

/-- Decode packed .text at instruction starts from `pc`,
    fuel-bounded; an lddw consumes its second slot. The
    packed counterpart of `decodeSlots`. -/
def decodePackedFuel (packed slotCount : Nat) :
    Nat → Nat → List Insn
  | 0, _ => []
  | n + 1, pc =>
      if pc < slotCount then
        decodeSlot (packedSlot packed pc)
            (packedSlot packed (pc + 1))
          :: decodePackedFuel packed slotCount n
              (pc + if byteAt (packedSlot packed pc) 0
                      = 0x18 then 2 else 1)
      else []

def decodePacked (packed slotCount : Nat) : List Insn :=
  decodePackedFuel packed slotCount slotCount 0

/-- Whole-text checker: every instruction start in the
    packed text decodes inside the modelled subset. -/
def allSupportedPacked (packed slotCount : Nat) : Bool :=
  (decodePacked packed slotCount).all isSupported

theorem allSupportedPacked_sound {packed slotCount : Nat}
    (h : allSupportedPacked packed slotCount = true)
    {insn : Insn} (hmem : insn ∈ decodePacked packed slotCount) :
    isSupported insn = true := by
  unfold allSupportedPacked at h
  rw [List.all_eq_true] at h
  exact h insn hmem

theorem decodePackedFuel_length_le (packed slotCount : Nat) :
    ∀ (n pc : Nat),
      (decodePackedFuel packed slotCount n pc).length ≤ n := by
  intro n
  induction n with
  | zero => intro pc; simp [decodePackedFuel]
  | succ n ih =>
      intro pc
      show (if pc < slotCount then
            decodeSlot (packedSlot packed pc)
                (packedSlot packed (pc + 1))
              :: decodePackedFuel packed slotCount n _
            else []).length ≤ n + 1
      split
      · simp only [List.length_cons]
        have := ih (pc + if byteAt (packedSlot packed pc) 0
            = 0x18 then 2 else 1)
        omega
      · simp

/-- Instruction-kind code for a decode census: 0 alu,
    1 jump, 2 load, 3 storeImm, 4 storeReg, 5 lddw,
    6 callImm, 7 callx, 8 exit, 9 unsupported. -/
def insnKind : Insn → Nat
  | .alu _ _ _ _ _ _ => 0
  | .jump _ _ _ _ _ _ => 1
  | .load _ _ _ _ => 2
  | .storeImm _ _ _ _ => 3
  | .storeReg _ _ _ _ => 4
  | .lddw _ _ => 5
  | .callImm _ => 6
  | .callx _ => 7
  | .exit => 8
  | .unsupported _ => 9

def kindCounts (insns : List Insn) : List Nat :=
  (List.range 10).map fun k =>
    (insns.filter fun insn => insnKind insn = k).length

theorem kindCounts_length (insns : List Insn) :
    (kindCounts insns).length = 10 := by
  simp [kindCounts]

/-- One-pass whole-text census: all-supported flag, decoded
    length and kind counts from a single decode walk, so a
    kernel check decides the three facts together. -/
def packedCensus (packed slotCount : Nat) :
    Bool × Nat × List Nat :=
  let insns := decodePacked packed slotCount
  (insns.all isSupported, insns.length, kindCounts insns)

theorem packedCensus_fst (packed slotCount : Nat) :
    (packedCensus packed slotCount).1
      = allSupportedPacked packed slotCount := rfl

theorem packedCensus_length (packed slotCount : Nat) :
    (packedCensus packed slotCount).2.1
      = (decodePacked packed slotCount).length := rfl

theorem packedCensus_kinds (packed slotCount : Nat) :
    (packedCensus packed slotCount).2.2
      = kindCounts (decodePacked packed slotCount) := rfl

/-- Initial memory from packed image and input bytes: image
    at `programBase`, input at `inputBase`, zero elsewhere
    (stack and heap start zeroed, as in the interpreter). -/
def packedMem (image input imageLen inputLen : Nat) :
    Nat → Nat :=
  fun a =>
    if programBase ≤ a ∧ a < programBase + imageLen then
      packedByte image (a - programBase)
    else if inputBase ≤ a ∧ a < inputBase + inputLen then
      packedByte input (a - inputBase)
    else 0

theorem packedMem_image {image input imageLen inputLen a : Nat}
    (h1 : programBase ≤ a) (h2 : a < programBase + imageLen) :
    packedMem image input imageLen inputLen a
      = packedByte image (a - programBase) := by
  simp [packedMem, h1, h2]

theorem packedMem_input {image input imageLen inputLen a : Nat}
    (himg : ¬ (programBase ≤ a ∧ a < programBase + imageLen))
    (h1 : inputBase ≤ a) (h2 : a < inputBase + inputLen) :
    packedMem image input imageLen inputLen a
      = packedByte input (a - inputBase) := by
  simp [packedMem, himg, h1, h2]

theorem packedMem_zero {image input imageLen inputLen a : Nat}
    (himg : ¬ (programBase ≤ a ∧ a < programBase + imageLen))
    (hin : ¬ (inputBase ≤ a ∧ a < inputBase + inputLen)) :
    packedMem image input imageLen inputLen a = 0 := by
  simp [packedMem, himg, hin]



/- Kernel-executable representation of the same semantics.
    The packed whole-text form decides the 565-step unsigned
    execution, but a signed Memo execution is roughly fifteen
    thousand steps: kernel reduction over function-valued
    registers/memory and 58-75 KB packed naturals retains
    gigabytes before it finishes (measured: the signed-valid
    execution OOMs the kernel checker, and even 1,000 steps
    of it take ~45 s of kernel time). This layer is the same
    step function over data-only state -- registers as an
    11-element list, memory writes as an overlay entry list
    over a paged initial memory, text as paged packed slots
    -- and the simulation theorems below prove it step-,
    outcome- and trace-equivalent to `step` / `runFuel` /
    `traceFuel` above. Kernel-deciding a signed execution
    here, in checkpointed chunks, therefore decides it in
    the semantics model; the chunking and the paged literal
    encoding are representation choices, labelled in the
    receipt, not new semantics. -/

/-- Paged byte read: pageSize-byte pages packed as naturals. -/
def pagedByte (pages : List Nat) (pageSize off : Nat) : Nat :=
  packedByte (pages.getD (off / pageSize) 0) (off % pageSize)

/-- Paged slot read: slotsPerPage 8-byte slots per page. -/
def pagedSlot (pages : List Nat) (slotsPerPage pc : Nat) :
    List Nat :=
  toBytes 8 ((pages.getD (pc / slotsPerPage) 0
    >>> (64 * (pc % slotsPerPage))) % 2 ^ 64)

structure FProg where
  textPages : List Nat
  slotsPerPage : Nat
  slotCount : Nat
  syscalls : List (Nat × Syscall)
  textOffset : Nat
  imageLen : Nat
  textLen : Nat

def fInsnAt (fp : FProg) (pc : Nat) : Option Insn :=
  if pc < fp.slotCount then
    some (decodeSlot (pagedSlot fp.textPages fp.slotsPerPage pc)
      (pagedSlot fp.textPages fp.slotsPerPage (pc + 1)))
  else none

def fSyscallAt : List (Nat × Syscall) → Nat → Option Syscall
  | [], _ => none
  | (p, sys) :: rest, pc =>
      if p = pc then some sys else fSyscallAt rest pc

/-- One overlay write entry: address, size, bytes. -/
abbrev FEntry := Nat × Nat × List Nat

/-- Overlay writes bucketed by 4 GiB region index, newest
    entry first in each bucket. -/
abbrev FWrites := List FEntry

def fScanEntries (entries : List FEntry) (fallback : Nat)
    (addr : Nat) : Nat :=
  match entries with
  | [] => fallback
  | (a, sz, bs) :: rest =>
      if a ≤ addr && addr < a + sz then
        (bs.getD (addr - a) 0) % 256
      else fScanEntries rest fallback addr

def fMemByte (entries : FWrites) (base : Nat → Nat)
    (addr : Nat) : Nat :=
  fScanEntries entries (base addr) addr

def fInsertWrite (entries : FWrites) (addr : Nat)
    (bs : List Nat) : FWrites :=
  (addr, bs.length, bs) :: entries

structure FState where
  regs : List Nat
  pc : Nat
  stack : List Frame
  writes : FWrites
  baseMem : Nat → Nat
  regions : List Region
  logs : List (List Nat)
  returnData : List Nat

inductive FOutcome where
  | running (s : FState)
  | halted (r0 : Nat) (s : FState)
  | fault (f : Fault) (s : FState)

def fReg (s : FState) (i : Nat) : Nat := s.regs.getD i 0

def fSetReg (s : FState) (i v : Nat) : FState :=
  { s with regs := s.regs.set i v }

def fMem (s : FState) : Nat → Nat :=
  fun addr => fMemByte s.writes s.baseMem addr

def fLoadStep (s : FState) (size dst addr : Nat) : FOutcome :=
  if accessOk s.regions addr size false then
    .running { fSetReg s dst (readBytes (fMem s) addr size) with
      pc := s.pc + 1 }
  else .fault (.unmappedRead addr size) s

def fStoreStep (s : FState) (size addr value : Nat) : FOutcome :=
  if accessOk s.regions addr size true then
    .running { s with
      writes := fInsertWrite s.writes addr (toBytes size value)
      pc := s.pc + 1 }
  else if accessOk s.regions addr size false then
    .fault (.roWrite addr) s
  else .fault (.unmappedWrite addr size) s

def fWriteBytes (s : FState) (addr : Nat) (bs : List Nat) :
    FState :=
  { s with writes := fInsertWrite s.writes addr bs }

def fSyscallStep (s : FState) (sys : Syscall) : FOutcome :=
  let next (s' : FState) : FOutcome :=
    .running { s' with pc := s.pc + 1 }
  match sys with
  | .abort => .fault .abort s
  | .unknown hash => .fault (.unknownSyscall hash) s
  | .log =>
      if accessOk s.regions (fReg s 1) (fReg s 2) false then
        next (fSetReg { s with
          logs := s.logs ++ [readList (fMem s) (fReg s 1)
            (fReg s 2)] } 0 0)
      else .fault (.unmappedRead (fReg s 1) (fReg s 2)) s
  | .log64 =>
      next (fSetReg { s with
        logs := s.logs ++ [[fReg s 1, fReg s 2, fReg s 3,
          fReg s 4, fReg s 5]] } 0 0)
  | .logPubkey =>
      if accessOk s.regions (fReg s 1) 32 false then
        next (fSetReg { s with
          logs := s.logs ++ [readList (fMem s) (fReg s 1) 32] }
          0 0)
      else .fault (.unmappedRead (fReg s 1) 32) s
  | .memcpy | .memmove =>
      if accessOk s.regions (fReg s 2) (fReg s 3) false
          && accessOk s.regions (fReg s 1) (fReg s 3) true then
        next (fSetReg (fWriteBytes s (fReg s 1)
            (readList (fMem s) (fReg s 2) (fReg s 3)))
          0 (fReg s 1))
      else .fault (.unmappedWrite (fReg s 1) (fReg s 3)) s
  | .memset =>
      if accessOk s.regions (fReg s 1) (fReg s 3) true then
        next (fSetReg (fWriteBytes s (fReg s 1)
            (List.replicate (fReg s 3) (fReg s 2 % 256)))
          0 (fReg s 1))
      else .fault (.unmappedWrite (fReg s 1) (fReg s 3)) s
  | .memcmp =>
      if accessOk s.regions (fReg s 1) (fReg s 3) false
          && accessOk s.regions (fReg s 2) (fReg s 3) false then
        let a := readList (fMem s) (fReg s 1) (fReg s 3)
        let b := readList (fMem s) (fReg s 2) (fReg s 3)
        next (fSetReg s 0
          (if a = b then 0 else if b < a then 1 else mask64))
      else .fault (.unmappedRead (fReg s 1) (fReg s 3)) s
  | .setReturnData =>
      if accessOk s.regions (fReg s 1) (fReg s 2) false then
        next (fSetReg { s with
          returnData := readList (fMem s) (fReg s 1)
            (fReg s 2) } 0 0)
      else .fault (.unmappedRead (fReg s 1) (fReg s 2)) s
  | .getReturnData =>
      let take := min (fReg s 2) s.returnData.length
      if accessOk s.regions (fReg s 1) take true then
        next (fSetReg (fWriteBytes s (fReg s 1)
            (s.returnData.take take))
          0 s.returnData.length)
      else .fault (.unmappedWrite (fReg s 1) take) s

def fCallTo (s : FState) (target : Nat) : FOutcome :=
  if maxCallDepth ≤ s.stack.length then .fault .callDepth s
  else
    let frame : Frame := {
      retPc := s.pc + 1
      saved6 := fReg s 6
      saved7 := fReg s 7
      saved8 := fReg s 8
      saved9 := fReg s 9
      saved10 := fReg s 10 }
    .running { fSetReg s 10
        (fReg s 10 + stackFrame + stackGap) with
      pc := target
      stack := frame :: s.stack }

def fStep (fp : FProg) (s : FState) : FOutcome :=
  match fInsnAt fp s.pc with
  | none => .fault (.pcOutOfText s.pc) s
  | some insn =>
    match insn with
    | .unsupported op => .fault (.unsupportedOpcode op) s
    | .exit =>
        match s.stack with
        | [] => .halted (fReg s 0) s
        | frame :: rest =>
            let s1 := fSetReg s 6 frame.saved6
            let s2 := fSetReg s1 7 frame.saved7
            let s3 := fSetReg s2 8 frame.saved8
            let s4 := fSetReg s3 9 frame.saved9
            let s5 := fSetReg s4 10 frame.saved10
            .running { s5 with pc := frame.retPc, stack := rest }
    | .alu wide code dst src imm useReg =>
        if code = 8 then
          let mask := if wide then mask64 else mask32
          .running { fSetReg s dst
              ((mask + 1 - fReg s dst % (mask + 1))
                % (mask + 1)) with pc := s.pc + 1 }
        else
          let operand := if useReg then fReg s src else u64 imm
          match aluOp wide code (fReg s dst) operand with
          | none => .fault (.unsupportedAlu code) s
          | some value =>
              let mask := if wide then mask64 else mask32
              .running { fSetReg s dst (value % (mask + 1)) with
                pc := s.pc + 1 }
    | .jump code dst src imm off useReg =>
        let operand := if useReg then fReg s src else u64 imm
        match jumpTaken code (fReg s dst) operand with
        | none => .fault (.unsupportedJump code) s
        | some false => .running { s with pc := s.pc + 1 }
        | some true =>
            match relPc s.pc off with
            | none => .fault .badJump s
            | some target => .running { s with pc := target }
    | .load size dst src off =>
        fLoadStep s size dst ((fReg s src : Int) + off).toNat
    | .storeImm size dst off imm =>
        fStoreStep s size ((fReg s dst : Int) + off).toNat
          (u64 imm)
    | .storeReg size dst src off =>
        fStoreStep s size ((fReg s dst : Int) + off).toNat
          (fReg s src)
    | .lddw dst imm64 =>
        .running { fSetReg s dst (imm64 % 2 ^ 64) with
          pc := s.pc + 2 }
    | .callImm imm =>
        match fSyscallAt fp.syscalls s.pc with
        | some sys => fSyscallStep s sys
        | none =>
            match relPc s.pc imm with
            | none => .fault .badJump s
            | some target => fCallTo s target
    | .callx reg =>
        let target := fReg s reg
        if programBase ≤ target
            ∧ target < programBase + fp.imageLen then
          fCallTo s ((target - programBase - fp.textOffset) / 8)
        else if target < fp.textLen then
          fCallTo s (target / 8)
        else .fault (.badCallx target) s

def runFastTraceFuel (fp : FProg) :
    Nat → FState → FOutcome × List Nat
  | 0, s => (.running s, [])
  | n + 1, s =>
      match fStep fp s with
      | .running s' =>
          let r := runFastTraceFuel fp n s'
          (r.1, s.pc :: r.2)
      | o => (o, [s.pc])

/-- Paged initial memory: image pages at programBase, input
    pages at inputBase, zero elsewhere. -/
def pagedMem (imagePages inputPages : List Nat)
    (pageSize imageLen inputLen : Nat) : Nat → Nat :=
  fun a =>
    if programBase ≤ a && a < programBase + imageLen then
      pagedByte imagePages pageSize (a - programBase)
    else if inputBase ≤ a && a < inputBase + inputLen then
      pagedByte inputPages pageSize (a - inputBase)
    else 0

def fInitState (imageLen inputLen : Nat) (baseMem : Nat → Nat)
    (entryPc : Nat) : FState where
  regs := [0, inputBase, 0, 0, 0, 0, 0, 0, 0, 0,
    stackBase + stackFrame]
  pc := entryPc
  stack := []
  writes := []
  baseMem := baseMem
  regions := [
    (programBase, imageLen, false),
    (stackBase,
      stackFrame + maxCallDepth * (stackFrame + stackGap), true),
    (heapBase, heapSize, true),
    (inputBase, inputLen, true)]
  logs := []
  returnData := []

/-- Abstraction of a fast program into the semantics `Prog`:
    same instruction decode, syscall table and geometry. -/
def absProg (fp : FProg) : Prog where
  insnAt := fInsnAt fp
  syscallAt := fSyscallAt fp.syscalls
  textOffset := fp.textOffset
  imageLen := fp.imageLen
  textLen := fp.textLen

/-- Abstraction of a fast state into the semantics `State`:
    registers read by list index, memory is the overlay
    scan over the paged base memory. -/
def absState (s : FState) : State where
  regs := fun i => fReg s i
  pc := s.pc
  stack := s.stack
  mem := fMem s
  regions := s.regions
  logs := s.logs
  returnData := s.returnData

def absOutcome : FOutcome → Outcome
  | .running s => .running (absState s)
  | .halted r0 s => .halted r0 (absState s)
  | .fault f s => .fault f (absState s)

theorem getD_set (regs : List Nat) (i v j : Nat)
    (hi : i < regs.length) :
    (regs.set i v).getD j 0
      = if j = i then v else regs.getD j 0 := by
  induction regs generalizing i j with
  | nil => simp at hi
  | cons x xs ih =>
      cases i with
      | zero =>
          cases j with
          | zero => simp [List.set, List.getD]
          | succ j => simp [List.set, List.getD]
      | succ i =>
          cases j with
          | zero => simp [List.set, List.getD]
          | succ j =>
              have hi' : i < xs.length := by
                simpa using hi
              have h := ih i j hi'
              simp only [List.set, List.getD,
                List.getElem?_cons_succ] at h ⊢
              by_cases hji : j = i <;> simp [hji] at h ⊢
                <;> exact h

theorem absState_fSetReg {s : FState} {i v : Nat}
    (hlen : s.regs.length = 11) (hi : i < 11) :
    absState (fSetReg s i v) = setReg (absState s) i v := by
  have hi' : i < s.regs.length := by omega
  unfold absState fSetReg setReg fReg
  congr 1
  funext j
  exact getD_set s.regs i v j hi'

theorem writeBytes_pointwise (mem : Nat → Nat) (a : Nat)
    (bs : List Nat) (addr : Nat) :
    writeBytes mem a bs addr
      = if a ≤ addr ∧ addr < a + bs.length then
          (bs.getD (addr - a) 0) % 256
        else mem addr := by
  induction bs generalizing a with
  | nil =>
      have h : ¬ (a ≤ addr ∧ addr < a + ([] : List Nat).length) := by
        simp
      rw [ite_eq_right h]
      simp [writeBytes]
  | cons b rest ih =>
      by_cases haddr : addr = a
      · subst haddr
        simp [writeBytes, List.getD]
      · have h1 : writeBytes mem a (b :: rest) addr
            = writeBytes mem (a + 1) rest addr := by
          simp [writeBytes, haddr]
        rw [h1, ih (a + 1)]
        by_cases hrange : a ≤ addr ∧ addr < a + (b :: rest).length
        · have hrange' : a + 1 ≤ addr
              ∧ addr < a + 1 + rest.length := by
            simp only [List.length_cons] at hrange
            omega
          rw [ite_eq_left hrange, ite_eq_left hrange']
          have hidx : addr - a = (addr - (a + 1)) + 1 := by
            omega
          rw [hidx]
          simp [List.getD]
        · have hrange' : ¬ (a + 1 ≤ addr
              ∧ addr < a + 1 + rest.length) := by
            intro h
            apply hrange
            simp only [List.length_cons]
            omega
          rw [ite_eq_right hrange, ite_eq_right hrange']

/-- Overlay insert is exactly a semantics memory write. -/
theorem fMem_fWriteBytes (s : FState) (addr : Nat)
    (bs : List Nat) :
    fMem (fWriteBytes s addr bs)
      = writeBytes (fMem s) addr bs := by
  funext a
  unfold fMem fWriteBytes fInsertWrite fMemByte
  rw [writeBytes_pointwise]
  simp only [fScanEntries]
  by_cases h : addr ≤ a ∧ a < addr + bs.length
  · rw [ite_eq_left h]
    have hb : (addr ≤ a && a < addr + bs.length) = true := by
      simp [h]
    rw [hb]
    rfl
  · rw [ite_eq_right h]
    have hb : (addr ≤ a && a < addr + bs.length) = false := by
      by_cases h1 : addr ≤ a <;> by_cases h2 : a < addr + bs.length
      · exact absurd ⟨h1, h2⟩ h
      · simp [h2]
      · simp [h1]
      · simp [h1]
    rw [hb]
    rfl

theorem fMem_fSetReg (s : FState) (i v : Nat) :
    fMem (fSetReg s i v) = fMem s := rfl

theorem fMem_insertWrite (s : FState) (addr : Nat)
    (bs : List Nat) :
    fMem { s with writes := fInsertWrite s.writes addr bs }
      = writeBytes (fMem s) addr bs :=
  fMem_fWriteBytes s addr bs

theorem absState_fWriteBytes (s : FState) (addr : Nat)
    (bs : List Nat) :
    absState (fWriteBytes s addr bs)
      = { absState s with
          mem := writeBytes (absState s).mem addr bs } := by
  unfold absState
  congr 1
  exact fMem_fWriteBytes s addr bs


theorem absState_regions (s : FState) :
    (absState s).regions = s.regions := rfl

theorem absState_pc (s : FState) : (absState s).pc = s.pc := rfl

theorem absState_stack (s : FState) :
    (absState s).stack = s.stack := rfl

theorem absState_mem (s : FState) :
    (absState s).mem = fMem s := rfl

theorem absState_regs (s : FState) (i : Nat) :
    (absState s).regs i = fReg s i := rfl

theorem absState_logs (s : FState) :
    (absState s).logs = s.logs := rfl

theorem absState_returnData (s : FState) :
    (absState s).returnData = s.returnData := rfl

theorem absState_pc_update (s : FState) (p : Nat) :
    absState { s with pc := p } = { absState s with pc := p } :=
  rfl

theorem absState_pc_stack_update (s : FState) (p : Nat)
    (st : List Frame) :
    absState { s with pc := p, stack := st }
      = { absState s with pc := p, stack := st } := rfl

theorem absState_logs_update (s : FState)
    (logs : List (List Nat)) :
    absState { s with logs := logs }
      = { absState s with logs := logs } := rfl

theorem absState_returnData_update (s : FState)
    (rd : List Nat) :
    absState { s with returnData := rd }
      = { absState s with returnData := rd } := rfl

theorem absState_insertWrite (s : FState) (addr : Nat)
    (bs : List Nat) :
    absState { s with writes := fInsertWrite s.writes addr bs }
      = { absState s with
          mem := writeBytes (absState s).mem addr bs } := by
  show absState (fWriteBytes s addr bs) = _
  exact absState_fWriteBytes s addr bs

theorem absState_insertWrite_pc (s : FState) (addr : Nat)
    (bs : List Nat) (p : Nat) :
    absState { s with
        writes := fInsertWrite s.writes addr bs, pc := p }
      = { absState s with
          mem := writeBytes (absState s).mem addr bs,
          pc := p } := by
  show absState { fWriteBytes s addr bs with pc := p } = _
  rw [absState_pc_update, absState_fWriteBytes]

theorem fLoadStep_abs {s : FState} {size dst addr : Nat}
    (hlen : s.regs.length = 11) (hdst : dst < 11) :
    loadStep (absState s) size dst addr
      = absOutcome (fLoadStep s size dst addr) := by
  unfold loadStep fLoadStep
  simp only [absState_regions, absState_pc, absState_mem]
  split <;> simp_all [absOutcome, absState_pc_update,
    absState_fSetReg, hlen, hdst]

theorem fStoreStep_abs {s : FState} {size addr value : Nat} :
    storeStep (absState s) size addr value
      = absOutcome (fStoreStep s size addr value) := by
  unfold storeStep fStoreStep
  simp only [absState_regions, absState_pc, absState_mem]
  by_cases h : accessOk s.regions addr size true = true
  · simp [h, absOutcome, absState_insertWrite_pc, absState_mem,
      absState_regions]
  · by_cases h2 : accessOk s.regions addr size false = true
    · simp [h, h2, absOutcome]
    · simp [h, h2, absOutcome]

theorem fSyscallStep_abs {s : FState} {sys : Syscall}
    (hlen : s.regs.length = 11) :
    syscallStep (absState s) sys
      = absOutcome (fSyscallStep s sys) := by
  cases sys <;>
    unfold syscallStep fSyscallStep <;>
    simp only [absState_regions, absState_pc, absState_mem,
      absState_regs, absState_logs, absState_returnData] <;>
    (try split) <;>
    simp_all [absOutcome, absState_pc_update,
      absState_logs_update, absState_returnData_update,
      absState_fSetReg, absState_fWriteBytes,
      absState_insertWrite, absState_logs,
      absState_returnData, absState_pc, absState_mem,
      absState_regions, absState_stack, hlen] <;>
    simp [getD_set, fMem_insertWrite, hlen, setReg, absState,
      fSetReg, fWriteBytes, fMem, fReg] <;>
    refine ⟨?_, ?_⟩ <;>
    first
      | (funext j
         exact (getD_set s.regs 0 _ j (by omega)).symm)
      | (show writeBytes (fMem s) _ _
            = fMem (fSetReg (fWriteBytes s _ _) 0 _)
         rw [fMem_fSetReg, fMem_fWriteBytes])

theorem fCallTo_abs {s : FState} {target : Nat}
    (hlen : s.regs.length = 11) :
    callTo (absState s) target
      = absOutcome (fCallTo s target) := by
  unfold callTo fCallTo
  simp only [absState_stack, absState_pc, absState_regs]
  by_cases h : maxCallDepth ≤ s.stack.length
  · simp [h, absOutcome]
  · simp only [h, ite_false, absOutcome,
      absState_pc_stack_update,
      absState_fSetReg hlen (by omega : (10 : Nat) < 11)]

/-- Destination-register bound the simulation needs: the
    semantics register file is a function (any index
    writes), the fast one is an 11-element list. Decoded
    Memo instructions satisfy it (dst nibble of an executed
    instruction is a real register); the receipt checks it
    over the whole decoded text. -/
def insnDstOk : Insn → Prop
  | .alu _ _ dst _ _ _ => dst < 11
  | .load _ dst _ _ => dst < 11
  | .lddw dst _ => dst < 11
  | _ => True

theorem absProg_insnAt (fp : FProg) :
    (absProg fp).insnAt = fInsnAt fp := rfl

theorem absProg_syscallAt (fp : FProg) :
    (absProg fp).syscallAt = fSyscallAt fp.syscalls := rfl

theorem absProg_textOffset (fp : FProg) :
    (absProg fp).textOffset = fp.textOffset := rfl

theorem absProg_imageLen (fp : FProg) :
    (absProg fp).imageLen = fp.imageLen := rfl

theorem absProg_textLen (fp : FProg) :
    (absProg fp).textLen = fp.textLen := rfl

theorem fSetReg_regs_length (s : FState) (i v : Nat) :
    (fSetReg s i v).regs.length = s.regs.length :=
  List.length_set

theorem fStep_abs {fp : FProg} {s : FState}
    (hlen : s.regs.length = 11)
    (hdst : ∀ insn, fInsnAt fp s.pc = some insn
      → insnDstOk insn) :
    step (absProg fp) (absState s)
      = absOutcome (fStep fp s) := by
  unfold step fStep
  simp only [absProg_insnAt, absProg_syscallAt,
    absProg_textOffset, absProg_imageLen, absProg_textLen,
    absState_pc, absState_stack, absState_regs]
  cases hinsn : fInsnAt fp s.pc with
  | none => rfl
  | some insn =>
      have hok := hdst insn hinsn
      cases insn with
      | unsupported op => rfl
      | exit =>
          cases hstack : s.stack with
          | nil => rfl
          | cons frame rest =>
              simp only [absState_stack, hstack]
              simp [absOutcome, absState_pc_stack_update,
                absState_fSetReg, fSetReg_regs_length, hlen]
      | alu wide code dst src imm useReg =>
          have hdst' : dst < 11 := hok
          by_cases hcode : code = 8
          · simp [hcode, absOutcome, absState_pc_update,
              absState_fSetReg, hlen, hdst', absState_regs]
          · simp only [hcode, ite_false, absState_regs]
            cases hmatch : aluOp wide code (fReg s dst)
                (if useReg then fReg s src else u64 imm) with
            | none => rfl
            | some value =>
                simp [absOutcome, absState_pc_update,
                  absState_fSetReg, hlen, hdst']
      | jump code dst src imm off useReg =>
          simp only [absState_regs]
          cases hmatch : jumpTaken code (fReg s dst)
              (if useReg then fReg s src else u64 imm) with
          | none => rfl
          | some taken =>
              cases taken with
              | false =>
                  simp [absOutcome, absState_pc_update, absState_stack]
              | true =>
                  cases hrel : relPc s.pc off with
                  | none => rfl
                  | some target =>
                      simp [absOutcome, absState_pc_update,
                        absState_stack]
      | load size dst src off =>
          have hdst' : dst < 11 := hok
          simp only [absState_regs]
          exact fLoadStep_abs hlen hdst'
      | storeImm size dst off imm =>
          simp only [absState_regs]
          exact fStoreStep_abs
      | storeReg size dst src off =>
          simp only [absState_regs]
          exact fStoreStep_abs
      | lddw dst imm64 =>
          have hdst' : dst < 11 := hok
          simp [absOutcome, absState_pc_update,
            absState_fSetReg, hlen, hdst']
      | callImm imm =>
          dsimp only
          cases hsys : fSyscallAt fp.syscalls s.pc with
          | some sys => exact fSyscallStep_abs hlen
          | none =>
              cases hrel : relPc s.pc imm with
              | none => rfl
              | some target => exact fCallTo_abs hlen
      | callx reg =>
          simp only [absState_regs]
          by_cases h1 : programBase ≤ fReg s reg
              ∧ fReg s reg < programBase + fp.imageLen
          · simp [h1, fCallTo_abs hlen]
          · by_cases h2 : fReg s reg < fp.textLen
            · simp [h1, h2, fCallTo_abs hlen]
            · simp [h1, h2, absOutcome]

/-- Fast steps preserve the register-list length, so the
    simulation invariant carries across a run. -/
theorem fStep_regs_length {fp : FProg} {s s' : FState}
    (h : fStep fp s = .running s') :
    s'.regs.length = s.regs.length := by
  unfold fStep at h
  cases hinsn : fInsnAt fp s.pc with
  | none => simp [hinsn] at h
  | some insn =>
      cases insn <;>
        simp only [hinsn] at h <;>
        (try simp only [fLoadStep, fStoreStep, fSyscallStep,
            fCallTo] at h) <;>
        (try split at h) <;>
        (try simp_all [fSetReg, fWriteBytes,
            List.length_set]) <;>
        (try split at h) <;>
        (try cases h) <;>
        (try split at h) <;>
        (try cases h) <;>
        simp_all [fSetReg, List.length_set]


/-- One-pass fast execution is the semantics execution:
    outcome and pc trace agree with `runFuel` / `traceFuel`
    on the abstracted program and state, given the
    register-length invariant and the destination bound on
    every instruction the program can present. -/
theorem runFastTraceFuel_abs {fp : FProg}
    (hdst : ∀ pc insn, fInsnAt fp pc = some insn
      → insnDstOk insn) :
    ∀ (n : Nat) (s : FState), s.regs.length = 11 →
      absOutcome (runFastTraceFuel fp n s).1
        = runFuel (absProg fp) n (absState s)
      ∧ (runFastTraceFuel fp n s).2
        = traceFuel (absProg fp) n (absState s) := by
  intro n
  induction n with
  | zero => intro s _; exact ⟨rfl, rfl⟩
  | succ n ih =>
      intro s hlen
      have hstep := fStep_abs hlen (hdst s.pc)
      cases hfast : fStep fp s with
      | running s' =>
          have hlen' : s'.regs.length = 11 := by
            have := fStep_regs_length hfast
            omega
          obtain ⟨hout, htrace⟩ := ih s' hlen'
          have hrun : runFuel (absProg fp) (n + 1) (absState s)
              = runFuel (absProg fp) n (absState s') := by
            show (match step (absProg fp) (absState s) with
                  | .running s'' =>
                      runFuel (absProg fp) n s''
                  | o => o) = _
            rw [hstep, hfast]
            rfl
          have htr : traceFuel (absProg fp) (n + 1)
                (absState s)
              = s.pc :: traceFuel (absProg fp) n
                  (absState s') := by
            rw [traceFuel_succ, hstep, hfast]
            rfl
          simp only [runFastTraceFuel, hfast]
          constructor
          · show absOutcome (runFastTraceFuel fp n s').1 = _
            rw [hout, hrun]
          · show s.pc :: (runFastTraceFuel fp n s').2 = _
            rw [htrace, htr]
      | halted r0 s' =>
          have hrun : runFuel (absProg fp) (n + 1) (absState s)
              = .halted r0 (absState s') := by
            show (match step (absProg fp) (absState s) with
                  | .running s'' =>
                      runFuel (absProg fp) n s''
                  | o => o) = _
            rw [hstep, hfast]
            rfl
          have htr : traceFuel (absProg fp) (n + 1)
                (absState s) = [s.pc] := by
            rw [traceFuel_succ, hstep, hfast]
            rfl
          simp only [runFastTraceFuel, hfast, absOutcome]
          exact ⟨hrun.symm, htr.symm⟩
      | fault f s' =>
          have hrun : runFuel (absProg fp) (n + 1) (absState s)
              = .fault f (absState s') := by
            show (match step (absProg fp) (absState s) with
                  | .running s'' =>
                      runFuel (absProg fp) n s''
                  | o => o) = _
            rw [hstep, hfast]
            rfl
          have htr : traceFuel (absProg fp) (n + 1)
                (absState s) = [s.pc] := by
            rw [traceFuel_succ, hstep, hfast]
            rfl
          simp only [runFastTraceFuel, hfast, absOutcome]
          exact ⟨hrun.symm, htr.symm⟩

/-- Boolean form of the destination-register bound, so a
    whole paged text can be kernel-decided against it
    instead of the bound being checked only in Python. -/
def insnDstOkBool : Insn → Bool
  | .alu _ _ dst _ _ _ => dst < 11
  | .load _ dst _ _ => dst < 11
  | .lddw dst _ => dst < 11
  | _ => true

theorem insnDstOkBool_iff {insn : Insn} :
    insnDstOkBool insn = true ↔ insnDstOk insn := by
  cases insn <;> simp [insnDstOkBool, insnDstOk]

/-- Destination-bound scan over `n` consecutive slot pcs
    starting at `pc`, decoding each slot exactly as
    `fInsnAt` presents it. Every slot is scanned, including
    the second slot of an lddw: a jump into that slot would
    present its bytes as an instruction, so the bound the
    simulation needs is over all slots, not only over
    instruction starts. -/
def fDstBoundFuel (fp : FProg) : Nat → Nat → Bool
  | 0, _ => true
  | n + 1, pc =>
      (match fInsnAt fp pc with
       | some insn => insnDstOkBool insn
       | none => true)
        && fDstBoundFuel fp n (pc + 1)

/-- Whole-text destination-bound checker: scan every slot
    pc of the paged text. -/
def fDstBoundOk (fp : FProg) : Bool :=
  fDstBoundFuel fp fp.slotCount 0

theorem fDstBoundFuel_sound {fp : FProg} :
    ∀ (n pc k : Nat) (insn : Insn),
      fDstBoundFuel fp n pc = true → k < n →
      fInsnAt fp (pc + k) = some insn → insnDstOk insn := by
  intro n
  induction n with
  | zero =>
      intro pc k insn _ hk _
      omega
  | succ n ih =>
      intro pc k insn h hk hinsn
      simp only [fDstBoundFuel, Bool.and_eq_true] at h
      obtain ⟨hhead, htail⟩ := h
      cases k with
      | zero =>
          simp only [Nat.add_zero] at hinsn
          rw [hinsn] at hhead
          exact insnDstOkBool_iff.mp hhead
      | succ k =>
          have hpc : pc + (k + 1) = (pc + 1) + k := by omega
          rw [hpc] at hinsn
          exact ih (pc + 1) k insn htail (by omega) hinsn

/-- An accepted whole-text scan discharges the destination
    bound at every pc the program can present, which is
    exactly the hypothesis `runFastTraceFuel_abs` needs. -/
theorem fDstBoundOk_sound {fp : FProg}
    (h : fDstBoundOk fp = true) (pc : Nat) (insn : Insn)
    (hinsn : fInsnAt fp pc = some insn) :
    insnDstOk insn := by
  have hlt : pc < fp.slotCount := by
    by_cases hlt : pc < fp.slotCount
    · exact hlt
    · simp [fInsnAt, hlt] at hinsn
  exact fDstBoundFuel_sound fp.slotCount 0 pc insn h hlt
    (by simpa using hinsn)

/-- The fast/semantics simulation with the destination
    bound discharged by the kernel-decidable whole-text
    checker instead of assumed per presented instruction. -/
theorem runFastTraceFuel_abs_of_dstBoundOk {fp : FProg}
    (h : fDstBoundOk fp = true) :
    ∀ (n : Nat) (s : FState), s.regs.length = 11 →
      absOutcome (runFastTraceFuel fp n s).1
        = runFuel (absProg fp) n (absState s)
      ∧ (runFastTraceFuel fp n s).2
        = traceFuel (absProg fp) n (absState s) :=
  runFastTraceFuel_abs (fDstBoundOk_sound h)

/-- Byte-map trie for overlay equality: a binary trie
    keyed by address bits, depth 35 (every region base the
    model writes is below 2^35: stack at 2^33, heap at
    3 * 2^32, input at 2^34). Checking two overlays agree
    by scanning both at every covered address is
    quadratic and the kernel runs out of memory on a real
    checkpoint (measured); inserting each entry's bytes
    into a trie is linear in the written bytes, and trie
    equality is then one structural comparison. -/
inductive FTrie where
  | leaf (v : Option Nat)
  | node (l r : FTrie)
deriving DecidableEq

def fTrieInsert : Nat → Nat → Nat → FTrie → FTrie
  | 0, _, v, _ => .leaf (some v)
  | d + 1, addr, v, .leaf _ =>
      if addr % 2 = 0 then
        .node (fTrieInsert d (addr / 2) v (.leaf none))
          (.leaf none)
      else
        .node (.leaf none)
          (fTrieInsert d (addr / 2) v (.leaf none))
  | d + 1, addr, v, .node l r =>
      if addr % 2 = 0 then
        .node (fTrieInsert d (addr / 2) v l) r
      else
        .node l (fTrieInsert d (addr / 2) v r)

def fTrieLookup : Nat → Nat → FTrie → Option Nat
  | 0, _, .leaf v => v
  | 0, _, .node _ _ => none
  | _ + 1, _, .leaf _ => none
  | d + 1, addr, .node l r =>
      if addr % 2 = 0 then fTrieLookup d (addr / 2) l
      else fTrieLookup d (addr / 2) r

/-- Insert one entry's bytes at consecutive addresses,
    reduced mod 256 exactly as `fScanEntries` reads them. -/
def fTrieInsertBytes : Nat → List Nat → FTrie → FTrie
  | _, [], t => t
  | a, b :: bs, t =>
      fTrieInsertBytes (a + 1) bs
        (fTrieInsert 35 a (b % 256) t)

/-- Trie of an overlay: head entry inserted over the
    trie of the rest, so the newest write wins, matching
    `fScanEntries`. -/
def fTrieOf : FWrites → FTrie
  | [] => .leaf none
  | (a, _, bs) :: rest =>
      fTrieInsertBytes a bs (fTrieOf rest)

/-- Entry-level well-formedness the trie checker needs:
    the size field is the byte-list length (the scan
    covers by size, the trie inserts by bytes) and the
    covered range stays inside the trie depth. -/
def fOverlayBounded (e : FWrites) : Bool :=
  e.all fun entry =>
    (entry.2.1 == entry.2.2.length)
      && decide (entry.1 + entry.2.1 ≤ 2 ^ 35)

/-- Kernel-decidable overlay equality: both overlays
    bounded and their byte-map tries equal. This is the
    check the checkpoint compaction between decided
    chunks needs: a chunk ends with its write overlay in
    history form and the next chunk starts from the
    compacted coalesced form, and until now that byte-map
    equality was checked in Python, not decided by the
    kernel. Soundness and completeness are both proved
    below (fOverlayEqBool_sound /
    fOverlayEqBool_complete / fOverlayEqBool_iff): for
    bounded overlays the check decides byte-map
    equality exactly, so a rejection is a proof the
    maps differ somewhere
    (fOverlayEqBool_false_exists). -/
def fOverlayEqBool (e1 e2 : FWrites) : Bool :=
  fOverlayBounded e1 && fOverlayBounded e2
    && (fTrieOf e1 == fTrieOf e2)

theorem fTrieLookup_leaf_none (d a : Nat) :
    fTrieLookup d a (.leaf none) = none := by
  cases d <;> rfl

theorem fTrieLookup_insert :
    ∀ (d addr v : Nat) (t : FTrie) (a : Nat),
      a < 2 ^ d → addr < 2 ^ d →
      fTrieLookup d a (fTrieInsert d addr v t)
        = if a = addr then some v
          else fTrieLookup d a t := by
  intro d
  induction d with
  | zero =>
      intro addr v t a ha haddr
      have : a = addr := by omega
      simp [fTrieInsert, fTrieLookup, this]
  | succ d ih =>
      intro addr v t a ha haddr
      have ha2 : a / 2 < 2 ^ d := by
        have h : 2 ^ (d + 1) = 2 * 2 ^ d := by
          rw [Nat.pow_succ]; omega
        omega
      have haddr2 : addr / 2 < 2 ^ d := by
        have h : 2 ^ (d + 1) = 2 * 2 ^ d := by
          rw [Nat.pow_succ]; omega
        omega
      cases t with
      | leaf w =>
          by_cases hbit : addr % 2 = 0
          · by_cases abit : a % 2 = 0
            · simp only [fTrieInsert, hbit, if_true,
                fTrieLookup, abit, if_true]
              rw [ih (addr / 2) v (.leaf none) (a / 2)
                ha2 haddr2]
              by_cases heq : a = addr
              · have : a / 2 = addr / 2 := by omega
                simp [heq, this]
              · have hne : a / 2 ≠ addr / 2 := by omega
                simp [heq, hne, fTrieLookup_leaf_none]
            · have hne : a ≠ addr := by omega
              simp [fTrieInsert, hbit, fTrieLookup, abit,
                hne, fTrieLookup_leaf_none]
          · by_cases abit : a % 2 = 0
            · have hne : a ≠ addr := by omega
              simp [fTrieInsert, hbit, fTrieLookup, abit,
                hne, fTrieLookup_leaf_none]
            · simp only [fTrieInsert, hbit, if_false,
                fTrieLookup, abit, if_false]
              rw [ih (addr / 2) v (.leaf none) (a / 2)
                ha2 haddr2]
              by_cases heq : a = addr
              · have : a / 2 = addr / 2 := by omega
                simp [heq, this]
              · have hne : a / 2 ≠ addr / 2 := by omega
                simp [heq, hne, fTrieLookup_leaf_none]
      | node l r =>
          by_cases hbit : addr % 2 = 0
          · by_cases abit : a % 2 = 0
            · simp only [fTrieInsert, hbit, if_true,
                fTrieLookup, abit, if_true]
              rw [ih (addr / 2) v l (a / 2) ha2 haddr2]
              by_cases heq : a = addr
              · have : a / 2 = addr / 2 := by omega
                simp [heq, this]
              · have hne : a / 2 ≠ addr / 2 := by omega
                simp [heq, hne]
            · have hne : a ≠ addr := by omega
              simp [fTrieInsert, hbit, fTrieLookup, abit,
                hne, fTrieLookup_leaf_none]
          · by_cases abit : a % 2 = 0
            · have hne : a ≠ addr := by omega
              simp [fTrieInsert, hbit, fTrieLookup, abit,
                hne, fTrieLookup_leaf_none]
            · simp only [fTrieInsert, hbit, if_false,
                fTrieLookup, abit, if_false]
              rw [ih (addr / 2) v r (a / 2) ha2 haddr2]
              by_cases heq : a = addr
              · have : a / 2 = addr / 2 := by omega
                simp [heq, this]
              · have hne : a / 2 ≠ addr / 2 := by omega
                simp [heq, hne]

theorem fTrieLookup_insertBytes :
    ∀ (bs : List Nat) (a : Nat) (t : FTrie) (addr : Nat),
      addr < 2 ^ 35 → a + bs.length ≤ 2 ^ 35 →
      fTrieLookup 35 addr (fTrieInsertBytes a bs t)
        = if a ≤ addr ∧ addr < a + bs.length then
            some (bs.getD (addr - a) 0 % 256)
          else fTrieLookup 35 addr t := by
  intro bs
  induction bs with
  | nil =>
      intro a t addr _ _
      have hnot : ¬ (a ≤ addr ∧ addr < a + ([] : List Nat).length) := by
        simp only [List.length_nil, Nat.add_zero]
        omega
      rw [if_neg hnot]
      rfl
  | cons b bs ih =>
      intro a t addr haddr hbound
      have hlen : (b :: bs).length = bs.length + 1 := rfl
      rw [hlen] at hbound
      show fTrieLookup 35 addr
          (fTrieInsertBytes (a + 1) bs
            (fTrieInsert 35 a (b % 256) t)) = _
      rw [ih (a + 1) (fTrieInsert 35 a (b % 256) t) addr
        haddr (by omega)]
      by_cases heq : addr = a
      · rw [heq]
        have hnot : ¬ (a + 1 ≤ a
            ∧ a < a + 1 + bs.length) := by omega
        rw [if_neg hnot]
        rw [fTrieLookup_insert 35 a (b % 256) t a
          (by omega) (by omega)]
        simp
      · by_cases hcov : a + 1 ≤ addr
            ∧ addr < a + 1 + bs.length
        · rw [if_pos hcov]
          have hcov' : a ≤ addr
              ∧ addr < a + (b :: bs).length := by
            simp only [List.length_cons]; omega
          rw [if_pos hcov']
          have hidx : addr - a = (addr - (a + 1)) + 1 := by
            omega
          rw [hidx]
          simp [List.getD]
        · rw [if_neg hcov]
          have hcov' : ¬ (a ≤ addr
              ∧ addr < a + (b :: bs).length) := by
            simp only [List.length_cons]; omega
          rw [if_neg hcov']
          rw [fTrieLookup_insert 35 a (b % 256) t addr
            haddr (by omega)]
          simp [heq]

theorem fOverlayBounded_iff {e : FWrites} :
    fOverlayBounded e = true ↔
      ∀ entry ∈ e, entry.2.1 = entry.2.2.length
        ∧ entry.1 + entry.2.1 ≤ 2 ^ 35 := by
  simp only [fOverlayBounded, List.all_eq_true,
    Bool.and_eq_true, beq_iff_eq, decide_eq_true_eq]

theorem fTrieLookup_trieOf :
    ∀ (e : FWrites) (addr fallback : Nat),
      addr < 2 ^ 35 → fOverlayBounded e = true →
      (fTrieLookup 35 addr (fTrieOf e)).getD fallback
        = fScanEntries e fallback addr := by
  intro e
  induction e with
  | nil =>
      intro addr fallback _ _
      rfl
  | cons entry rest ih =>
      obtain ⟨a, sz, bs⟩ := entry
      intro addr fallback haddr hbound
      have hhead : sz = bs.length
          ∧ a + sz ≤ 2 ^ 35 :=
        fOverlayBounded_iff.mp hbound (a, sz, bs)
          (List.mem_cons_self)
      have hrest : fOverlayBounded rest = true := by
        apply fOverlayBounded_iff.mpr
        intro entry hmem
        exact fOverlayBounded_iff.mp hbound entry
          (List.mem_cons_of_mem _ hmem)
      show (fTrieLookup 35 addr
          (fTrieInsertBytes a bs (fTrieOf rest))).getD
            fallback
        = fScanEntries ((a, sz, bs) :: rest) fallback addr
      rw [fTrieLookup_insertBytes bs a (fTrieOf rest) addr
        haddr (by omega)]
      by_cases hcov : a ≤ addr ∧ addr < a + sz
      · have hcov' : a ≤ addr
            ∧ addr < a + bs.length := by omega
        rw [if_pos hcov']
        simp only [fScanEntries, hcov.1, hcov.2,
          Bool.and_eq_true, decide_eq_true_eq]
        simp
      · have hcov' : ¬ (a ≤ addr
            ∧ addr < a + bs.length) := by omega
        rw [if_neg hcov']
        have hcond : ¬ (a ≤ addr && addr < a + sz) := by
          simp only [Bool.and_eq_true,
            decide_eq_true_eq]
          exact hcov
        simp only [fScanEntries, hcond, if_false]
        exact ih addr fallback haddr hrest

theorem fScanEntries_eq_fallback_of_bounded
    {e : FWrites} {addr : Nat}
    (hbound : fOverlayBounded e = true)
    (haddr : 2 ^ 35 ≤ addr) (fallback : Nat) :
    fScanEntries e fallback addr = fallback := by
  induction e with
  | nil => rfl
  | cons entry rest ih =>
      obtain ⟨a, sz, bs⟩ := entry
      have hhead : sz = bs.length
          ∧ a + sz ≤ 2 ^ 35 :=
        fOverlayBounded_iff.mp hbound (a, sz, bs)
          (List.mem_cons_self)
      have hrest : fOverlayBounded rest = true := by
        apply fOverlayBounded_iff.mpr
        intro entry hmem
        exact fOverlayBounded_iff.mp hbound entry
          (List.mem_cons_of_mem _ hmem)
      have hcond : ¬ (a ≤ addr && addr < a + sz) := by
        simp only [Bool.and_eq_true, decide_eq_true_eq]
        omega
      simp only [fScanEntries, hcond, if_false]
      exact ih hrest

/-- An accepted overlay-equality check is byte-map
    equality over every base memory and every address,
    not only the covered ones. -/
theorem fOverlayEqBool_sound {e1 e2 : FWrites}
    (h : fOverlayEqBool e1 e2 = true)
    (base : Nat → Nat) (addr : Nat) :
    fMemByte e1 base addr = fMemByte e2 base addr := by
  simp only [fOverlayEqBool, Bool.and_eq_true,
    beq_iff_eq] at h
  obtain ⟨⟨hb1, hb2⟩, htrie⟩ := h
  by_cases haddr : addr < 2 ^ 35
  · show fScanEntries e1 (base addr) addr
      = fScanEntries e2 (base addr) addr
    rw [← fTrieLookup_trieOf e1 addr (base addr) haddr hb1,
      ← fTrieLookup_trieOf e2 addr (base addr) haddr hb2,
      htrie]
  · show fScanEntries e1 (base addr) addr
      = fScanEntries e2 (base addr) addr
    rw [fScanEntries_eq_fallback_of_bounded hb1
        (by omega),
      fScanEntries_eq_fallback_of_bounded hb2
        (by omega)]

/-- Overlay byte-map equality survives the same later
    write on both sides, so a compacted checkpoint stays
    byte-map-equal to the history form through every
    subsequent store. -/
theorem fMemByte_insertWrite_congr {e1 e2 : FWrites}
    (h : fOverlayEqBool e1 e2 = true)
    (addr : Nat) (bs : List Nat)
    (base : Nat → Nat) (a : Nat) :
    fMemByte (fInsertWrite e1 addr bs) base a
      = fMemByte (fInsertWrite e2 addr bs) base a := by
  show fScanEntries ((addr, bs.length, bs) :: e1)
      (base a) a
    = fScanEntries ((addr, bs.length, bs) :: e2)
      (base a) a
  by_cases hcov : addr ≤ a ∧ a < addr + bs.length
  · simp [fScanEntries, hcov.1, hcov.2]
  · have hcond : ¬ (addr ≤ a && a < addr + bs.length) := by
      simp only [Bool.and_eq_true, decide_eq_true_eq]
      exact hcov
    simp only [fScanEntries, hcond, if_false]
    exact fOverlayEqBool_sound h base a

/-- Two fast states that agree field by field and whose
    write overlays pass the equality check abstract to the
    same semantics state. With the chunk decides this is
    what chains a history-form chunk end to the compacted
    checkpoint the next chunk starts from, in the model,
    instead of the compaction being Python-checked. -/
theorem absState_overlay_congr {s1 s2 : FState}
    (hregs : s1.regs = s2.regs) (hpc : s1.pc = s2.pc)
    (hstack : s1.stack = s2.stack)
    (hbase : s1.baseMem = s2.baseMem)
    (hregions : s1.regions = s2.regions)
    (hlogs : s1.logs = s2.logs)
    (hret : s1.returnData = s2.returnData)
    (hover : fOverlayEqBool s1.writes s2.writes = true) :
    absState s1 = absState s2 := by
  have hmem : fMem s1 = fMem s2 := by
    funext addr
    show fMemByte s1.writes s1.baseMem addr
      = fMemByte s2.writes s2.baseMem addr
    rw [hbase]
    exact fOverlayEqBool_sound hover s2.baseMem addr
  show (⟨fun i => s1.regs.getD i 0, s1.pc, s1.stack,
      fMem s1, s1.regions, s1.logs, s1.returnData⟩ : State)
    = ⟨fun i => s2.regs.getD i 0, s2.pc, s2.stack,
      fMem s2, s2.regions, s2.logs, s2.returnData⟩
  rw [hregs, hpc, hstack, hmem, hregions, hlogs, hret]

/-- Reduced byte-map trie at a fixed depth: a leaf at
    depth zero, an uncovered leaf, or a node whose
    children are reduced and are not both uncovered
    leaves. Tries built by insertion from the uncovered
    leaf are reduced, and a reduced trie is determined
    by its lookups -- the two facts completeness of the
    overlay checker needs. Without reducedness a node
    of two uncovered leaves and the uncovered leaf
    itself have the same lookups but differ. -/
inductive FTrieReduced : Nat → FTrie → Prop where
  | leaf_zero (v : Option Nat) :
      FTrieReduced 0 (.leaf v)
  | leaf_none (d : Nat) :
      FTrieReduced (d + 1) (.leaf none)
  | node {d : Nat} {l r : FTrie}
      (hl : FTrieReduced d l)
      (hr : FTrieReduced d r)
      (hne : ¬ (l = .leaf none ∧ r = .leaf none)) :
      FTrieReduced (d + 1) (.node l r)

theorem fTrieReduced_leaf_none (d : Nat) :
    FTrieReduced d (.leaf none) := by
  cases d with
  | zero => exact .leaf_zero none
  | succ d => exact .leaf_none d

theorem fTrieInsert_ne_leaf_none :
    ∀ (d addr v : Nat) (t : FTrie),
      fTrieInsert d addr v t ≠ .leaf none := by
  intro d
  induction d with
  | zero =>
      intro addr v t
      simp [fTrieInsert]
  | succ d _ih =>
      intro addr v t
      cases t <;> by_cases hbit : addr % 2 = 0 <;>
        simp [fTrieInsert, hbit]

theorem fTrieInsert_reduced :
    ∀ (d addr v : Nat) (t : FTrie),
      FTrieReduced d t →
      FTrieReduced d (fTrieInsert d addr v t) := by
  intro d
  induction d with
  | zero =>
      intro addr v t _
      exact .leaf_zero _
  | succ d ih =>
      intro addr v t h
      cases t with
      | leaf w =>
          cases w with
          | none =>
              by_cases hbit : addr % 2 = 0
              · simp only [fTrieInsert, hbit, ite_true]
                exact .node
                  (ih _ _ _ (fTrieReduced_leaf_none d))
                  (fTrieReduced_leaf_none d)
                  (fun hpair =>
                    fTrieInsert_ne_leaf_none d _ _ _
                      hpair.1)
              · simp only [fTrieInsert, hbit, ite_false]
                exact .node
                  (fTrieReduced_leaf_none d)
                  (ih _ _ _ (fTrieReduced_leaf_none d))
                  (fun hpair =>
                    fTrieInsert_ne_leaf_none d _ _ _
                      hpair.2)
          | some w => cases h
      | node l r =>
          cases h with
          | node hl hr _hne =>
              by_cases hbit : addr % 2 = 0
              · simp only [fTrieInsert, hbit, ite_true]
                exact .node (ih _ _ _ hl) hr
                  (fun hpair =>
                    fTrieInsert_ne_leaf_none d _ _ _
                      hpair.1)
              · simp only [fTrieInsert, hbit, ite_false]
                exact .node hl (ih _ _ _ hr)
                  (fun hpair =>
                    fTrieInsert_ne_leaf_none d _ _ _
                      hpair.2)

theorem fTrieInsertBytes_reduced :
    ∀ (bs : List Nat) (a : Nat) (t : FTrie),
      FTrieReduced 35 t →
      FTrieReduced 35 (fTrieInsertBytes a bs t) := by
  intro bs
  induction bs with
  | nil => intro a t h; exact h
  | cons b bs ih =>
      intro a t h
      exact ih (a + 1) _
        (fTrieInsert_reduced 35 a (b % 256) t h)

theorem fTrieOf_reduced (e : FWrites) :
    FTrieReduced 35 (fTrieOf e) := by
  induction e with
  | nil => exact fTrieReduced_leaf_none 35
  | cons entry rest ih =>
      obtain ⟨a, _sz, bs⟩ := entry
      exact fTrieInsertBytes_reduced bs a _ ih

/-- A reduced trie whose lookups are all uncovered is
    the uncovered leaf: a reduced node always covers
    some address below its depth bound. -/
theorem fTrieReduced_eq_leaf_none_of_lookup_none :
    ∀ (d : Nat) (t : FTrie), FTrieReduced d t →
      (∀ a : Nat, a < 2 ^ d →
        fTrieLookup d a t = none) →
      t = .leaf none := by
  intro d
  induction d with
  | zero =>
      intro t h hlook
      cases t with
      | leaf w =>
          have h0 := hlook 0 (by simp)
          cases w with
          | none => rfl
          | some v => simp [fTrieLookup] at h0
      | node l r => cases h
  | succ d ih =>
      intro t h hlook
      have hpow : 2 ^ (d + 1) = 2 * 2 ^ d := by
        rw [Nat.pow_succ]; omega
      cases t with
      | leaf w =>
          cases w with
          | none => rfl
          | some v => cases h
      | node l r =>
          cases h with
          | node hl hr hne =>
              exfalso
              apply hne
              constructor
              · apply ih l hl
                intro a ha
                have h2 := hlook (2 * a) (by omega)
                have hmod : (2 * a) % 2 = 0 := by omega
                have hdiv : (2 * a) / 2 = a := by omega
                simpa [fTrieLookup, hmod, hdiv] using h2
              · apply ih r hr
                intro a ha
                have h2 := hlook (2 * a + 1) (by omega)
                have hmod : ¬ ((2 * a + 1) % 2 = 0) := by
                  omega
                have hdiv : (2 * a + 1) / 2 = a := by omega
                simpa [fTrieLookup, hmod, hdiv] using h2

/-- Reduced tries at the same depth with the same
    lookups at every address below the depth bound are
    equal. Even addresses read the left child at half
    the address, odd addresses the right child, matching
    the least-significant-bit-first keying. -/
theorem fTrieReduced_ext :
    ∀ (d : Nat) (t1 t2 : FTrie),
      FTrieReduced d t1 → FTrieReduced d t2 →
      (∀ a : Nat, a < 2 ^ d →
        fTrieLookup d a t1 = fTrieLookup d a t2) →
      t1 = t2 := by
  intro d
  induction d with
  | zero =>
      intro t1 t2 h1 h2 hlook
      cases t1 with
      | leaf w1 =>
          cases t2 with
          | leaf w2 =>
              have h0 := hlook 0 (by simp)
              simp only [fTrieLookup] at h0
              rw [h0]
          | node l r => cases h2
      | node l r => cases h1
  | succ d ih =>
      intro t1 t2 h1 h2 hlook
      have hpow : 2 ^ (d + 1) = 2 * 2 ^ d := by
        rw [Nat.pow_succ]; omega
      cases t1 with
      | leaf w1 =>
          cases w1 with
          | some v => cases h1
          | none =>
              cases t2 with
              | leaf w2 =>
                  cases w2 with
                  | none => rfl
                  | some v => cases h2
              | node l r =>
                  have hnode :=
                    fTrieReduced_eq_leaf_none_of_lookup_none
                      (d + 1) (.node l r) h2 (fun a ha => by
                        rw [← hlook a ha]
                        exact fTrieLookup_leaf_none (d + 1) a)
                  cases hnode
      | node l1 r1 =>
          cases t2 with
          | leaf w2 =>
              cases w2 with
              | some v => cases h2
              | none =>
                  have hnode :=
                    fTrieReduced_eq_leaf_none_of_lookup_none
                      (d + 1) (.node l1 r1) h1 (fun a ha => by
                        rw [hlook a ha]
                        exact fTrieLookup_leaf_none (d + 1) a)
                  cases hnode
          | node l2 r2 =>
              cases h1 with
              | node hl1 hr1 _hne1 =>
                  cases h2 with
                  | node hl2 hr2 _hne2 =>
                      have hl : l1 = l2 := by
                        apply ih l1 l2 hl1 hl2
                        intro a ha
                        have h2 := hlook (2 * a) (by omega)
                        have hmod : (2 * a) % 2 = 0 := by
                          omega
                        have hdiv : (2 * a) / 2 = a := by
                          omega
                        simpa [fTrieLookup, hmod, hdiv]
                          using h2
                      have hr : r1 = r2 := by
                        apply ih r1 r2 hr1 hr2
                        intro a ha
                        have h2 :=
                          hlook (2 * a + 1) (by omega)
                        have hmod :
                            ¬ ((2 * a + 1) % 2 = 0) := by
                          omega
                        have hdiv : (2 * a + 1) / 2 = a := by
                          omega
                        simpa [fTrieLookup, hmod, hdiv]
                          using h2
                      rw [hl, hr]

theorem option_getD_ext {x y : Option Nat}
    (h : ∀ fallback : Nat,
      x.getD fallback = y.getD fallback) :
    x = y := by
  cases x with
  | none =>
      cases y with
      | none => rfl
      | some v =>
          have hv := h (v + 1)
          simp only [Option.getD_none, Option.getD_some]
            at hv
          omega
  | some v =>
      cases y with
      | none =>
          have hv := h (v + 1)
          simp only [Option.getD_some, Option.getD_none]
            at hv
          omega
      | some w =>
          have hv := h 0
          simp only [Option.getD_some] at hv
          rw [hv]

/-- Completeness of the overlay checker: bounded
    overlays with the same byte map over every base
    memory and every address pass the check. The
    boundedness hypotheses cannot be dropped -- the
    checker refuses a size/byte-length mismatch and an
    out-of-depth range even when the byte maps agree,
    as the synthetic mutants in the receipt decide. -/
theorem fOverlayEqBool_complete {e1 e2 : FWrites}
    (hb1 : fOverlayBounded e1 = true)
    (hb2 : fOverlayBounded e2 = true)
    (hmap : ∀ (base : Nat → Nat) (addr : Nat),
      fMemByte e1 base addr = fMemByte e2 base addr) :
    fOverlayEqBool e1 e2 = true := by
  have htrie : fTrieOf e1 = fTrieOf e2 := by
    apply fTrieReduced_ext 35 _ _
      (fTrieOf_reduced e1) (fTrieOf_reduced e2)
    intro addr haddr
    apply option_getD_ext
    intro fallback
    rw [fTrieLookup_trieOf e1 addr fallback haddr hb1,
      fTrieLookup_trieOf e2 addr fallback haddr hb2]
    exact hmap (fun _ => fallback) addr
  simp [fOverlayEqBool, hb1, hb2, htrie]

/-- For bounded overlays the checker decides byte-map
    equality exactly: acceptance is byte-map equality
    over every base memory and address, and nothing
    else is accepted. -/
theorem fOverlayEqBool_iff {e1 e2 : FWrites}
    (hb1 : fOverlayBounded e1 = true)
    (hb2 : fOverlayBounded e2 = true) :
    fOverlayEqBool e1 e2 = true ↔
      ∀ (base : Nat → Nat) (addr : Nat),
        fMemByte e1 base addr
          = fMemByte e2 base addr :=
  ⟨fun h => fOverlayEqBool_sound h,
    fun h => fOverlayEqBool_complete hb1 hb2 h⟩

/-- A rejected check on bounded overlays is a proof
    the byte maps differ somewhere: some base memory
    and address read different bytes. Before
    completeness this did not follow; a rejection could
    have been two equal maps whose tries differed in
    shape. -/
theorem fOverlayEqBool_false_exists {e1 e2 : FWrites}
    (hb1 : fOverlayBounded e1 = true)
    (hb2 : fOverlayBounded e2 = true)
    (h : fOverlayEqBool e1 e2 = false) :
    ∃ (base : Nat → Nat) (addr : Nat),
      fMemByte e1 base addr ≠ fMemByte e2 base addr := by
  cases Classical.em
      (∃ (base : Nat → Nat) (addr : Nat),
        fMemByte e1 base addr
          ≠ fMemByte e2 base addr) with
  | inl hex => exact hex
  | inr hcon =>
      exfalso
      have hmap : ∀ (base : Nat → Nat) (addr : Nat),
          fMemByte e1 base addr
            = fMemByte e2 base addr := by
        intro base addr
        cases Classical.em
            (fMemByte e1 base addr
              = fMemByte e2 base addr) with
        | inl heq => exact heq
        | inr hne => exact absurd ⟨base, addr, hne⟩ hcon
      have htrue := fOverlayEqBool_complete hb1 hb2 hmap
      rw [h] at htrue
      cases htrue

/-- An accepted check carries boundedness of both
    sides, so symmetry and transitivity below need no
    separate boundedness hypotheses. -/
theorem fOverlayEqBool_bounded {e1 e2 : FWrites}
    (h : fOverlayEqBool e1 e2 = true) :
    fOverlayBounded e1 = true
      ∧ fOverlayBounded e2 = true := by
  simp only [fOverlayEqBool, Bool.and_eq_true] at h
  exact h.1

/-- The overlay check is reflexive on bounded
    overlays: a bounded overlay passes against itself.
    An unbounded overlay is refused even against
    itself, which is why the hypothesis is needed. -/
theorem fOverlayEqBool_refl {e : FWrites}
    (hb : fOverlayBounded e = true) :
    fOverlayEqBool e e = true :=
  fOverlayEqBool_complete hb hb (fun _ _ => rfl)

/-- The overlay check is symmetric: acceptance in one
    direction is acceptance in the other, because both
    are byte-map equality over every base memory and
    address. -/
theorem fOverlayEqBool_symm {e1 e2 : FWrites}
    (h : fOverlayEqBool e1 e2 = true) :
    fOverlayEqBool e2 e1 = true := by
  obtain ⟨hb1, hb2⟩ := fOverlayEqBool_bounded h
  exact fOverlayEqBool_complete hb2 hb1
    (fun base addr =>
      (fOverlayEqBool_sound h base addr).symm)

/-- The overlay check is transitive: accepted checks
    chain, so a history overlay, its compaction and a
    re-chunking of that compaction all pass against
    each other, not only against their neighbour. With
    reflexivity on bounded overlays and symmetry, the
    accepted check is an equivalence relation on
    bounded overlays. -/
theorem fOverlayEqBool_trans {e1 e2 e3 : FWrites}
    (h12 : fOverlayEqBool e1 e2 = true)
    (h23 : fOverlayEqBool e2 e3 = true) :
    fOverlayEqBool e1 e3 = true := by
  obtain ⟨hb1, -⟩ := fOverlayEqBool_bounded h12
  obtain ⟨-, hb3⟩ := fOverlayEqBool_bounded h23
  exact fOverlayEqBool_complete hb1 hb3
    (fun base addr =>
      (fOverlayEqBool_sound h12 base addr).trans
        (fOverlayEqBool_sound h23 base addr))

/-- Overlay congruence through execution, not only at a
    checkpoint: two fast states that agree field by field
    and whose write overlays pass the equality check --
    a history-form chunk end and its compacted checkpoint,
    say -- run to the same abstracted outcome with the
    same pc trace at every fuel, under the destination
    bound the whole-text scan decides. The concrete write
    overlays of the two runs may still differ in form;
    what is equal is the abstracted outcome (halt r0 or
    fault, registers, memory as a byte map, logs, return
    data) and the trace, so the choice of overlay form at
    a chunk boundary cannot change what the rest of the
    execution does in the semantics model. -/
theorem runFastTraceFuel_overlay_congr {fp : FProg}
    (hdst : fDstBoundOk fp = true)
    {s1 s2 : FState}
    (hlen1 : s1.regs.length = 11)
    (hlen2 : s2.regs.length = 11)
    (hregs : s1.regs = s2.regs) (hpc : s1.pc = s2.pc)
    (hstack : s1.stack = s2.stack)
    (hbase : s1.baseMem = s2.baseMem)
    (hregions : s1.regions = s2.regions)
    (hlogs : s1.logs = s2.logs)
    (hret : s1.returnData = s2.returnData)
    (hover : fOverlayEqBool s1.writes s2.writes = true)
    (n : Nat) :
    absOutcome (runFastTraceFuel fp n s1).1
      = absOutcome (runFastTraceFuel fp n s2).1
    ∧ (runFastTraceFuel fp n s1).2
      = (runFastTraceFuel fp n s2).2 := by
  obtain ⟨hout1, htr1⟩ :=
    runFastTraceFuel_abs_of_dstBoundOk hdst n s1 hlen1
  obtain ⟨hout2, htr2⟩ :=
    runFastTraceFuel_abs_of_dstBoundOk hdst n s2 hlen2
  have habs : absState s1 = absState s2 :=
    absState_overlay_congr hregs hpc hstack hbase
      hregions hlogs hret hover
  exact ⟨hout1.trans (by rw [habs]; exact hout2.symm),
    htr1.trans (by rw [habs]; exact htr2.symm)⟩

/-- Fast-layer chunk composition: if the first fuel
    segment ends still running in `s'`, the whole
    `m + n` run is the second segment from `s'`, with
    the trace the concatenation of the two segment
    traces. This is the fast-layer counterpart of
    `runFuel_append` / `traceFuel_append_running`, so
    checkpointed chunk decides chain inside the
    kernel-executable representation itself, not only
    after abstraction. -/
theorem runFastTraceFuel_append_running (fp : FProg) :
    ∀ (m n : Nat) (s s' : FState),
      (runFastTraceFuel fp m s).1 = .running s' →
      runFastTraceFuel fp (m + n) s
        = ((runFastTraceFuel fp n s').1,
            (runFastTraceFuel fp m s).2
              ++ (runFastTraceFuel fp n s').2) := by
  intro m
  induction m with
  | zero =>
      intro n s s' h
      have hs : s' = s := by
        have h' : (runFastTraceFuel fp 0 s).1
            = .running s' := h
        simp only [runFastTraceFuel] at h'
        injection h' with h''
        exact h''.symm
      subst hs
      simp [runFastTraceFuel]
  | succ m ih =>
      intro n s s' h
      cases hstep : fStep fp s with
      | running s'' =>
          have hfirst : (runFastTraceFuel fp m s'').1
              = .running s' := by
            have h' := h
            simp only [runFastTraceFuel, hstep] at h'
            exact h'
          have hsplit := ih n s'' s' hfirst
          have hwhole : m + 1 + n = (m + n) + 1 := by
            omega
          rw [hwhole]
          simp only [runFastTraceFuel, hstep]
          rw [hsplit]
          rfl
      | halted r0 s'' =>
          simp only [runFastTraceFuel, hstep] at h
          cases h
      | fault f s'' =>
          simp only [runFastTraceFuel, hstep] at h
          cases h

/-- Fast-layer terminal stability, halted case: once a
    fuel segment has halted, extra fuel changes neither
    the outcome nor the trace. With
    `runFastTraceFuel_append_running` this covers every
    first segment: a still-running segment continues,
    a halted or faulted one is final. A chunk decide
    that reaches the halt therefore also decides every
    larger fuel bound, not only the exact step count. -/
theorem runFastTraceFuel_append_halted (fp : FProg) :
    ∀ (m n : Nat) (s s' : FState) (r0 : Nat),
      (runFastTraceFuel fp m s).1 = .halted r0 s' →
      runFastTraceFuel fp (m + n) s
        = runFastTraceFuel fp m s := by
  intro m
  induction m with
  | zero =>
      intro n s s' r0 h
      simp only [runFastTraceFuel] at h
      cases h
  | succ m ih =>
      intro n s s' r0 h
      cases hstep : fStep fp s with
      | running s'' =>
          have hfirst :
              (runFastTraceFuel fp m s'').1
                = .halted r0 s' := by
            have h' := h
            simp only [runFastTraceFuel, hstep] at h'
            exact h'
          have hwhole : m + 1 + n = (m + n) + 1 := by
            omega
          rw [hwhole]
          simp only [runFastTraceFuel, hstep]
          rw [ih n s'' s' r0 hfirst]
      | halted r1 s'' =>
          have hwhole : m + 1 + n = (m + n) + 1 := by
            omega
          rw [hwhole]
          simp [runFastTraceFuel, hstep]
      | fault f s'' =>
          simp only [runFastTraceFuel, hstep] at h
          cases h

/-- Fast-layer terminal stability, faulted case: once a
    fuel segment has faulted, extra fuel changes neither
    the outcome nor the trace, so a faulting chunk
    decide also decides every larger fuel bound. -/
theorem runFastTraceFuel_append_fault (fp : FProg) :
    ∀ (m n : Nat) (s s' : FState) (f : Fault),
      (runFastTraceFuel fp m s).1 = .fault f s' →
      runFastTraceFuel fp (m + n) s
        = runFastTraceFuel fp m s := by
  intro m
  induction m with
  | zero =>
      intro n s s' f h
      simp only [runFastTraceFuel] at h
      cases h
  | succ m ih =>
      intro n s s' f h
      cases hstep : fStep fp s with
      | running s'' =>
          have hfirst :
              (runFastTraceFuel fp m s'').1
                = .fault f s' := by
            have h' := h
            simp only [runFastTraceFuel, hstep] at h'
            exact h'
          have hwhole : m + 1 + n = (m + n) + 1 := by
            omega
          rw [hwhole]
          simp only [runFastTraceFuel, hstep]
          rw [ih n s'' s' f hfirst]
      | halted r1 s'' =>
          simp only [runFastTraceFuel, hstep] at h
          cases h
      | fault f1 s'' =>
          have hwhole : m + 1 + n = (m + n) + 1 := by
            omega
          rw [hwhole]
          simp [runFastTraceFuel, hstep]

/-- Fast-layer fuel append, unified: for every first
    segment, either it ends still running and the whole
    `m + n` run is the continuation from that checkpoint
    with concatenated traces, or it has already halted
    or faulted and extra fuel changes neither outcome
    nor trace. This is the single dichotomy the chunked
    kernel decides use at every boundary and at the
    final chunk: no third behaviour (a halted segment
    resuming, a running segment discarding its trace)
    is possible in the fast layer. Composed from
    `runFastTraceFuel_append_running`,
    `runFastTraceFuel_append_halted` and
    `runFastTraceFuel_append_fault`. -/
theorem runFastTraceFuel_append_cases (fp : FProg)
    (m n : Nat) (s : FState) :
    (∃ s', (runFastTraceFuel fp m s).1 = .running s'
      ∧ runFastTraceFuel fp (m + n) s
        = ((runFastTraceFuel fp n s').1,
            (runFastTraceFuel fp m s).2
              ++ (runFastTraceFuel fp n s').2))
    ∨ runFastTraceFuel fp (m + n) s
        = runFastTraceFuel fp m s := by
  cases hfirst : (runFastTraceFuel fp m s).1 with
  | running s' =>
      exact Or.inl ⟨s', rfl,
        runFastTraceFuel_append_running fp m n s s'
          hfirst⟩
  | halted r0 s' =>
      exact Or.inr
        (runFastTraceFuel_append_halted fp m n s s' r0
          hfirst)
  | fault f s' =>
      exact Or.inr
        (runFastTraceFuel_append_fault fp m n s s' f
          hfirst)

/-- Fast-layer trace length is bounded by the fuel: a
    segment never records more pcs than steps it was
    given, so a decided packed segment of length `m`
    cannot hide extra executed steps beyond the chunk. -/
theorem runFastTraceFuel_trace_length_le (fp : FProg) :
    ∀ (n : Nat) (s : FState),
      (runFastTraceFuel fp n s).2.length ≤ n := by
  intro n
  induction n with
  | zero => intro s; simp [runFastTraceFuel]
  | succ n ih =>
      intro s
      cases hstep : fStep fp s with
      | running s' =>
          simp only [runFastTraceFuel, hstep,
            List.length_cons]
          have h := ih s'
          omega
      | halted r0 s' => simp [runFastTraceFuel, hstep]
      | fault f s' => simp [runFastTraceFuel, hstep]

/-- Fast-layer trace length, running case: a segment
    that ends still running used every step of its
    fuel, so its trace has exactly `n` pcs. With
    `runFastTraceFuel_trace_length_le`, a chunk that
    decides to a running checkpoint therefore pins
    the executed step count exactly, not only an upper
    bound -- the length half of the packed-trace
    equality the chunk decides state. -/
theorem runFastTraceFuel_trace_length_eq_of_running
    (fp : FProg) :
    ∀ (n : Nat) (s s' : FState),
      (runFastTraceFuel fp n s).1 = .running s' →
      (runFastTraceFuel fp n s).2.length = n := by
  intro n
  induction n with
  | zero => intro s s' h; simp [runFastTraceFuel]
  | succ n ih =>
      intro s s' h
      cases hstep : fStep fp s with
      | running s'' =>
          have hfirst :
              (runFastTraceFuel fp n s'').1
                = .running s' := by
            have h' := h
            simp only [runFastTraceFuel, hstep] at h'
            exact h'
          simp only [runFastTraceFuel, hstep,
            List.length_cons]
          rw [ih s'' s' hfirst]
      | halted r0 s'' =>
          simp only [runFastTraceFuel, hstep] at h
          cases h
      | fault f s'' =>
          simp only [runFastTraceFuel, hstep] at h
          cases h

/-- Checkpoint substitution through a chunk boundary, in
    one statement: if a first segment ends still running
    in a history-form state `s'`, and `s''` is the same
    checkpoint with the write overlay in another form
    (field-for-field equal, overlays passing the equality
    check), then continuing from the substituted
    checkpoint for the remaining fuel gives the same
    abstracted outcome as the unsegmented `m + n` run,
    and the two segment traces concatenate to the whole
    run's trace. This is exactly the step the chunked
    kernel decides rely on at every boundary --
    compaction between chunks -- composed from
    `runFastTraceFuel_append_running` and
    `runFastTraceFuel_overlay_congr`; the concrete
    overlay of the substituted run may still differ in
    form from the unsegmented run's. -/
theorem runFastTraceFuel_checkpoint_overlay_congr
    {fp : FProg} (hdst : fDstBoundOk fp = true)
    {m : Nat} {s s' s'' : FState}
    (hfirst : (runFastTraceFuel fp m s).1
      = .running s')
    (hlen' : s'.regs.length = 11)
    (hlen'' : s''.regs.length = 11)
    (hregs : s'.regs = s''.regs) (hpc : s'.pc = s''.pc)
    (hstack : s'.stack = s''.stack)
    (hbase : s'.baseMem = s''.baseMem)
    (hregions : s'.regions = s''.regions)
    (hlogs : s'.logs = s''.logs)
    (hret : s'.returnData = s''.returnData)
    (hover : fOverlayEqBool s'.writes s''.writes = true)
    (n : Nat) :
    absOutcome (runFastTraceFuel fp n s'').1
      = absOutcome (runFastTraceFuel fp (m + n) s).1
    ∧ (runFastTraceFuel fp m s).2
        ++ (runFastTraceFuel fp n s'').2
      = (runFastTraceFuel fp (m + n) s).2 := by
  have hsplit := runFastTraceFuel_append_running fp m n
    s s' hfirst
  obtain ⟨hout, htr⟩ := runFastTraceFuel_overlay_congr
    hdst hlen' hlen'' hregs hpc hstack hbase hregions
    hlogs hret hover n
  constructor
  · rw [hsplit]
    exact hout.symm
  · rw [hsplit]
    rw [← htr]

/-- Checkpoint composition across two boundaries, concrete
    form: if a first segment ends still running in `s'`
    and a second segment from `s'` ends still running in
    `s''`, the whole `m + n + k` run is the third segment
    from `s''`, with the three segment traces
    concatenating in order. Composed from
    `runFastTraceFuel_append_running` at each boundary;
    this is the two-boundary step the chunked kernel
    decides rely on when a decided execution spans more
    than two chunks, stated without abstraction so the
    checkpoint states themselves, not only their
    abstractions, chain. -/
theorem runFastTraceFuel_append_three_running
    (fp : FProg) (m n k : Nat) (s s' s'' : FState)
    (h1 : (runFastTraceFuel fp m s).1 = .running s')
    (h2 : (runFastTraceFuel fp n s').1 = .running s'') :
    runFastTraceFuel fp (m + n + k) s
      = ((runFastTraceFuel fp k s'').1,
          (runFastTraceFuel fp m s).2
            ++ (runFastTraceFuel fp n s').2
            ++ (runFastTraceFuel fp k s'').2) := by
  have hmn := runFastTraceFuel_append_running fp m n
    s s' h1
  have hfirst : (runFastTraceFuel fp (m + n) s).1
      = .running s'' := by
    rw [hmn]
    exact h2
  have hwhole := runFastTraceFuel_append_running fp
    (m + n) k s s'' hfirst
  rw [hwhole, hmn, List.append_assoc]

/-- Checkpoint substitution, halted continuation: under
    the hypotheses of
    `runFastTraceFuel_checkpoint_overlay_congr`, if the
    continuation from the substituted (compacted)
    checkpoint halts with `r0` in `s'''`, then the
    unsegmented `m + n` run abstractly halts with the
    same `r0` in the abstraction of `s'''`, and the two
    segment traces concatenate to the whole run's trace.
    This is the final-chunk form of the boundary step:
    the halt a last chunk decides from a compacted
    checkpoint is the halt of the whole execution, not
    only of the segment. -/
theorem runFastTraceFuel_checkpoint_overlay_congr_halted
    {fp : FProg} (hdst : fDstBoundOk fp = true)
    {m : Nat} {s s' s'' s''' : FState} {r0 n : Nat}
    (hfirst : (runFastTraceFuel fp m s).1
      = .running s')
    (hlen' : s'.regs.length = 11)
    (hlen'' : s''.regs.length = 11)
    (hregs : s'.regs = s''.regs) (hpc : s'.pc = s''.pc)
    (hstack : s'.stack = s''.stack)
    (hbase : s'.baseMem = s''.baseMem)
    (hregions : s'.regions = s''.regions)
    (hlogs : s'.logs = s''.logs)
    (hret : s'.returnData = s''.returnData)
    (hover : fOverlayEqBool s'.writes s''.writes = true)
    (hhalt : (runFastTraceFuel fp n s'').1
      = .halted r0 s''') :
    absOutcome (runFastTraceFuel fp (m + n) s).1
      = .halted r0 (absState s''')
    ∧ (runFastTraceFuel fp m s).2
        ++ (runFastTraceFuel fp n s'').2
      = (runFastTraceFuel fp (m + n) s).2 := by
  obtain ⟨hout, htr⟩ :=
    runFastTraceFuel_checkpoint_overlay_congr hdst
      hfirst hlen' hlen'' hregs hpc hstack hbase
      hregions hlogs hret hover n
  refine ⟨?_, htr⟩
  rw [← hout, hhalt]
  rfl

/-- Checkpoint substitution, trace length: under the
    hypotheses of
    `runFastTraceFuel_checkpoint_overlay_congr`, the
    whole run's trace length is the first segment's fuel
    plus the substituted continuation's trace length.
    Composed from the checkpoint trace concatenation and
    `runFastTraceFuel_trace_length_eq_of_running`: a
    boundary compaction neither drops nor duplicates a
    recorded pc, so decided segment lengths add to the
    decided whole-execution length. -/
theorem
    runFastTraceFuel_checkpoint_overlay_congr_trace_length
    {fp : FProg} (hdst : fDstBoundOk fp = true)
    {m : Nat} {s s' s'' : FState}
    (hfirst : (runFastTraceFuel fp m s).1
      = .running s')
    (hlen' : s'.regs.length = 11)
    (hlen'' : s''.regs.length = 11)
    (hregs : s'.regs = s''.regs) (hpc : s'.pc = s''.pc)
    (hstack : s'.stack = s''.stack)
    (hbase : s'.baseMem = s''.baseMem)
    (hregions : s'.regions = s''.regions)
    (hlogs : s'.logs = s''.logs)
    (hret : s'.returnData = s''.returnData)
    (hover : fOverlayEqBool s'.writes s''.writes = true)
    (n : Nat) :
    (runFastTraceFuel fp (m + n) s).2.length
      = m + (runFastTraceFuel fp n s'').2.length := by
  obtain ⟨-, htr⟩ :=
    runFastTraceFuel_checkpoint_overlay_congr hdst
      hfirst hlen' hlen'' hregs hpc hstack hbase
      hregions hlogs hret hover n
  rw [← htr, List.length_append,
    runFastTraceFuel_trace_length_eq_of_running fp m
      s s' hfirst]

theorem packTrace_append (base : Nat) :
    ∀ (l1 l2 : List Nat),
      packTrace base (l1 ++ l2)
        = packTrace base l1
          + base ^ l1.length * packTrace base l2 := by
  intro l1
  induction l1 with
  | nil => intro l2; simp [packTrace]
  | cons p ps ih =>
      intro l2
      simp only [List.cons_append, packTrace, List.length_cons,
        ih l2, Nat.pow_succ, Nat.mul_add]
      ac_rfl

/-- Checkpoint substitution, running continuation: under
    the hypotheses of
    `runFastTraceFuel_checkpoint_overlay_congr`, if the
    continuation from the substituted (compacted)
    checkpoint ends still running in `s'''`, then the
    unsegmented `m + n` run abstractly ends still
    running in the abstraction of `s'''`, and the two
    segment traces concatenate to the whole run's trace.
    With the halted form (iteration 17) and the fault
    form below, every continuation outcome a chunk
    decide can reach from a compacted checkpoint --
    running, halted or faulted -- is the abstracted
    outcome of the whole execution. -/
theorem runFastTraceFuel_checkpoint_overlay_congr_running
    {fp : FProg} (hdst : fDstBoundOk fp = true)
    {m : Nat} {s s' s'' s''' : FState} {n : Nat}
    (hfirst : (runFastTraceFuel fp m s).1
      = .running s')
    (hlen' : s'.regs.length = 11)
    (hlen'' : s''.regs.length = 11)
    (hregs : s'.regs = s''.regs) (hpc : s'.pc = s''.pc)
    (hstack : s'.stack = s''.stack)
    (hbase : s'.baseMem = s''.baseMem)
    (hregions : s'.regions = s''.regions)
    (hlogs : s'.logs = s''.logs)
    (hret : s'.returnData = s''.returnData)
    (hover : fOverlayEqBool s'.writes s''.writes = true)
    (hrun : (runFastTraceFuel fp n s'').1
      = .running s''') :
    absOutcome (runFastTraceFuel fp (m + n) s).1
      = .running (absState s''')
    ∧ (runFastTraceFuel fp m s).2
        ++ (runFastTraceFuel fp n s'').2
      = (runFastTraceFuel fp (m + n) s).2 := by
  obtain ⟨hout, htr⟩ :=
    runFastTraceFuel_checkpoint_overlay_congr hdst
      hfirst hlen' hlen'' hregs hpc hstack hbase
      hregions hlogs hret hover n
  refine ⟨?_, htr⟩
  rw [← hout, hrun]
  rfl

/-- Checkpoint substitution, faulted continuation: under
    the hypotheses of
    `runFastTraceFuel_checkpoint_overlay_congr`, if the
    continuation from the substituted (compacted)
    checkpoint faults with `f` in `s'''`, then the
    unsegmented `m + n` run abstractly faults with the
    same `f` in the abstraction of `s'''`, and the two
    segment traces concatenate to the whole run's trace.
    No decided Memo path faults, so this branch is
    proved for the model but not exercised by a
    kernel-decided faulting execution. -/
theorem runFastTraceFuel_checkpoint_overlay_congr_fault
    {fp : FProg} (hdst : fDstBoundOk fp = true)
    {m : Nat} {s s' s'' s''' : FState} {f : Fault}
    {n : Nat}
    (hfirst : (runFastTraceFuel fp m s).1
      = .running s')
    (hlen' : s'.regs.length = 11)
    (hlen'' : s''.regs.length = 11)
    (hregs : s'.regs = s''.regs) (hpc : s'.pc = s''.pc)
    (hstack : s'.stack = s''.stack)
    (hbase : s'.baseMem = s''.baseMem)
    (hregions : s'.regions = s''.regions)
    (hlogs : s'.logs = s''.logs)
    (hret : s'.returnData = s''.returnData)
    (hover : fOverlayEqBool s'.writes s''.writes = true)
    (hfault : (runFastTraceFuel fp n s'').1
      = .fault f s''') :
    absOutcome (runFastTraceFuel fp (m + n) s).1
      = .fault f (absState s''')
    ∧ (runFastTraceFuel fp m s).2
        ++ (runFastTraceFuel fp n s'').2
      = (runFastTraceFuel fp (m + n) s).2 := by
  obtain ⟨hout, htr⟩ :=
    runFastTraceFuel_checkpoint_overlay_congr hdst
      hfirst hlen' hlen'' hregs hpc hstack hbase
      hregions hlogs hret hover n
  refine ⟨?_, htr⟩
  rw [← hout, hfault]
  rfl

/-- Checkpoint substitution, packed trace: under the
    hypotheses of
    `runFastTraceFuel_checkpoint_overlay_congr`, the
    packed trace of the whole `m + n` run is the packed
    first segment plus `base ^ m` times the packed
    continuation from the substituted (compacted)
    checkpoint, for every base. Composed from the
    checkpoint trace concatenation,
    `runFastTraceFuel_trace_length_eq_of_running` and
    `packTrace_append`, so the packed segment a chunk
    decide pins after a boundary compaction is exactly
    the high part of the whole execution's packed trace
    at the first segment's fuel offset -- neither
    shifted by the compaction nor missing the boundary
    pc. -/
theorem runFastTraceFuel_checkpoint_overlay_congr_packTrace
    {fp : FProg} (hdst : fDstBoundOk fp = true)
    {m : Nat} {s s' s'' : FState}
    (hfirst : (runFastTraceFuel fp m s).1
      = .running s')
    (hlen' : s'.regs.length = 11)
    (hlen'' : s''.regs.length = 11)
    (hregs : s'.regs = s''.regs) (hpc : s'.pc = s''.pc)
    (hstack : s'.stack = s''.stack)
    (hbase : s'.baseMem = s''.baseMem)
    (hregions : s'.regions = s''.regions)
    (hlogs : s'.logs = s''.logs)
    (hret : s'.returnData = s''.returnData)
    (hover : fOverlayEqBool s'.writes s''.writes = true)
    (base n : Nat) :
    packTrace base (runFastTraceFuel fp (m + n) s).2
      = packTrace base (runFastTraceFuel fp m s).2
        + base ^ m
          * packTrace base
              (runFastTraceFuel fp n s'').2 := by
  obtain ⟨-, htr⟩ :=
    runFastTraceFuel_checkpoint_overlay_congr hdst
      hfirst hlen' hlen'' hregs hpc hstack hbase
      hregions hlogs hret hover n
  rw [← htr, packTrace_append,
    runFastTraceFuel_trace_length_eq_of_running fp m
      s s' hfirst]

/-- Checkpoint composition across three boundaries,
    concrete form: if three successive fuel segments each
    end still running, the whole `m + n + k + l` run is
    the fourth segment from the third checkpoint, with
    the four segment traces concatenating in order.
    Composed from `runFastTraceFuel_append_three_running`
    and `runFastTraceFuel_append_running`; this is the
    three-boundary step a chunked kernel decide relies on
    when a decided execution spans more than three chunks,
    stated without abstraction so the checkpoint states
    themselves chain. -/
theorem runFastTraceFuel_append_four_running
    (fp : FProg) (m n k l : Nat)
    (s s' s'' s''' : FState)
    (h1 : (runFastTraceFuel fp m s).1 = .running s')
    (h2 : (runFastTraceFuel fp n s').1 = .running s'')
    (h3 : (runFastTraceFuel fp k s'').1
      = .running s''') :
    runFastTraceFuel fp (m + n + k + l) s
      = ((runFastTraceFuel fp l s''').1,
          (runFastTraceFuel fp m s).2
            ++ (runFastTraceFuel fp n s').2
            ++ (runFastTraceFuel fp k s'').2
            ++ (runFastTraceFuel fp l s''').2) := by
  have hmnk := runFastTraceFuel_append_three_running fp
    m n k s s' s'' h1 h2
  have hfirst : (runFastTraceFuel fp (m + n + k) s).1
      = .running s''' := by
    rw [hmnk]
    exact h3
  have hwhole := runFastTraceFuel_append_running fp
    (m + n + k) l s s''' hfirst
  rw [hwhole, hmnk, List.append_assoc,
    List.append_assoc]

/-- Packed trace of a three-way concatenation: the
    packed whole is the packed first segment, plus
    `base ^ l1.length` times the packed second, plus
    `base ^ (l1.length + l2.length)` times the packed
    third, for every base. Composed from
    `packTrace_append` at each boundary, so the packed
    segments a chunk decide pins at successive
    boundaries sit at exactly their fuel offsets in the
    whole execution's packed trace, with no segment
    shifted or overlapping another. -/
theorem packTrace_append_three (base : Nat)
    (l1 l2 l3 : List Nat) :
    packTrace base (l1 ++ l2 ++ l3)
      = packTrace base l1
        + base ^ l1.length * packTrace base l2
        + base ^ (l1.length + l2.length)
          * packTrace base l3 := by
  rw [packTrace_append base (l1 ++ l2) l3,
    packTrace_append base l1 l2, List.length_append]

/-- Packed trace across a concrete checkpoint: if the
    first fuel segment ends still running in `s'`, the
    packed trace of the whole `m + n` run is the packed
    first segment plus `base ^ m` times the packed
    continuation from `s'`, for every base. This is the
    concrete-checkpoint counterpart of the iteration-18
    substituted-checkpoint form
    (`runFastTraceFuel_checkpoint_overlay_congr_packTrace`):
    with no overlay substitution at the boundary, the
    packed segment a chunk decide pins is exactly the
    high part of the whole execution's packed trace at
    the first segment's fuel offset. Composed from
    `runFastTraceFuel_append_running`,
    `runFastTraceFuel_trace_length_eq_of_running` and
    `packTrace_append`. -/
theorem runFastTraceFuel_append_running_packTrace
    (fp : FProg) (m n : Nat) (s s' : FState)
    (hfirst : (runFastTraceFuel fp m s).1
      = .running s') (base : Nat) :
    packTrace base (runFastTraceFuel fp (m + n) s).2
      = packTrace base (runFastTraceFuel fp m s).2
        + base ^ m
          * packTrace base
              (runFastTraceFuel fp n s').2 := by
  have hsplit := runFastTraceFuel_append_running fp
    m n s s' hfirst
  rw [hsplit]
  simp only []
  rw [packTrace_append,
    runFastTraceFuel_trace_length_eq_of_running fp m
      s s' hfirst]

/-- Trace length across a concrete checkpoint: if the
    first fuel segment ends still running in `s'`, the
    whole `m + n` run's trace has exactly `m` pcs from
    the first segment plus the continuation's trace
    length from `s'` -- no pc is dropped or duplicated
    at the boundary, and the first segment contributes
    its full fuel, not merely at most its fuel.
    Composed from `runFastTraceFuel_append_running`,
    `List.length_append` and
    `runFastTraceFuel_trace_length_eq_of_running`, so
    the step counts a chunked kernel decide pins chunk
    by chunk add up to the whole execution's trace
    length with the boundary counted once. -/
theorem runFastTraceFuel_append_running_trace_length
    (fp : FProg) (m n : Nat) (s s' : FState)
    (hfirst : (runFastTraceFuel fp m s).1
      = .running s') :
    (runFastTraceFuel fp (m + n) s).2.length
      = m + (runFastTraceFuel fp n s').2.length := by
  rw [runFastTraceFuel_append_running fp m n s s'
    hfirst]
  simp only []
  rw [List.length_append,
    runFastTraceFuel_trace_length_eq_of_running fp m
      s s' hfirst]

/-- Trace length across two concrete checkpoints: if
    the first two fuel segments each end still running,
    the whole `m + n + k` run's trace has exactly
    `m + n` pcs from the first two segments plus the
    continuation's trace length from the second
    checkpoint -- neither boundary drops or duplicates
    a pc, and each running segment contributes its full
    fuel. Composed from
    `runFastTraceFuel_append_three_running`,
    `List.length_append` and
    `runFastTraceFuel_trace_length_eq_of_running`, so
    the step counts a chunked kernel decide pins over
    successive chunks add up to the whole execution's
    trace length with every boundary counted once. -/
theorem runFastTraceFuel_append_three_running_trace_length
    (fp : FProg) (m n k : Nat) (s s' s'' : FState)
    (h1 : (runFastTraceFuel fp m s).1 = .running s')
    (h2 : (runFastTraceFuel fp n s').1
      = .running s'') :
    (runFastTraceFuel fp (m + n + k) s).2.length
      = m + n
        + (runFastTraceFuel fp k s'').2.length := by
  rw [runFastTraceFuel_append_three_running fp m n k
    s s' s'' h1 h2]
  simp only []
  rw [List.length_append, List.length_append,
    runFastTraceFuel_trace_length_eq_of_running fp m
      s s' h1,
    runFastTraceFuel_trace_length_eq_of_running fp n
      s' s'' h2]

/-- Trace length across three concrete checkpoints: if
    the first three fuel segments each end still running,
    the whole `m + n + k + l` run's trace has exactly
    `m + n + k` pcs from the first three segments plus
    the continuation's trace length from the third
    checkpoint -- no boundary drops or duplicates a pc,
    and each running segment contributes its full fuel.
    Composed from `runFastTraceFuel_append_four_running`,
    `List.length_append` and
    `runFastTraceFuel_trace_length_eq_of_running`, so
    the step counts a chunked kernel decide pins over
    four successive chunks add up to the whole
    execution's trace length with every boundary counted
    once. -/
theorem runFastTraceFuel_append_four_running_trace_length
    (fp : FProg) (m n k l : Nat)
    (s s' s'' s''' : FState)
    (h1 : (runFastTraceFuel fp m s).1 = .running s')
    (h2 : (runFastTraceFuel fp n s').1
      = .running s'')
    (h3 : (runFastTraceFuel fp k s'').1
      = .running s''') :
    (runFastTraceFuel fp (m + n + k + l) s).2.length
      = m + n + k
        + (runFastTraceFuel fp l s''').2.length := by
  rw [runFastTraceFuel_append_four_running fp m n k l
    s s' s'' s''' h1 h2 h3]
  simp only []
  rw [List.length_append, List.length_append,
    List.length_append,
    runFastTraceFuel_trace_length_eq_of_running fp m
      s s' h1,
    runFastTraceFuel_trace_length_eq_of_running fp n
      s' s'' h2,
    runFastTraceFuel_trace_length_eq_of_running fp k
      s'' s''' h3]

/-- Checkpoint composition across four boundaries,
    concrete form: if four successive fuel segments each
    end still running, the whole `m + n + k + l + p` run
    is the fifth segment from the fourth checkpoint, with
    the five segment traces concatenating in order.
    Composed from `runFastTraceFuel_append_four_running`
    and `runFastTraceFuel_append_running`; this is the
    four-boundary step a chunked kernel decide relies on
    when a decided execution spans more than four chunks,
    stated without abstraction so the checkpoint states
    themselves chain. -/
theorem runFastTraceFuel_append_five_running
    (fp : FProg) (m n k l p : Nat)
    (s s' s'' s''' s'''' : FState)
    (h1 : (runFastTraceFuel fp m s).1 = .running s')
    (h2 : (runFastTraceFuel fp n s').1 = .running s'')
    (h3 : (runFastTraceFuel fp k s'').1
      = .running s''')
    (h4 : (runFastTraceFuel fp l s''').1
      = .running s'''') :
    runFastTraceFuel fp (m + n + k + l + p) s
      = ((runFastTraceFuel fp p s'''').1,
          (runFastTraceFuel fp m s).2
            ++ (runFastTraceFuel fp n s').2
            ++ (runFastTraceFuel fp k s'').2
            ++ (runFastTraceFuel fp l s''').2
            ++ (runFastTraceFuel fp p s'''').2) := by
  have hmnkl := runFastTraceFuel_append_four_running fp
    m n k l s s' s'' s''' h1 h2 h3
  have hfirst : (runFastTraceFuel fp (m + n + k + l) s).1
      = .running s'''' := by
    rw [hmnkl]
    exact h4
  have hwhole := runFastTraceFuel_append_running fp
    (m + n + k + l) p s s'''' hfirst
  rw [hwhole, hmnkl, List.append_assoc,
    List.append_assoc, List.append_assoc]

/-- Trace length across four concrete checkpoints: if
    the first four fuel segments each end still running,
    the whole `m + n + k + l + p` run's trace has exactly
    `m + n + k + l` pcs from the first four segments plus
    the continuation's trace length from the fourth
    checkpoint -- no boundary drops or duplicates a pc,
    and each running segment contributes its full fuel.
    Composed from `runFastTraceFuel_append_five_running`,
    `List.length_append` and
    `runFastTraceFuel_trace_length_eq_of_running`, so
    the step counts a chunked kernel decide pins over
    five successive chunks add up to the whole
    execution's trace length with every boundary counted
    once. -/
theorem runFastTraceFuel_append_five_running_trace_length
    (fp : FProg) (m n k l p : Nat)
    (s s' s'' s''' s'''' : FState)
    (h1 : (runFastTraceFuel fp m s).1 = .running s')
    (h2 : (runFastTraceFuel fp n s').1
      = .running s'')
    (h3 : (runFastTraceFuel fp k s'').1
      = .running s''')
    (h4 : (runFastTraceFuel fp l s''').1
      = .running s'''') :
    (runFastTraceFuel fp (m + n + k + l + p) s).2.length
      = m + n + k + l
        + (runFastTraceFuel fp p s'''').2.length := by
  rw [runFastTraceFuel_append_five_running fp m n k l p
    s s' s'' s''' s'''' h1 h2 h3 h4]
  simp only []
  rw [List.length_append, List.length_append,
    List.length_append, List.length_append,
    runFastTraceFuel_trace_length_eq_of_running fp m
      s s' h1,
    runFastTraceFuel_trace_length_eq_of_running fp n
      s' s'' h2,
    runFastTraceFuel_trace_length_eq_of_running fp k
      s'' s''' h3,
    runFastTraceFuel_trace_length_eq_of_running fp l
      s''' s'''' h4]

/-- Checkpoint composition across five boundaries,
    concrete form: if five successive fuel segments each
    end still running, the whole
    `m + n + k + l + p + q` run is the sixth segment
    from the fifth checkpoint, with the six segment
    traces concatenating in order. Composed from
    `runFastTraceFuel_append_five_running` and
    `runFastTraceFuel_append_running`; this is the
    five-boundary step a chunked kernel decide relies on
    when a decided execution spans more than five
    chunks, stated without abstraction so the checkpoint
    states themselves chain. -/
theorem runFastTraceFuel_append_six_running
    (fp : FProg) (m n k l p q : Nat)
    (s s' s'' s''' s'''' s''''' : FState)
    (h1 : (runFastTraceFuel fp m s).1 = .running s')
    (h2 : (runFastTraceFuel fp n s').1 = .running s'')
    (h3 : (runFastTraceFuel fp k s'').1
      = .running s''')
    (h4 : (runFastTraceFuel fp l s''').1
      = .running s'''')
    (h5 : (runFastTraceFuel fp p s'''').1
      = .running s''''') :
    runFastTraceFuel fp (m + n + k + l + p + q) s
      = ((runFastTraceFuel fp q s''''').1,
          (runFastTraceFuel fp m s).2
            ++ (runFastTraceFuel fp n s').2
            ++ (runFastTraceFuel fp k s'').2
            ++ (runFastTraceFuel fp l s''').2
            ++ (runFastTraceFuel fp p s'''').2
            ++ (runFastTraceFuel fp q s''''').2) := by
  have hmnklp := runFastTraceFuel_append_five_running fp
    m n k l p s s' s'' s''' s'''' h1 h2 h3 h4
  have hfirst : (runFastTraceFuel fp (m + n + k + l + p) s).1
      = .running s''''' := by
    rw [hmnklp]
    exact h5
  have hwhole := runFastTraceFuel_append_running fp
    (m + n + k + l + p) q s s''''' hfirst
  rw [hwhole, hmnklp, List.append_assoc,
    List.append_assoc, List.append_assoc,
    List.append_assoc]

/-- Trace length across five concrete checkpoints: if
    the first five fuel segments each end still running,
    the whole `m + n + k + l + p + q` run's trace has
    exactly `m + n + k + l + p` pcs from the first five
    segments plus the continuation's trace length from
    the fifth checkpoint -- no boundary drops or
    duplicates a pc, and each running segment
    contributes its full fuel. Composed from
    `runFastTraceFuel_append_six_running`,
    `List.length_append` and
    `runFastTraceFuel_trace_length_eq_of_running`, so
    the step counts a chunked kernel decide pins over
    six successive chunks add up to the whole
    execution's trace length with every boundary counted
    once. -/
theorem runFastTraceFuel_append_six_running_trace_length
    (fp : FProg) (m n k l p q : Nat)
    (s s' s'' s''' s'''' s''''' : FState)
    (h1 : (runFastTraceFuel fp m s).1 = .running s')
    (h2 : (runFastTraceFuel fp n s').1
      = .running s'')
    (h3 : (runFastTraceFuel fp k s'').1
      = .running s''')
    (h4 : (runFastTraceFuel fp l s''').1
      = .running s'''')
    (h5 : (runFastTraceFuel fp p s'''').1
      = .running s''''') :
    (runFastTraceFuel fp (m + n + k + l + p + q) s).2.length
      = m + n + k + l + p
        + (runFastTraceFuel fp q s''''').2.length := by
  rw [runFastTraceFuel_append_six_running fp m n k l p q
    s s' s'' s''' s'''' s''''' h1 h2 h3 h4 h5]
  simp only []
  rw [List.length_append, List.length_append,
    List.length_append, List.length_append,
    List.length_append,
    runFastTraceFuel_trace_length_eq_of_running fp m
      s s' h1,
    runFastTraceFuel_trace_length_eq_of_running fp n
      s' s'' h2,
    runFastTraceFuel_trace_length_eq_of_running fp k
      s'' s''' h3,
    runFastTraceFuel_trace_length_eq_of_running fp l
      s''' s'''' h4,
    runFastTraceFuel_trace_length_eq_of_running fp p
      s'''' s''''' h5]

/-- Checkpoint composition across six boundaries,
    concrete form: if six successive fuel segments each
    end still running, the whole
    `m + n + k + l + p + q + r` run is the seventh
    segment from the sixth checkpoint, with the seven
    segment traces concatenating in order. Composed from
    `runFastTraceFuel_append_six_running` and
    `runFastTraceFuel_append_running`; this is the
    six-boundary step a chunked kernel decide relies on
    when a decided execution spans more than six chunks,
    stated without abstraction so the checkpoint states
    themselves chain. -/
theorem runFastTraceFuel_append_seven_running
    (fp : FProg) (m n k l p q r : Nat)
    (s s' s'' s''' s'''' s''''' s'''''' : FState)
    (h1 : (runFastTraceFuel fp m s).1 = .running s')
    (h2 : (runFastTraceFuel fp n s').1 = .running s'')
    (h3 : (runFastTraceFuel fp k s'').1
      = .running s''')
    (h4 : (runFastTraceFuel fp l s''').1
      = .running s'''')
    (h5 : (runFastTraceFuel fp p s'''').1
      = .running s''''')
    (h6 : (runFastTraceFuel fp q s''''').1
      = .running s'''''') :
    runFastTraceFuel fp (m + n + k + l + p + q + r) s
      = ((runFastTraceFuel fp r s'''''').1,
          (runFastTraceFuel fp m s).2
            ++ (runFastTraceFuel fp n s').2
            ++ (runFastTraceFuel fp k s'').2
            ++ (runFastTraceFuel fp l s''').2
            ++ (runFastTraceFuel fp p s'''').2
            ++ (runFastTraceFuel fp q s''''').2
            ++ (runFastTraceFuel fp r s'''''').2) := by
  have hmnklpq := runFastTraceFuel_append_six_running fp
    m n k l p q s s' s'' s''' s'''' s''''' h1 h2 h3 h4 h5
  have hfirst :
      (runFastTraceFuel fp (m + n + k + l + p + q) s).1
        = .running s'''''' := by
    rw [hmnklpq]
    exact h6
  have hwhole := runFastTraceFuel_append_running fp
    (m + n + k + l + p + q) r s s'''''' hfirst
  rw [hwhole, hmnklpq, List.append_assoc,
    List.append_assoc, List.append_assoc,
    List.append_assoc, List.append_assoc]

/-- Trace length across six concrete checkpoints: if
    the first six fuel segments each end still running,
    the whole `m + n + k + l + p + q + r` run's trace
    has exactly `m + n + k + l + p + q` pcs from the
    first six segments plus the continuation's trace
    length from the sixth checkpoint -- no boundary
    drops or duplicates a pc, and each running segment
    contributes its full fuel. Composed from
    `runFastTraceFuel_append_seven_running`,
    `List.length_append` and
    `runFastTraceFuel_trace_length_eq_of_running`, so
    the step counts a chunked kernel decide pins over
    seven successive chunks add up to the whole
    execution's trace length with every boundary counted
    once. -/
theorem runFastTraceFuel_append_seven_running_trace_length
    (fp : FProg) (m n k l p q r : Nat)
    (s s' s'' s''' s'''' s''''' s'''''' : FState)
    (h1 : (runFastTraceFuel fp m s).1 = .running s')
    (h2 : (runFastTraceFuel fp n s').1
      = .running s'')
    (h3 : (runFastTraceFuel fp k s'').1
      = .running s''')
    (h4 : (runFastTraceFuel fp l s''').1
      = .running s'''')
    (h5 : (runFastTraceFuel fp p s'''').1
      = .running s''''')
    (h6 : (runFastTraceFuel fp q s''''').1
      = .running s'''''') :
    (runFastTraceFuel fp
        (m + n + k + l + p + q + r) s).2.length
      = m + n + k + l + p + q
        + (runFastTraceFuel fp r s'''''').2.length := by
  rw [runFastTraceFuel_append_seven_running fp
    m n k l p q r s s' s'' s''' s'''' s''''' s''''''
    h1 h2 h3 h4 h5 h6]
  simp only []
  rw [List.length_append, List.length_append,
    List.length_append, List.length_append,
    List.length_append, List.length_append,
    runFastTraceFuel_trace_length_eq_of_running fp m
      s s' h1,
    runFastTraceFuel_trace_length_eq_of_running fp n
      s' s'' h2,
    runFastTraceFuel_trace_length_eq_of_running fp k
      s'' s''' h3,
    runFastTraceFuel_trace_length_eq_of_running fp l
      s''' s'''' h4,
    runFastTraceFuel_trace_length_eq_of_running fp p
      s'''' s''''' h5,
    runFastTraceFuel_trace_length_eq_of_running fp q
      s''''' s'''''' h6]


/-- A chain of running checkpoints over an arbitrary
    list of fuel segments: starting in `s`, each segment
    in `ms` ends still running in the next checkpoint
    state, and the last segment ends still running in
    `send`. The empty list is the zero-checkpoint chain
    (`send = s`); `cons` prepends one running segment.
    This is the arbitrary-length form of the concrete
    one- to six-checkpoint hypotheses above: a chunked
    kernel decide with any number of chunks is a chain
    over its chunk fuels, not only up to six. -/
inductive RunningCheckpoints (fp : FProg) :
    FState → List Nat → FState → Prop where
  | nil (s : FState) : RunningCheckpoints fp s [] s
  | cons {s s' s'' : FState} {m : Nat} {ms : List Nat}
      (h : (runFastTraceFuel fp m s).1 = .running s')
      (rest : RunningCheckpoints fp s' ms s'') :
      RunningCheckpoints fp s (m :: ms) s''

/-- Checkpoint chains compose: a chain over `ms` from
    `s` to `smid` followed by a chain over `ns` from
    `smid` to `send` is a chain over `ms ++ ns` from
    `s` to `send`, for arbitrary segment counts on both
    sides. Induction on the first chain; the boundary
    state `smid` is shared, so no segment is dropped or
    duplicated at the join. -/
theorem runningCheckpoints_append {fp : FProg}
    {s smid send : FState} {ms ns : List Nat}
    (h1 : RunningCheckpoints fp s ms smid)
    (h2 : RunningCheckpoints fp smid ns send) :
    RunningCheckpoints fp s (ms ++ ns) send := by
  induction h1 with
  | nil _ => exact h2
  | cons h _ ih => exact .cons h (ih h2)

/-- Arbitrary checkpoint composition, by induction on
    the chain: if `ms` is a chain of running checkpoint
    segments from `s` to `send`, then for every final
    fuel `k` the whole `ms.sum + k` run is the final
    segment from `send`, with the whole trace a prefix
    trace of length exactly `ms.sum` (the concatenation
    of the chain segments' traces, in order) followed
    by the final segment's trace. This generalizes the
    concrete one- to six-checkpoint composition
    theorems above (`runFastTraceFuel_append_running`
    through `runFastTraceFuel_append_seven_running`) to
    an arbitrary number of checkpoints: each running
    segment contributes its full fuel to the prefix
    length (`runFastTraceFuel_trace_length_eq_of_running`)
    and the traces concatenate at every boundary
    (`runFastTraceFuel_append_running`), so a chunked
    kernel decide over any number of chunks chains into
    the unsegmented execution with every boundary
    counted once. -/
theorem runFastTraceFuel_runningCheckpoints
    {fp : FProg} {s send : FState} {ms : List Nat}
    (hchain : RunningCheckpoints fp s ms send)
    (k : Nat) :
    ∃ pre : List Nat, pre.length = ms.sum
      ∧ runFastTraceFuel fp (ms.sum + k) s
        = ((runFastTraceFuel fp k send).1,
            pre ++ (runFastTraceFuel fp k send).2) := by
  induction hchain with
  | nil s =>
      exact ⟨[], rfl, by simp⟩
  | @cons s s' s'' m ms h _ ih =>
      obtain ⟨pre, hlen, hwhole⟩ := ih
      refine ⟨(runFastTraceFuel fp m s).2 ++ pre, ?_, ?_⟩
      · rw [List.length_append,
          runFastTraceFuel_trace_length_eq_of_running
            fp m s s' h, hlen]
        rfl
      · have hsplit := runFastTraceFuel_append_running
          fp m (ms.sum + k) s s' h
        have hfuel : (m :: ms).sum + k
            = m + (ms.sum + k) := by
          simp [Nat.add_assoc]
        rw [hfuel, hsplit, hwhole]
        simp [List.append_assoc]

/-- Trace length across an arbitrary checkpoint chain:
    the whole `ms.sum + k` run's trace has exactly
    `ms.sum` pcs from the chain segments plus the final
    segment's trace length from `send`, for a chain of
    any length. This is the arbitrary-checkpoint form
    of the concrete trace-length theorems above
    (`runFastTraceFuel_append_running_trace_length`
    through
    `runFastTraceFuel_append_seven_running_trace_length`):
    no boundary drops or duplicates a pc, however many
    chunks the decide spans. Composed from
    `runFastTraceFuel_runningCheckpoints` and
    `List.length_append`. -/
theorem runFastTraceFuel_runningCheckpoints_trace_length
    {fp : FProg} {s send : FState} {ms : List Nat}
    (hchain : RunningCheckpoints fp s ms send)
    (k : Nat) :
    (runFastTraceFuel fp (ms.sum + k) s).2.length
      = ms.sum
        + (runFastTraceFuel fp k send).2.length := by
  obtain ⟨pre, hlen, hwhole⟩ :=
    runFastTraceFuel_runningCheckpoints hchain k
  rw [hwhole]
  simp only []
  rw [List.length_append, hlen]

/-- Outcome across an arbitrary checkpoint chain: the
    whole `ms.sum + k` run's outcome is exactly the
    final segment's outcome from `send`, for a chain of
    any length -- the chain segments, all still running
    at their boundaries, decide nothing about the final
    outcome beyond reaching `send`. Composed from
    `runFastTraceFuel_runningCheckpoints`. -/
theorem runFastTraceFuel_runningCheckpoints_outcome
    {fp : FProg} {s send : FState} {ms : List Nat}
    (hchain : RunningCheckpoints fp s ms send)
    (k : Nat) :
    (runFastTraceFuel fp (ms.sum + k) s).1
      = (runFastTraceFuel fp k send).1 := by
  obtain ⟨pre, _, hwhole⟩ :=
    runFastTraceFuel_runningCheckpoints hchain k
  rw [hwhole]

/-- Packed trace across an arbitrary checkpoint chain:
    for every base, the packed trace of the whole
    `ms.sum + k` run is the packed prefix trace (length
    exactly `ms.sum`) plus `base ^ ms.sum` times the
    packed final segment from `send`, for a chain of
    any length. This is the arbitrary-checkpoint form
    of `runFastTraceFuel_append_running_packTrace`: the
    packed segments a chunk decide pins sit at exactly
    their cumulative fuel offsets in the whole
    execution's packed trace, however many chunks there
    are. Composed from
    `runFastTraceFuel_runningCheckpoints` and
    `packTrace_append`. -/
theorem runFastTraceFuel_runningCheckpoints_packTrace
    {fp : FProg} {s send : FState} {ms : List Nat}
    (hchain : RunningCheckpoints fp s ms send)
    (k base : Nat) :
    ∃ pre : List Nat, pre.length = ms.sum
      ∧ packTrace base
          (runFastTraceFuel fp (ms.sum + k) s).2
        = packTrace base pre
          + base ^ ms.sum
            * packTrace base
                (runFastTraceFuel fp k send).2 := by
  obtain ⟨pre, hlen, hwhole⟩ :=
    runFastTraceFuel_runningCheckpoints hchain k
  refine ⟨pre, hlen, ?_⟩
  rw [hwhole]
  simp only []
  rw [packTrace_append, hlen]


/-- Trace composition across a checkpoint: if the first
    fuel segment ends still running in `s'`, the whole
    trace is the first segment's trace followed by the
    second segment's trace from `s'`. With `runFuel_append`
    this is what chains checkpointed chunks into one
    execution. -/
theorem traceFuel_append_running (prog : Prog) :
    ∀ (m n : Nat) (s s' : State),
      runFuel prog m s = .running s' →
      traceFuel prog (m + n) s
        = traceFuel prog m s ++ traceFuel prog n s' := by
  intro m
  induction m with
  | zero =>
      intro n s s' h
      have : s' = s := by
        have h' : runFuel prog 0 s = .running s' := h
        simp only [runFuel] at h'
        injection h' with h''
        exact h''.symm
      subst this
      simp [traceFuel]
  | succ m ih =>
      intro n s s' h
      have hstep : ∃ s'', step prog s = .running s''
          ∧ runFuel prog m s'' = .running s' := by
        have h' : (match step prog s with
            | .running s'' => runFuel prog m s''
            | o => o) = .running s' := h
        cases hst : step prog s with
        | running s'' => exact ⟨s'', rfl, by rwa [hst] at h'⟩
        | halted r0 s'' => rw [hst] at h'; simp at h'
        | fault f s'' => rw [hst] at h'; simp at h'
      obtain ⟨s'', hst, hrun⟩ := hstep
      have h1 : traceFuel prog (m + 1 + n) s
          = s.pc :: traceFuel prog (m + n) s'' := by
        have : m + 1 + n = (m + n) + 1 := by omega
        rw [this, traceFuel_succ, hst]
      have h2 : traceFuel prog (m + 1) s
          = s.pc :: traceFuel prog m s'' := by
        rw [traceFuel_succ, hst]
      rw [h1, h2, ih n s'' s' hrun]
      rfl

theorem pagedSlot_length (pages : List Nat)
    (slotsPerPage pc : Nat) :
    (pagedSlot pages slotsPerPage pc).length = 8 :=
  toBytes_length 8 _

theorem fInsnAt_none {fp : FProg} {pc : Nat}
    (h : ¬ pc < fp.slotCount) : fInsnAt fp pc = none := by
  simp [fInsnAt, h]

theorem fInsnAt_some {fp : FProg} {pc : Nat}
    (h : pc < fp.slotCount) :
    fInsnAt fp pc
      = some (decodeSlot
          (pagedSlot fp.textPages fp.slotsPerPage pc)
          (pagedSlot fp.textPages fp.slotsPerPage (pc + 1))) := by
  simp [fInsnAt, h]

theorem pagedMem_image {imagePages inputPages : List Nat}
    {pageSize imageLen inputLen a : Nat}
    (h1 : programBase ≤ a) (h2 : a < programBase + imageLen) :
    pagedMem imagePages inputPages pageSize imageLen inputLen a
      = pagedByte imagePages pageSize (a - programBase) := by
  simp [pagedMem, h1, h2]

theorem pagedMem_input {imagePages inputPages : List Nat}
    {pageSize imageLen inputLen a : Nat}
    (himg : ¬ (programBase ≤ a ∧ a < programBase + imageLen))
    (h1 : inputBase ≤ a) (h2 : a < inputBase + inputLen) :
    pagedMem imagePages inputPages pageSize imageLen inputLen a
      = pagedByte inputPages pageSize (a - inputBase) := by
  unfold pagedMem
  have hb1 : (programBase ≤ a
      && a < programBase + imageLen) = false := by
    by_cases ha : programBase ≤ a
      <;> by_cases hb : a < programBase + imageLen
    · exact absurd ⟨ha, hb⟩ himg
    · simp [hb]
    · simp [ha]
    · simp [ha]
  rw [hb1]
  simp [h1, h2]

theorem pagedMem_zero {imagePages inputPages : List Nat}
    {pageSize imageLen inputLen a : Nat}
    (himg : ¬ (programBase ≤ a ∧ a < programBase + imageLen))
    (hin : ¬ (inputBase ≤ a ∧ a < inputBase + inputLen)) :
    pagedMem imagePages inputPages pageSize imageLen inputLen a
      = 0 := by
  unfold pagedMem
  have hb1 : (programBase ≤ a
      && a < programBase + imageLen) = false := by
    by_cases ha : programBase ≤ a
      <;> by_cases hb : a < programBase + imageLen
    · exact absurd ⟨ha, hb⟩ himg
    · simp [hb]
    · simp [ha]
    · simp [ha]
  have hb2 : (inputBase ≤ a
      && a < inputBase + inputLen) = false := by
    by_cases ha : inputBase ≤ a
      <;> by_cases hb : a < inputBase + inputLen
    · exact absurd ⟨ha, hb⟩ hin
    · simp [hb]
    · simp [ha]
    · simp [ha]
  rw [hb1, hb2]
  rfl

theorem fInitState_regs_length (imageLen inputLen : Nat)
    (baseMem : Nat → Nat) (entryPc : Nat) :
    (fInitState imageLen inputLen baseMem entryPc).regs.length
      = 11 := rfl

/-- The fast entry state abstracts to the semantics entry
    state (same registers, regions, empty stack/logs) at
    the entry pc, over whatever base memory encoding. -/
theorem absState_fInitState (imageLen inputLen : Nat)
    (baseMem : Nat → Nat) (entryPc : Nat) :
    absState (fInitState imageLen inputLen baseMem entryPc)
      = { initState imageLen inputLen baseMem with
          pc := entryPc } := by
  unfold absState fInitState initState fMem fReg
  congr 1
  funext i
  match i with
  | 0 => rfl
  | 1 => rfl
  | 2 => rfl
  | 3 => rfl
  | 4 => rfl
  | 5 => rfl
  | 6 => rfl
  | 7 => rfl
  | 8 => rfl
  | 9 => rfl
  | 10 => rfl
  | _ + 11 => rfl



/-- Abort syscall step, semantics layer: faults with
    `.abort` in exactly the pre-step state. No register,
    pc, stack, memory, log or return-data change is
    modelled, matching the interpreter raising its abort
    fault before any state update. -/
theorem syscallStep_abort (s : State) :
    syscallStep s .abort = .fault .abort s := rfl

/-- sol_log_ syscall step on a readable r1/r2 range,
    semantics layer: appends exactly the byte snapshot
    `readList s.mem (s.regs 1) (s.regs 2)` (whose length
    is r2) as one new log entry after the existing logs,
    zeroes r0, leaves every other register, the stack,
    memory, regions and return data unchanged, and
    advances pc by one. -/
theorem syscallStep_log_ok {s : State}
    (h : accessOk s.regions (s.regs 1) (s.regs 2) false
      = true) :
    ∃ s', syscallStep s .log = .running s'
      ∧ s'.logs = s.logs
          ++ [readList s.mem (s.regs 1) (s.regs 2)]
      ∧ (readList s.mem (s.regs 1) (s.regs 2)).length
          = s.regs 2
      ∧ s'.pc = s.pc + 1
      ∧ s'.regs 0 = 0
      ∧ (∀ j, j ≠ 0 → s'.regs j = s.regs j)
      ∧ s'.stack = s.stack
      ∧ s'.mem = s.mem
      ∧ s'.regions = s.regions
      ∧ s'.returnData = s.returnData := by
  refine ⟨{ setReg { s with
      logs := s.logs
        ++ [readList s.mem (s.regs 1) (s.regs 2)] } 0 0 with
    pc := s.pc + 1 }, ?_, rfl, readList_length _ _ _,
    rfl, ?_, ?_, rfl, rfl, rfl, rfl⟩
  · unfold syscallStep
    rw [h]
    rfl
  · simp [setReg]
  · intro j hj
    simp [setReg, hj]

/-- sol_log_ syscall step on an unreadable r1/r2 range,
    semantics layer: faults `unmappedRead` naming exactly
    r1/r2, in exactly the pre-step state; in particular
    no log entry is appended. -/
theorem syscallStep_log_unmapped {s : State}
    (h : accessOk s.regions (s.regs 1) (s.regs 2) false
      = false) :
    syscallStep s .log
      = .fault (.unmappedRead (s.regs 1) (s.regs 2)) s := by
  unfold syscallStep
  rw [h]
  rfl

/-- sol_log_ dichotomy, semantics layer: every log step
    either appends the r1/r2 snapshot and continues at
    pc + 1, or faults unmappedRead in place. There is no
    third outcome (no partial log, no halt). -/
theorem syscallStep_log_cases (s : State) :
    (∃ s', syscallStep s .log = .running s'
      ∧ s'.logs = s.logs
          ++ [readList s.mem (s.regs 1) (s.regs 2)]
      ∧ s'.pc = s.pc + 1)
    ∨ syscallStep s .log
        = .fault (.unmappedRead (s.regs 1) (s.regs 2)) s := by
  cases h : accessOk s.regions (s.regs 1) (s.regs 2) false with
  | true =>
      obtain ⟨s', hstep, hlogs, -, hpc, -⟩ :=
        syscallStep_log_ok h
      exact Or.inl ⟨s', hstep, hlogs, hpc⟩
  | false =>
      exact Or.inr (syscallStep_log_unmapped h)

/-- A call site resolved to abort steps to the abort
    fault in place, whatever immediate the call carries:
    the syscall table, not the immediate, decides. -/
theorem step_abort_call {prog : Prog} {s : State}
    {imm : Int}
    (hinsn : prog.insnAt s.pc = some (.callImm imm))
    (hsys : prog.syscallAt s.pc = some .abort) :
    step prog s = .fault .abort s := by
  unfold step
  rw [hinsn, hsys]
  rfl

/-- A call site resolved to sol_log_ steps by the log
    dichotomy: append the r1/r2 snapshot and continue at
    pc + 1, or fault unmappedRead in place. -/
theorem step_log_call_cases {prog : Prog} {s : State}
    {imm : Int}
    (hinsn : prog.insnAt s.pc = some (.callImm imm))
    (hsys : prog.syscallAt s.pc = some .log) :
    (∃ s', step prog s = .running s'
      ∧ s'.logs = s.logs
          ++ [readList s.mem (s.regs 1) (s.regs 2)]
      ∧ s'.pc = s.pc + 1)
    ∨ step prog s
        = .fault (.unmappedRead (s.regs 1) (s.regs 2)) s := by
  have hstep : step prog s = syscallStep s .log := by
    unfold step
    rw [hinsn, hsys]
  rw [hstep]
  exact syscallStep_log_cases s

/-- Abort is terminal under fuel: once a step faults
    `.abort`, any positive remaining fuel returns that
    same fault in that same state; execution does not
    resume past an abort call site. -/
theorem runFuel_abort_terminal {prog : Prog} {s : State}
    (h : step prog s = .fault .abort s) (n : Nat) :
    runFuel prog (n + 1) s = .fault .abort s := by
  show (match step prog s with
    | .running s' => runFuel prog n s'
    | o => o) = .fault .abort s
  rw [h]

/-- The abort pc is the last pc of its trace segment:
    with positive fuel the trace from an aborting step
    is exactly that one pc, nothing after it. -/
theorem traceFuel_abort_terminal {prog : Prog} {s : State}
    (h : step prog s = .fault .abort s) (n : Nat) :
    traceFuel prog (n + 1) s = [s.pc] := by
  show s.pc :: (match step prog s with
    | .running s' => traceFuel prog n s'
    | _ => []) = [s.pc]
  rw [h]

/-- Abort syscall step, fast layer: faults with `.abort`
    in exactly the pre-step state, as in the semantics
    layer (fSyscallStep_abs ties the two). -/
theorem fSyscallStep_abort (s : FState) :
    fSyscallStep s .abort = .fault .abort s := rfl

/-- sol_log_ syscall step on a readable r1/r2 range,
    fast layer: appends exactly the byte snapshot
    `readList (fMem s) (fReg s 1) (fReg s 2)` (length r2)
    after the existing logs, sets the register list to
    `s.regs.set 0 0`, leaves stack, write overlay, base
    memory, regions and return data unchanged, and
    advances pc by one. -/
theorem fSyscallStep_log_ok {s : FState}
    (h : accessOk s.regions (fReg s 1) (fReg s 2) false
      = true) :
    ∃ s', fSyscallStep s .log = .running s'
      ∧ s'.logs = s.logs
          ++ [readList (fMem s) (fReg s 1) (fReg s 2)]
      ∧ (readList (fMem s) (fReg s 1) (fReg s 2)).length
          = fReg s 2
      ∧ s'.pc = s.pc + 1
      ∧ s'.regs = s.regs.set 0 0
      ∧ s'.stack = s.stack
      ∧ s'.writes = s.writes
      ∧ s'.baseMem = s.baseMem
      ∧ s'.regions = s.regions
      ∧ s'.returnData = s.returnData := by
  refine ⟨{ fSetReg { s with
      logs := s.logs
        ++ [readList (fMem s) (fReg s 1) (fReg s 2)] }
      0 0 with pc := s.pc + 1 }, ?_, rfl,
    readList_length _ _ _, rfl, rfl, rfl, rfl, rfl, rfl,
    rfl⟩
  unfold fSyscallStep
  rw [h]
  rfl

/-- sol_log_ syscall step on an unreadable r1/r2 range,
    fast layer: faults `unmappedRead` naming exactly
    r1/r2, in exactly the pre-step state; no log entry
    is appended. -/
theorem fSyscallStep_log_unmapped {s : FState}
    (h : accessOk s.regions (fReg s 1) (fReg s 2) false
      = false) :
    fSyscallStep s .log
      = .fault (.unmappedRead (fReg s 1) (fReg s 2)) s := by
  unfold fSyscallStep
  rw [h]
  rfl

/-- A fast-layer call site resolved to abort steps to
    the abort fault in place. This is the step the
    kernel-decided abort executions end on. -/
theorem fStep_abort_call {fp : FProg} {s : FState}
    {imm : Int}
    (hinsn : fInsnAt fp s.pc = some (.callImm imm))
    (hsys : fSyscallAt fp.syscalls s.pc = some .abort) :
    fStep fp s = .fault .abort s := by
  unfold fStep
  rw [hinsn, hsys]
  rfl

/-- Abort is terminal in the fast layer too: with
    positive fuel the outcome is the abort fault in the
    pre-step state and the trace segment is exactly the
    abort pc. -/
theorem runFastTraceFuel_abort_terminal {fp : FProg}
    {s : FState}
    (h : fStep fp s = .fault .abort s) (n : Nat) :
    runFastTraceFuel fp (n + 1) s
      = (.fault .abort s, [s.pc]) := by
  show (match fStep fp s with
    | .running s' =>
        let r := runFastTraceFuel fp n s'
        (r.1, s.pc :: r.2)
    | o => (o, [s.pc])) = (.fault .abort s, [s.pc])
  rw [h]


/-- Exact sol_log_ step equation, semantics layer: the
    step is definitionally the readable/unreadable
    branch on `accessOk` of the r1/r2 range, with the
    full post-state named, not only its projections.
    Every classification below is read off this
    equation; there is no other branch. -/
theorem syscallStep_log_eq (s : State) :
    syscallStep s .log =
      if accessOk s.regions (s.regs 1) (s.regs 2) false
      then .running { setReg { s with
          logs := s.logs
            ++ [readList s.mem (s.regs 1) (s.regs 2)] }
          0 0 with pc := s.pc + 1 }
      else .fault (.unmappedRead (s.regs 1) (s.regs 2))
        s := by
  unfold syscallStep
  cases h : accessOk s.regions (s.regs 1) (s.regs 2)
    false <;> simp [h]

/-- Exact sol_log_ step equation, fast layer: the same
    branch, with the register list set at index 0 and
    the write overlay / base memory untouched. -/
theorem fSyscallStep_log_eq (s : FState) :
    fSyscallStep s .log =
      if accessOk s.regions (fReg s 1) (fReg s 2) false
      then .running { fSetReg { s with
          logs := s.logs
            ++ [readList (fMem s) (fReg s 1)
              (fReg s 2)] } 0 0 with pc := s.pc + 1 }
      else .fault (.unmappedRead (fReg s 1) (fReg s 2))
        s := by
  unfold fSyscallStep
  cases h : accessOk s.regions (fReg s 1) (fReg s 2)
    false <;> simp [h]

/-- sol_log_ runs iff the r1/r2 range is readable,
    semantics layer. The forward direction is the
    converse the step lemmas did not state: a running
    log outcome cannot come from an unreadable range. -/
theorem syscallStep_log_running_iff (s : State) :
    (∃ s', syscallStep s .log = .running s')
      ↔ accessOk s.regions (s.regs 1) (s.regs 2) false
        = true := by
  constructor
  · rintro ⟨s', h⟩
    cases hc : accessOk s.regions (s.regs 1) (s.regs 2)
      false with
    | true => rfl
    | false =>
        rw [syscallStep_log_unmapped hc] at h
        simp at h
  · intro h
    obtain ⟨s', hstep, -⟩ := syscallStep_log_ok h
    exact ⟨s', hstep⟩

/-- sol_log_ faults `unmappedRead` in place iff the
    r1/r2 range is unreadable, semantics layer: the
    fault outcome characterizes unreadability exactly,
    it is not merely implied by it. -/
theorem syscallStep_log_fault_iff (s : State) :
    syscallStep s .log
        = .fault (.unmappedRead (s.regs 1) (s.regs 2)) s
      ↔ accessOk s.regions (s.regs 1) (s.regs 2) false
        = false := by
  constructor
  · intro h
    cases hc : accessOk s.regions (s.regs 1) (s.regs 2)
      false with
    | false => rfl
    | true =>
        obtain ⟨s', hstep, -⟩ := syscallStep_log_ok hc
        rw [hstep] at h
        simp at h
  · intro h
    exact syscallStep_log_unmapped h

/-- sol_log_ never halts, semantics layer: the outcome
    is running or the unmappedRead fault, so a halted
    outcome in a decided execution never came from a
    log step. -/
theorem syscallStep_log_ne_halted (s : State)
    (r0 : Nat) (s' : State) :
    syscallStep s .log ≠ .halted r0 s' := by
  cases hc : accessOk s.regions (s.regs 1) (s.regs 2)
    false with
  | true =>
      obtain ⟨s'', hstep, -⟩ := syscallStep_log_ok hc
      rw [hstep]
      simp
  | false =>
      rw [syscallStep_log_unmapped hc]
      simp

/-- Every byte of a read snapshot is a byte: entries of
    `readList` are below 256, whatever the underlying
    memory function returns. -/
theorem readList_mem_lt (mem : Nat → Nat) (addr : Nat) :
    ∀ (n : Nat) (b : Nat),
      b ∈ readList mem addr n → b < 256 := by
  intro n
  induction n generalizing addr with
  | zero => intro b h; simp [readList] at h
  | succ n ih =>
      intro b h
      simp only [readList, List.mem_cons] at h
      rcases h with rfl | h
      · exact Nat.mod_lt _ (by omega)
      · exact ih (addr + 1) b h

/-- Snapshot bytes pointwise: entry `i` of the snapshot
    is the memory byte at `addr + i`, reduced mod 256.
    This is the byte-level content of a log entry. -/
theorem readList_getD (mem : Nat → Nat) (addr : Nat) :
    ∀ (n i : Nat), i < n →
      (readList mem addr n).getD i 0
        = mem (addr + i) % 256 := by
  intro n
  induction n generalizing addr with
  | zero => intro i hi; omega
  | succ n ih =>
      intro i hi
      cases i with
      | zero => simp [readList]
      | succ i =>
          have h := ih (addr + 1) i (by omega)
          rw [show addr + (i + 1) = addr + 1 + i by omega]
          simpa [readList, List.getD] using h

/-- A readable sol_log_ grows the log by exactly one
    entry: the previous entries are the prefix, the
    new last entry is exactly the r1/r2 snapshot, and
    every snapshot byte is below 256. No entry is
    dropped, reordered or rewritten. -/
theorem syscallStep_log_ok_logs {s : State}
    (h : accessOk s.regions (s.regs 1) (s.regs 2) false
      = true) :
    ∃ s', syscallStep s .log = .running s'
      ∧ s'.logs.length = s.logs.length + 1
      ∧ s'.logs.take s.logs.length = s.logs
      ∧ s'.logs.getLast?
          = some (readList s.mem (s.regs 1) (s.regs 2))
      ∧ ∀ b ∈ readList s.mem (s.regs 1) (s.regs 2),
          b < 256 := by
  obtain ⟨s', hstep, hlogs, -⟩ := syscallStep_log_ok h
  refine ⟨s', hstep, ?_, ?_, ?_,
    fun b hb => readList_mem_lt s.mem (s.regs 1)
      (s.regs 2) b hb⟩ <;> rw [hlogs] <;> simp

/-- Zero-length sol_log_: with r2 = 0 and a readable
    (empty) range the step still appends exactly one
    entry, the empty byte list, zeroes r0 and advances
    pc by one. Readability of the empty range is still
    the `accessOk` condition; r2 = 0 alone does not
    make an out-of-region address readable. -/
theorem syscallStep_log_zero {s : State}
    (h2 : s.regs 2 = 0)
    (h : accessOk s.regions (s.regs 1) (s.regs 2) false
      = true) :
    ∃ s', syscallStep s .log = .running s'
      ∧ s'.logs = s.logs ++ [[]]
      ∧ s'.pc = s.pc + 1
      ∧ s'.regs 0 = 0 := by
  obtain ⟨s', hstep, hlogs, -, hpc, hr0, -⟩ :=
    syscallStep_log_ok h
  refine ⟨s', hstep, ?_, hpc, hr0⟩
  rw [hlogs, h2]
  simp [readList]

/-- Two successive readable sol_log_ steps append the
    same snapshot twice: the first step changes only
    r0, pc and the log, so r1, r2, memory and regions
    facing the second step are the original ones, the
    second snapshot is byte-identical to the first,
    pc advances by two in total, and stack, memory,
    regions and return data are unchanged throughout.
    This is the two-log shape of the accepting Memo
    path, stated for the model. -/
theorem syscallStep_log_twice {s : State}
    (h : accessOk s.regions (s.regs 1) (s.regs 2) false
      = true) :
    ∃ s' s'', syscallStep s .log = .running s'
      ∧ syscallStep s' .log = .running s''
      ∧ s''.logs = s.logs
          ++ [readList s.mem (s.regs 1) (s.regs 2),
              readList s.mem (s.regs 1) (s.regs 2)]
      ∧ s''.pc = s.pc + 2
      ∧ s''.regs 0 = 0
      ∧ (∀ j, j ≠ 0 → s''.regs j = s.regs j)
      ∧ s''.stack = s.stack
      ∧ s''.mem = s.mem
      ∧ s''.regions = s.regions
      ∧ s''.returnData = s.returnData := by
  obtain ⟨s', h1, hlogs1, -, hpc1, -, hregs1, hstack1,
    hmem1, hregions1, hrd1⟩ := syscallStep_log_ok h
  have haccess : accessOk s'.regions (s'.regs 1)
      (s'.regs 2) false = true := by
    rw [hregions1, hregs1 1 (by omega),
      hregs1 2 (by omega)]
    exact h
  obtain ⟨s'', h2, hlogs2, -, hpc2, hr02, hregs2,
    hstack2, hmem2, hregions2, hrd2⟩ :=
    syscallStep_log_ok haccess
  have hsnap : readList s'.mem (s'.regs 1) (s'.regs 2)
      = readList s.mem (s.regs 1) (s.regs 2) := by
    rw [hmem1, hregs1 1 (by omega), hregs1 2 (by omega)]
  refine ⟨s', s'', h1, h2, ?_, by omega, hr02,
    fun j hj => by rw [hregs2 j hj]; exact hregs1 j hj,
    by rw [hstack2, hstack1], by rw [hmem2, hmem1],
    by rw [hregions2, hregions1], by rw [hrd2, hrd1]⟩
  rw [hlogs2, hlogs1, hsnap]
  simp [List.append_assoc]

/-- A readable sol_log_ call site steps to the running
    post-log state, semantics layer: exact outcome,
    not only the dichotomy. -/
theorem step_log_call_ok {prog : Prog} {s : State}
    {imm : Int}
    (hinsn : prog.insnAt s.pc = some (.callImm imm))
    (hsys : prog.syscallAt s.pc = some .log)
    (h : accessOk s.regions (s.regs 1) (s.regs 2) false
      = true) :
    ∃ s', step prog s = .running s'
      ∧ s'.logs = s.logs
          ++ [readList s.mem (s.regs 1) (s.regs 2)]
      ∧ s'.pc = s.pc + 1
      ∧ s'.regs 0 = 0
      ∧ (∀ j, j ≠ 0 → s'.regs j = s.regs j)
      ∧ s'.stack = s.stack
      ∧ s'.mem = s.mem
      ∧ s'.regions = s.regions
      ∧ s'.returnData = s.returnData := by
  have hstep : step prog s = syscallStep s .log := by
    unfold step
    rw [hinsn, hsys]
  obtain ⟨s', hlog, hlogs, -, hpc, hr0, hregs, hstack,
    hmem, hregions, hrd⟩ := syscallStep_log_ok h
  exact ⟨s', by rw [hstep]; exact hlog, hlogs, hpc, hr0,
    hregs, hstack, hmem, hregions, hrd⟩

/-- An unreadable sol_log_ call site faults
    `unmappedRead` in place, semantics layer. -/
theorem step_log_call_unmapped {prog : Prog} {s : State}
    {imm : Int}
    (hinsn : prog.insnAt s.pc = some (.callImm imm))
    (hsys : prog.syscallAt s.pc = some .log)
    (h : accessOk s.regions (s.regs 1) (s.regs 2) false
      = false) :
    step prog s
      = .fault (.unmappedRead (s.regs 1) (s.regs 2)) s := by
  unfold step
  rw [hinsn, hsys]
  exact syscallStep_log_unmapped h

/-- An unreadable sol_log_ call is terminal under fuel,
    semantics layer, like abort: any positive remaining
    fuel returns the same unmappedRead fault in the
    same state, and the trace segment is exactly the
    log pc. Execution does not resume past it and no
    log entry is appended on the way out. -/
theorem runFuel_log_unmapped_terminal {prog : Prog}
    {s : State} {imm : Int}
    (hinsn : prog.insnAt s.pc = some (.callImm imm))
    (hsys : prog.syscallAt s.pc = some .log)
    (h : accessOk s.regions (s.regs 1) (s.regs 2) false
      = false) (n : Nat) :
    runFuel prog (n + 1) s
      = .fault (.unmappedRead (s.regs 1) (s.regs 2)) s
      ∧ traceFuel prog (n + 1) s = [s.pc] := by
  have hstep := step_log_call_unmapped hinsn hsys h
  constructor
  · show (match step prog s with
      | .running s' => runFuel prog n s'
      | o => o) = _
    rw [hstep]
  · rw [traceFuel_succ, hstep]

/-- A readable sol_log_ call under fuel, semantics
    layer: the first fuel unit is exactly the log step
    (snapshot appended, pc + 1) and the remaining fuel
    runs from the post-log state, with the log pc at
    the head of the trace. -/
theorem runFuel_log_ok_succ {prog : Prog} {s : State}
    {imm : Int}
    (hinsn : prog.insnAt s.pc = some (.callImm imm))
    (hsys : prog.syscallAt s.pc = some .log)
    (h : accessOk s.regions (s.regs 1) (s.regs 2) false
      = true) (n : Nat) :
    ∃ s', step prog s = .running s'
      ∧ s'.logs = s.logs
          ++ [readList s.mem (s.regs 1) (s.regs 2)]
      ∧ s'.pc = s.pc + 1
      ∧ runFuel prog (n + 1) s = runFuel prog n s'
      ∧ traceFuel prog (n + 1) s
          = s.pc :: traceFuel prog n s' := by
  obtain ⟨s', hstep, hlogs, hpc, -⟩ :=
    step_log_call_ok hinsn hsys h
  refine ⟨s', hstep, hlogs, hpc, ?_, ?_⟩
  · show (match step prog s with
      | .running s'' => runFuel prog n s''
      | o => o) = _
    rw [hstep]
  · rw [traceFuel_succ, hstep]

/-- sol_log_ dichotomy, fast layer: every log step
    either appends the r1/r2 snapshot and continues at
    pc + 1, or faults unmappedRead in place. This is
    the fast-layer form the earlier leg stated only
    for the semantics layer. -/
theorem fSyscallStep_log_cases (s : FState) :
    (∃ s', fSyscallStep s .log = .running s'
      ∧ s'.logs = s.logs
          ++ [readList (fMem s) (fReg s 1) (fReg s 2)]
      ∧ s'.pc = s.pc + 1)
    ∨ fSyscallStep s .log
        = .fault (.unmappedRead (fReg s 1) (fReg s 2))
          s := by
  cases h : accessOk s.regions (fReg s 1) (fReg s 2)
    false with
  | true =>
      obtain ⟨s', hstep, hlogs, -, hpc, -⟩ :=
        fSyscallStep_log_ok h
      exact Or.inl ⟨s', hstep, hlogs, hpc⟩
  | false =>
      exact Or.inr (fSyscallStep_log_unmapped h)

/-- sol_log_ runs iff the r1/r2 range is readable, and
    faults unmappedRead in place iff it is not, fast
    layer; in particular it never halts. -/
theorem fSyscallStep_log_running_iff (s : FState) :
    (∃ s', fSyscallStep s .log = .running s')
      ↔ accessOk s.regions (fReg s 1) (fReg s 2) false
        = true := by
  constructor
  · rintro ⟨s', h⟩
    cases hc : accessOk s.regions (fReg s 1) (fReg s 2)
      false with
    | true => rfl
    | false =>
        rw [fSyscallStep_log_unmapped hc] at h
        simp at h
  · intro h
    obtain ⟨s', hstep, -⟩ := fSyscallStep_log_ok h
    exact ⟨s', hstep⟩

theorem fSyscallStep_log_fault_iff (s : FState) :
    fSyscallStep s .log
        = .fault (.unmappedRead (fReg s 1) (fReg s 2)) s
      ↔ accessOk s.regions (fReg s 1) (fReg s 2) false
        = false := by
  constructor
  · intro h
    cases hc : accessOk s.regions (fReg s 1) (fReg s 2)
      false with
    | false => rfl
    | true =>
        obtain ⟨s', hstep, -⟩ := fSyscallStep_log_ok hc
        rw [hstep] at h
        simp at h
  · intro h
    exact fSyscallStep_log_unmapped h

theorem fSyscallStep_log_ne_halted (s : FState)
    (r0 : Nat) (s' : FState) :
    fSyscallStep s .log ≠ .halted r0 s' := by
  cases hc : accessOk s.regions (fReg s 1) (fReg s 2)
    false with
  | true =>
      obtain ⟨s'', hstep, -⟩ := fSyscallStep_log_ok hc
      rw [hstep]
      simp
  | false =>
      rw [fSyscallStep_log_unmapped hc]
      simp

/-- A readable sol_log_ grows the fast-layer log by
    exactly one entry, previous entries as prefix, the
    snapshot as last entry, snapshot bytes below 256;
    the write overlay and base memory are unchanged,
    so the snapshot is taken from the same memory the
    next step sees. -/
theorem fSyscallStep_log_ok_logs {s : FState}
    (h : accessOk s.regions (fReg s 1) (fReg s 2) false
      = true) :
    ∃ s', fSyscallStep s .log = .running s'
      ∧ s'.logs.length = s.logs.length + 1
      ∧ s'.logs.take s.logs.length = s.logs
      ∧ s'.logs.getLast?
          = some (readList (fMem s) (fReg s 1)
              (fReg s 2))
      ∧ s'.writes = s.writes
      ∧ s'.baseMem = s.baseMem := by
  obtain ⟨s', hstep, hlogs, -, -, -, -, hwrites, hbase,
    -⟩ := fSyscallStep_log_ok h
  refine ⟨s', hstep, ?_, ?_, ?_, hwrites, hbase⟩ <;>
    rw [hlogs] <;> simp

/-- A readable sol_log_ call site steps to the running
    post-log state, fast layer: exact outcome. -/
theorem fStep_log_call_ok {fp : FProg} {s : FState}
    {imm : Int}
    (hinsn : fInsnAt fp s.pc = some (.callImm imm))
    (hsys : fSyscallAt fp.syscalls s.pc = some .log)
    (h : accessOk s.regions (fReg s 1) (fReg s 2) false
      = true) :
    ∃ s', fStep fp s = .running s'
      ∧ s'.logs = s.logs
          ++ [readList (fMem s) (fReg s 1) (fReg s 2)]
      ∧ s'.pc = s.pc + 1
      ∧ s'.regs = s.regs.set 0 0
      ∧ s'.stack = s.stack
      ∧ s'.writes = s.writes
      ∧ s'.baseMem = s.baseMem
      ∧ s'.regions = s.regions
      ∧ s'.returnData = s.returnData := by
  have hstep : fStep fp s = fSyscallStep s .log := by
    unfold fStep
    rw [hinsn, hsys]
  obtain ⟨s', hlog, hlogs, -, hpc, hregs, hstack,
    hwrites, hbase, hregions, hrd⟩ :=
    fSyscallStep_log_ok h
  exact ⟨s', by rw [hstep]; exact hlog, hlogs, hpc,
    hregs, hstack, hwrites, hbase, hregions, hrd⟩

/-- An unreadable sol_log_ call site faults
    `unmappedRead` in place, fast layer, and a call
    site resolved to sol_log_ steps by the fast
    dichotomy. -/
theorem fStep_log_call_unmapped {fp : FProg}
    {s : FState} {imm : Int}
    (hinsn : fInsnAt fp s.pc = some (.callImm imm))
    (hsys : fSyscallAt fp.syscalls s.pc = some .log)
    (h : accessOk s.regions (fReg s 1) (fReg s 2) false
      = false) :
    fStep fp s
      = .fault (.unmappedRead (fReg s 1) (fReg s 2)) s := by
  unfold fStep
  rw [hinsn, hsys]
  exact fSyscallStep_log_unmapped h

theorem fStep_log_call_cases {fp : FProg} {s : FState}
    {imm : Int}
    (hinsn : fInsnAt fp s.pc = some (.callImm imm))
    (hsys : fSyscallAt fp.syscalls s.pc = some .log) :
    (∃ s', fStep fp s = .running s'
      ∧ s'.logs = s.logs
          ++ [readList (fMem s) (fReg s 1) (fReg s 2)]
      ∧ s'.pc = s.pc + 1)
    ∨ fStep fp s
        = .fault (.unmappedRead (fReg s 1) (fReg s 2))
          s := by
  have hstep : fStep fp s = fSyscallStep s .log := by
    unfold fStep
    rw [hinsn, hsys]
  rw [hstep]
  exact fSyscallStep_log_cases s

/-- An unreadable sol_log_ call is terminal in the
    fast layer: positive remaining fuel returns the
    same unmappedRead fault in the pre-step state and
    the trace segment is exactly the log pc. -/
theorem runFastTraceFuel_log_unmapped_terminal
    {fp : FProg} {s : FState} {imm : Int}
    (hinsn : fInsnAt fp s.pc = some (.callImm imm))
    (hsys : fSyscallAt fp.syscalls s.pc = some .log)
    (h : accessOk s.regions (fReg s 1) (fReg s 2) false
      = false) (n : Nat) :
    runFastTraceFuel fp (n + 1) s
      = (.fault (.unmappedRead (fReg s 1) (fReg s 2)) s,
          [s.pc]) := by
  have hstep := fStep_log_call_unmapped hinsn hsys h
  show (match fStep fp s with
    | .running s' =>
        let r := runFastTraceFuel fp n s'
        (r.1, s.pc :: r.2)
    | o => (o, [s.pc])) = _
  rw [hstep]

/-- A readable sol_log_ call under fast fuel: the
    first fuel unit is exactly the log step and the
    remaining fuel runs from the post-log state, log
    pc at the head of the trace segment. -/
theorem runFastTraceFuel_log_ok_succ {fp : FProg}
    {s : FState} {imm : Int}
    (hinsn : fInsnAt fp s.pc = some (.callImm imm))
    (hsys : fSyscallAt fp.syscalls s.pc = some .log)
    (h : accessOk s.regions (fReg s 1) (fReg s 2) false
      = true) (n : Nat) :
    ∃ s', fStep fp s = .running s'
      ∧ s'.logs = s.logs
          ++ [readList (fMem s) (fReg s 1) (fReg s 2)]
      ∧ s'.pc = s.pc + 1
      ∧ runFastTraceFuel fp (n + 1) s
          = ((runFastTraceFuel fp n s').1,
              s.pc :: (runFastTraceFuel fp n s').2) := by
  obtain ⟨s', hstep, hlogs, hpc, -⟩ :=
    fStep_log_call_ok hinsn hsys h
  refine ⟨s', hstep, hlogs, hpc, ?_⟩
  show (match fStep fp s with
    | .running s'' =>
        let r := runFastTraceFuel fp n s''
        (r.1, s.pc :: r.2)
    | o => (o, [s.pc])) = _
  rw [hstep]

/-- A readable sol_log_ step is a one-fuel running
    checkpoint segment: it forms a `RunningCheckpoints`
    chain over `[1]` ending in the post-log state, so
    by the arbitrary checkpoint induction a chunked
    decide may cut a checkpoint immediately after a
    log step and still chain into the unsegmented
    execution. -/
theorem runningCheckpoints_log {fp : FProg}
    {s : FState} {imm : Int}
    (hinsn : fInsnAt fp s.pc = some (.callImm imm))
    (hsys : fSyscallAt fp.syscalls s.pc = some .log)
    (h : accessOk s.regions (fReg s 1) (fReg s 2) false
      = true) :
    ∃ s', RunningCheckpoints fp s [1] s'
      ∧ s'.logs = s.logs
          ++ [readList (fMem s) (fReg s 1) (fReg s 2)]
      ∧ s'.pc = s.pc + 1 := by
  obtain ⟨s', hstep, hlogs, hpc, hrun⟩ :=
    runFastTraceFuel_log_ok_succ hinsn hsys h 0
  refine ⟨s', .cons ?_ (.nil s'), hlogs, hpc⟩
  show (runFastTraceFuel fp 1 s).1 = .running s'
  rw [show (1 : Nat) = 0 + 1 from rfl, hrun]
  rfl

/-- A readable sol_log_ step prepends to an arbitrary
    checkpoint chain: if the post-log state chains
    over `ms` to `send`, the pre-log state chains over
    `1 :: ms` to `send`, and the whole run's outcome
    is the final segment's outcome by the arbitrary
    checkpoint induction. The log step is counted
    once, at the head, however long the chain is. -/
theorem runningCheckpoints_log_cons {fp : FProg}
    {s s' send : FState} {imm : Int} {ms : List Nat}
    (hinsn : fInsnAt fp s.pc = some (.callImm imm))
    (hsys : fSyscallAt fp.syscalls s.pc = some .log)
    (h : accessOk s.regions (fReg s 1) (fReg s 2) false
      = true)
    (hstep : fStep fp s = .running s')
    (hchain : RunningCheckpoints fp s' ms send) :
    RunningCheckpoints fp s (1 :: ms) send
      ∧ ∀ k : Nat,
          (runFastTraceFuel fp ((1 :: ms).sum + k) s).1
            = (runFastTraceFuel fp k send).1 := by
  have hseg : (runFastTraceFuel fp 1 s).1
      = .running s' := by
    show ((match fStep fp s with
      | .running s'' =>
          let r := runFastTraceFuel fp 0 s''
          (r.1, s.pc :: r.2)
      | o => (o, [s.pc]))).1 = .running s'
    rw [hstep]
    rfl
  have hwhole : RunningCheckpoints fp s (1 :: ms)
      send := .cons hseg hchain
  exact ⟨hwhole, fun k =>
    runFastTraceFuel_runningCheckpoints_outcome
      hwhole k⟩

/-- The two layers agree on sol_log_ exactly: under
    the 11-register bound, abstracting the fast log
    step is the semantics log step of the abstracted
    state, so the classification above is one
    classification, not two. -/
theorem syscallStep_log_abs {s : FState}
    (hlen : s.regs.length = 11) :
    syscallStep (absState s) .log
      = absOutcome (fSyscallStep s .log) :=
  fSyscallStep_abs hlen


/-- Abstract/fast simulation relation between a fast
    (kernel-executable) state and a semantics state:
    the fast register list has the 11 registers the
    semantics layer reads by index, and the semantics
    state is exactly the abstraction of the fast state
    (registers by list index, memory the overlay scan
    over the base memory, pc / stack / regions / logs /
    return data carried across). This is the relation
    the step, fuel and checkpoint simulation theorems
    below preserve; it is a relation between the two
    Lean layers only and says nothing by itself about
    the ELF, the interpreter or Agave. -/
def AbsSim (s : FState) (a : State) : Prop :=
  s.regs.length = 11 ∧ a = absState s

/-- Simulation relation lifted to outcomes: running
    outcomes relate by `AbsSim` (so the invariant is
    available for the next step), halted outcomes agree
    on the halt value and the abstracted final state,
    fault outcomes agree on the fault and the
    abstracted final state, and mismatched outcome
    kinds do not relate. -/
def AbsOutcomeSim : FOutcome → Outcome → Prop
  | .running s, .running a => AbsSim s a
  | .halted r s, .halted r' a => r = r' ∧ a = absState s
  | .fault f s, .fault f' a => f = f' ∧ a = absState s
  | _, _ => False

theorem absSim_absState {s : FState}
    (hlen : s.regs.length = 11) :
    AbsSim s (absState s) := ⟨hlen, rfl⟩

/-- Field reading of the simulation relation: a related
    semantics state has the fast state's pc, stack,
    regions, logs and return data, reads registers by
    fast list index and memory by the fast overlay
    scan, and the fast register list has length 11. -/
theorem absSim_fields {s : FState} {a : State}
    (hsim : AbsSim s a) :
    s.regs.length = 11
      ∧ (∀ i, a.regs i = fReg s i)
      ∧ a.pc = s.pc
      ∧ a.stack = s.stack
      ∧ a.mem = fMem s
      ∧ a.regions = s.regions
      ∧ a.logs = s.logs
      ∧ a.returnData = s.returnData := by
  obtain ⟨hlen, rfl⟩ := hsim
  exact ⟨hlen, fun _ => rfl, rfl, rfl, rfl, rfl, rfl, rfl⟩

/-- Converse field reading: any semantics state whose
    fields are the fast state's fields in the sense of
    `absSim_fields`, over an 11-register fast state,
    is related to it. The relation is therefore the
    field agreement, not an extra hidden condition. -/
theorem absSim_of_fields {s : FState} {a : State}
    (hlen : s.regs.length = 11)
    (hregs : a.regs = fun i => fReg s i)
    (hpc : a.pc = s.pc)
    (hstack : a.stack = s.stack)
    (hmem : a.mem = fMem s)
    (hregions : a.regions = s.regions)
    (hlogs : a.logs = s.logs)
    (hrd : a.returnData = s.returnData) :
    AbsSim s a := by
  obtain ⟨regs, pc, stack, mem, regions, logs, rd⟩ := a
  simp only [] at hregs hpc hstack hmem hregions hlogs hrd
  subst hregs
  subst hpc
  subst hstack
  subst hmem
  subst hregions
  subst hlogs
  subst hrd
  exact ⟨hlen, rfl⟩

/-- The entry states are related: the fast initial
    state simulates the semantics initial state at the
    entry pc, over any base-memory encoding, so a
    whole-execution simulation starts from `AbsSim`
    with no extra hypothesis. -/
theorem absSim_fInitState (imageLen inputLen : Nat)
    (baseMem : Nat → Nat) (entryPc : Nat) :
    AbsSim (fInitState imageLen inputLen baseMem entryPc)
      { initState imageLen inputLen baseMem with
        pc := entryPc } :=
  ⟨fInitState_regs_length imageLen inputLen baseMem
      entryPc,
    (absState_fInitState imageLen inputLen baseMem
      entryPc).symm⟩

/-- Exact reading of the outcome relation: related
    outcomes are exactly the abstraction equation
    `a = absOutcome o` plus, in the running case only,
    the 11-register invariant the next step needs.
    Halted and fault outcomes carry no register-length
    claim, because no further step is taken from them. -/
theorem absOutcomeSim_iff {o : FOutcome} {a : Outcome} :
    AbsOutcomeSim o a
      ↔ a = absOutcome o
        ∧ ∀ s, o = .running s → s.regs.length = 11 := by
  cases o with
  | running s =>
      cases a with
      | running a =>
          constructor
          · rintro ⟨hlen, rfl⟩
            refine ⟨rfl, fun s' h => ?_⟩
            injection h with h'
            subst h'
            exact hlen
          · rintro ⟨h, hlen⟩
            injection h with h'
            subst h'
            exact ⟨hlen s rfl, rfl⟩
      | halted r a => simp [AbsOutcomeSim, absOutcome]
      | fault f a => simp [AbsOutcomeSim, absOutcome]
  | halted r s =>
      cases a with
      | running a => simp [AbsOutcomeSim, absOutcome]
      | halted r' a =>
          constructor
          · rintro ⟨rfl, rfl⟩
            exact ⟨rfl, fun s' h => by simp at h⟩
          · rintro ⟨h, -⟩
            injection h with h1 h2
            exact ⟨h1.symm, h2⟩
      | fault f a => simp [AbsOutcomeSim, absOutcome]
  | fault f s =>
      cases a with
      | running a => simp [AbsOutcomeSim, absOutcome]
      | halted r a => simp [AbsOutcomeSim, absOutcome]
      | fault f' a =>
          constructor
          · rintro ⟨rfl, rfl⟩
            exact ⟨rfl, fun s' h => by simp at h⟩
          · rintro ⟨h, -⟩
            injection h with h1 h2
            exact ⟨h1.symm, h2⟩

/-- One-step simulation: from related states, under
    the destination bound on the instruction the fast
    program presents at the current pc, the semantics
    step of the related state is related to the fast
    step. In the running case the successor states are
    again `AbsSim`-related (the register-length
    invariant is preserved by `fStep_regs_length`);
    halted and fault steps agree on the halt value /
    fault and the abstracted final state. -/
theorem fStep_absSim {fp : FProg} {s : FState}
    {a : State}
    (hdst : ∀ insn, fInsnAt fp s.pc = some insn
      → insnDstOk insn)
    (hsim : AbsSim s a) :
    AbsOutcomeSim (fStep fp s) (step (absProg fp) a) := by
  obtain ⟨hlen, rfl⟩ := hsim
  rw [fStep_abs hlen hdst]
  cases hfast : fStep fp s with
  | running s' =>
      exact ⟨by
        have h := fStep_regs_length hfast
        omega, rfl⟩
  | halted r s' => exact ⟨rfl, rfl⟩
  | fault f s' => exact ⟨rfl, rfl⟩

/-- One-step simulation with the destination bound
    discharged by the kernel-decidable whole-text
    checker `fDstBoundOk`, as a chunked decide over a
    paged text discharges it. -/
theorem fStep_absSim_of_dstBoundOk {fp : FProg}
    {s : FState} {a : State}
    (hbound : fDstBoundOk fp = true)
    (hsim : AbsSim s a) :
    AbsOutcomeSim (fStep fp s) (step (absProg fp) a) :=
  fStep_absSim
    (fun insn hinsn => fDstBoundOk_sound hbound s.pc
      insn hinsn) hsim

/-- Fuel simulation, by induction on fuel through the
    one-step simulation: from related states, under
    the destination bound on every instruction the
    fast program can present, the fast bounded
    execution and the semantics bounded execution end
    in related outcomes with identical pc traces, for
    every fuel. The induction goes through the
    relation, so a still-running outcome at any fuel
    carries `AbsSim` for the successor states and the
    simulation can be resumed from there; this is the
    relation form of `runFastTraceFuel_abs`. -/
theorem runFastTraceFuel_absSim {fp : FProg}
    (hdst : ∀ pc insn, fInsnAt fp pc = some insn
      → insnDstOk insn) :
    ∀ (n : Nat) (s : FState) (a : State),
      AbsSim s a
      → AbsOutcomeSim (runFastTraceFuel fp n s).1
          (runFuel (absProg fp) n a)
        ∧ (runFastTraceFuel fp n s).2
          = traceFuel (absProg fp) n a := by
  intro n
  induction n with
  | zero => intro s a hsim; exact ⟨hsim, rfl⟩
  | succ n ih =>
      intro s a hsim
      obtain ⟨hlen, rfl⟩ := hsim
      have hstep := fStep_abs hlen (hdst s.pc)
      cases hfast : fStep fp s with
      | running s' =>
          have hlen' : s'.regs.length = 11 := by
            have h := fStep_regs_length hfast
            omega
          obtain ⟨hout, htrace⟩ :=
            ih s' (absState s') ⟨hlen', rfl⟩
          have hrun : runFuel (absProg fp) (n + 1)
                (absState s)
              = runFuel (absProg fp) n (absState s') := by
            show (match step (absProg fp) (absState s)
                  with
                  | .running s'' =>
                      runFuel (absProg fp) n s''
                  | o => o) = _
            rw [hstep, hfast]
            rfl
          simp only [runFastTraceFuel, hfast]
          constructor
          · show AbsOutcomeSim
              (runFastTraceFuel fp n s').1 _
            rw [hrun]
            exact hout
          · show s.pc :: (runFastTraceFuel fp n s').2 = _
            rw [htrace, traceFuel_succ, hstep, hfast]
            rfl
      | halted r s' =>
          have hrun : runFuel (absProg fp) (n + 1)
                (absState s)
              = .halted r (absState s') := by
            show (match step (absProg fp) (absState s)
                  with
                  | .running s'' =>
                      runFuel (absProg fp) n s''
                  | o => o) = _
            rw [hstep, hfast]
            rfl
          simp only [runFastTraceFuel, hfast]
          constructor
          · show AbsOutcomeSim (.halted r s') _
            rw [hrun]
            exact ⟨rfl, rfl⟩
          · show [s.pc] = _
            rw [traceFuel_succ, hstep, hfast]
            rfl
      | fault f s' =>
          have hrun : runFuel (absProg fp) (n + 1)
                (absState s)
              = .fault f (absState s') := by
            show (match step (absProg fp) (absState s)
                  with
                  | .running s'' =>
                      runFuel (absProg fp) n s''
                  | o => o) = _
            rw [hstep, hfast]
            rfl
          simp only [runFastTraceFuel, hfast]
          constructor
          · show AbsOutcomeSim (.fault f s') _
            rw [hrun]
            exact ⟨rfl, rfl⟩
          · show [s.pc] = _
            rw [traceFuel_succ, hstep, hfast]
            rfl

/-- Fuel simulation with the destination bound
    discharged by the whole-text checker. -/
theorem runFastTraceFuel_absSim_of_dstBoundOk
    {fp : FProg} (hbound : fDstBoundOk fp = true) :
    ∀ (n : Nat) (s : FState) (a : State),
      AbsSim s a
      → AbsOutcomeSim (runFastTraceFuel fp n s).1
          (runFuel (absProg fp) n a)
        ∧ (runFastTraceFuel fp n s).2
          = traceFuel (absProg fp) n a :=
  runFastTraceFuel_absSim (fDstBoundOk_sound hbound)

/-- The simulation is two-way on running outcomes:
    the semantics execution ends running in `a'` after
    `n` fuel iff the fast execution ends running in
    some `s'` related to `a'`. The abstract layer
    reaches no running state the fast layer does not
    reach, and vice versa. -/
theorem absSim_runFuel_running_iff {fp : FProg}
    {s : FState} {a a' : State} {n : Nat}
    (hbound : fDstBoundOk fp = true)
    (hsim : AbsSim s a) :
    (∃ s', (runFastTraceFuel fp n s).1 = .running s'
      ∧ AbsSim s' a')
      ↔ runFuel (absProg fp) n a = .running a' := by
  have hout := (runFastTraceFuel_absSim_of_dstBoundOk
    hbound n s a hsim).1
  obtain ⟨hrun, hlen⟩ := absOutcomeSim_iff.mp hout
  constructor
  · rintro ⟨s', hfast, -, rfl⟩
    rw [hrun, hfast]
    rfl
  · intro h
    cases hfast : (runFastTraceFuel fp n s).1 with
    | running s' =>
        refine ⟨s', rfl, hlen s' hfast, ?_⟩
        rw [hfast] at hrun
        rw [h] at hrun
        injection hrun with h'
    | halted r s' =>
        rw [hfast] at hrun
        rw [h] at hrun
        simp [absOutcome] at hrun
    | fault f s' =>
        rw [hfast] at hrun
        rw [h] at hrun
        simp [absOutcome] at hrun

/-- Two-way on halted outcomes: the semantics
    execution halts with value `r` in `a'` after `n`
    fuel iff the fast execution halts with the same
    value in a state abstracting to `a'`. -/
theorem absSim_runFuel_halted_iff {fp : FProg}
    {s : FState} {a a' : State} {n r : Nat}
    (hbound : fDstBoundOk fp = true)
    (hsim : AbsSim s a) :
    (∃ s', (runFastTraceFuel fp n s).1 = .halted r s'
      ∧ a' = absState s')
      ↔ runFuel (absProg fp) n a = .halted r a' := by
  have hout := (runFastTraceFuel_absSim_of_dstBoundOk
    hbound n s a hsim).1
  obtain ⟨hrun, -⟩ := absOutcomeSim_iff.mp hout
  constructor
  · rintro ⟨s', hfast, rfl⟩
    rw [hrun, hfast]
    rfl
  · intro h
    cases hfast : (runFastTraceFuel fp n s).1 with
    | running s' =>
        rw [hfast] at hrun
        rw [h] at hrun
        simp [absOutcome] at hrun
    | halted r' s' =>
        rw [hfast] at hrun
        rw [h] at hrun
        injection hrun with h1 h2
        exact ⟨s', by rw [h1], h2⟩
    | fault f s' =>
        rw [hfast] at hrun
        rw [h] at hrun
        simp [absOutcome] at hrun

/-- Two-way on fault outcomes: the semantics
    execution faults with `f` in `a'` after `n` fuel
    iff the fast execution faults with the same fault
    in a state abstracting to `a'`. -/
theorem absSim_runFuel_fault_iff {fp : FProg}
    {s : FState} {a a' : State} {n : Nat} {f : Fault}
    (hbound : fDstBoundOk fp = true)
    (hsim : AbsSim s a) :
    (∃ s', (runFastTraceFuel fp n s).1 = .fault f s'
      ∧ a' = absState s')
      ↔ runFuel (absProg fp) n a = .fault f a' := by
  have hout := (runFastTraceFuel_absSim_of_dstBoundOk
    hbound n s a hsim).1
  obtain ⟨hrun, -⟩ := absOutcomeSim_iff.mp hout
  constructor
  · rintro ⟨s', hfast, rfl⟩
    rw [hrun, hfast]
    rfl
  · intro h
    cases hfast : (runFastTraceFuel fp n s).1 with
    | running s' =>
        rw [hfast] at hrun
        rw [h] at hrun
        simp [absOutcome] at hrun
    | halted r s' =>
        rw [hfast] at hrun
        rw [h] at hrun
        simp [absOutcome] at hrun
    | fault f' s' =>
        rw [hfast] at hrun
        rw [h] at hrun
        injection hrun with h1 h2
        exact ⟨s', by rw [h1], h2⟩

/-- Checkpoint simulation: an arbitrary fast
    checkpoint chain (the iteration-27
    `RunningCheckpoints` induction) transfers across
    the simulation. From related start states, the
    semantics execution over the chain's total fuel
    ends running in the abstraction of the chain's
    end state, which is again `AbsSim`-related, with
    the fast chain trace as its trace, of length
    exactly the total fuel; and for every continuation
    fuel `k` the whole `ms.sum + k` executions in the
    two layers end in related outcomes with identical
    traces and identical packed traces at every base.
    A chunked kernel decide therefore decides the
    semantics execution segment by segment, however
    many chunks it spans. -/
theorem runningCheckpoints_absSim {fp : FProg}
    {s send : FState} {a : State} {ms : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hsim : AbsSim s a)
    (hchain : RunningCheckpoints fp s ms send) :
    AbsSim send (absState send)
      ∧ runFuel (absProg fp) ms.sum a
          = .running (absState send)
      ∧ traceFuel (absProg fp) ms.sum a
          = (runFastTraceFuel fp ms.sum s).2
      ∧ (traceFuel (absProg fp) ms.sum a).length
          = ms.sum
      ∧ ∀ k : Nat,
          AbsOutcomeSim
            (runFastTraceFuel fp (ms.sum + k) s).1
            (runFuel (absProg fp) (ms.sum + k) a)
          ∧ (runFastTraceFuel fp (ms.sum + k) s).2
              = traceFuel (absProg fp) (ms.sum + k) a
          ∧ ∀ base : Nat,
              packTrace base
                  (traceFuel (absProg fp)
                    (ms.sum + k) a)
                = packTrace base
                    (runFastTraceFuel fp
                      (ms.sum + k) s).2 := by
  have hfastEnd : (runFastTraceFuel fp ms.sum s).1
      = .running send := by
    have h := runFastTraceFuel_runningCheckpoints_outcome
      hchain 0
    rw [Nat.add_zero] at h
    exact h
  obtain ⟨hout, htrace⟩ :=
    runFastTraceFuel_absSim_of_dstBoundOk hbound
      ms.sum s a hsim
  rw [hfastEnd] at hout
  obtain ⟨hrun, hlen⟩ := absOutcomeSim_iff.mp hout
  refine ⟨⟨hlen send rfl, rfl⟩, hrun, htrace.symm, ?_,
    fun k => ?_⟩
  · rw [← htrace]
    have h := runFastTraceFuel_runningCheckpoints_trace_length
      hchain 0
    rw [Nat.add_zero] at h
    exact h
  · obtain ⟨houtk, htracek⟩ :=
      runFastTraceFuel_absSim_of_dstBoundOk hbound
        (ms.sum + k) s a hsim
    exact ⟨houtk, htracek,
      fun base => by rw [← htracek]⟩

/-- Checkpoint decomposition in the abstract layer:
    across an arbitrary fast checkpoint chain, the
    semantics execution splits at the chain boundary
    for every continuation fuel: outcome is the
    continuation from the abstracted chain-end state,
    trace is a fixed prefix of length exactly the
    chain's total fuel followed by the continuation
    trace, and the fast whole outcome is related to
    that continuation outcome. This is the abstract
    form of the fast checkpoint composition, obtained
    through the simulation and the semantics layer's
    own trace composition at the boundary state the
    simulation identifies. -/
theorem runningCheckpoints_absSim_decomp {fp : FProg}
    {s send : FState} {a : State} {ms : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hsim : AbsSim s a)
    (hchain : RunningCheckpoints fp s ms send) :
    ∃ pre : List Nat, pre.length = ms.sum
      ∧ ∀ k : Nat,
          runFuel (absProg fp) (ms.sum + k) a
            = runFuel (absProg fp) k (absState send)
          ∧ traceFuel (absProg fp) (ms.sum + k) a
              = pre
                ++ traceFuel (absProg fp) k
                    (absState send)
          ∧ AbsOutcomeSim
              (runFastTraceFuel fp (ms.sum + k) s).1
              (runFuel (absProg fp) k (absState send)) := by
  obtain ⟨-, hrunEnd, -, hpreLen, hwhole⟩ :=
    runningCheckpoints_absSim hbound hsim hchain
  refine ⟨traceFuel (absProg fp) ms.sum a, hpreLen,
    fun k => ?_⟩
  have hrun : runFuel (absProg fp) (ms.sum + k) a
      = runFuel (absProg fp) k (absState send) := by
    rw [runFuel_append, hrunEnd]
  refine ⟨hrun, ?_, ?_⟩
  · exact traceFuel_append_running (absProg fp)
      ms.sum k a (absState send) hrunEnd
  · rw [← hrun]
    exact (hwhole k).1

/-- sol_log_ step simulation with its outcome
    classification: from related states the fast and
    semantics log steps are related outcomes, and the
    semantics step is exactly the readable branch
    (snapshot appended, pc + 1, r0 zeroed) or the
    unmappedRead fault in place naming r1/r2. The
    classification proved for each layer separately
    is one classification across the simulation. -/
theorem absSim_log_step_cases {s : FState} {a : State}
    (hsim : AbsSim s a) :
    AbsOutcomeSim (fSyscallStep s .log)
        (syscallStep a .log)
      ∧ ((∃ a', syscallStep a .log = .running a'
            ∧ a'.logs = a.logs
                ++ [readList a.mem (a.regs 1)
                    (a.regs 2)]
            ∧ a'.pc = a.pc + 1
            ∧ a'.regs 0 = 0)
          ∨ syscallStep a .log
              = .fault (.unmappedRead (a.regs 1)
                  (a.regs 2)) a) := by
  obtain ⟨hlen, rfl⟩ := hsim
  constructor
  · cases h : accessOk s.regions (fReg s 1) (fReg s 2)
        false with
    | true =>
        obtain ⟨s', hfast, -, -, -, hregs, -⟩ :=
          fSyscallStep_log_ok h
        rw [hfast, syscallStep_log_abs hlen, hfast]
        exact ⟨by
          rw [hregs]
          simp [List.length_set, hlen], rfl⟩
    | false =>
        rw [fSyscallStep_log_unmapped h,
          syscallStep_log_abs hlen,
          fSyscallStep_log_unmapped h]
        exact ⟨rfl, rfl⟩
  · cases h : accessOk (absState s).regions
        ((absState s).regs 1) ((absState s).regs 2)
        false with
    | true =>
        obtain ⟨a', hstep, hlogs, -, hpc, hr0, -⟩ :=
          syscallStep_log_ok h
        exact Or.inl ⟨a', hstep, hlogs, hpc, hr0⟩
    | false =>
        exact Or.inr (syscallStep_log_unmapped h)

/-- Abort step simulation: from related states both
    layers fault `.abort` in exactly the pre-step
    state, related outcomes, nothing appended or
    unwound on either side. -/
theorem absSim_abort_step {s : FState} {a : State}
    (hsim : AbsSim s a) :
    AbsOutcomeSim (fSyscallStep s .abort)
        (syscallStep a .abort)
      ∧ syscallStep a .abort = .fault .abort a := by
  obtain ⟨-, rfl⟩ := hsim
  rw [fSyscallStep_abort, syscallStep_abort]
  exact ⟨⟨rfl, rfl⟩, rfl⟩

/-- A readable sol_log_ step followed by an arbitrary
    checkpoint chain, across the simulation: the log
    step is the first one-fuel segment (snapshot
    appended, pc + 1, in the fast state the chain
    continues from), the whole `1 + ms.sum + k`
    executions in the two layers end in related
    outcomes, and the semantics execution splits at
    the chain end with a trace prefix of length
    exactly `1 + ms.sum`. A chunk boundary may sit
    immediately after a log step without changing
    what the chunked decide decides about the
    semantics execution. -/
theorem runningCheckpoints_log_absSim {fp : FProg}
    {s s' send : FState} {a : State} {imm : Int}
    {ms : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hsim : AbsSim s a)
    (hinsn : fInsnAt fp s.pc = some (.callImm imm))
    (hsys : fSyscallAt fp.syscalls s.pc = some .log)
    (h : accessOk s.regions (fReg s 1) (fReg s 2) false
      = true)
    (hstep : fStep fp s = .running s')
    (hchain : RunningCheckpoints fp s' ms send) :
    s'.logs = s.logs
        ++ [readList (fMem s) (fReg s 1) (fReg s 2)]
      ∧ s'.pc = s.pc + 1
      ∧ ∃ pre : List Nat, pre.length = 1 + ms.sum
          ∧ ∀ k : Nat,
              AbsOutcomeSim
                (runFastTraceFuel fp
                  (1 + ms.sum + k) s).1
                (runFuel (absProg fp)
                  (1 + ms.sum + k) a)
              ∧ runFuel (absProg fp)
                    (1 + ms.sum + k) a
                  = runFuel (absProg fp) k
                      (absState send)
              ∧ traceFuel (absProg fp)
                    (1 + ms.sum + k) a
                  = pre
                    ++ traceFuel (absProg fp) k
                        (absState send) := by
  obtain ⟨s'', hstep'', hlogs, hpc, -⟩ :=
    fStep_log_call_ok hinsn hsys h
  have hs' : s'' = s' := by
    rw [hstep] at hstep''
    injection hstep'' with h'
    exact h'.symm
  subst hs'
  obtain ⟨hwhole, -⟩ := runningCheckpoints_log_cons
    hinsn hsys h hstep hchain
  obtain ⟨pre, hpreLen, hdecomp⟩ :=
    runningCheckpoints_absSim_decomp hbound hsim hwhole
  refine ⟨hlogs, hpc, pre, hpreLen, fun k => ?_⟩
  obtain ⟨hrun, htrace, hsimk⟩ := hdecomp k
  have hfuel : (1 :: ms).sum + k = 1 + ms.sum + k := by
    simp [Nat.add_assoc]
  rw [hfuel] at hrun htrace hsimk
  exact ⟨by rw [hrun]; exact hsimk, hrun, htrace⟩

-- Reachable-site census layer: distinct sites and
-- observed edges of a trace, a visited-site bitmap, the
-- pc-paired whole-text decode, branch-outcome
-- classification of jump sites under a visited bitmap
-- and an observed-edge list, and the flat siteCensus
-- count list over a packed text. The theorems state
-- what the census counts mean (membership, adjacency,
-- outcome classes, count sums and bounds); which sites
-- the kernel-decided Memo executions visited is a
-- concrete bitmap/edge literal kernel-decided against
-- this census in proof/sbpf_site_census.py. Visited
-- under those inputs is not reachable in general, and
-- unvisited does not mean unreachable, so the census
-- does not prove model-to-ELF equivalence.

def distinctSites : List Nat → List Nat
  | [] => []
  | p :: ps =>
      if p ∈ distinctSites ps then distinctSites ps
      else p :: distinctSites ps

theorem mem_distinctSites :
    ∀ (l : List Nat) (p : Nat),
      p ∈ distinctSites l ↔ p ∈ l := by
  intro l
  induction l with
  | nil => intro p; simp [distinctSites]
  | cons q qs ih =>
      intro p
      by_cases hq : q ∈ distinctSites qs
      · have hq' : q ∈ qs := (ih q).mp hq
        simp only [distinctSites, hq, ite_true,
          List.mem_cons, ih p]
        constructor
        · intro h; exact Or.inr h
        · intro h
          cases h with
          | inl h => exact h.symm ▸ hq'
          | inr h => exact h
      · simp [distinctSites, hq, ih p]

theorem nodup_distinctSites :
    ∀ (l : List Nat), (distinctSites l).Nodup := by
  intro l
  induction l with
  | nil => simp [distinctSites]
  | cons q qs ih =>
      by_cases hq : q ∈ distinctSites qs
      · simp [distinctSites, hq, ih]
      · simp [distinctSites, hq, ih]

theorem distinctSites_length_le :
    ∀ (l : List Nat), (distinctSites l).length ≤ l.length := by
  intro l
  induction l with
  | nil => simp [distinctSites]
  | cons q qs ih =>
      by_cases hq : q ∈ distinctSites qs
      · simp only [distinctSites, hq, ite_true,
          List.length_cons]
        omega
      · simp only [distinctSites, hq, ite_false,
          List.length_cons]
        omega

def traceEdges : List Nat → List (Nat × Nat)
  | [] => []
  | [_] => []
  | a :: b :: rest => (a, b) :: traceEdges (b :: rest)

theorem traceEdges_length :
    ∀ (l : List Nat),
      (traceEdges l).length = l.length - 1 := by
  intro l
  induction l with
  | nil => rfl
  | cons a l ih =>
      cases l with
      | nil => rfl
      | cons b rest =>
          simp only [traceEdges, List.length_cons] at ih ⊢
          omega

theorem mem_traceEdges_of_append {a b : Nat}
    {pre post : List Nat} :
    (a, b) ∈ traceEdges (pre ++ a :: b :: post) := by
  induction pre with
  | nil => simp [traceEdges]
  | cons x pre ih =>
      cases pre with
      | nil => simp [traceEdges]
      | cons y pre =>
          simp only [List.cons_append, traceEdges,
            List.mem_cons]
          exact Or.inr ih

theorem mem_traceEdges_iff {a b : Nat} :
    ∀ {l : List Nat}, (a, b) ∈ traceEdges l ↔
      ∃ pre post, l = pre ++ a :: b :: post := by
  intro l
  induction l with
  | nil =>
      simp only [traceEdges, List.not_mem_nil,
        false_iff]
      intro h
      obtain ⟨pre, post, h⟩ := h
      cases pre <;> simp at h
  | cons x l ih =>
      cases l with
      | nil =>
          simp only [traceEdges, List.not_mem_nil,
            false_iff]
          intro h
          obtain ⟨pre, post, h⟩ := h
          cases pre with
          | nil => simp at h
          | cons y pre =>
              cases pre <;> simp at h
      | cons y rest =>
          constructor
          · intro h
            simp only [traceEdges, List.mem_cons,
              Prod.mk.injEq] at h
            cases h with
            | inl h =>
                obtain ⟨rfl, rfl⟩ := h
                exact ⟨[], rest, rfl⟩
            | inr h =>
                obtain ⟨pre, post, hpre⟩ := ih.mp h
                exact ⟨x :: pre, post, by simp [hpre]⟩
          · intro h
            obtain ⟨pre, post, h⟩ := h
            rw [h]
            exact mem_traceEdges_of_append

def sitesBitmap (l : List Nat) : Nat :=
  l.foldl (fun acc p => acc ||| (1 <<< p)) 0

theorem testBit_one_shiftLeft (p q : Nat) :
    (1 <<< q).testBit p = decide (p = q) := by
  have h : (1 <<< q) = 2 ^ q := by
    simp [Nat.shiftLeft_eq]
  rw [h, Nat.testBit_two_pow]
  by_cases hpq : p = q
  · simp [hpq]
  · have hqp : ¬ q = p := fun h => hpq h.symm
    simp [hpq, hqp]

theorem testBit_sitesBitmap_aux {p : Nat} :
    ∀ (l : List Nat) (acc : Nat),
      (l.foldl (fun a q => a ||| (1 <<< q)) acc).testBit p
        = (acc.testBit p || decide (p ∈ l)) := by
  intro l
  induction l with
  | nil => intro acc; simp
  | cons q qs ih =>
      intro acc
      simp only [List.foldl_cons, ih, Nat.testBit_or,
        testBit_one_shiftLeft, List.mem_cons]
      by_cases hpq : p = q <;> simp [hpq]

theorem testBit_sitesBitmap {p : Nat} {l : List Nat} :
    (sitesBitmap l).testBit p = true ↔ p ∈ l := by
  unfold sitesBitmap
  rw [testBit_sitesBitmap_aux]
  simp

/-- Decode packed .text at instruction starts, keeping
    the pc of each start: the site list a census counts
    over. Same walk as `decodePackedFuel` (an lddw
    consumes its second slot), so the instruction
    projection is exactly the whole-text decode. -/
def decodePackedSitesFuel (packed slotCount : Nat) :
    Nat → Nat → List (Nat × Insn)
  | 0, _ => []
  | n + 1, pc =>
      if pc < slotCount then
        (pc, decodeSlot (packedSlot packed pc)
            (packedSlot packed (pc + 1)))
          :: decodePackedSitesFuel packed slotCount n
              (pc + if byteAt (packedSlot packed pc) 0
                      = 0x18 then 2 else 1)
      else []

def decodePackedSites (packed slotCount : Nat) :
    List (Nat × Insn) :=
  decodePackedSitesFuel packed slotCount slotCount 0

theorem decodePackedSitesFuel_map_snd
    (packed slotCount : Nat) :
    ∀ (n pc : Nat),
      (decodePackedSitesFuel packed slotCount n pc).map
          Prod.snd
        = decodePackedFuel packed slotCount n pc := by
  intro n
  induction n with
  | zero => intro pc; rfl
  | succ n ih =>
      intro pc
      by_cases h : pc < slotCount
      · simp only [decodePackedSitesFuel,
          decodePackedFuel, h, ite_true, List.map_cons, ih]
      · simp only [decodePackedSitesFuel,
          decodePackedFuel, h, ite_false, List.map_nil]

theorem decodePackedSites_map_snd
    (packed slotCount : Nat) :
    (decodePackedSites packed slotCount).map Prod.snd
      = decodePacked packed slotCount :=
  decodePackedSitesFuel_map_snd packed slotCount
    slotCount 0

theorem decodePackedSitesFuel_fst_bounds
    (packed slotCount : Nat) :
    ∀ {n pc q : Nat} {insn : Insn},
      (q, insn) ∈ decodePackedSitesFuel packed slotCount
          n pc →
      pc ≤ q ∧ q < slotCount := by
  intro n
  induction n with
  | zero =>
      intro pc q insn h
      simp [decodePackedSitesFuel] at h
  | succ n ih =>
      intro pc q insn h
      by_cases hlt : pc < slotCount
      · simp only [decodePackedSitesFuel, hlt, ite_true,
          List.mem_cons, Prod.mk.injEq] at h
        cases h with
        | inl h =>
            obtain ⟨hq, -⟩ := h
            exact ⟨by omega, by omega⟩
        | inr h =>
            obtain ⟨hge, hlt'⟩ := ih h
            constructor
            · have : pc ≤ pc + (if byteAt
                  (packedSlot packed pc) 0 = 0x18
                  then 2 else 1) := by
                split <;> omega
              omega
            · exact hlt'
      · simp [decodePackedSitesFuel, hlt] at h

theorem decodePackedSites_fst_lt
    {packed slotCount q : Nat} {insn : Insn}
    (h : (q, insn) ∈ decodePackedSites packed slotCount) :
    q < slotCount :=
  (decodePackedSitesFuel_fst_bounds packed slotCount h).2

theorem decodePackedSitesFuel_nodup_fst
    (packed slotCount : Nat) :
    ∀ (n pc : Nat),
      ((decodePackedSitesFuel packed slotCount n pc).map
        Prod.fst).Nodup := by
  intro n
  induction n with
  | zero => intro pc; simp [decodePackedSitesFuel]
  | succ n ih =>
      intro pc
      by_cases hlt : pc < slotCount
      · simp only [decodePackedSitesFuel, hlt, ite_true,
          List.map_cons, List.nodup_cons]
        constructor
        · intro hmem
          rw [List.mem_map] at hmem
          obtain ⟨⟨q', insn⟩, hmem, hq⟩ := hmem
          simp only [] at hq
          obtain ⟨hge, -⟩ :=
            decodePackedSitesFuel_fst_bounds packed
              slotCount hmem
          have hstep : 1 ≤ (if byteAt
              (packedSlot packed pc) 0 = 0x18
              then 2 else 1) := by split <;> omega
          omega
        · exact ih _
      · simp [decodePackedSitesFuel, hlt]

theorem decodePackedSites_nodup_fst
    (packed slotCount : Nat) :
    ((decodePackedSites packed slotCount).map
      Prod.fst).Nodup :=
  decodePackedSitesFuel_nodup_fst packed slotCount
    slotCount 0


/-- Outcome class of one jump site under a visited set
    and an observed-edge list: unvisited, both successors
    observed, only the taken target, only the
    fallthrough, or visited with no observed successor
    (the trace ended at the site). A jump with offset 0
    has target = fallthrough; that degenerate shape is
    classified by the same two edge tests, so a visited
    degenerate site with its successor observed reads
    as `both` -- the census receipt records that the
    pinned text has no offset-0 jump sites. -/
inductive BranchOutcome where
  | unvisited
  | both
  | takenOnly
  | fallOnly
  | noSuccessor
deriving DecidableEq, Repr

def branchOutcomeCode : BranchOutcome → Nat
  | .unvisited => 0
  | .both => 1
  | .takenOnly => 2
  | .fallOnly => 3
  | .noSuccessor => 4

/-- Taken edge observed: some edge out of `pc` lands on
    `pc + 1 + off`. -/
def takenObserved (edges : List (Nat × Nat))
    (pc : Nat) (off : Int) : Bool :=
  edges.any fun e =>
    e.1 = pc && (e.2 : Int) = (pc : Int) + 1 + off

/-- Fallthrough edge observed: the edge list contains
    `(pc, pc + 1)`. Stated with `List.any` so the census
    classification is a Bool computation throughout. -/
def fallObserved (edges : List (Nat × Nat))
    (pc : Nat) : Bool :=
  edges.any fun e => e = (pc, pc + 1)

theorem fallObserved_iff {edges : List (Nat × Nat)}
    {pc : Nat} :
    fallObserved edges pc = true ↔ (pc, pc + 1) ∈ edges := by
  simp [fallObserved]

def branchOutcome (visitedBitmap : Nat)
    (edges : List (Nat × Nat)) (pc : Nat) (off : Int) :
    BranchOutcome :=
  if visitedBitmap.testBit pc = false then .unvisited
  else if takenObserved edges pc off
      && fallObserved edges pc then .both
  else if takenObserved edges pc off then .takenOnly
  else if fallObserved edges pc then .fallOnly
  else .noSuccessor

theorem branchOutcome_unvisited {bm : Nat}
    {edges : List (Nat × Nat)} {pc : Nat} {off : Int}
    (h : bm.testBit pc = false) :
    branchOutcome bm edges pc off = .unvisited := by
  simp [branchOutcome, h]

theorem branchOutcome_ne_unvisited_of_visited
    {bm : Nat} {edges : List (Nat × Nat)}
    {pc : Nat} {off : Int}
    (h : bm.testBit pc = true) :
    branchOutcome bm edges pc off ≠ .unvisited := by
  cases ht : takenObserved edges pc off <;>
    cases hf : fallObserved edges pc <;>
    simp [branchOutcome, h, ht, hf]

theorem visited_of_branchOutcome_ne_unvisited
    {bm : Nat} {edges : List (Nat × Nat)}
    {pc : Nat} {off : Int}
    (h : branchOutcome bm edges pc off ≠ .unvisited) :
    bm.testBit pc = true := by
  by_cases hbit : bm.testBit pc = true
  · exact hbit
  · have : bm.testBit pc = false := by
      cases hb : bm.testBit pc with
      | false => rfl
      | true => exact absurd hb hbit
    exact absurd (branchOutcome_unvisited this) h

theorem branchOutcome_both_iff {bm : Nat}
    {edges : List (Nat × Nat)} {pc : Nat} {off : Int}
    (h : bm.testBit pc = true) :
    branchOutcome bm edges pc off = .both ↔
      takenObserved edges pc off = true
        ∧ (pc, pc + 1) ∈ edges  := by
  cases ht : takenObserved edges pc off <;>
    cases hf : fallObserved edges pc <;>
    simp [branchOutcome, h, ht, hf,
      ← fallObserved_iff]

theorem branchOutcome_takenOnly_iff {bm : Nat}
    {edges : List (Nat × Nat)} {pc : Nat} {off : Int}
    (h : bm.testBit pc = true) :
    branchOutcome bm edges pc off = .takenOnly ↔
      takenObserved edges pc off = true
        ∧ (pc, pc + 1) ∉ edges  := by
  cases ht : takenObserved edges pc off <;>
    cases hf : fallObserved edges pc <;>
    simp [branchOutcome, h, ht, hf,
      ← fallObserved_iff]

theorem branchOutcome_fallOnly_iff {bm : Nat}
    {edges : List (Nat × Nat)} {pc : Nat} {off : Int}
    (h : bm.testBit pc = true) :
    branchOutcome bm edges pc off = .fallOnly ↔
      takenObserved edges pc off = false
        ∧ (pc, pc + 1) ∈ edges  := by
  cases ht : takenObserved edges pc off <;>
    cases hf : fallObserved edges pc <;>
    simp [branchOutcome, h, ht, hf,
      ← fallObserved_iff]

theorem branchOutcome_noSuccessor_iff {bm : Nat}
    {edges : List (Nat × Nat)} {pc : Nat} {off : Int}
    (h : bm.testBit pc = true) :
    branchOutcome bm edges pc off = .noSuccessor ↔
      takenObserved edges pc off = false
        ∧ (pc, pc + 1) ∉ edges  := by
  cases ht : takenObserved edges pc off <;>
    cases hf : fallObserved edges pc <;>
    simp [branchOutcome, h, ht, hf,
      ← fallObserved_iff]

theorem takenObserved_traceEdges {trace : List Nat}
    {pc : Nat} {off : Int}
    (h : takenObserved (traceEdges trace) pc off
      = true) :
    ∃ target : Nat, (target : Int) = (pc : Int) + 1 + off
      ∧ ∃ pre post, trace = pre ++ pc :: target :: post := by
  unfold takenObserved at h
  rw [List.any_eq_true] at h
  obtain ⟨⟨a, b⟩, hmem, hcond⟩ := h
  simp only [Bool.and_eq_true, decide_eq_true_eq] at hcond
  obtain ⟨rfl, htarget⟩ := hcond
  exact ⟨b, htarget, mem_traceEdges_iff.mp hmem⟩

theorem fallthrough_mem_traceEdges {trace : List Nat}
    {pc : Nat} (h : (pc, pc + 1) ∈ traceEdges trace) :
    ∃ pre post, trace = pre ++ pc :: (pc + 1) :: post :=
  mem_traceEdges_iff.mp h

/-- Conditional-jump sites (jump code ≠ 0; code 0 is the
    unconditional `ja`) of a site list. -/
def condJumpSites (sites : List (Nat × Insn)) :
    List (Nat × Int) :=
  sites.filterMap fun s =>
    match s.2 with
    | .jump code _ _ _ off _ =>
        if code = 0 then none else some (s.1, off)
    | _ => none

def jaSites (sites : List (Nat × Insn)) :
    List (Nat × Int) :=
  sites.filterMap fun s =>
    match s.2 with
    | .jump code _ _ _ off _ =>
        if code = 0 then some (s.1, off) else none
    | _ => none

theorem condJumpSites_length_add_jaSites_length
    (sites : List (Nat × Insn)) :
    (condJumpSites sites).length + (jaSites sites).length
      = (sites.filter fun s =>
          match s.2 with
          | .jump _ _ _ _ _ _ => true
          | _ => false).length := by
  induction sites with
  | nil => rfl
  | cons s sites ih =>
      obtain ⟨pc, insn⟩ := s
      cases insn with
      | jump code dst src imm off useReg =>
          by_cases hcode : code = 0 <;>
            simp [condJumpSites, jaSites, hcode] at ih ⊢ <;>
            omega
      | alu wide code dst src imm useReg =>
          simp [condJumpSites, jaSites] at ih ⊢
          exact ih
      | load size dst src off =>
          simp [condJumpSites, jaSites] at ih ⊢
          exact ih
      | storeImm size dst off imm =>
          simp [condJumpSites, jaSites] at ih ⊢
          exact ih
      | storeReg size dst src off =>
          simp [condJumpSites, jaSites] at ih ⊢
          exact ih
      | lddw dst imm64 =>
          simp [condJumpSites, jaSites] at ih ⊢
          exact ih
      | callImm imm =>
          simp [condJumpSites, jaSites] at ih ⊢
          exact ih
      | callx reg =>
          simp [condJumpSites, jaSites] at ih ⊢
          exact ih
      | exit =>
          simp [condJumpSites, jaSites] at ih ⊢
          exact ih
      | unsupported op =>
          simp [condJumpSites, jaSites] at ih ⊢
          exact ih

/-- Increment counter `k` of a counts list. -/
def bumpCount : List Nat → Nat → List Nat
  | [], _ => []
  | c :: cs, 0 => (c + 1) :: cs
  | c :: cs, k + 1 => c :: bumpCount cs k

theorem bumpCount_length :
    ∀ (cs : List Nat) (k : Nat),
      (bumpCount cs k).length = cs.length := by
  intro cs
  induction cs with
  | nil => intro k; rfl
  | cons c cs ih =>
      intro k
      cases k with
      | zero => rfl
      | succ k => simp [bumpCount, ih k]

theorem bumpCount_sum {cs : List Nat} {k : Nat}
    (h : k < cs.length) :
    (bumpCount cs k).sum = cs.sum + 1 := by
  induction cs generalizing k with
  | nil => simp at h
  | cons c cs ih =>
      cases k with
      | zero => simp [bumpCount]; omega
      | succ k =>
          have hk : k < cs.length := by
            simp at h; omega
          simp [bumpCount, ih hk]
          omega

theorem branchOutcomeCode_lt (o : BranchOutcome) :
    branchOutcomeCode o < 5 := by
  cases o <;> simp [branchOutcomeCode]

/-- Outcome counts [unvisited, both, takenOnly,
    fallOnly, noSuccessor] over a jump-site list, one
    bump per site. -/
def branchOutcomeCounts (jumps : List (Nat × Int))
    (bm : Nat) (edges : List (Nat × Nat)) : List Nat :=
  jumps.foldl (fun cs j =>
    bumpCount cs
      (branchOutcomeCode (branchOutcome bm edges j.1 j.2)))
    [0, 0, 0, 0, 0]

theorem branchOutcomeCounts_length
    (jumps : List (Nat × Int)) (bm : Nat)
    (edges : List (Nat × Nat)) :
    (branchOutcomeCounts jumps bm edges).length = 5 := by
  unfold branchOutcomeCounts
  have h : ∀ (l : List (Nat × Int)) (cs : List Nat),
      cs.length = 5 →
      (l.foldl (fun cs j => bumpCount cs
          (branchOutcomeCode
            (branchOutcome bm edges j.1 j.2))) cs).length
        = 5 := by
    intro l
    induction l with
    | nil => intro cs hcs; exact hcs
    | cons j l ih =>
        intro cs hcs
        simp only [List.foldl_cons]
        exact ih _ (by rw [bumpCount_length]; exact hcs)
  exact h jumps [0, 0, 0, 0, 0] rfl

theorem branchOutcomeCounts_sum
    (jumps : List (Nat × Int)) (bm : Nat)
    (edges : List (Nat × Nat)) :
    (branchOutcomeCounts jumps bm edges).sum
      = jumps.length := by
  unfold branchOutcomeCounts
  have h : ∀ (l : List (Nat × Int)) (cs : List Nat),
      cs.length = 5 →
      (l.foldl (fun cs j => bumpCount cs
          (branchOutcomeCode
            (branchOutcome bm edges j.1 j.2))) cs).sum
        = cs.sum + l.length := by
    intro l
    induction l with
    | nil => intro cs _; simp
    | cons j l ih =>
        intro cs hcs
        simp only [List.foldl_cons, List.length_cons]
        rw [ih _ (by rw [bumpCount_length]; exact hcs),
          bumpCount_sum (by
            rw [hcs]
            exact branchOutcomeCode_lt _)]
        omega
  have := h jumps [0, 0, 0, 0, 0] rfl
  simpa using this

def isCallImm : Insn → Bool
  | .callImm _ => true
  | _ => false

/-- The reachable-site census of a packed text under a
    visited bitmap and an observed jump-edge list, as
    one flat list of counts, in this order:
    [instruction starts, visited starts]
    ++ kind totals (kindCounts order)
    ++ kind visited
    ++ [conditional jumps] ++ conditional outcome counts
    ++ [ja jumps] ++ ja outcome counts
    ++ [callImm sites, callImm visited,
        internal call sites, internal call visited,
        syscall sites, syscall visited,
        abort sites, abort visited,
        sol_log_ sites, sol_log_ visited].
    "Visited" means the pc's bit is set in the bitmap;
    what the bitmap records is the caller's statement
    (sitesBitmap ties it to a visited list, and the
    receipt ties that list to the kernel-decided
    traces). Unvisited is total minus visited per row;
    unvisited does not mean unreachable on other
    inputs. -/
def siteCensus (packed slotCount bm : Nat)
    (edges : List (Nat × Nat))
    (syscalls : List (Nat × Syscall)) : List Nat :=
  let sites := decodePackedSites packed slotCount
  let visited := sites.filter fun s => bm.testBit s.1
  let callSites := sites.filter fun s => isCallImm s.2
  let internal := callSites.filter fun s =>
    !(syscalls.map Prod.fst).contains s.1
  [sites.length, visited.length]
    ++ kindCounts (sites.map Prod.snd)
    ++ kindCounts (visited.map Prod.snd)
    ++ [(condJumpSites sites).length]
    ++ branchOutcomeCounts (condJumpSites sites) bm edges
    ++ [(jaSites sites).length]
    ++ branchOutcomeCounts (jaSites sites) bm edges
    ++ [callSites.length,
        (callSites.filter fun s => bm.testBit s.1).length,
        internal.length,
        (internal.filter fun s => bm.testBit s.1).length,
        syscalls.length,
        (syscalls.filter fun s => bm.testBit s.1).length,
        (syscalls.filter fun s => s.2 = .abort).length,
        (syscalls.filter fun s =>
          s.2 = .abort && bm.testBit s.1).length,
        (syscalls.filter fun s => s.2 = .log).length,
        (syscalls.filter fun s =>
          s.2 = .log && bm.testBit s.1).length]

theorem siteCensus_length (packed slotCount bm : Nat)
    (edges : List (Nat × Nat))
    (syscalls : List (Nat × Syscall)) :
    (siteCensus packed slotCount bm edges syscalls).length
      = 44 := by
  simp [siteCensus, kindCounts_length,
    branchOutcomeCounts_length]

theorem visitedSites_length_le (packed slotCount bm : Nat) :
    ((decodePackedSites packed slotCount).filter
      fun s => bm.testBit s.1).length
      ≤ (decodePackedSites packed slotCount).length :=
  List.length_filter_le _ _

theorem siteCensus_kind_totals (packed slotCount : Nat) :
    kindCounts ((decodePackedSites packed slotCount).map
        Prod.snd)
      = (packedCensus packed slotCount).2.2 := by
  rw [decodePackedSites_map_snd, packedCensus_kinds]

/-- The census count list as its six segments (starts,
    kind totals, kind visited, conditional outcomes,
    ja outcomes, call/syscall rows), each segment an
    expression over the decoded sites alone. This is
    the definition unfolded; it lets a kernel decide
    of a concrete census run segment by segment in
    one process instead of re-evaluating the whole
    list (and the decode under it) at once. -/
theorem siteCensus_segments (packed slotCount bm : Nat)
    (edges : List (Nat × Nat))
    (syscalls : List (Nat × Syscall)) :
    siteCensus packed slotCount bm edges syscalls
      = [(decodePackedSites packed slotCount).length,
          ((decodePackedSites packed slotCount).filter
            fun s => bm.testBit s.1).length]
        ++ kindCounts
            ((decodePackedSites packed slotCount).map
              Prod.snd)
        ++ kindCounts
            (((decodePackedSites packed
                slotCount).filter
              fun s => bm.testBit s.1).map Prod.snd)
        ++ [(condJumpSites
              (decodePackedSites packed
                slotCount)).length]
        ++ branchOutcomeCounts
            (condJumpSites
              (decodePackedSites packed slotCount))
            bm edges
        ++ [(jaSites
              (decodePackedSites packed
                slotCount)).length]
        ++ branchOutcomeCounts
            (jaSites
              (decodePackedSites packed slotCount))
            bm edges
        ++ [((decodePackedSites packed slotCount).filter
              fun s => isCallImm s.2).length,
            (((decodePackedSites packed
                slotCount).filter
              fun s => isCallImm s.2).filter
              fun s => bm.testBit s.1).length,
            (((decodePackedSites packed
                slotCount).filter
              fun s => isCallImm s.2).filter fun s =>
              !(syscalls.map Prod.fst).contains
                s.1).length,
            ((((decodePackedSites packed
                  slotCount).filter
                fun s => isCallImm s.2).filter fun s =>
                !(syscalls.map Prod.fst).contains
                  s.1).filter
              fun s => bm.testBit s.1).length,
            syscalls.length,
            (syscalls.filter
              fun s => bm.testBit s.1).length,
            (syscalls.filter
              fun s => s.2 = .abort).length,
            (syscalls.filter fun s =>
              s.2 = .abort && bm.testBit s.1).length,
            (syscalls.filter
              fun s => s.2 = .log).length,
            (syscalls.filter fun s =>
              s.2 = .log && bm.testBit s.1).length] :=
  rfl

/- Census monotonicity and reachable-site restriction:
   appending more executions (more visited sites, more
   observed edges) never un-visits a site and never
   loses a both-successors outcome, and a trace whose
   pcs all lie in a visited list contributes only sites
   from that list. These restrict what a growing census
   can do; they do not bound the reachable set from
   above, and unvisited still does not mean
   unreachable. -/

theorem takenObserved_append {edges more :
    List (Nat × Nat)} {pc : Nat} {off : Int}
    (h : takenObserved edges pc off = true) :
    takenObserved (edges ++ more) pc off = true := by
  unfold takenObserved at h ⊢
  rw [List.any_append, h]
  simp

theorem fallObserved_append {edges more :
    List (Nat × Nat)} {pc : Nat}
    (h : fallObserved edges pc = true) :
    fallObserved (edges ++ more) pc = true := by
  rw [fallObserved_iff] at h ⊢
  exact List.mem_append_left more h

theorem testBit_sitesBitmap_append_left {p : Nat}
    {l m : List Nat} (h : p ∈ l) :
    (sitesBitmap (l ++ m)).testBit p = true :=
  testBit_sitesBitmap.mpr (List.mem_append_left m h)

theorem testBit_sitesBitmap_append_right {p : Nat}
    {l m : List Nat} (h : p ∈ m) :
    (sitesBitmap (l ++ m)).testBit p = true :=
  testBit_sitesBitmap.mpr (List.mem_append_right l h)

theorem branchOutcome_both_append_edges {bm : Nat}
    {edges more : List (Nat × Nat)} {pc : Nat}
    {off : Int}
    (h : branchOutcome bm edges pc off = .both) :
    branchOutcome bm (edges ++ more) pc off = .both := by
  have hbit : bm.testBit pc = true :=
    visited_of_branchOutcome_ne_unvisited
      (by rw [h]; simp)
  obtain ⟨htaken, hfall⟩ :=
    (branchOutcome_both_iff hbit).mp h
  exact (branchOutcome_both_iff hbit).mpr
    ⟨takenObserved_append htaken,
      List.mem_append_left more hfall⟩

theorem branchOutcome_unvisited_append_edges {bm : Nat}
    {edges more : List (Nat × Nat)} {pc : Nat}
    {off : Int}
    (h : branchOutcome bm edges pc off = .unvisited) :
    branchOutcome bm (edges ++ more) pc off
      = .unvisited := by
  by_cases hbit : bm.testBit pc = true
  · exact absurd h
      (branchOutcome_ne_unvisited_of_visited hbit)
  · have hfalse : bm.testBit pc = false := by
      cases hb : bm.testBit pc with
      | false => rfl
      | true => exact absurd hb hbit
    exact branchOutcome_unvisited hfalse

theorem branchOutcome_ne_unvisited_append_visited
    {l m : List Nat} {edges : List (Nat × Nat)}
    {pc : Nat} {off : Int}
    (h : branchOutcome (sitesBitmap l) edges pc off
      ≠ .unvisited) :
    branchOutcome (sitesBitmap (l ++ m)) edges pc off
      ≠ .unvisited := by
  have hbit : (sitesBitmap l).testBit pc = true :=
    visited_of_branchOutcome_ne_unvisited h
  have hmem : pc ∈ l := testBit_sitesBitmap.mp hbit
  exact branchOutcome_ne_unvisited_of_visited
    (testBit_sitesBitmap_append_left hmem)

theorem distinctSites_subset_visited {trace visited :
    List Nat}
    (h : ∀ p ∈ trace, p ∈ visited) :
    ∀ p ∈ distinctSites trace, p ∈ visited :=
  fun p hp => h p ((mem_distinctSites trace p).mp hp)

theorem branchOutcome_fall_successor {bm : Nat}
    {edges : List (Nat × Nat)} {pc : Nat} {off : Int}
    (hbit : bm.testBit pc = true)
    (hfall : (pc, pc + 1) ∈ edges) :
    branchOutcome bm edges pc off = .both
      ∨ branchOutcome bm edges pc off = .fallOnly := by
  cases ht : takenObserved edges pc off with
  | true =>
      exact Or.inl ((branchOutcome_both_iff hbit).mpr
        ⟨ht, hfall⟩)
  | false =>
      exact Or.inr ((branchOutcome_fallOnly_iff hbit).mpr
        ⟨ht, hfall⟩)

theorem branchOutcome_taken_successor {bm : Nat}
    {edges : List (Nat × Nat)} {pc : Nat} {off : Int}
    (hbit : bm.testBit pc = true)
    (htaken : takenObserved edges pc off = true) :
    branchOutcome bm edges pc off = .both
      ∨ branchOutcome bm edges pc off = .takenOnly := by
  by_cases hfall : (pc, pc + 1) ∈ edges
  · exact Or.inl ((branchOutcome_both_iff hbit).mpr
      ⟨htaken, hfall⟩)
  · exact Or.inr
      ((branchOutcome_takenOnly_iff hbit).mpr
        ⟨htaken, hfall⟩)

theorem trace_fallthrough_outcome {trace : List Nat}
    {pre post : List Nat} {pc : Nat} {off : Int}
    (h : trace = pre ++ pc :: (pc + 1) :: post) :
    branchOutcome (sitesBitmap trace)
        (traceEdges trace) pc off = .both
      ∨ branchOutcome (sitesBitmap trace)
          (traceEdges trace) pc off = .fallOnly := by
  have hmem : pc ∈ trace := by
    rw [h]
    exact List.mem_append_right pre (by simp)
  have hedge : (pc, pc + 1) ∈ traceEdges trace := by
    rw [h]
    exact mem_traceEdges_of_append
  exact branchOutcome_fall_successor
    (testBit_sitesBitmap.mpr hmem) hedge

/- Census restriction, second step: outcome classes
   under appending executions on both axes at once
   (visited list and edge list grow together), the
   visited count monotone in the visited list and
   bounded by the instruction-start count, and
   successor closure -- both endpoints of an observed
   trace edge are visited sites of that trace, so an
   observed successor of a visited jump is itself
   visited. These restrict how the census can move
   as executions append (a one-sided outcome can only
   stay one-sided or become both; both never
   regresses; the visited count never drops and
   never exceeds the start count); they do not bound
   the reachable set from above, and unvisited does
   not mean unreachable.
   proof/sbpf_census_abort.py kernel-decides the
   census over seventy-seven executions. -/

theorem mem_trace_of_mem_traceEdges {trace : List Nat}
    {a b : Nat} (h : (a, b) ∈ traceEdges trace) :
    a ∈ trace ∧ b ∈ trace := by
  obtain ⟨pre, post, htrace⟩ :=
    mem_traceEdges_iff.mp h
  constructor <;> rw [htrace] <;>
    exact List.mem_append_right pre (by simp)

theorem branchOutcome_both_append_visited_edges
    {l m : List Nat} {edges more : List (Nat × Nat)}
    {pc : Nat} {off : Int}
    (h : branchOutcome (sitesBitmap l) edges pc off
      = .both) :
    branchOutcome (sitesBitmap (l ++ m))
        (edges ++ more) pc off = .both := by
  have hbit : (sitesBitmap l).testBit pc = true :=
    visited_of_branchOutcome_ne_unvisited
      (by rw [h]; simp)
  have hmem : pc ∈ l := testBit_sitesBitmap.mp hbit
  obtain ⟨htaken, hfall⟩ :=
    (branchOutcome_both_iff hbit).mp h
  exact (branchOutcome_both_iff
    (testBit_sitesBitmap_append_left hmem)).mpr
    ⟨takenObserved_append htaken,
      List.mem_append_left more hfall⟩

theorem branchOutcome_takenOnly_append_visited_edges
    {l m : List Nat} {edges more : List (Nat × Nat)}
    {pc : Nat} {off : Int}
    (h : branchOutcome (sitesBitmap l) edges pc off
      = .takenOnly) :
    branchOutcome (sitesBitmap (l ++ m))
          (edges ++ more) pc off = .takenOnly
      ∨ branchOutcome (sitesBitmap (l ++ m))
          (edges ++ more) pc off = .both := by
  have hbit : (sitesBitmap l).testBit pc = true :=
    visited_of_branchOutcome_ne_unvisited
      (by rw [h]; simp)
  have hmem : pc ∈ l := testBit_sitesBitmap.mp hbit
  have hbit' : (sitesBitmap (l ++ m)).testBit pc
      = true := testBit_sitesBitmap_append_left hmem
  obtain ⟨htaken, -⟩ :=
    (branchOutcome_takenOnly_iff hbit).mp h
  exact (branchOutcome_taken_successor hbit'
    (takenObserved_append htaken)).symm

theorem branchOutcome_fallOnly_append_visited_edges
    {l m : List Nat} {edges more : List (Nat × Nat)}
    {pc : Nat} {off : Int}
    (h : branchOutcome (sitesBitmap l) edges pc off
      = .fallOnly) :
    branchOutcome (sitesBitmap (l ++ m))
          (edges ++ more) pc off = .fallOnly
      ∨ branchOutcome (sitesBitmap (l ++ m))
          (edges ++ more) pc off = .both := by
  have hbit : (sitesBitmap l).testBit pc = true :=
    visited_of_branchOutcome_ne_unvisited
      (by rw [h]; simp)
  have hmem : pc ∈ l := testBit_sitesBitmap.mp hbit
  have hbit' : (sitesBitmap (l ++ m)).testBit pc
      = true := testBit_sitesBitmap_append_left hmem
  obtain ⟨-, hfall⟩ :=
    (branchOutcome_fallOnly_iff hbit).mp h
  exact (branchOutcome_fall_successor hbit'
    (List.mem_append_left more hfall)).symm

theorem filter_length_mono_of_imp {α : Type}
    {p q : α → Bool} (h : ∀ x, p x = true → q x = true) :
    ∀ (l : List α),
      (l.filter p).length ≤ (l.filter q).length := by
  intro l
  induction l with
  | nil => simp
  | cons x xs ih =>
      by_cases hp : p x = true
      · have hq : q x = true := h x hp
        simp [hp, hq, ih]
      · have hp' : p x = false := by
          cases hpx : p x with
          | false => rfl
          | true => exact absurd hpx hp
        by_cases hq : q x = true
        · simp [hp', hq]
          omega
        · have hq' : q x = false := by
            cases hqx : q x with
            | false => rfl
            | true => exact absurd hqx hq
          simp [hp', hq', ih]

theorem visited_count_append_mono_bounded
    (packed slotCount : Nat) (l m : List Nat) :
    ((decodePackedSites packed slotCount).filter
        fun s => (sitesBitmap l).testBit s.1).length
      ≤ ((decodePackedSites packed slotCount).filter
          fun s =>
            (sitesBitmap (l ++ m)).testBit s.1).length
    ∧ ((decodePackedSites packed slotCount).filter
          fun s =>
            (sitesBitmap (l ++ m)).testBit s.1).length
        ≤ (decodePackedSites packed slotCount).length :=
  ⟨filter_length_mono_of_imp
      (fun s hs =>
        testBit_sitesBitmap_append_left
          (testBit_sitesBitmap.mp hs)) _,
    List.length_filter_le _ _⟩

/- Serialized-input deserialization correspondence.

   The byte layout is the runtime input serialization the
   bridge feeds the pinned ELF (proof/validator.py
   serialize_input / deserialize_input): u64 account count,
   then per account either an 8-byte duplicate slot (marker
   byte = index of the earlier copy, 7 pad bytes) or a unique
   slot (0xFF marker, signer / writable / executable flag
   bytes, 4 pad bytes, key[32], owner[32], u64 lamports,
   u64 data length, data, 10,240 zero bytes of realloc
   headroom, pad to 8-byte alignment, u64 rent epoch), then
   u64 instruction-data length, instruction data, and
   program_id[32]. Every account slot starts at an offset
   that is a multiple of 8 (the count is 8 bytes, a duplicate
   slot is 8, a unique slot is 10,336 + data + alignment
   pad), so the alignment pad after the realloc headroom is
   a function of the data length alone: serPadLen below. The
   Python serializer pads by absolute offset and the Python
   deserializer aligns by absolute offset; on buffers whose
   slots start 8-aligned the two readings coincide, and the
   theorems below state the correspondence for the
   data-length form. The concrete kernel decides in
   proof/sbpf_deserialize.py tie this model to the exact
   bytes validator.serialize_input writes for the decided
   cases, in both directions.

   Scope, exactly: serializeInput / deserializeInput are
   inverse on well-formed entries (SerEntriesWF: 32-byte
   key/owner, lamports / rent epoch / data length below
   2^64, duplicate index below the entries already seen and
   below 255 so it cannot be confused with the 0xFF unique
   marker), with account count and instruction length below
   2^64 and a 32-byte program id. A successful parse of a
   byte buffer is sound in the stated ways (entry count,
   consumed length a multiple of 8, duplicate indices in
   range, 32-byte key/owner/program id, fields below 2^64,
   exact total length). Truncation and out-of-range
   duplicate markers parse to none. The parser does not
   check the pad or realloc bytes and reads flag bytes as
   nonzero-is-true, matching deserialize_input; it does
   require the buffer to end exactly after the program id,
   where deserialize_input ignores trailing bytes. So
   serialize-after-deserialize is not the identity on
   arbitrary buffers and is not claimed. Nothing here proves
   the ELF's own deserializer agrees with this model on any
   input: that agreement is exercised by the kernel-decided
   executions, and model-to-ELF equivalence is not proved. -/

/-- One unique (non-duplicate) serialized account. Byte
    fields are byte lists; lengths are constrained by
    SerEntriesWF, not by the type. -/
structure SerAccount where
  key : List Nat
  owner : List Nat
  lamports : Nat
  data : List Nat
  signer : Bool
  writable : Bool
  executable : Bool
  rentEpoch : Nat
deriving DecidableEq

/-- One serialized account slot: a unique account, or a
    duplicate of the entry at the given earlier index. -/
inductive SerEntry where
  | unique (a : SerAccount)
  | duplicate (i : Nat)
deriving DecidableEq

/-- Realloc headroom after account data
    (MAX_PERMITTED_DATA_INCREASE). -/
def serRealloc : Nat := 10240

/-- Alignment pad after data + realloc headroom, as a
    function of the data length alone (slot starts are
    8-aligned; see the section comment). -/
def serPadLen (dataLen : Nat) : Nat := (8 - dataLen % 8) % 8

theorem serPadLen_lt (n : Nat) : serPadLen n < 8 := by
  unfold serPadLen; omega

theorem serPadLen_align (n : Nat) :
    (n + serPadLen n) % 8 = 0 := by
  unfold serPadLen; omega

def serFlag (b : Bool) : Nat := if b then 1 else 0

theorem serFlag_ne_zero (b : Bool) :
    (serFlag b != 0) = b := by cases b <;> rfl

/-- Little-endian value of a byte list (bytes read mod 256,
    matching readBytes). -/
def leValue : List Nat → Nat
  | [] => 0
  | b :: rest => b % 256 + 256 * leValue rest

theorem leValue_toBytes8 (v : Nat) :
    leValue (toBytes 8 v) = v % 2 ^ 64 := by
  simp only [toBytes, leValue]
  omega

theorem leValue_lt (bs : List Nat) :
    leValue bs < 256 ^ bs.length := by
  induction bs with
  | nil => simp [leValue]
  | cons b rest ih =>
      simp only [leValue, List.length_cons, Nat.pow_succ]
      have h : b % 256 < 256 := Nat.mod_lt _ (by omega)
      omega

theorem mem_toBytes_lt {n v b : Nat}
    (h : b ∈ toBytes n v) : b < 256 := by
  induction n generalizing v with
  | zero => simp [toBytes] at h
  | succ n ih =>
      simp only [toBytes, List.mem_cons] at h
      rcases h with rfl | h
      · exact Nat.mod_lt _ (by omega)
      · exact ih h

/-- Take exactly n bytes, or fail. The deserializer's only
    truncation check, matching deserialize_input's need. -/
def takeExact (n : Nat) (bs : List Nat) :
    Option (List Nat × List Nat) :=
  if n ≤ bs.length then some (bs.take n, bs.drop n)
  else none

theorem takeExact_append {n : Nat} {xs rest : List Nat}
    (h : xs.length = n) :
    takeExact n (xs ++ rest) = some (xs, rest) := by
  simp [takeExact, List.length_append, h,
    List.take_left' h, List.drop_left' h]

theorem takeExact_none {n : Nat} {bs : List Nat}
    (h : bs.length < n) : takeExact n bs = none := by
  simp [takeExact, Nat.not_le.mpr h]

theorem takeExact_spec {n : Nat} {bs xs rest : List Nat}
    (h : takeExact n bs = some (xs, rest)) :
    xs.length = n ∧ bs = xs ++ rest := by
  unfold takeExact at h
  split at h
  · injection h with h
    injection h with h1 h2
    subst h1; subst h2
    exact ⟨List.length_take_of_le (by assumption),
      (List.take_append_drop n bs).symm⟩
  · simp at h

def parseU64 (bs : List Nat) :
    Option (Nat × List Nat) :=
  (takeExact 8 bs).bind fun (b, rest) =>
    some (leValue b, rest)

theorem parseU64_toBytes (v : Nat) (rest : List Nat) :
    parseU64 (toBytes 8 v ++ rest)
      = some (v % 2 ^ 64, rest) := by
  unfold parseU64
  rw [takeExact_append (toBytes_length 8 v)]
  simp [leValue_toBytes8]

theorem parseU64_spec {bs : List Nat} {v : Nat}
    {rest : List Nat} (h : parseU64 bs = some (v, rest)) :
    v < 2 ^ 64 ∧ bs.length = 8 + rest.length
      ∧ ∃ b, b.length = 8 ∧ bs = b ++ rest := by
  unfold parseU64 at h
  cases hb : takeExact 8 bs with
  | none => simp [hb] at h
  | some p =>
      obtain ⟨b, rest'⟩ := p
      simp only [hb] at h
      rcases h with ⟨rfl, rfl⟩
      show leValue b < 2 ^ 64
        ∧ bs.length = 8 + rest'.length
        ∧ ∃ b₁, b₁.length = 8 ∧ bs = b₁ ++ rest'
      obtain ⟨hlen, hbs⟩ := takeExact_spec hb
      refine ⟨?_, ?_, b, hlen, hbs⟩
      · have := leValue_lt b
        rw [hlen] at this
        omega
      · rw [hbs, List.length_append, hlen]

/-- Serialize one account slot. -/
def serEntry : SerEntry → List Nat
  | .duplicate i => i :: List.replicate 7 0
  | .unique a =>
      [255, serFlag a.signer, serFlag a.writable,
        serFlag a.executable, 0, 0, 0, 0]
      ++ a.key ++ a.owner
      ++ toBytes 8 a.lamports
      ++ toBytes 8 a.data.length
      ++ a.data
      ++ List.replicate serRealloc 0
      ++ List.replicate (serPadLen a.data.length) 0
      ++ toBytes 8 a.rentEpoch

def serEntries : List SerEntry → List Nat
  | [] => []
  | e :: rest => serEntry e ++ serEntries rest

theorem serEntries_append (xs ys : List SerEntry) :
    serEntries (xs ++ ys)
      = serEntries xs ++ serEntries ys := by
  induction xs with
  | nil => rfl
  | cons e rest ih =>
      simp [serEntries, ih, List.append_assoc]

/-- Serialize a whole runtime input buffer. -/
def serializeInput (entries : List SerEntry)
    (ix prog : List Nat) : List Nat :=
  toBytes 8 entries.length ++ serEntries entries
    ++ toBytes 8 ix.length ++ ix ++ prog

theorem serializeInput_length (entries : List SerEntry)
    (ix prog : List Nat) :
    (serializeInput entries ix prog).length
      = 8 + (serEntries entries).length + 8
        + ix.length + prog.length := by
  simp [serializeInput, List.length_append,
    toBytes_length]
  omega

/-- Well-formed unique account: the field widths the
    deserializer reads back exactly. -/
def SerAccountWF (a : SerAccount) : Prop :=
  a.key.length = 32 ∧ a.owner.length = 32
    ∧ a.lamports < 2 ^ 64 ∧ a.data.length < 2 ^ 64
    ∧ a.rentEpoch < 2 ^ 64

/-- Well-formed entry list given `seen` entries already
    serialized before it: duplicate indices point at an
    earlier entry and stay below the 0xFF unique marker. -/
def SerEntriesWF : Nat → List SerEntry → Prop
  | _, [] => True
  | seen, .unique a :: rest =>
      SerAccountWF a ∧ SerEntriesWF (seen + 1) rest
  | seen, .duplicate i :: rest =>
      i < seen ∧ i < 255 ∧ SerEntriesWF (seen + 1) rest

theorem serEntry_length_mod8 {seen : Nat} {e : SerEntry}
    (h : SerEntriesWF seen [e]) :
    (serEntry e).length % 8 = 0 := by
  cases e with
  | duplicate i => simp [serEntry]
  | unique a =>
      obtain ⟨⟨hkey, howner, -, -, -⟩, -⟩ := h
      have hpad := serPadLen_align a.data.length
      show ([255, serFlag a.signer, serFlag a.writable,
          serFlag a.executable, 0, 0, 0, 0]
        ++ a.key ++ a.owner
        ++ toBytes 8 a.lamports
        ++ toBytes 8 a.data.length
        ++ a.data
        ++ List.replicate serRealloc 0
        ++ List.replicate (serPadLen a.data.length) 0
        ++ toBytes 8 a.rentEpoch).length % 8 = 0
      simp only [List.length_append, List.length_cons,
        List.length_nil, hkey, howner, toBytes_length,
        List.length_replicate]
      show (8 + 32 + 32 + 8 + 8 + a.data.length
        + serRealloc + serPadLen a.data.length + 8) % 8 = 0
      unfold serRealloc
      omega

theorem serEntries_length_mod8 {seen : Nat}
    {entries : List SerEntry}
    (h : SerEntriesWF seen entries) :
    (serEntries entries).length % 8 = 0 := by
  induction entries generalizing seen with
  | nil => rfl
  | cons e rest ih =>
      have he : SerEntriesWF seen [e] := by
        cases e with
        | unique a =>
            obtain ⟨ha, -⟩ := h
            exact ⟨ha, trivial⟩
        | duplicate i =>
            obtain ⟨h1, h2, -⟩ := h
            exact ⟨h1, h2, trivial⟩
      have hrest : SerEntriesWF (seen + 1) rest := by
        cases e with
        | unique a => exact h.2
        | duplicate i => exact h.2.2
      have h1 := serEntry_length_mod8 he
      have h2 := ih hrest
      simp only [serEntries, List.length_append]
      omega

theorem serializeInput_length_mod8
    {entries : List SerEntry} {ix prog : List Nat}
    (h : SerEntriesWF 0 entries) (hprog : prog.length = 32) :
    (serializeInput entries ix prog).length % 8
      = ix.length % 8 := by
  rw [serializeInput_length, hprog]
  have := serEntries_length_mod8 h
  omega

/-- Parse the fields after a unique marker. Flag bytes read
    as nonzero-is-true; pad and realloc bytes are skipped
    unchecked, matching deserialize_input. -/
def parseUnique (bs : List Nat) :
    Option (SerAccount × List Nat) :=
  (takeExact 7 bs).bind fun (flags, bs) =>
  (takeExact 32 bs).bind fun (key, bs) =>
  (takeExact 32 bs).bind fun (owner, bs) =>
  (parseU64 bs).bind fun (lamports, bs) =>
  (parseU64 bs).bind fun (dataLen, bs) =>
  (takeExact dataLen bs).bind fun (data, bs) =>
  (takeExact serRealloc bs).bind fun (_, bs) =>
  (takeExact (serPadLen dataLen) bs).bind fun (_, bs) =>
  (parseU64 bs).bind fun (rentEpoch, bs) =>
  match flags with
  | s :: w :: e :: _ =>
      some (⟨key, owner, lamports, data, (s != 0),
        (w != 0), (e != 0), rentEpoch⟩, bs)
  | _ => none

/-- Parse `n` account slots with `seen` entries already
    parsed (the duplicate-index bound). -/
def parseEntries : Nat → Nat → List Nat →
    Option (List SerEntry × List Nat)
  | _, 0, bs => some ([], bs)
  | _, _ + 1, [] => none
  | seen, n + 1, d :: bs =>
      if d = 255 then
        (parseUnique bs).bind fun (a, bs) =>
        (parseEntries (seen + 1) n bs).bind
          fun (entries, bs) =>
            some (.unique a :: entries, bs)
      else if d < seen then
        (takeExact 7 bs).bind fun (_, bs) =>
        (parseEntries (seen + 1) n bs).bind
          fun (entries, bs) =>
            some (.duplicate d :: entries, bs)
      else none

/-- Parse a whole runtime input buffer. Unlike
    deserialize_input, trailing bytes after the program id
    are rejected. -/
def deserializeInput (bs : List Nat) :
    Option (List SerEntry × List Nat × List Nat) :=
  (parseU64 bs).bind fun (count, bs) =>
  (parseEntries 0 count bs).bind fun (entries, bs) =>
  (parseU64 bs).bind fun (ixLen, bs) =>
  (takeExact ixLen bs).bind fun (ix, bs) =>
  (takeExact 32 bs).bind fun (prog, bs) =>
  if bs = [] then some (entries, ix, prog) else none

theorem parseUnique_ser {a : SerAccount}
    (h : SerAccountWF a) (rest : List Nat) :
    parseUnique
        ([serFlag a.signer, serFlag a.writable,
          serFlag a.executable, 0, 0, 0, 0]
        ++ a.key ++ a.owner
        ++ toBytes 8 a.lamports
        ++ toBytes 8 a.data.length
        ++ a.data
        ++ List.replicate serRealloc 0
        ++ List.replicate (serPadLen a.data.length) 0
        ++ toBytes 8 a.rentEpoch ++ rest)
      = some (a, rest) := by
  obtain ⟨hkey, howner, hlam, hdata, hrent⟩ := h
  unfold parseUnique
  simp only [List.append_assoc]
  rw [takeExact_append (n := 7) (xs :=
    [serFlag a.signer, serFlag a.writable,
      serFlag a.executable, 0, 0, 0, 0]) rfl]
  simp only [Option.bind_some]
  rw [takeExact_append hkey]
  simp only [Option.bind_some]
  rw [takeExact_append howner]
  simp only [Option.bind_some]
  rw [parseU64_toBytes, Nat.mod_eq_of_lt hlam]
  simp only [Option.bind_some]
  rw [parseU64_toBytes, Nat.mod_eq_of_lt hdata]
  simp only [Option.bind_some]
  rw [takeExact_append (n := a.data.length) (xs := a.data) rfl]
  simp only [Option.bind_some]
  rw [takeExact_append (n := serRealloc) (xs :=
    List.replicate serRealloc 0)
    List.length_replicate]
  simp only [Option.bind_some]
  rw [takeExact_append
    (n := serPadLen a.data.length) (xs :=
    List.replicate (serPadLen a.data.length) 0)
    List.length_replicate]
  simp only [Option.bind_some]
  rw [parseU64_toBytes, Nat.mod_eq_of_lt hrent]
  simp [serFlag_ne_zero]

theorem parseEntries_serEntries {seen : Nat}
    {entries : List SerEntry}
    (h : SerEntriesWF seen entries) (rest : List Nat) :
    parseEntries seen entries.length
        (serEntries entries ++ rest)
      = some (entries, rest) := by
  induction entries generalizing seen rest with
  | nil => rfl
  | cons e entries ih =>
      cases e with
      | unique a =>
          obtain ⟨ha, hrest⟩ := h
          have ih' := ih hrest rest
          have hbuf : serEntries (.unique a :: entries)
                ++ rest
              = 255 :: ([serFlag a.signer,
                  serFlag a.writable,
                  serFlag a.executable, 0, 0, 0, 0]
                ++ a.key ++ a.owner
                ++ toBytes 8 a.lamports
                ++ toBytes 8 a.data.length
                ++ a.data
                ++ List.replicate serRealloc 0
                ++ List.replicate
                    (serPadLen a.data.length) 0
                ++ toBytes 8 a.rentEpoch
                ++ (serEntries entries ++ rest)) := by
            simp [serEntries, serEntry, List.append_assoc]
          simp only [List.length_cons]
          rw [hbuf]
          simp only [parseEntries, ↓reduceIte]
          rw [parseUnique_ser ha]
          simp [ih']
      | duplicate i =>
          obtain ⟨hi, hi255, hrest⟩ := h
          have ih' := ih hrest rest
          have hbuf : serEntries (.duplicate i :: entries)
                ++ rest
              = i :: (List.replicate 7 0
                ++ (serEntries entries ++ rest)) := by
            simp [serEntries, serEntry]
          simp only [List.length_cons]
          rw [hbuf]
          simp only [parseEntries,
            show ¬ i = 255 by omega, hi, ↓reduceIte]
          rw [takeExact_append (n := 7)
            (xs := List.replicate 7 0)
            List.length_replicate]
          simp [ih']

theorem deserialize_serialize {entries : List SerEntry}
    {ix prog : List Nat}
    (h : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    deserializeInput (serializeInput entries ix prog)
      = some (entries, ix, prog) := by
  unfold deserializeInput serializeInput
  simp only [List.append_assoc]
  rw [parseU64_toBytes, Nat.mod_eq_of_lt hcount]
  simp only [Option.bind_some]
  rw [parseEntries_serEntries h]
  simp only [Option.bind_some]
  rw [parseU64_toBytes, Nat.mod_eq_of_lt hix]
  simp only [Option.bind_some]
  rw [takeExact_append (n := ix.length) (xs := ix) rfl]
  simp only [Option.bind_some]
  have htake : takeExact 32 prog = some (prog, []) := by
    simp [takeExact, hprog, List.take_of_length_le (show prog.length ≤ 32 by omega)]
  rw [htake]
  rfl

theorem serEntry_length_unique {a : SerAccount}
    (h : SerAccountWF a) :
    (serEntry (.unique a)).length
      = 10336 + a.data.length
        + serPadLen a.data.length := by
  obtain ⟨hkey, howner, -, -, -⟩ := h
  show ([255, serFlag a.signer, serFlag a.writable,
      serFlag a.executable, 0, 0, 0, 0]
    ++ a.key ++ a.owner
    ++ toBytes 8 a.lamports
    ++ toBytes 8 a.data.length
    ++ a.data
    ++ List.replicate serRealloc 0
    ++ List.replicate (serPadLen a.data.length) 0
    ++ toBytes 8 a.rentEpoch).length = _
  simp only [List.length_append, List.length_cons,
    List.length_nil, hkey, howner, toBytes_length,
    List.length_replicate]
  unfold serRealloc
  omega

theorem parseUnique_spec {bs : List Nat}
    {a : SerAccount} {rest : List Nat}
    (h : parseUnique bs = some (a, rest)) :
    SerAccountWF a ∧ ∃ consumed,
      bs = consumed ++ rest
      ∧ consumed.length = 10335 + a.data.length
          + serPadLen a.data.length := by
  unfold parseUnique at h
  simp only [Option.bind_eq_some_iff] at h
  rcases h with ⟨⟨flags, bs1⟩, hflags,
    ⟨⟨key, bs2⟩, hkey,
    ⟨⟨owner, bs3⟩, howner,
    ⟨⟨lamports, bs4⟩, hlam,
    ⟨⟨dataLen, bs5⟩, hlen,
    ⟨⟨data, bs6⟩, hdata,
    ⟨⟨realloc, bs7⟩, hrealloc,
    ⟨⟨pad, bs8⟩, hpad,
    ⟨⟨rentEpoch, bs9⟩, hrent, h⟩⟩⟩⟩⟩⟩⟩⟩⟩
  simp only [] at hflags hkey howner hlam hlen hdata hrealloc hpad hrent h
  obtain ⟨hflags_len, hbs⟩ := takeExact_spec hflags
  obtain ⟨hkey_len, hbs1⟩ := takeExact_spec hkey
  obtain ⟨howner_len, hbs2⟩ := takeExact_spec howner
  obtain ⟨hlam_lt, -, blam, hblam_len, hbs3⟩ :=
    parseU64_spec hlam
  obtain ⟨hlen_lt, -, blen, hblen_len, hbs4⟩ :=
    parseU64_spec hlen
  obtain ⟨hdata_len, hbs5⟩ := takeExact_spec hdata
  obtain ⟨hrealloc_len, hbs6⟩ := takeExact_spec hrealloc
  obtain ⟨hpad_len, hbs7⟩ := takeExact_spec hpad
  obtain ⟨hrent_lt, -, brent, hbrent_len, hbs8⟩ :=
    parseU64_spec hrent
  obtain ⟨s, w, e, flags, rfl⟩ :
      ∃ s w e tail, flags = s :: w :: e :: tail := by
    cases flags with
    | nil => simp at hflags_len
    | cons s flags =>
        cases flags with
        | nil => simp at hflags_len
        | cons w flags =>
            cases flags with
            | nil => simp at hflags_len
            | cons e flags => exact ⟨s, w, e, flags, rfl⟩
  simp only [Option.some.injEq, Prod.mk.injEq] at h
  obtain ⟨rfl, rfl⟩ := h
  refine ⟨⟨hkey_len, howner_len, hlam_lt,
    by rw [hdata_len]; exact hlen_lt, hrent_lt⟩,
    (s :: w :: e :: flags) ++ key ++ owner ++ blam
      ++ blen ++ data ++ realloc ++ pad ++ brent,
    ?_, ?_⟩
  · rw [hbs, hbs1, hbs2, hbs3, hbs4, hbs5, hbs6, hbs7,
      hbs8]
    simp [List.append_assoc]
  · simp only [List.length_append, hflags_len, hkey_len,
      howner_len, hblam_len, hblen_len, hdata_len,
      hrealloc_len, hpad_len, hbrent_len]
    unfold serRealloc
    omega

theorem parseEntries_sound {seen n : Nat}
    {bs : List Nat} {entries : List SerEntry}
    {rest : List Nat}
    (hbytes : ∀ b ∈ bs, b < 256)
    (h : parseEntries seen n bs = some (entries, rest)) :
    entries.length = n ∧ SerEntriesWF seen entries
      ∧ ∃ consumed, bs = consumed ++ rest
        ∧ consumed.length
            = (serEntries entries).length := by
  induction n generalizing seen bs entries rest with
  | zero =>
      simp only [parseEntries, Option.some.injEq,
        Prod.mk.injEq] at h
      obtain ⟨rfl, rfl⟩ := h
      exact ⟨rfl, trivial, [], rfl, rfl⟩
  | succ n ih =>
      cases bs with
      | nil => simp [parseEntries] at h
      | cons d bs =>
          simp only [parseEntries] at h
          by_cases hd : d = 255
          · subst hd
            simp only [↓reduceIte,
              Option.bind_eq_some_iff] at h
            rcases h with ⟨⟨a, bs1⟩, ha,
              ⟨⟨entries, rest'⟩, hentries, h⟩⟩
            simp only [] at ha hentries h
            simp only [Option.some.injEq,
              Prod.mk.injEq] at h
            obtain ⟨rfl, rfl⟩ := h
            obtain ⟨ha_wf, consumedU, hbsU, hlenU⟩ :=
              parseUnique_spec ha
            have hbytes1 : ∀ b ∈ bs1, b < 256 := by
              intro b hb
              apply hbytes
              simp [hbsU, hb]
            obtain ⟨hlen, hwf, consumedR, hbsR, hlenR⟩ :=
              ih hbytes1 hentries
            refine ⟨by simp [hlen], ⟨ha_wf, hwf⟩,
              255 :: (consumedU ++ consumedR), ?_, ?_⟩
            · simp [hbsU, hbsR, List.append_assoc]
            · have hpad := serPadLen_align a.data.length
              simp only [List.length_cons,
                List.length_append, hlenU, hlenR,
                serEntries, serEntry_length_unique ha_wf]
              omega
          · by_cases hlt : d < seen
            · simp only [hd, hlt, ↓reduceIte,
                Option.bind_eq_some_iff] at h
              rcases h with ⟨⟨pad, bs1⟩, hpad,
                ⟨⟨entries, rest'⟩, hentries, h⟩⟩
              simp only [] at hpad hentries h
              simp only [Option.some.injEq,
                Prod.mk.injEq] at h
              obtain ⟨rfl, rfl⟩ := h
              obtain ⟨hpad_len, hbs1⟩ :=
                takeExact_spec hpad
              have hbytes1 : ∀ b ∈ bs1, b < 256 := by
                intro b hb
                apply hbytes
                simp [hbs1, hb]
              obtain ⟨hlen, hwf, consumedR, hbsR,
                hlenR⟩ := ih hbytes1 hentries
              have hd256 : d < 256 :=
                hbytes d (by simp)
              refine ⟨by simp [hlen],
                ⟨hlt, by omega, hwf⟩,
                d :: (pad ++ consumedR), ?_, ?_⟩
              · simp [hbs1, hbsR, List.append_assoc]
              · simp only [List.length_cons,
                  List.length_append, hpad_len, hlenR,
                  serEntries, serEntry, List.length_replicate]
                omega
            · simp [hd, hlt] at h

theorem deserialize_sound {bs : List Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbytes : ∀ b ∈ bs, b < 256)
    (h : deserializeInput bs = some (entries, ix, prog)) :
    SerEntriesWF 0 entries ∧ prog.length = 32
      ∧ ix.length < 2 ^ 64
      ∧ bs.length = 48 + (serEntries entries).length
          + ix.length := by
  unfold deserializeInput at h
  simp only [Option.bind_eq_some_iff] at h
  rcases h with ⟨⟨count, bs1⟩, hcount,
    ⟨⟨entries', bs2⟩, hentries,
    ⟨⟨ixLen, bs3⟩, hixLen,
    ⟨⟨ix', bs4⟩, hix,
    ⟨⟨prog', bs5⟩, hprog, h⟩⟩⟩⟩⟩
  simp only [] at hcount hentries hixLen hix hprog h
  obtain ⟨-, hbs1_len, bcount, -, hbs⟩ :=
    parseU64_spec hcount
  have hbytes1 : ∀ b ∈ bs1, b < 256 := by
    intro b hb
    apply hbytes
    rw [hbs]
    simp [hb]
  obtain ⟨hlen_entries, hwf, consumed, hbs1,
    hconsumed_len⟩ := parseEntries_sound hbytes1 hentries
  obtain ⟨hixLen_lt, hbs2_len, bixLen, -, hbs2⟩ :=
    parseU64_spec hixLen
  obtain ⟨hix_len, hbs3⟩ := takeExact_spec hix
  obtain ⟨hprog_len, hbs4⟩ := takeExact_spec hprog
  by_cases hbs5 : bs5 = []
  · simp only [hbs5, ↓reduceIte, Option.some.injEq,
      Prod.mk.injEq] at h
    obtain ⟨rfl, rfl, rfl⟩ := h
    refine ⟨hwf, hprog_len,
      by rw [hix_len]; exact hixLen_lt, ?_⟩
    have e1 : bs.length = 8 + bs1.length := hbs1_len
    have e2 : bs1.length
        = (serEntries entries').length + bs2.length := by
      rw [hbs1, List.length_append, hconsumed_len]
    have e3 : bs2.length = 8 + bs3.length := hbs2_len
    have e4 : bs3.length = ix'.length + bs4.length := by
      rw [hbs3, List.length_append, hix_len]
    have e5 : bs4.length = 32 := by
      rw [hbs4, hbs5]
      simp [hprog_len]
    omega
  · simp [hbs5] at h

theorem deserializeInput_none_of_short {bs : List Nat}
    (h : bs.length < 8) : deserializeInput bs = none := by
  unfold deserializeInput parseU64
  rw [takeExact_none h]
  rfl

theorem parseEntries_dup_out_of_range {seen n d : Nat}
    {bs : List Nat} (h1 : ¬ d = 255) (h2 : ¬ d < seen) :
    parseEntries seen (n + 1) (d :: bs) = none := by
  simp [parseEntries, h1, h2]

theorem parseUnique_none_of_short {bs : List Nat}
    (h : bs.length < 87) : parseUnique bs = none := by
  cases hparse : parseUnique bs with
  | none => rfl
  | some p =>
      obtain ⟨a, rest⟩ := p
      obtain ⟨-, consumed, hbs, hlen⟩ :=
        parseUnique_spec hparse
      rw [hbs, List.length_append, hlen] at h
      omega

theorem parseEntries_truncated_unique {seen n : Nat}
    {bs : List Nat} (h : bs.length < 87) :
    parseEntries seen (n + 1) (255 :: bs) = none := by
  simp [parseEntries, parseUnique_none_of_short h]

theorem deserializeInput_count_no_account :
    deserializeInput (toBytes 8 1) = none := by
  have hbuf : toBytes 8 1 = toBytes 8 1 ++ [] := by simp
  unfold deserializeInput
  rw [hbuf, parseU64_toBytes]
  simp [parseEntries]

theorem serFlag_lt (b : Bool) : serFlag b < 256 := by
  cases b <;> simp [serFlag]

theorem serEntry_bytes_lt {e : SerEntry}
    (h : ∀ a, e = .unique a →
      (∀ b ∈ a.key, b < 256)
      ∧ (∀ b ∈ a.owner, b < 256)
      ∧ ∀ b ∈ a.data, b < 256)
    (hdup : ∀ i, e = .duplicate i → i < 256) :
    ∀ b ∈ serEntry e, b < 256 := by
  intro b hb
  cases e with
  | duplicate i =>
      simp only [serEntry, List.mem_cons,
        List.mem_replicate] at hb
      rcases hb with rfl | ⟨-, rfl⟩
      · exact hdup _ rfl
      · omega
  | unique a =>
      obtain ⟨hkey, howner, hdata⟩ := h a rfl
      simp only [serEntry, List.mem_append,
        List.mem_cons, List.mem_nil_iff,
        List.mem_replicate, or_false] at hb
      rcases hb with
        (((((((hb | hb) | hb) | hb) | hb) | hb) | hb)
          | hb) | hb
      · rcases hb with
          rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl
        · omega
        · exact serFlag_lt _
        · exact serFlag_lt _
        · exact serFlag_lt _
        · omega
        · omega
        · omega
        · omega
      · exact hkey b hb
      · exact howner b hb
      · exact mem_toBytes_lt hb
      · exact mem_toBytes_lt hb
      · exact hdata b hb
      · obtain ⟨-, rfl⟩ := hb
        omega
      · obtain ⟨-, rfl⟩ := hb
        omega
      · exact mem_toBytes_lt hb

theorem serEntries_bytes_lt {seen : Nat}
    {entries : List SerEntry}
    (hWF : SerEntriesWF seen entries)
    (h : ∀ a, SerEntry.unique a ∈ entries →
      (∀ b ∈ a.key, b < 256)
      ∧ (∀ b ∈ a.owner, b < 256)
      ∧ ∀ b ∈ a.data, b < 256) :
    ∀ b ∈ serEntries entries, b < 256 := by
  induction entries generalizing seen with
  | nil => simp [serEntries]
  | cons e entries ih =>
      intro b hb
      simp only [serEntries, List.mem_append] at hb
      rcases hb with hb | hb
      · refine serEntry_bytes_lt ?_ ?_ b hb
        · intro a ha
          subst ha
          exact h a (by simp)
        · intro i hi
          subst hi
          obtain ⟨-, hi255, -⟩ := hWF
          omega
      · have hrest : SerEntriesWF (seen + 1) entries := by
          cases e with
          | unique a => exact hWF.2
          | duplicate i => exact hWF.2.2
        exact ih hrest
          (fun a ha => h a (List.mem_cons_of_mem e ha))
          b hb

theorem serializeInput_bytes_lt
    {entries : List SerEntry} {ix prog : List Nat}
    (hWF : SerEntriesWF 0 entries)
    (h : ∀ a, SerEntry.unique a ∈ entries →
      (∀ b ∈ a.key, b < 256)
      ∧ (∀ b ∈ a.owner, b < 256)
      ∧ ∀ b ∈ a.data, b < 256)
    (hix : ∀ b ∈ ix, b < 256)
    (hprog : ∀ b ∈ prog, b < 256) :
    ∀ b ∈ serializeInput entries ix prog, b < 256 := by
  intro b hb
  simp only [serializeInput, List.mem_append] at hb
  rcases hb with ((((hb | hb) | hb) | hb) | hb)
  · exact mem_toBytes_lt hb
  · exact serEntries_bytes_lt hWF h b hb
  · exact mem_toBytes_lt hb
  · exact hix b hb
  · exact hprog b hb

/-- Byte-list memory at a base address, zero elsewhere:
    the input region of the entry state. -/
def listMem : Nat → List Nat → Nat → Nat
  | _, [], _ => 0
  | base, b :: rest, a =>
      if a = base then b else listMem (base + 1) rest a

theorem readList_congr {mem1 mem2 : Nat → Nat}
    {addr n : Nat}
    (h : ∀ a, addr ≤ a → a < addr + n →
      mem1 a = mem2 a) :
    readList mem1 addr n = readList mem2 addr n := by
  induction n generalizing addr with
  | zero => rfl
  | succ n ih =>
      simp only [readList]
      rw [h addr (by omega) (by omega),
        ih (addr := addr + 1)
          (fun a ha1 ha2 => h a (by omega) (by omega))]

theorem readList_listMem (base : Nat) (bytes : List Nat)
    (hbytes : ∀ b ∈ bytes, b < 256) (n : Nat)
    (hn : n ≤ bytes.length) :
    readList (listMem base bytes) base n
      = bytes.take n := by
  induction bytes generalizing base n with
  | nil =>
      have : n = 0 := by simp at hn; omega
      subst this
      rfl
  | cons b rest ih =>
      cases n with
      | zero => rfl
      | succ n =>
          have hb : b < 256 := hbytes b (by simp)
          have hrest : ∀ x ∈ rest, x < 256 :=
            fun x hx => hbytes x (List.mem_cons_of_mem b hx)
          simp only [readList, List.take_succ_cons]
          have hhead : listMem base (b :: rest) base = b := by
            simp [listMem]
          rw [hhead, Nat.mod_eq_of_lt hb]
          congr 1
          rw [readList_congr (mem2 :=
            listMem (base + 1) rest) ?_]
          · exact ih (base + 1) hrest n (by
              simp only [List.length_cons] at hn
              omega)
          · intro a ha1 ha2
            simp only [listMem]
            rw [ite_eq_right (by omega : ¬ a = base)]

theorem readBytes_eq_leValue (mem : Nat → Nat)
    (addr n : Nat) :
    readBytes mem addr n
      = leValue (readList mem addr n) := by
  induction n generalizing addr with
  | zero => rfl
  | succ n ih =>
      simp only [readBytes, readList, leValue, ih, Nat.mod_mod]

theorem serInput_readList_full {bytes : List Nat}
    (hbytes : ∀ b ∈ bytes, b < 256) :
    readList (listMem inputBase bytes) inputBase
        bytes.length = bytes := by
  rw [readList_listMem inputBase bytes hbytes
    bytes.length (by omega),
    List.take_of_length_le (by omega)]

theorem serInput_count_read {entries : List SerEntry}
    {ix prog : List Nat}
    (hbytes : ∀ b ∈ serializeInput entries ix prog,
      b < 256)
    (hcount : entries.length < 2 ^ 64) :
    readBytes (listMem inputBase
        (serializeInput entries ix prog)) inputBase 8
      = entries.length := by
  rw [readBytes_eq_leValue,
    readList_listMem inputBase _ hbytes 8 (by
      rw [serializeInput_length]; omega)]
  have htake : (serializeInput entries ix prog).take 8
      = toBytes 8 entries.length := by
    unfold serializeInput
    rw [List.append_assoc, List.append_assoc,
      List.append_assoc,
      List.take_left' (toBytes_length 8 entries.length)]
  rw [htake, leValue_toBytes8, Nat.mod_eq_of_lt hcount]

theorem serInput_initState {imageLen : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbytes : ∀ b ∈ serializeInput entries ix prog,
      b < 256)
    (hcount : entries.length < 2 ^ 64) :
    (initState imageLen
        (serializeInput entries ix prog).length
        (listMem inputBase
          (serializeInput entries ix prog))).regs 1
        = inputBase
      ∧ readBytes (initState imageLen
          (serializeInput entries ix prog).length
          (listMem inputBase
            (serializeInput entries ix prog))).mem
          inputBase 8 = entries.length :=
  ⟨rfl, serInput_count_read hbytes hcount⟩

/- Serialized-entry execution correspondence: composing
   the deserialization layer above with the abstract/fast
   simulation and the arbitrary checkpoint chain. The
   entry states below are the two layers' initial states
   over the serialized input buffer placed at inputBase
   (byte-list memory, zero elsewhere), with the input
   region sized to exactly that buffer. What is proved:
   the entry states are AbsSim-related; the buffer reads
   back out of entry memory byte for byte and
   deserializes to exactly the entries / instruction
   data / program id that were serialized (well-formed
   entries, counts below 2^64, 32-byte program id); the
   fast and semantics executions from the entry states
   end in related outcomes with identical traces at
   every fuel, two-way on running / halted / fault; an
   arbitrary fast checkpoint chain from the fast entry
   state transfers to the semantics execution with the
   usual prefix decomposition; and a buffer that
   deserializes successfully yields well-formed entries
   whose re-serialization deserializes to the same
   triple, has the same length as the buffer, and
   executes from its entry states in the same related
   way. What is not proved: that the ELF's own
   deserializer agrees with deserializeInput on any
   input, that serialize-after-deserialize is the
   identity on arbitrary buffers (pad / realloc bytes
   are unchecked and flag bytes read nonzero-is-true,
   so it is not), that a real transaction's account
   metas merge into this serialization, or
   whole-program model-to-ELF equivalence for the Memo
   acceptance rule. The correspondence is between the
   Lean serialization model, the two Lean execution
   layers and their checkpoint chains; agreement with
   the pinned ELF on concrete inputs is exercised by
   the kernel-decided executions in
   proof/sbpf_serialized_entry.py, not proved here. -/

/-- Fast entry state over a serialized input buffer. -/
def serFastEntry (imageLen entryPc : Nat)
    (entries : List SerEntry) (ix prog : List Nat) :
    FState :=
  fInitState imageLen
    (serializeInput entries ix prog).length
    (listMem inputBase (serializeInput entries ix prog))
    entryPc

/-- Semantics entry state over a serialized input
    buffer: `initState` at the entry pc. -/
def serAbsEntry (imageLen entryPc : Nat)
    (entries : List SerEntry) (ix prog : List Nat) :
    State :=
  { initState imageLen
      (serializeInput entries ix prog).length
      (listMem inputBase
        (serializeInput entries ix prog)) with
    pc := entryPc }

/-- The serialized entry states are simulation-related,
    with no hypothesis on the entries: the simulation
    starts at the serialized buffer exactly as it starts
    at any base memory. -/
theorem absSim_serEntry (imageLen entryPc : Nat)
    (entries : List SerEntry) (ix prog : List Nat) :
    AbsSim (serFastEntry imageLen entryPc entries ix prog)
      (serAbsEntry imageLen entryPc entries ix prog) :=
  absSim_fInitState imageLen _ _ entryPc

/-- Entry-state reading: registers, pc, stack, logs,
    return data and the input region are the entry
    values in both layers, the serialized buffer reads
    back out of entry memory byte for byte (semantics
    memory and fast overlay memory alike), the account
    count at inputBase is the entry count, and the
    read-back buffer deserializes to exactly the
    serialized triple. -/
theorem serEntry_memory_readback
    {imageLen entryPc : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbytes : ∀ b ∈ serializeInput entries ix prog,
      b < 256)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    (serAbsEntry imageLen entryPc entries ix prog).pc
        = entryPc
      ∧ (serAbsEntry imageLen entryPc entries ix prog).regs 1
          = inputBase
      ∧ (serAbsEntry imageLen entryPc entries ix prog).regs 10
          = stackBase + stackFrame
      ∧ (serAbsEntry imageLen entryPc entries ix prog).stack
          = []
      ∧ (serAbsEntry imageLen entryPc entries ix prog).logs
          = []
      ∧ (serAbsEntry imageLen entryPc entries ix
          prog).returnData = []
      ∧ (inputBase,
          (serializeInput entries ix prog).length, true)
          ∈ (serAbsEntry imageLen entryPc entries ix
              prog).regions
      ∧ readList
          (serAbsEntry imageLen entryPc entries ix
            prog).mem
          inputBase (serializeInput entries ix prog).length
        = serializeInput entries ix prog
      ∧ readList
          (fMem (serFastEntry imageLen entryPc entries ix
            prog))
          inputBase (serializeInput entries ix prog).length
        = serializeInput entries ix prog
      ∧ readBytes
          (serAbsEntry imageLen entryPc entries ix
            prog).mem
          inputBase 8 = entries.length
      ∧ deserializeInput
          (readList
            (serAbsEntry imageLen entryPc entries ix
              prog).mem
            inputBase
            (serializeInput entries ix prog).length)
        = some (entries, ix, prog) := by
  have hread : readList
      (serAbsEntry imageLen entryPc entries ix prog).mem
      inputBase (serializeInput entries ix prog).length
      = serializeInput entries ix prog :=
    serInput_readList_full hbytes
  have hmem : (serAbsEntry imageLen entryPc entries ix
        prog).mem
      = fMem (serFastEntry imageLen entryPc entries ix
          prog) :=
    (absSim_fields
      (absSim_serEntry imageLen entryPc entries ix
        prog)).2.2.2.2.1
  refine ⟨rfl, rfl, rfl, rfl, rfl, rfl, ?_, hread, ?_,
    serInput_count_read hbytes hcount, ?_⟩
  · simp [serAbsEntry, initState]
  · rw [← hmem]; exact hread
  · rw [hread]
    exact deserialize_serialize hWF hcount hix hprog

/-- Serialized-entry execution correspondence at every
    fuel: under the destination bound, the fast
    execution from the fast entry state and the
    semantics execution from the semantics entry state
    end in related outcomes with identical pc traces,
    and the buffer both started over deserializes to
    exactly the serialized triple. A kernel decide over
    the fast entry state therefore decides the semantics
    execution over the serialized input, for these
    entries, at the fuel decided. -/
theorem serEntry_execution_absSim {fp : FProg}
    {imageLen entryPc : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ ∀ n : Nat,
          AbsOutcomeSim
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
            (runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog))
          ∧ (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).2
            = traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries ix
                  prog) :=
  ⟨deserialize_serialize hWF hcount hix hprog,
    fun n => runFastTraceFuel_absSim_of_dstBoundOk
      hbound n _ _
      (absSim_serEntry imageLen entryPc entries ix
        prog)⟩

/-- Two-way on running outcomes from the serialized
    entry states: the semantics execution ends running
    in `a'` after `n` fuel iff the fast execution ends
    running in some state related to `a'`. -/
theorem serEntry_runFuel_running_iff {fp : FProg}
    {imageLen entryPc : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    {a' : State} {n : Nat}
    (hbound : fDstBoundOk fp = true) :
    (∃ s', (runFastTraceFuel fp n
          (serFastEntry imageLen entryPc entries ix
            prog)).1 = .running s'
        ∧ AbsSim s' a')
      ↔ runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix prog)
        = .running a' :=
  absSim_runFuel_running_iff hbound
    (absSim_serEntry imageLen entryPc entries ix prog)

/-- Two-way on halted outcomes from the serialized
    entry states, same halt value both layers. -/
theorem serEntry_runFuel_halted_iff {fp : FProg}
    {imageLen entryPc : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    {a' : State} {n r : Nat}
    (hbound : fDstBoundOk fp = true) :
    (∃ s', (runFastTraceFuel fp n
          (serFastEntry imageLen entryPc entries ix
            prog)).1 = .halted r s'
        ∧ a' = absState s')
      ↔ runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix prog)
        = .halted r a' :=
  absSim_runFuel_halted_iff hbound
    (absSim_serEntry imageLen entryPc entries ix prog)

/-- Two-way on fault outcomes from the serialized entry
    states, same fault both layers. -/
theorem serEntry_runFuel_fault_iff {fp : FProg}
    {imageLen entryPc : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    {a' : State} {n : Nat} {f : Fault}
    (hbound : fDstBoundOk fp = true) :
    (∃ s', (runFastTraceFuel fp n
          (serFastEntry imageLen entryPc entries ix
            prog)).1 = .fault f s'
        ∧ a' = absState s')
      ↔ runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix prog)
        = .fault f a' :=
  absSim_runFuel_fault_iff hbound
    (absSim_serEntry imageLen entryPc entries ix prog)

/-- Serialized-entry checkpoint correspondence: an
    arbitrary fast checkpoint chain from the fast entry
    state (the chunked kernel decide shape) transfers
    across the simulation. The semantics execution over
    the chain's total fuel ends running in the
    abstraction of the chain end, again related; for
    every continuation fuel the whole executions end in
    related outcomes with identical traces and packed
    traces; and the semantics execution splits at the
    chain boundary with a fixed trace prefix of length
    exactly the chain's total fuel. The buffer both
    started over deserializes to the serialized triple,
    so the chunked decide is a decide about the
    execution over exactly those entries. -/
theorem serEntry_checkpoint_absSim {fp : FProg}
    {imageLen entryPc : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    {send : FState} {ms : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hchain : RunningCheckpoints fp
      (serFastEntry imageLen entryPc entries ix prog)
      ms send) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ AbsSim send (absState send)
      ∧ runFuel (absProg fp) ms.sum
          (serAbsEntry imageLen entryPc entries ix prog)
        = .running (absState send)
      ∧ (traceFuel (absProg fp) ms.sum
          (serAbsEntry imageLen entryPc entries ix
            prog)).length = ms.sum
      ∧ ∀ k : Nat,
          AbsOutcomeSim
            (runFastTraceFuel fp (ms.sum + k)
              (serFastEntry imageLen entryPc entries ix
                prog)).1
            (runFuel (absProg fp) (ms.sum + k)
              (serAbsEntry imageLen entryPc entries ix
                prog))
          ∧ (runFastTraceFuel fp (ms.sum + k)
              (serFastEntry imageLen entryPc entries ix
                prog)).2
            = traceFuel (absProg fp) (ms.sum + k)
                (serAbsEntry imageLen entryPc entries ix
                  prog)
          ∧ runFuel (absProg fp) (ms.sum + k)
              (serAbsEntry imageLen entryPc entries ix
                prog)
            = runFuel (absProg fp) k (absState send) := by
  have hsim := absSim_serEntry imageLen entryPc entries
    ix prog
  obtain ⟨hsend, hrun, -, hlen, hwhole⟩ :=
    runningCheckpoints_absSim hbound hsim hchain
  obtain ⟨_pre, _preLen, hdecomp⟩ :=
    runningCheckpoints_absSim_decomp hbound hsim hchain
  exact ⟨deserialize_serialize hWF hcount hix hprog,
    hsend, hrun, hlen,
    fun k => ⟨(hwhole k).1, (hwhole k).2.1,
      (hdecomp k).1⟩⟩

/-- A successful entry parse returns exactly the count
    it was asked for. -/
theorem parseEntries_length {seen n : Nat}
    {bs : List Nat} {entries : List SerEntry}
    {rest : List Nat}
    (h : parseEntries seen n bs = some (entries, rest)) :
    entries.length = n := by
  induction n generalizing seen bs entries rest with
  | zero =>
      simp only [parseEntries, Option.some.injEq,
        Prod.mk.injEq] at h
      rw [← h.1]; rfl
  | succ n ih =>
      cases bs with
      | nil => simp [parseEntries] at h
      | cons d bs =>
          by_cases hd : d = 255
          · subst hd
            simp only [parseEntries, ↓reduceIte,
              Option.bind_eq_some_iff] at h
            obtain ⟨⟨a, bs1⟩, -, ⟨entries', rest'⟩,
              hrest, hcons⟩ := h
            simp only [Option.some.injEq, Prod.mk.injEq]
              at hcons
            rw [← hcons.1]
            simp [ih hrest]
          · by_cases hlt : d < seen
            · simp only [parseEntries, hd, hlt,
                ↓reduceIte, Option.bind_eq_some_iff]
                at h
              obtain ⟨⟨pad, bs1⟩, -, ⟨entries', rest'⟩,
                hrest, hcons⟩ := h
              simp only [Option.some.injEq,
                Prod.mk.injEq] at hcons
              rw [← hcons.1]
              simp [ih hrest]
            · simp [parseEntries, hd, hlt] at h

/-- The account count a successful whole-buffer parse
    returns is the u64 it read, so below 2^64. -/
theorem deserialize_entries_length_lt {bs : List Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (h : deserializeInput bs
      = some (entries, ix, prog)) :
    entries.length < 2 ^ 64 := by
  unfold deserializeInput at h
  simp only [Option.bind_eq_some_iff] at h
  obtain ⟨⟨count, bs1⟩, hcount,
    ⟨⟨entries', bs2⟩, hentries,
    ⟨⟨ixLen, bs3⟩, -,
    ⟨⟨ix', bs4⟩, -,
    ⟨⟨prog', bs5⟩, -, htail⟩⟩⟩⟩⟩ := h
  obtain ⟨hcount_lt, -⟩ := parseU64_spec hcount
  have hlen : entries'.length = count :=
    parseEntries_length hentries
  by_cases hbs5 : bs5 = []
  · simp only [hbs5, ↓reduceIte, Option.some.injEq,
      Prod.mk.injEq] at htail
    obtain ⟨rfl, -, -⟩ := htail
    omega
  · simp [hbs5] at htail

/-- Soundness direction composed with execution: a
    byte buffer that deserializes to a triple yields
    well-formed entries (32-byte program id, counts
    below 2^64), the re-serialization of the triple has
    exactly the buffer's length and deserializes back
    to the same triple, and executions from the
    re-serialized entry states correspond across the
    simulation at every fuel. The buffer itself need
    not equal the re-serialization: pad and realloc
    bytes are unchecked and flag bytes read
    nonzero-is-true, so this is a correspondence of
    parsed triples and lengths, not byte identity on
    arbitrary buffers. -/
theorem serEntry_of_deserialize {bs : List Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbytes : ∀ b ∈ bs, b < 256)
    (h : deserializeInput bs
      = some (entries, ix, prog)) :
    SerEntriesWF 0 entries
      ∧ prog.length = 32
      ∧ entries.length < 2 ^ 64
      ∧ ix.length < 2 ^ 64
      ∧ bs.length
          = (serializeInput entries ix prog).length
      ∧ deserializeInput
          (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ ∀ (fp : FProg) (imageLen entryPc n : Nat),
          fDstBoundOk fp = true →
          AbsOutcomeSim
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
            (runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog))
          ∧ (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).2
            = traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries ix
                  prog) := by
  obtain ⟨hWF, hprog, hix, hlen⟩ :=
    deserialize_sound hbytes h
  have hcount : entries.length < 2 ^ 64 :=
    deserialize_entries_length_lt h
  refine ⟨hWF, hprog, hcount, hix, ?_,
    deserialize_serialize hWF hcount hix hprog,
    fun fp imageLen entryPc n hbound =>
      runFastTraceFuel_absSim_of_dstBoundOk hbound n
        _ _ (absSim_serEntry imageLen entryPc entries
          ix prog)⟩
  rw [hlen, serializeInput_length, hprog]
  omega

/- Entrypoint-slice correspondence: the serialized-entry
   correspondence above composed with the progOfSlice
   entrypoint slice and arbitrary checkpoint chains.
   traceFuel_congr is the trace counterpart of the
   runFuel_congr restriction lemma, and
   runFuel_running_preserves carries a step-preserved
   slice-agreement invariant to a checkpoint boundary.
   serEntry_slice_execution / serEntry_slice_checkpoint /
   serEntry_of_deserialize_slice then state that, under
   that invariant taken as a hypothesis, slice execution
   from the serialized entry state equals the
   whole-program semantics execution in outcome and
   trace at every fuel and across a checkpoint chain.
   The invariant is not proved for a concrete ELF slice
   or any input, unvisited does not mean unreachable,
   and whole-program equivalence is not proved.
   proof/sbpf_entrypoint_slice.py kernel-decides the
   census over eighty executions. -/

/-- Trace counterpart of `runFuel_congr`: two programs
    agreeing at every pc of every `P` state, with `P`
    preserved by running steps of `p`, generate the
    identical pc trace for any fuel from a `P` state.
    Outcome agreement alone would leave the traces free
    to differ; this is the statement a slice execution
    needs to inherit the whole program's trace. -/
theorem traceFuel_congr {p q : Prog} (P : State → Prop)
    (htext : p.textOffset = q.textOffset)
    (himage : p.imageLen = q.imageLen)
    (hlen : p.textLen = q.textLen)
    (hagree : ∀ s, P s →
      p.insnAt s.pc = q.insnAt s.pc
        ∧ p.syscallAt s.pc = q.syscallAt s.pc)
    (hpres : ∀ s, P s → ∀ s',
      step p s = .running s' → P s') :
    ∀ (n : Nat) (s : State), P s →
      traceFuel p n s = traceFuel q n s := by
  intro n
  induction n with
  | zero => intro s _; rfl
  | succ n ih =>
      intro s hs
      have hstep : step p s = step q s :=
        step_congr (hagree s hs).1 (hagree s hs).2
          htext himage hlen
      rw [traceFuel_succ, traceFuel_succ, hstep]
      cases hq : step q s with
      | running s' =>
          simp [ih s' (hpres s hs s' (by rw [hstep]; exact hq))]
      | halted r0 s' => rfl
      | fault f s' => rfl

/-- A predicate preserved by every running step is still
    true at the end of any fuel-bounded run that ends
    running: the invariant a checkpoint boundary needs
    before a continuation can be stated under it. -/
theorem runFuel_running_preserves {p : Prog}
    (P : State → Prop)
    (hpres : ∀ s, P s → ∀ s',
      step p s = .running s' → P s') :
    ∀ (n : Nat) (s s' : State), P s →
      runFuel p n s = .running s' → P s' := by
  intro n
  induction n with
  | zero =>
      intro s s' hs hrun
      have : s' = s := by
        injection hrun with h
        exact h.symm
      rw [this]; exact hs
  | succ n ih =>
      intro s s' hs hrun
      have h' : (match step p s with
          | .running s'' => runFuel p n s''
          | o => o) = .running s' := hrun
      cases hstep : step p s with
      | running s'' =>
          rw [hstep] at h'
          exact ih s'' s' (hpres s hs s'' hstep) h'
      | halted r0 s'' => rw [hstep] at h'; simp at h'
      | fault f s'' => rw [hstep] at h'; simp at h'

/-- Entrypoint-slice correspondence for a serialized
    entry, composing the serialized-entry simulation
    with the slice restriction lemma. The slice is a
    `progOfSlice` over raw slots (the entrypoint slice
    shape: slots from a base pc, syscall sites by
    absolute pc) with the fast program's geometry; `P`
    is the slice-agreement invariant (the slice decodes
    the whole text and binds the same syscalls at every
    `P` pc, and whole-program running steps preserve
    `P`), and the serialized entry state satisfies `P`.
    Then at every fuel the slice execution from the
    serialized entry state is exactly the whole-program
    semantics execution -- same outcome, same pc trace
    -- the fast execution from the fast serialized entry
    state is related to the slice outcome with the
    slice trace, and the buffer deserializes to exactly
    the serialized triple. The hypotheses are the
    content: nothing here proves `P` for a concrete ELF
    slice or any input, and a slice execution that
    steps outside `P` is not covered. -/
theorem serEntry_slice_execution {fp : FProg}
    {imageLen entryPc basePc : Nat}
    {slots : List (List Nat)}
    {syscalls : List (Nat × Syscall)}
    {entries : List SerEntry} {ix prog : List Nat}
    (P : State → Prop)
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hentry : P (serAbsEntry imageLen entryPc entries
      ix prog))
    (hagree : ∀ s, P s →
      (absProg fp).insnAt s.pc
        = (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen).insnAt
            s.pc
        ∧ (absProg fp).syscallAt s.pc
          = (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen
              fp.textLen).syscallAt s.pc)
    (hpres : ∀ s, P s → ∀ s',
      step (absProg fp) s = .running s' → P s') :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ ∀ n : Nat,
          runFuel (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
            = runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries ix
                  prog)
          ∧ traceFuel (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
            = traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries ix
                  prog)
          ∧ AbsOutcomeSim
              (runFastTraceFuel fp n
                (serFastEntry imageLen entryPc entries ix
                  prog)).1
              (runFuel (progOfSlice basePc slots syscalls
                  fp.textOffset fp.imageLen fp.textLen) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
          ∧ (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).2
            = traceFuel (progOfSlice basePc slots
                syscalls fp.textOffset fp.imageLen
                fp.textLen) n
                (serAbsEntry imageLen entryPc entries ix
                  prog) := by
  have hrun : ∀ n : Nat,
      runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix prog)
        = runFuel (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog) :=
    fun n => runFuel_congr (p := absProg fp)
      (q := progOfSlice basePc slots syscalls
        fp.textOffset fp.imageLen fp.textLen) P rfl rfl
      rfl hagree hpres n
      _ hentry
  have htrace : ∀ n : Nat,
      traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix prog)
        = traceFuel (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog) :=
    fun n => traceFuel_congr (p := absProg fp)
      (q := progOfSlice basePc slots syscalls
        fp.textOffset fp.imageLen fp.textLen) P rfl rfl
      rfl hagree hpres n
      _ hentry
  obtain ⟨hdeser, hwhole⟩ :=
    serEntry_execution_absSim hbound hWF hcount hix hprog
  refine ⟨hdeser, fun n => ?_⟩
  obtain ⟨hout, hftrace⟩ := hwhole n
  exact ⟨(hrun n).symm, (htrace n).symm,
    by rw [← hrun n]; exact hout,
    by rw [hftrace, htrace n]⟩

/-- Checkpoint form of the entrypoint-slice
    correspondence: an arbitrary fast checkpoint chain
    from the fast serialized entry state (the chunked
    kernel decide shape) transfers to the slice. The
    slice execution over the chain's total fuel ends
    running in the abstraction of the chain end, the
    slice-agreement invariant still holds there, the
    first `ms.sum` pcs of any longer slice trace are
    exactly the chain-length slice trace, and every
    continuation under the slice is the continuation
    from the chain end under the slice, related to the
    fast whole execution with identical traces. This
    composes the serialized-entry checkpoint transfer
    with the slice restriction on both sides of the
    boundary; the boundary invariant is what licenses
    the continuation half. -/
theorem serEntry_slice_checkpoint {fp : FProg}
    {imageLen entryPc basePc : Nat}
    {slots : List (List Nat)}
    {syscalls : List (Nat × Syscall)}
    {entries : List SerEntry} {ix prog : List Nat}
    {send : FState} {ms : List Nat}
    (P : State → Prop)
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hentry : P (serAbsEntry imageLen entryPc entries
      ix prog))
    (hagree : ∀ s, P s →
      (absProg fp).insnAt s.pc
        = (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen).insnAt
            s.pc
        ∧ (absProg fp).syscallAt s.pc
          = (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen
              fp.textLen).syscallAt s.pc)
    (hpres : ∀ s, P s → ∀ s',
      step (absProg fp) s = .running s' → P s')
    (hchain : RunningCheckpoints fp
      (serFastEntry imageLen entryPc entries ix prog)
      ms send) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ AbsSim send (absState send)
      ∧ runFuel (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen) ms.sum
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = .running (absState send)
      ∧ P (absState send)
      ∧ (traceFuel (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen) ms.sum
            (serAbsEntry imageLen entryPc entries ix
              prog)).length = ms.sum
      ∧ ∀ k : Nat,
          runFuel (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen fp.textLen)
              (ms.sum + k)
              (serAbsEntry imageLen entryPc entries ix
                prog)
            = runFuel (progOfSlice basePc slots syscalls
                fp.textOffset fp.imageLen fp.textLen) k
                (absState send)
          ∧ traceFuel (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen fp.textLen)
              (ms.sum + k)
              (serAbsEntry imageLen entryPc entries ix
                prog)
            = traceFuel (progOfSlice basePc slots
                syscalls fp.textOffset fp.imageLen
                fp.textLen) ms.sum
                (serAbsEntry imageLen entryPc entries ix
                  prog)
              ++ traceFuel (progOfSlice basePc slots
                  syscalls fp.textOffset fp.imageLen
                  fp.textLen) k (absState send)
          ∧ (traceFuel (progOfSlice basePc slots
              syscalls fp.textOffset fp.imageLen
              fp.textLen) (ms.sum + k)
              (serAbsEntry imageLen entryPc entries ix
                prog)).take ms.sum
            = traceFuel (progOfSlice basePc slots
                syscalls fp.textOffset fp.imageLen
                fp.textLen) ms.sum
                (serAbsEntry imageLen entryPc entries ix
                  prog)
          ∧ AbsOutcomeSim
              (runFastTraceFuel fp (ms.sum + k)
                (serFastEntry imageLen entryPc entries ix
                  prog)).1
              (runFuel (progOfSlice basePc slots syscalls
                  fp.textOffset fp.imageLen fp.textLen)
                  (ms.sum + k)
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
          ∧ (runFastTraceFuel fp (ms.sum + k)
              (serFastEntry imageLen entryPc entries ix
                prog)).2
            = traceFuel (progOfSlice basePc slots
                syscalls fp.textOffset fp.imageLen
                fp.textLen) (ms.sum + k)
                (serAbsEntry imageLen entryPc entries ix
                  prog) := by
  obtain ⟨hdeser, hsend, hrunEnd, hlen, hwhole⟩ :=
    serEntry_checkpoint_absSim hbound hWF hcount hix
      hprog hchain
  have hPsend : P (absState send) :=
    runFuel_running_preserves P hpres ms.sum _ _
      hentry hrunEnd
  have hcongr : ∀ (n : Nat) (s : State), P s →
      runFuel (absProg fp) n s
        = runFuel (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen) n s :=
    fun n s hs => runFuel_congr (p := absProg fp)
      (q := progOfSlice basePc slots syscalls
        fp.textOffset fp.imageLen fp.textLen) P rfl rfl
      rfl hagree hpres n s hs
  have hsliceEnd :
      runFuel (progOfSlice basePc slots syscalls
          fp.textOffset fp.imageLen fp.textLen) ms.sum
          (serAbsEntry imageLen entryPc entries ix prog)
        = .running (absState send) := by
    rw [← hcongr ms.sum _ hentry]; exact hrunEnd
  have hsliceLen :
      (traceFuel (progOfSlice basePc slots syscalls
          fp.textOffset fp.imageLen fp.textLen) ms.sum
          (serAbsEntry imageLen entryPc entries ix
            prog)).length = ms.sum := by
    have h := traceFuel_congr (p := absProg fp)
      (q := progOfSlice basePc slots syscalls
        fp.textOffset fp.imageLen fp.textLen) P rfl rfl
      rfl hagree hpres ms.sum _ hentry
    rw [← h]; exact hlen
  refine ⟨hdeser, hsend, hsliceEnd, hPsend, hsliceLen,
    fun k => ?_⟩
  obtain ⟨hout, hftrace, hdecomp⟩ := hwhole k
  have hcont :
      runFuel (progOfSlice basePc slots syscalls
          fp.textOffset fp.imageLen fp.textLen)
          (ms.sum + k)
          (serAbsEntry imageLen entryPc entries ix prog)
        = runFuel (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen) k
            (absState send) := by
    rw [← hcongr (ms.sum + k) _ hentry, hdecomp,
      hcongr k _ hPsend]
  have htraceSplit :
      traceFuel (progOfSlice basePc slots syscalls
          fp.textOffset fp.imageLen fp.textLen)
          (ms.sum + k)
          (serAbsEntry imageLen entryPc entries ix prog)
        = traceFuel (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen) ms.sum
            (serAbsEntry imageLen entryPc entries ix
              prog)
          ++ traceFuel (progOfSlice basePc slots
              syscalls fp.textOffset fp.imageLen
              fp.textLen) k (absState send) :=
    traceFuel_append_running _ ms.sum k _ _ hsliceEnd
  have htake :
      (traceFuel (progOfSlice basePc slots syscalls
          fp.textOffset fp.imageLen fp.textLen)
          (ms.sum + k)
          (serAbsEntry imageLen entryPc entries ix
            prog)).take ms.sum
        = traceFuel (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen) ms.sum
            (serAbsEntry imageLen entryPc entries ix
              prog) := by
    rw [htraceSplit, List.take_left' hsliceLen]
  have hwholeSlice := (serEntry_slice_execution P
    hbound hWF hcount hix hprog hentry hagree
    hpres).2 (ms.sum + k)
  exact ⟨hcont, htraceSplit, htake,
    hwholeSlice.2.2.1, hwholeSlice.2.2.2⟩

/-- Buffer form: a byte buffer that deserializes to a
    triple, executed from its re-serialized entry
    states, is the entrypoint-slice execution at every
    fuel under the same slice-agreement invariant, with
    the buffer length equal to the re-serialization
    length. Not byte identity on the buffer (pad and
    realloc bytes unchecked, flags nonzero-is-true),
    and the invariant is a hypothesis, not proved for
    a concrete slice. -/
theorem serEntry_of_deserialize_slice {fp : FProg}
    {imageLen entryPc basePc : Nat}
    {slots : List (List Nat)}
    {syscalls : List (Nat × Syscall)}
    {bs : List Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (P : State → Prop)
    (hbytes : ∀ b ∈ bs, b < 256)
    (h : deserializeInput bs = some (entries, ix, prog))
    (hbound : fDstBoundOk fp = true)
    (hentry : P (serAbsEntry imageLen entryPc entries
      ix prog))
    (hagree : ∀ s, P s →
      (absProg fp).insnAt s.pc
        = (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen).insnAt
            s.pc
        ∧ (absProg fp).syscallAt s.pc
          = (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen
              fp.textLen).syscallAt s.pc)
    (hpres : ∀ s, P s → ∀ s',
      step (absProg fp) s = .running s' → P s') :
    SerEntriesWF 0 entries
      ∧ bs.length
          = (serializeInput entries ix prog).length
      ∧ ∀ n : Nat,
          runFuel (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
            = runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries ix
                  prog)
          ∧ traceFuel (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
            = traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries ix
                  prog)
          ∧ AbsOutcomeSim
              (runFastTraceFuel fp n
                (serFastEntry imageLen entryPc entries ix
                  prog)).1
              (runFuel (progOfSlice basePc slots syscalls
                  fp.textOffset fp.imageLen fp.textLen) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
          ∧ (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).2
            = traceFuel (progOfSlice basePc slots
                syscalls fp.textOffset fp.imageLen
                fp.textLen) n
                (serAbsEntry imageLen entryPc entries ix
                  prog) := by
  obtain ⟨hWF, hprog, hcount, hix, hlen, -, -⟩ :=
    serEntry_of_deserialize hbytes h
  exact ⟨hWF, hlen,
    (serEntry_slice_execution P hbound hWF hcount hix
      hprog hentry hagree hpres).2⟩

/- Outcome classification: every execution outcome, in
   both layers, is exactly one of running at the fuel
   boundary (fuel exhausted before halt or fault, not
   success), halted, or fault -- exhaustive and
   pairwise exclusive. The class is preserved where
   the earlier legs compose executions: across a
   fuel split (a terminal first segment decides the
   whole run, a running first segment hands the
   class to its continuation), across an arbitrary
   fast checkpoint chain (the chain boundary is
   running and every continuation's class is the
   whole run's class), across the abstract/fast
   simulation, and across the serialized-entry /
   entrypoint-slice correspondence under its
   slice-agreement invariant. Classification is a
   statement about this model: it does not show any
   concrete input halts, faults or runs, unvisited
   does not mean unreachable, and whole-program
   equivalence is not proved.
   proof/sbpf_outcome_class.py kernel-decides the
   census over eighty-three executions. -/

/-- The three outcome classes of a fuel-bounded
    execution. `running` at a fuel boundary means
    the fuel ran out before halt or fault, not
    success; `halted` and `fault` are terminal. -/
inductive OutcomeClass where
  | running
  | halted
  | fault
deriving DecidableEq

/-- Class of a semantics outcome. -/
def outcomeClass : Outcome → OutcomeClass
  | .running _ => .running
  | .halted _ _ => .halted
  | .fault _ _ => .fault

/-- Class of a fast outcome, same three classes. -/
def fOutcomeClass : FOutcome → OutcomeClass
  | .running _ => .running
  | .halted _ _ => .halted
  | .fault _ _ => .fault

/-- Trichotomy for semantics outcomes: the class is
    `running` iff the outcome is a running state,
    `halted` iff it is a halt with some value, and
    `fault` iff it is a fault -- so every outcome
    has exactly one of the three forms, the class
    being a single value. -/
theorem outcome_classification (o : Outcome) :
    (outcomeClass o = .running
        ↔ ∃ s, o = .running s)
      ∧ (outcomeClass o = .halted
          ↔ ∃ r s, o = .halted r s)
      ∧ (outcomeClass o = .fault
          ↔ ∃ f s, o = .fault f s) := by
  cases o <;> simp [outcomeClass]

/-- Trichotomy for fast outcomes, same three forms. -/
theorem fOutcome_classification (o : FOutcome) :
    (fOutcomeClass o = .running
        ↔ ∃ s, o = .running s)
      ∧ (fOutcomeClass o = .halted
          ↔ ∃ r s, o = .halted r s)
      ∧ (fOutcomeClass o = .fault
          ↔ ∃ f s, o = .fault f s) := by
  cases o <;> simp [fOutcomeClass]

/-- Exclusivity, stated directly: no semantics
    outcome is both running and halted, both running
    and fault, or both halted and fault. With
    `outcome_classification` this is exactly one of
    the three, not at most one. -/
theorem outcomeClass_exclusive (o : Outcome) :
    ¬ ((∃ s, o = .running s)
        ∧ (∃ r s, o = .halted r s))
      ∧ ¬ ((∃ s, o = .running s)
        ∧ (∃ f s, o = .fault f s))
      ∧ ¬ ((∃ r s, o = .halted r s)
        ∧ (∃ f s, o = .fault f s)) := by
  cases o <;> simp

/-- Classification across a fuel split, composing
    `runFuel_append`: if the first `m` fuel ends
    running in `s'`, the class of the whole `m + n`
    run is the class of the `n`-fuel continuation
    from `s'`; if the first segment is already
    terminal (class not `running`), the whole run
    is that same outcome, so its class -- halted or
    fault, with the same value, fault and state --
    is final no matter how much fuel follows. -/
theorem runFuel_append_classification (prog : Prog)
    (m n : Nat) (s : State) :
    (∀ s', runFuel prog m s = .running s' →
        outcomeClass (runFuel prog (m + n) s)
          = outcomeClass (runFuel prog n s'))
      ∧ (outcomeClass (runFuel prog m s) ≠ .running →
          runFuel prog (m + n) s
            = runFuel prog m s) := by
  constructor
  · intro s' hrun
    rw [runFuel_append prog m n s, hrun]
  · intro hterm
    rw [runFuel_append prog m n s]
    cases hfirst : runFuel prog m s with
    | running s' =>
        exact absurd (by rw [hfirst]; rfl) hterm
    | halted r s' => rfl
    | fault f s' => rfl

/-- Classification across a fast fuel split,
    composing `runFastTraceFuel_append_cases`:
    either the first `m` fuel ends running and the
    class of the whole `m + n` run is the class of
    the `n`-fuel continuation from the boundary
    state, or the whole run is the first segment
    itself, outcome and trace, so a terminal class
    reached inside the first segment is final. -/
theorem runFastTraceFuel_append_classification
    (fp : FProg) (m n : Nat) (s : FState) :
    (∃ s', (runFastTraceFuel fp m s).1 = .running s'
        ∧ fOutcomeClass
            (runFastTraceFuel fp (m + n) s).1
          = fOutcomeClass
              (runFastTraceFuel fp n s').1)
      ∨ runFastTraceFuel fp (m + n) s
          = runFastTraceFuel fp m s := by
  cases runFastTraceFuel_append_cases fp m n s with
  | inl h =>
      obtain ⟨s', hrun, hwhole⟩ := h
      exact Or.inl ⟨s', hrun, by rw [hwhole]⟩
  | inr h => exact Or.inr h

/-- Classification across an arbitrary fast
    checkpoint chain, composing
    `runFastTraceFuel_runningCheckpoints_outcome`:
    the run over the chain's total fuel ends in the
    running class (the chain boundary `send`), and
    for every continuation fuel `k` the class of
    the whole `ms.sum + k` run is exactly the class
    of the `k`-fuel continuation from `send` -- the
    running segments decide nothing about the final
    class beyond reaching the boundary. -/
theorem runningCheckpoints_classification
    {fp : FProg} {s send : FState} {ms : List Nat}
    (hchain : RunningCheckpoints fp s ms send) :
    fOutcomeClass (runFastTraceFuel fp ms.sum s).1
        = .running
      ∧ ∀ k : Nat,
          fOutcomeClass
              (runFastTraceFuel fp (ms.sum + k) s).1
            = fOutcomeClass
                (runFastTraceFuel fp k send).1 := by
  constructor
  · have h := runFastTraceFuel_runningCheckpoints_outcome
      hchain 0
    rw [Nat.add_zero] at h
    rw [h]
    rfl
  · intro k
    rw [runFastTraceFuel_runningCheckpoints_outcome
      hchain k]

/-- Abstraction preserves the class: a fast outcome
    and its abstracted semantics outcome are running,
    halted or fault together. -/
theorem absOutcome_class (o : FOutcome) :
    outcomeClass (absOutcome o) = fOutcomeClass o := by
  cases o <;> rfl

/-- Related outcomes have the same class: the
    simulation relation never relates a running
    outcome to a halted or fault one. Composes
    `absOutcomeSim_iff` with `absOutcome_class`. -/
theorem absOutcomeSim_class {o : FOutcome}
    {a : Outcome} (h : AbsOutcomeSim o a) :
    fOutcomeClass o = outcomeClass a := by
  obtain ⟨rfl, -⟩ := absOutcomeSim_iff.mp h
  exact (absOutcome_class o).symm

/-- Classification is preserved by the abstract/fast
    simulation at every fuel: under the destination
    bound, related entry states give fast and
    semantics executions of the same class --
    running at the fuel boundary together, halted
    together, fault together. Composes
    `runFastTraceFuel_absSim_of_dstBoundOk` with
    `absOutcomeSim_class`. -/
theorem absSim_outcome_class {fp : FProg}
    (hbound : fDstBoundOk fp = true)
    (n : Nat) (s : FState) (a : State)
    (hsim : AbsSim s a) :
    fOutcomeClass (runFastTraceFuel fp n s).1
      = outcomeClass (runFuel (absProg fp) n a) :=
  absOutcomeSim_class
    (runFastTraceFuel_absSim_of_dstBoundOk hbound n s a
      hsim).1

/-- Classification across the serialized-entry /
    entrypoint-slice correspondence: under the same
    slice-agreement invariant `P` as
    `serEntry_slice_execution` (a hypothesis, not
    proved for a concrete slice), at every fuel the
    fast execution from the fast serialized entry
    state, the slice execution from the serialized
    entry state, and the whole-program semantics
    execution all have the same outcome class. A
    halt or fault seen in any one of the three is
    a halt or fault in the other two, and running
    at the fuel boundary is running in all three;
    the invariant itself is not discharged here. -/
theorem serEntry_slice_outcome_class {fp : FProg}
    {imageLen entryPc basePc : Nat}
    {slots : List (List Nat)}
    {syscalls : List (Nat × Syscall)}
    {entries : List SerEntry} {ix prog : List Nat}
    (P : State → Prop)
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hentry : P (serAbsEntry imageLen entryPc entries
      ix prog))
    (hagree : ∀ s, P s →
      (absProg fp).insnAt s.pc
        = (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen).insnAt
            s.pc
        ∧ (absProg fp).syscallAt s.pc
          = (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen
              fp.textLen).syscallAt s.pc)
    (hpres : ∀ s, P s → ∀ s',
      step (absProg fp) s = .running s' → P s') :
    ∀ n : Nat,
      fOutcomeClass
          (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).1
        = outcomeClass
            (runFuel (progOfSlice basePc slots syscalls
                fp.textOffset fp.imageLen fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
        ∧ outcomeClass
            (runFuel (progOfSlice basePc slots syscalls
                fp.textOffset fp.imageLen fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
          = outcomeClass
              (runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)) := by
  intro n
  obtain ⟨hslice, -, hsim, -⟩ :=
    (serEntry_slice_execution P hbound hWF hcount hix
      hprog hentry hagree hpres).2 n
  exact ⟨absOutcomeSim_class hsim, by rw [hslice]⟩

/- Trace/log correspondence under serialized entry: the
   pc trace (traceFuel / the fast trace) and the sol_log_
   sequence (the outcome state's logs, in order) of an
   execution from a well-formed serialized entry are the
   same object in every layer the earlier legs relate --
   fast, whole-program semantics, entrypoint slice under
   its slice-agreement invariant, and the direct entry
   state built over the serialized buffer -- and a
   sol_log_ call site inside such an execution appends
   exactly its r1/r2 snapshot (readable) or faults
   unmappedRead in place appending nothing (unreadable),
   with the trace continuing past the log pc exactly in
   the readable case. This composes
   serEntry_execution_absSim / serEntry_slice_execution
   with the sol_log_ characterization
   (step_log_call_ok / step_log_call_unmapped /
   runFuel_log_ok_succ / runFuel_log_unmapped_terminal).
   The buffer form needs the stronger hypothesis stated
   there exactly: the buffer IS the serialization, not
   merely a buffer that deserializes to the same triple
   (pad / realloc bytes are unchecked by the parser, so
   a merely-deserializing buffer can differ in bytes an
   execution reads). Correspondence of traces and log
   sequences between Lean layers is not model-to-ELF
   equivalence, unvisited does not mean unreachable, and
   no theorem here states which pcs or log lines any
   concrete input produces.
   proof/sbpf_trace_log.py kernel-decides the census
   over eighty-six executions. -/

/-- The sol_log_ sequence of a semantics outcome: the
    final state's logs, in append order, whatever the
    outcome class. -/
def outcomeLogs : Outcome → List (List Nat)
  | .running s => s.logs
  | .halted _ s => s.logs
  | .fault _ s => s.logs

/-- The sol_log_ sequence of a fast outcome, same
    reading. -/
def fOutcomeLogs : FOutcome → List (List Nat)
  | .running s => s.logs
  | .halted _ s => s.logs
  | .fault _ s => s.logs

/-- Abstraction preserves the log sequence exactly. -/
theorem outcomeLogs_absOutcome (o : FOutcome) :
    outcomeLogs (absOutcome o) = fOutcomeLogs o := by
  cases o <;> rfl

/-- Related outcomes have identical log sequences: the
    simulation never relates executions that logged
    different lines, in any outcome class. Composes
    `absOutcomeSim_iff` with `outcomeLogs_absOutcome`,
    as `absOutcomeSim_class` does for the class. -/
theorem absOutcomeSim_logs {o : FOutcome} {a : Outcome}
    (h : AbsOutcomeSim o a) :
    fOutcomeLogs o = outcomeLogs a := by
  obtain ⟨rfl, -⟩ := absOutcomeSim_iff.mp h
  exact (outcomeLogs_absOutcome o).symm

/-- Trace/log dichotomy at a sol_log_ call site, any
    continuation fuel: either the r1/r2 range is
    readable and the step appends exactly the snapshot
    `readList s.mem (s.regs 1) (s.regs 2)` (length r2)
    after the existing logs, continues at pc + 1, and
    every `n + 1`-fuel run / trace from `s` is the
    `n`-fuel run from the post-log state with the log
    pc prepended to its trace; or the range is
    unreadable and every positive-fuel run faults
    `unmappedRead` in exactly `s` -- log sequence
    unchanged, nothing appended -- with trace exactly
    the log pc. No third shape: a log line in the
    sequence is always a readable snapshot appended at
    a pc the trace visited, and an unreadable log call
    ends both trace and sequence there. -/
theorem traceFuel_log_call_cases {prog : Prog}
    {s : State} {imm : Int}
    (hinsn : prog.insnAt s.pc = some (.callImm imm))
    (hsys : prog.syscallAt s.pc = some .log) :
    (∃ s', step prog s = .running s'
        ∧ s'.logs = s.logs
            ++ [readList s.mem (s.regs 1) (s.regs 2)]
        ∧ (readList s.mem (s.regs 1) (s.regs 2)).length
            = s.regs 2
        ∧ s'.pc = s.pc + 1
        ∧ ∀ n : Nat,
            runFuel prog (n + 1) s = runFuel prog n s'
            ∧ traceFuel prog (n + 1) s
                = s.pc :: traceFuel prog n s')
      ∨ (∀ n : Nat,
          runFuel prog (n + 1) s
            = .fault (.unmappedRead (s.regs 1)
                (s.regs 2)) s
          ∧ traceFuel prog (n + 1) s = [s.pc]
          ∧ outcomeLogs (runFuel prog (n + 1) s)
              = s.logs) := by
  cases h : accessOk s.regions (s.regs 1) (s.regs 2)
      false with
  | true =>
      obtain ⟨s', hstep, hlogs, hpc, -, -⟩ :=
        runFuel_log_ok_succ hinsn hsys h 0
      refine Or.inl ⟨s', hstep, hlogs,
        readList_length _ _ _, hpc, fun n => ?_⟩
      obtain ⟨s'', hstep'', -, -, hrun, htrace⟩ :=
        runFuel_log_ok_succ hinsn hsys h n
      have hss : s'' = s' := by
        rw [hstep] at hstep''
        injection hstep'' with ht'
        exact ht'.symm
      rw [hss] at hrun htrace
      exact ⟨hrun, htrace⟩
  | false =>
      refine Or.inr fun n => ?_
      obtain ⟨hrun, htrace⟩ :=
        runFuel_log_unmapped_terminal hinsn hsys h n
      exact ⟨hrun, htrace, by rw [hrun]; rfl⟩

/-- Trace/log correspondence for a well-formed
    serialized entry, fast against whole-program
    semantics against the direct entry state: under the
    destination bound, with `SerEntriesWF 0 entries`,
    the count / instruction lengths below 2^64 and a
    32-byte program id, the serialized buffer
    deserializes to exactly the serialized triple and
    at every fuel the fast execution from the fast
    serialized entry state, the semantics execution
    from the semantics serialized entry state, and the
    semantics execution from the direct entry state
    (`initState` over the serialized buffer in input
    memory, at the entry pc) have identical pc traces
    and identical sol_log_ sequences. A kernel decide
    pinning the fast trace and logs therefore pins the
    trace and log sequence of the execution over the
    serialized buffer itself, at the fuel decided.
    Composes `serEntry_execution_absSim` with
    `absOutcomeSim_logs`; the direct-entry equality is
    the definition of `serAbsEntry`, stated so the
    buffer form below has its exact target. -/
theorem serEntry_trace_log_correspondence {fp : FProg}
    {imageLen entryPc : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ ∀ n : Nat,
          (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).2
            = traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
          ∧ fOutcomeLogs
              (runFastTraceFuel fp n
                (serFastEntry imageLen entryPc entries
                  ix prog)).1
            = outcomeLogs
                (runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
          ∧ traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
            = traceFuel (absProg fp) n
                { initState imageLen
                    (serializeInput entries ix
                      prog).length
                    (listMem inputBase
                      (serializeInput entries ix prog))
                  with pc := entryPc }
          ∧ outcomeLogs
                (runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
            = outcomeLogs
                (runFuel (absProg fp) n
                  { initState imageLen
                      (serializeInput entries ix
                        prog).length
                      (listMem inputBase
                        (serializeInput entries ix
                          prog))
                    with pc := entryPc }) := by
  obtain ⟨hdeser, hwhole⟩ :=
    serEntry_execution_absSim hbound hWF hcount hix hprog
  refine ⟨hdeser, fun n => ?_⟩
  obtain ⟨hout, htrace⟩ := hwhole n
  exact ⟨htrace, absOutcomeSim_logs hout, rfl, rfl⟩

/-- Trace/log correspondence across the entrypoint
    slice: under the same slice-agreement invariant `P`
    as `serEntry_slice_execution` (a hypothesis, not
    proved for a concrete slice), at every fuel the
    fast execution from the fast serialized entry
    state, the slice execution and the whole-program
    semantics execution from the serialized entry state
    have identical pc traces and identical sol_log_
    sequences, and the buffer deserializes to exactly
    the serialized triple. The log sequence a chunked
    kernel decide pins on the fast layer is therefore
    the slice's and the whole program's log sequence
    over the serialized buffer, under `P`; `P` itself
    is not discharged here. -/
theorem serEntry_slice_trace_log_correspondence
    {fp : FProg}
    {imageLen entryPc basePc : Nat}
    {slots : List (List Nat)}
    {syscalls : List (Nat × Syscall)}
    {entries : List SerEntry} {ix prog : List Nat}
    (P : State → Prop)
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hentry : P (serAbsEntry imageLen entryPc entries
      ix prog))
    (hagree : ∀ s, P s →
      (absProg fp).insnAt s.pc
        = (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen).insnAt
            s.pc
        ∧ (absProg fp).syscallAt s.pc
          = (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen
              fp.textLen).syscallAt s.pc)
    (hpres : ∀ s, P s → ∀ s',
      step (absProg fp) s = .running s' → P s') :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ ∀ n : Nat,
          (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).2
            = traceFuel
                (progOfSlice basePc slots syscalls
                  fp.textOffset fp.imageLen fp.textLen)
                n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
          ∧ traceFuel
                (progOfSlice basePc slots syscalls
                  fp.textOffset fp.imageLen fp.textLen)
                n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
            = traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
          ∧ fOutcomeLogs
              (runFastTraceFuel fp n
                (serFastEntry imageLen entryPc entries
                  ix prog)).1
            = outcomeLogs
                (runFuel
                  (progOfSlice basePc slots syscalls
                    fp.textOffset fp.imageLen
                    fp.textLen) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
          ∧ outcomeLogs
                (runFuel
                  (progOfSlice basePc slots syscalls
                    fp.textOffset fp.imageLen
                    fp.textLen) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
            = outcomeLogs
                (runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)) := by
  obtain ⟨hdeser, hwhole⟩ :=
    serEntry_slice_execution P hbound hWF hcount hix
      hprog hentry hagree hpres
  refine ⟨hdeser, fun n => ?_⟩
  obtain ⟨hrun, htrace, hsim, hftrace⟩ := hwhole n
  exact ⟨hftrace, htrace, absOutcomeSim_logs hsim,
    by rw [hrun]⟩

/-- Buffer form, with the stronger hypothesis stated
    exactly: if a byte buffer `bs` deserializes to
    `(entries, ix, prog)` AND `bs` is byte-for-byte the
    serialization `serializeInput entries ix prog`,
    then at every fuel the execution from the direct
    entry state over `bs` in input memory has the same
    pc trace and the same sol_log_ sequence as the
    fast execution from the fast serialized entry
    state (under the destination bound), and the
    entries are well-formed with a 32-byte program id.
    The byte-identity hypothesis cannot be weakened to
    deserialization alone: the parser does not check
    pad / realloc bytes and reads flag bytes as
    nonzero-is-true (`serEntry_of_deserialize`), so a
    buffer that merely deserializes to the same triple
    may carry different bytes at offsets an execution
    reads, and its trace / log sequence is not claimed
    here. -/
theorem serEntry_of_buffer_trace_log {fp : FProg}
    {imageLen entryPc : Nat}
    {bs : List Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbytes : ∀ b ∈ bs, b < 256)
    (h : deserializeInput bs = some (entries, ix, prog))
    (hbs : bs = serializeInput entries ix prog)
    (hbound : fDstBoundOk fp = true) :
    SerEntriesWF 0 entries
      ∧ prog.length = 32
      ∧ ∀ n : Nat,
          traceFuel (absProg fp) n
              { initState imageLen bs.length
                  (listMem inputBase bs)
                with pc := entryPc }
            = (runFastTraceFuel fp n
                (serFastEntry imageLen entryPc entries
                  ix prog)).2
          ∧ outcomeLogs
                (runFuel (absProg fp) n
                  { initState imageLen bs.length
                      (listMem inputBase bs)
                    with pc := entryPc })
            = fOutcomeLogs
                (runFastTraceFuel fp n
                  (serFastEntry imageLen entryPc entries
                    ix prog)).1 := by
  obtain ⟨hWF, hprog, hcount, hix, -, -, -⟩ :=
    serEntry_of_deserialize hbytes h
  obtain ⟨-, hcorr⟩ :=
    serEntry_trace_log_correspondence hbound hWF
      hcount hix hprog
  refine ⟨hWF, hprog, fun n => ?_⟩
  obtain ⟨htrace, hlogs, hdirect, hdirectLogs⟩ :=
    hcorr n
  subst hbs
  exact ⟨by rw [← hdirect, ← htrace],
    by rw [← hdirectLogs, ← hlogs]⟩

/-- Checkpoint form of the trace/log correspondence:
    an arbitrary fast checkpoint chain from the fast
    serialized entry state (the chunked kernel decide
    shape) ends at a boundary whose log sequence is
    exactly the slice execution's log sequence over the
    chain fuel, the first `ms.sum` pcs of any longer
    slice trace are the chain-fuel slice trace, and
    every continuation's slice log sequence is the fast
    whole execution's log sequence -- so the logs a
    chunked decide pins chunk by chunk are the logs of
    the unsegmented slice / whole execution over the
    serialized buffer, under the slice-agreement
    invariant `P` of `serEntry_slice_checkpoint`, which
    stays a hypothesis. -/
theorem serEntry_slice_checkpoint_trace_log
    {fp : FProg}
    {imageLen entryPc basePc : Nat}
    {slots : List (List Nat)}
    {syscalls : List (Nat × Syscall)}
    {entries : List SerEntry} {ix prog : List Nat}
    {send : FState} {ms : List Nat}
    (P : State → Prop)
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hentry : P (serAbsEntry imageLen entryPc entries
      ix prog))
    (hagree : ∀ s, P s →
      (absProg fp).insnAt s.pc
        = (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen).insnAt
            s.pc
        ∧ (absProg fp).syscallAt s.pc
          = (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen
              fp.textLen).syscallAt s.pc)
    (hpres : ∀ s, P s → ∀ s',
      step (absProg fp) s = .running s' → P s')
    (hchain : RunningCheckpoints fp
      (serFastEntry imageLen entryPc entries ix prog)
      ms send) :
    outcomeLogs
        (runFuel
          (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen) ms.sum
          (serAbsEntry imageLen entryPc entries ix
            prog))
      = send.logs
      ∧ ∀ k : Nat,
          (traceFuel
              (progOfSlice basePc slots syscalls
                fp.textOffset fp.imageLen fp.textLen)
              (ms.sum + k)
              (serAbsEntry imageLen entryPc entries
                ix prog)).take ms.sum
            = traceFuel
                (progOfSlice basePc slots syscalls
                  fp.textOffset fp.imageLen
                  fp.textLen) ms.sum
                (serAbsEntry imageLen entryPc entries
                  ix prog)
          ∧ outcomeLogs
                (runFuel
                  (progOfSlice basePc slots syscalls
                    fp.textOffset fp.imageLen
                    fp.textLen) (ms.sum + k)
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
            = fOutcomeLogs
                (runFastTraceFuel fp (ms.sum + k)
                  (serFastEntry imageLen entryPc entries
                    ix prog)).1 := by
  obtain ⟨-, -, hsliceEnd, -, -, hcont⟩ :=
    serEntry_slice_checkpoint P hbound hWF hcount hix
      hprog hentry hagree hpres hchain
  obtain ⟨-, hcorr⟩ :=
    serEntry_slice_trace_log_correspondence P hbound
      hWF hcount hix hprog hentry hagree hpres
  refine ⟨by rw [hsliceEnd]; rfl, fun k => ?_⟩
  obtain ⟨-, -, htake, -, -⟩ := hcont k
  obtain ⟨-, -, hlogs, -⟩ := hcorr (ms.sum + k)
  exact ⟨htake, hlogs.symm⟩

/- Outcome classification composed with trace/log
   correspondence under serialized entry: the two
   previous legs stated separately that executions
   from a well-formed serialized entry share an
   outcome class (running at the fuel boundary,
   halted, or fault -- exactly one, by
   outcome_classification / fOutcome_classification
   and outcomeClass_exclusive) and that they share
   the pc trace and the sol_log_ sequence. This leg
   composes them into single serialized-entry
   statements, so one kernel decide pinning the fast
   execution's outcome, trace and logs at a fuel
   pins the class, trace and log sequence of the
   whole-program, direct-entry and (under its
   slice-agreement invariant P) slice executions at
   that fuel, and a checkpoint chain's boundary is
   running with the slice's logs. The composition
   adds no new hypothesis: P stays a hypothesis not
   proved for a concrete slice, the buffer form
   still needs byte identity with serializeInput
   rather than mere deserialization, classification
   says nothing about which class any concrete
   input reaches or at what fuel, unvisited does
   not mean unreachable, and whole-program
   model-to-ELF equivalence is not proved.
   proof/sbpf_outcome_trace.py kernel-decides the
   census over eighty-nine executions. -/

/-- Related outcomes agree in class and in log
    sequence together: the simulation relation
    never relates outcomes of different classes or
    with different sol_log_ sequences. Composes
    `absOutcomeSim_class` with
    `absOutcomeSim_logs`. -/
theorem absOutcomeSim_class_logs {o : FOutcome}
    {a : Outcome} (h : AbsOutcomeSim o a) :
    fOutcomeClass o = outcomeClass a
      ∧ fOutcomeLogs o = outcomeLogs a :=
  ⟨absOutcomeSim_class h, absOutcomeSim_logs h⟩

/-- Outcome classification and trace/log
    correspondence for a well-formed serialized
    entry, composed: under the destination bound,
    with `SerEntriesWF 0 entries`, the count /
    instruction lengths below 2^64 and a 32-byte
    program id, the serialized buffer deserializes
    to exactly the serialized triple and at every
    fuel the fast execution from the fast
    serialized entry state, the whole-program
    semantics execution from the semantics
    serialized entry state, and the semantics
    execution from the direct entry state
    (`initState` over the serialized buffer in
    input memory, at the entry pc) have the same
    outcome class, identical pc traces and
    identical sol_log_ sequences. Running at the
    fuel boundary in any one layer is running in
    all three, and a halt or fault in any one is
    the same class in the other two, with the
    trace and logs that led there identical.
    Composes `serEntry_trace_log_correspondence`
    with `absOutcomeSim_class` over
    `serEntry_execution_absSim`; the direct-entry
    class equality is the definition of
    `serAbsEntry`. -/
theorem serEntry_outcome_trace_correspondence
    {fp : FProg}
    {imageLen entryPc : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ ∀ n : Nat,
          fOutcomeClass
              (runFastTraceFuel fp n
                (serFastEntry imageLen entryPc entries ix
                  prog)).1
            = outcomeClass
                (runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
          ∧ outcomeClass
              (runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
            = outcomeClass
                (runFuel (absProg fp) n
                  { initState imageLen
                      (serializeInput entries ix
                        prog).length
                      (listMem inputBase
                        (serializeInput entries ix prog))
                    with pc := entryPc })
          ∧ (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).2
            = traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
          ∧ traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries
                ix prog)
            = traceFuel (absProg fp) n
                { initState imageLen
                    (serializeInput entries ix
                      prog).length
                    (listMem inputBase
                      (serializeInput entries ix prog))
                  with pc := entryPc }
          ∧ fOutcomeLogs
              (runFastTraceFuel fp n
                (serFastEntry imageLen entryPc entries ix
                  prog)).1
            = outcomeLogs
                (runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
          ∧ outcomeLogs
              (runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
            = outcomeLogs
                (runFuel (absProg fp) n
                  { initState imageLen
                      (serializeInput entries ix
                        prog).length
                      (listMem inputBase
                        (serializeInput entries ix prog))
                    with pc := entryPc }) := by
  obtain ⟨hdeser, htraceLog⟩ :=
    serEntry_trace_log_correspondence hbound hWF
      hcount hix hprog
  obtain ⟨-, hwhole⟩ :=
    serEntry_execution_absSim hbound hWF hcount hix
      hprog
  refine ⟨hdeser, fun n => ?_⟩
  obtain ⟨htrace, hlogs, hdirect, hdirectLogs⟩ :=
    htraceLog n
  exact ⟨absOutcomeSim_class (hwhole n).1, rfl,
    htrace, hdirect, hlogs, hdirectLogs⟩

/-- Classification transfer, stated as an iff: for
    a well-formed serialized entry under the
    destination bound, at every fuel and for every
    class `c`, the fast execution is in class `c`
    iff the whole-program and direct-entry
    executions are both in class `c`. With the
    trichotomy theorems this is exactly one of
    running / halted / fault, the same one in
    every layer; no layer can be halted while
    another is still running at the same fuel.
    Composes
    `serEntry_outcome_trace_correspondence`. -/
theorem serEntry_outcome_class_eq_iff {fp : FProg}
    {imageLen entryPc : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    ∀ (n : Nat) (c : OutcomeClass),
      fOutcomeClass
          (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).1 = c
        ↔ outcomeClass
            (runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries
                ix prog)) = c
          ∧ outcomeClass
              (runFuel (absProg fp) n
                { initState imageLen
                    (serializeInput entries ix
                      prog).length
                    (listMem inputBase
                      (serializeInput entries ix prog))
                  with pc := entryPc }) = c := by
  obtain ⟨-, hcorr⟩ :=
    serEntry_outcome_trace_correspondence hbound hWF
      hcount hix hprog
  intro n c
  obtain ⟨hfast, hwhole, -, -, -, -⟩ := hcorr n
  constructor
  · intro h
    exact ⟨by rw [← hfast]; exact h,
      by rw [← hwhole, ← hfast]; exact h⟩
  · intro h
    rw [hfast]
    exact h.1

/-- Outcome classification and trace/log
    correspondence across the entrypoint slice,
    composed: under the same slice-agreement
    invariant `P` as `serEntry_slice_execution`
    (a hypothesis, not proved for a concrete
    slice), at every fuel the fast execution from
    the fast serialized entry state, the slice
    execution and the whole-program semantics
    execution from the serialized entry state have
    the same outcome class, identical pc traces
    and identical sol_log_ sequences, and the
    buffer deserializes to exactly the serialized
    triple. Composes
    `serEntry_slice_outcome_class` with
    `serEntry_slice_trace_log_correspondence`;
    `P` itself is not discharged here. -/
theorem serEntry_slice_outcome_trace_correspondence
    {fp : FProg}
    {imageLen entryPc basePc : Nat}
    {slots : List (List Nat)}
    {syscalls : List (Nat × Syscall)}
    {entries : List SerEntry} {ix prog : List Nat}
    (P : State → Prop)
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hentry : P (serAbsEntry imageLen entryPc entries
      ix prog))
    (hagree : ∀ s, P s →
      (absProg fp).insnAt s.pc
        = (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen).insnAt
            s.pc
        ∧ (absProg fp).syscallAt s.pc
          = (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen
              fp.textLen).syscallAt s.pc)
    (hpres : ∀ s, P s → ∀ s',
      step (absProg fp) s = .running s' → P s') :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ ∀ n : Nat,
          fOutcomeClass
              (runFastTraceFuel fp n
                (serFastEntry imageLen entryPc entries ix
                  prog)).1
            = outcomeClass
                (runFuel
                  (progOfSlice basePc slots syscalls
                    fp.textOffset fp.imageLen fp.textLen)
                  n
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
          ∧ outcomeClass
              (runFuel
                (progOfSlice basePc slots syscalls
                  fp.textOffset fp.imageLen fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
            = outcomeClass
                (runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
          ∧ (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).2
            = traceFuel
                (progOfSlice basePc slots syscalls
                  fp.textOffset fp.imageLen fp.textLen)
                n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
          ∧ traceFuel
              (progOfSlice basePc slots syscalls
                fp.textOffset fp.imageLen fp.textLen) n
              (serAbsEntry imageLen entryPc entries
                ix prog)
            = traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
          ∧ fOutcomeLogs
              (runFastTraceFuel fp n
                (serFastEntry imageLen entryPc entries ix
                  prog)).1
            = outcomeLogs
                (runFuel
                  (progOfSlice basePc slots syscalls
                    fp.textOffset fp.imageLen
                    fp.textLen) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
          ∧ outcomeLogs
              (runFuel
                (progOfSlice basePc slots syscalls
                  fp.textOffset fp.imageLen fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
            = outcomeLogs
                (runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)) := by
  obtain ⟨hdeser, htraceLog⟩ :=
    serEntry_slice_trace_log_correspondence P hbound
      hWF hcount hix hprog hentry hagree hpres
  have hclass := serEntry_slice_outcome_class P
    hbound hWF hcount hix hprog hentry hagree hpres
  refine ⟨hdeser, fun n => ?_⟩
  obtain ⟨htrace, hsliceTrace, hlogs, hsliceLogs⟩ :=
    htraceLog n
  obtain ⟨hfastClass, hsliceClass⟩ := hclass n
  exact ⟨hfastClass, hsliceClass, htrace,
    hsliceTrace, hlogs, hsliceLogs⟩

/-- Buffer form of the composed statement, with
    the stronger hypothesis stated exactly: if a
    byte buffer `bs` deserializes to
    `(entries, ix, prog)` AND `bs` is byte-for-byte
    the serialization
    `serializeInput entries ix prog`, then at
    every fuel the execution from the direct entry
    state over `bs` in input memory has the same
    outcome class, the same pc trace and the same
    sol_log_ sequence as the fast execution from
    the fast serialized entry state (under the
    destination bound), and the entries are
    well-formed with a 32-byte program id. As in
    `serEntry_of_buffer_trace_log`, the
    byte-identity hypothesis cannot be weakened to
    deserialization alone: pad / realloc bytes are
    unchecked and flag bytes read nonzero-is-true,
    so a merely-deserializing buffer's class,
    trace and log sequence are not claimed here.
    Composes `serEntry_of_buffer_trace_log` with
    `absOutcomeSim_class` over
    `serEntry_execution_absSim`. -/
theorem serEntry_of_buffer_outcome_trace {fp : FProg}
    {imageLen entryPc : Nat}
    {bs : List Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbytes : ∀ b ∈ bs, b < 256)
    (h : deserializeInput bs = some (entries, ix, prog))
    (hbs : bs = serializeInput entries ix prog)
    (hbound : fDstBoundOk fp = true) :
    SerEntriesWF 0 entries
      ∧ prog.length = 32
      ∧ ∀ n : Nat,
          outcomeClass
              (runFuel (absProg fp) n
                { initState imageLen bs.length
                    (listMem inputBase bs)
                  with pc := entryPc })
            = fOutcomeClass
                (runFastTraceFuel fp n
                  (serFastEntry imageLen entryPc entries
                    ix prog)).1
          ∧ traceFuel (absProg fp) n
              { initState imageLen bs.length
                  (listMem inputBase bs)
                with pc := entryPc }
            = (runFastTraceFuel fp n
                (serFastEntry imageLen entryPc entries
                  ix prog)).2
          ∧ outcomeLogs
              (runFuel (absProg fp) n
                { initState imageLen bs.length
                    (listMem inputBase bs)
                  with pc := entryPc })
            = fOutcomeLogs
                (runFastTraceFuel fp n
                  (serFastEntry imageLen entryPc entries
                    ix prog)).1 := by
  obtain ⟨hWF, hprog, hcount, hix, -, -, -⟩ :=
    serEntry_of_deserialize hbytes h
  obtain ⟨-, -, hbuffer⟩ :=
    serEntry_of_buffer_trace_log hbytes h hbs hbound
  obtain ⟨-, hwhole⟩ :=
    serEntry_execution_absSim hbound hWF hcount hix
      hprog
  refine ⟨hWF, hprog, fun n => ?_⟩
  obtain ⟨htrace, hlogs⟩ := hbuffer n
  subst hbs
  exact ⟨(absOutcomeSim_class (hwhole n).1).symm,
    htrace, hlogs⟩

/-- Checkpoint form of the composed statement: an
    arbitrary fast checkpoint chain from the fast
    serialized entry state (the chunked kernel
    decide shape) ends at a boundary that is in
    the running class in the slice execution over
    the chain fuel -- the chain segments decide
    nothing about the final class beyond reaching
    the boundary -- with log sequence exactly
    `send.logs`; the first `ms.sum` pcs of any
    longer slice trace are the chain-fuel slice
    trace; and every continuation's slice outcome
    class and log sequence are the fast whole
    execution's class and log sequence. So the
    class, trace prefix and logs a chunked decide
    pins chunk by chunk are the unsegmented slice
    / whole execution's over the serialized
    buffer, under the slice-agreement invariant
    `P`, which stays a hypothesis. Composes
    `serEntry_slice_checkpoint_trace_log`,
    `serEntry_slice_outcome_class` and
    `runningCheckpoints_classification`. -/
theorem serEntry_slice_checkpoint_outcome_trace
    {fp : FProg}
    {imageLen entryPc basePc : Nat}
    {slots : List (List Nat)}
    {syscalls : List (Nat × Syscall)}
    {entries : List SerEntry} {ix prog : List Nat}
    {send : FState} {ms : List Nat}
    (P : State → Prop)
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hentry : P (serAbsEntry imageLen entryPc entries
      ix prog))
    (hagree : ∀ s, P s →
      (absProg fp).insnAt s.pc
        = (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen).insnAt
            s.pc
        ∧ (absProg fp).syscallAt s.pc
          = (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen
              fp.textLen).syscallAt s.pc)
    (hpres : ∀ s, P s → ∀ s',
      step (absProg fp) s = .running s' → P s')
    (hchain : RunningCheckpoints fp
      (serFastEntry imageLen entryPc entries ix prog)
      ms send) :
    outcomeClass
        (runFuel
          (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen) ms.sum
          (serAbsEntry imageLen entryPc entries ix
            prog))
      = .running
      ∧ outcomeLogs
          (runFuel
            (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen fp.textLen)
            ms.sum
            (serAbsEntry imageLen entryPc entries ix
              prog))
        = send.logs
      ∧ ∀ k : Nat,
          (traceFuel
              (progOfSlice basePc slots syscalls
                fp.textOffset fp.imageLen fp.textLen)
              (ms.sum + k)
              (serAbsEntry imageLen entryPc entries
                ix prog)).take ms.sum
            = traceFuel
                (progOfSlice basePc slots syscalls
                  fp.textOffset fp.imageLen
                  fp.textLen) ms.sum
                (serAbsEntry imageLen entryPc entries
                  ix prog)
          ∧ outcomeClass
              (runFuel
                (progOfSlice basePc slots syscalls
                  fp.textOffset fp.imageLen fp.textLen)
                (ms.sum + k)
                (serAbsEntry imageLen entryPc entries
                  ix prog))
            = fOutcomeClass
                (runFastTraceFuel fp (ms.sum + k)
                  (serFastEntry imageLen entryPc entries
                    ix prog)).1
          ∧ outcomeLogs
              (runFuel
                (progOfSlice basePc slots syscalls
                  fp.textOffset fp.imageLen fp.textLen)
                (ms.sum + k)
                (serAbsEntry imageLen entryPc entries
                  ix prog))
            = fOutcomeLogs
                (runFastTraceFuel fp (ms.sum + k)
                  (serFastEntry imageLen entryPc entries
                    ix prog)).1 := by
  obtain ⟨hsliceLogs, hcont⟩ :=
    serEntry_slice_checkpoint_trace_log P hbound hWF
      hcount hix hprog hentry hagree hpres hchain
  have hclass := serEntry_slice_outcome_class P
    hbound hWF hcount hix hprog hentry hagree hpres
  obtain ⟨hboundary, -⟩ :=
    runningCheckpoints_classification hchain
  refine ⟨?_, hsliceLogs, fun k => ?_⟩
  · rw [← (hclass ms.sum).1]
    exact hboundary
  · obtain ⟨htake, hlogs⟩ := hcont k
    exact ⟨htake, ((hclass (ms.sum + k)).1).symm,
      hlogs⟩

/- Attacking the slice hypothesis P: every slice theorem
   above takes an abstract invariant `P` with agreement
   at every `P` pc and preservation under every running
   whole-program step from a `P` state. That package is
   stronger than any single execution needs, and it is
   not proved for a concrete slice. This leg shrinks it
   to exactly what the composed theorem uses and then
   discharges the agreement half for an exact slice.

   `AgreeUpTo p q n s` is agreement at the pcs the
   `p`-trajectory from `s` actually visits within fuel
   `n`: no condition on unvisited states, no
   preservation beyond the trajectory, nothing at fuel
   zero. `runFuel_congr_of_agreeUpTo` /
   `traceFuel_congr_of_agreeUpTo` are the restriction
   lemmas at that strength, and
   `slice_invariant_iff_agreeUpTo_all` shows the shrink
   loses nothing: an invariant package `P` for `s`
   exists iff trajectory agreement holds at every fuel,
   so what remains assumed after the shrink is exactly
   trajectory agreement, stated as such.

   The agreement half is then discharged, not assumed,
   for the exact slice cut from the fast program itself:
   `fpSliceSlots fp base len` is `len` consecutive paged
   slots of `fp` starting at `base`, and
   `fpSlice_agreeAt` proves the whole program and that
   slice (with `fp`'s own syscall table, whose
   `List.lookup` form is `fSyscallAt` by
   `lookup_eq_fSyscallAt`) present the identical
   instruction and syscall at every pc in the first
   `len - 1` slots of the slice -- the last slot is the
   guard completing an lddw in the slot before it, so a
   first-`N` slice is `fpSliceSlots fp base (N + 1)`.
   What is not discharged is that a given execution
   stays in the slice: `agreeUpTo_of_trace_mem` reduces
   that to the pcs of its trace, and
   `serEntry_fpSlice_outcome_trace_of_trace_bound`
   composes everything so the only remaining hypothesis
   for a serialized entry at fuel `n` is that every pc
   of the whole-program trace at that fuel lies in the
   slice range and in the text. For the whole-text
   slice (`base = 0`, `N = fp.slotCount`) that remaining
   hypothesis is just trace pcs below the slot count.
   A trace that steps outside the stated range is not
   covered, unvisited does not mean unreachable, and
   whole-program equivalence is not proved.
   proof/sbpf_slice_p.py kernel-decides the census over
   ninety-two executions and the agreement of the exact
   512-slot entrypoint slice bytes against the paged
   whole text. -/

/-- Two programs present the identical instruction and
    the identical syscall at one pc: the pointwise
    content of the slice-agreement invariant `P`. -/
def ProgAgreeAt (p q : Prog) (pc : Nat) : Prop :=
  p.insnAt pc = q.insnAt pc
    ∧ p.syscallAt pc = q.syscallAt pc

/-- Agreement at a pc is decidable, so a concrete slice
    can be kernel-decided pc by pc against the whole
    program. -/
instance (p q : Prog) (pc : Nat) :
    Decidable (ProgAgreeAt p q pc) :=
  inferInstanceAs
    (Decidable (p.insnAt pc = q.insnAt pc
      ∧ p.syscallAt pc = q.syscallAt pc))

/-- Trajectory agreement within a fuel bound: agreement
    at the current pc, and recursively at every state a
    running step of `p` reaches within the remaining
    fuel. Fuel zero needs nothing. This is the weakest
    form the restriction lemmas use: agreement only at
    visited pcs, preservation only along the trajectory
    actually taken. -/
def AgreeUpTo (p q : Prog) : Nat → State → Prop
  | 0, _ => True
  | n + 1, s =>
      ProgAgreeAt p q s.pc
        ∧ ∀ s', step p s = .running s' →
            AgreeUpTo p q n s'

/-- Restriction lemma at trajectory strength: agreement
    along the visited trajectory within fuel `n` (plus
    equal geometry) makes the fuel-`n` outcomes equal.
    No invariant over unvisited states is needed. -/
theorem runFuel_congr_of_agreeUpTo {p q : Prog}
    (htext : p.textOffset = q.textOffset)
    (himage : p.imageLen = q.imageLen)
    (hlen : p.textLen = q.textLen) :
    ∀ (n : Nat) (s : State), AgreeUpTo p q n s →
      runFuel p n s = runFuel q n s := by
  intro n
  induction n with
  | zero => intro s _; rfl
  | succ n ih =>
      intro s hs
      obtain ⟨hagree, hnext⟩ := hs
      have hstep : step p s = step q s :=
        step_congr hagree.1 hagree.2 htext himage hlen
      show (match step p s with
            | .running s' => runFuel p n s'
            | o => o)
          = (match step q s with
            | .running s' => runFuel q n s'
            | o => o)
      rw [hstep]
      cases hq : step q s with
      | running s' =>
          exact ih s' (hnext s'
            (by rw [hstep]; exact hq))
      | halted r0 s' => rfl
      | fault f s' => rfl

/-- Trace restriction at trajectory strength: the pc
    traces within fuel `n` are identical under agreement
    along the visited trajectory. -/
theorem traceFuel_congr_of_agreeUpTo {p q : Prog}
    (htext : p.textOffset = q.textOffset)
    (himage : p.imageLen = q.imageLen)
    (hlen : p.textLen = q.textLen) :
    ∀ (n : Nat) (s : State), AgreeUpTo p q n s →
      traceFuel p n s = traceFuel q n s := by
  intro n
  induction n with
  | zero => intro s _; rfl
  | succ n ih =>
      intro s hs
      obtain ⟨hagree, hnext⟩ := hs
      have hstep : step p s = step q s :=
        step_congr hagree.1 hagree.2 htext himage hlen
      rw [traceFuel_succ, traceFuel_succ, hstep]
      cases hq : step q s with
      | running s' =>
          simp [ih s' (hnext s'
            (by rw [hstep]; exact hq))]
      | halted r0 s' => rfl
      | fault f s' => rfl

/-- Trajectory agreement at a larger fuel bound implies
    it at every smaller bound: a bounded check at fuel
    `n` covers every prefix fuel. -/
theorem agreeUpTo_of_le {p q : Prog} :
    ∀ {m n : Nat} (s : State), m ≤ n →
      AgreeUpTo p q n s → AgreeUpTo p q m s := by
  intro m
  induction m with
  | zero => intro n s _ _; trivial
  | succ m ih =>
      intro n s hmn hs
      cases n with
      | zero => omega
      | succ n =>
          obtain ⟨hagree, hnext⟩ := hs
          exact ⟨hagree, fun s' hstep =>
            ih s' (by omega) (hnext s' hstep)⟩

/-- The shrink is exact: an abstract invariant package
    `P` (entry state in `P`, agreement at every `P` pc,
    preservation under running steps) exists for `s`
    iff trajectory agreement holds at every fuel. So
    replacing `P` by `AgreeUpTo` in the composed slice
    theorems assumes strictly less per fuel and nothing
    different in the all-fuel limit; the remaining
    assumption is trajectory agreement itself. -/
theorem slice_invariant_iff_agreeUpTo_all {p q : Prog}
    {s : State} :
    (∃ P : State → Prop, P s
      ∧ (∀ t, P t → ProgAgreeAt p q t.pc)
      ∧ (∀ t, P t → ∀ t',
          step p t = .running t' → P t'))
    ↔ ∀ n, AgreeUpTo p q n s := by
  constructor
  · rintro ⟨P, hs, hagree, hpres⟩
    have aux : ∀ (n : Nat) (t : State), P t →
        AgreeUpTo p q n t := by
      intro n
      induction n with
      | zero => intro t _; trivial
      | succ n ih =>
          intro t ht
          exact ⟨hagree t ht, fun t' hstep =>
            ih t' (hpres t ht t' hstep)⟩
    exact fun n => aux n s hs
  · intro h
    exact ⟨fun t => ∀ n, AgreeUpTo p q n t, h,
      fun t ht => (ht 1).1,
      fun t ht t' hstep n => (ht (n + 1)).2 t' hstep⟩

/-- The slice program's syscall lookup and the fast
    program's syscall scan are the same function: both
    take the first entry bound at the pc. This closes
    the syscall half of slice agreement whenever the
    slice carries the fast program's own table. -/
theorem lookup_eq_fSyscallAt
    (syscalls : List (Nat × Syscall)) (pc : Nat) :
    syscalls.lookup pc = fSyscallAt syscalls pc := by
  induction syscalls with
  | nil => rfl
  | cons hd rest ih =>
      obtain ⟨p, sys⟩ := hd
      simp only [List.lookup, fSyscallAt]
      by_cases h : p = pc
      · simp [h]
      · have h2 : ¬ pc = p := fun e => h e.symm
        have hbeq : (pc == p) = false := by simp [h2]
        simp [h, hbeq, ih]

/-- The exact slice cut from a fast program: `len`
    consecutive paged slots starting at `base`, in slot
    order, byte for byte the slots `fInsnAt` decodes. -/
def fpSliceSlots (fp : FProg) (base len : Nat) :
    List (List Nat) :=
  (List.range len).map fun i =>
    pagedSlot fp.textPages fp.slotsPerPage (base + i)

/-- Agreement discharged for the exact slice: at every
    pc in the slice with one guard slot after it
    (`pc + 1 < base + len`, so an lddw at `pc` reads the
    same second slot in both programs) and inside the
    text, the whole program and the `progOfSlice` over
    `fpSliceSlots` with `fp`'s syscall table present the
    identical instruction and syscall. No hypothesis on
    the slot bytes: the slice is cut from the same paged
    text the whole program decodes. The last slot of the
    slice and pcs outside it are not covered. -/
theorem fpSlice_agreeAt {fp : FProg}
    {base len pc : Nat}
    (hbase : base ≤ pc)
    (hguard : pc + 1 < base + len)
    (hslot : pc < fp.slotCount) :
    ProgAgreeAt (absProg fp)
      (progOfSlice base (fpSliceSlots fp base len)
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) pc := by
  have hi : pc - base < len := by omega
  have hi1 : pc - base + 1 < len := by omega
  have hslot1 : (fpSliceSlots fp base len)[pc - base]?
      = some (pagedSlot fp.textPages fp.slotsPerPage
          pc) := by
    have hbase' : base + (pc - base) = pc :=
      Nat.add_sub_cancel' hbase
    simp [fpSliceSlots, hi, hbase']
  have hslot2 :
      (fpSliceSlots fp base len)[pc - base + 1]?
      = some (pagedSlot fp.textPages fp.slotsPerPage
          (pc + 1)) := by
    have hbase' : base + (pc - base + 1) = pc + 1 := by
      omega
    simp [fpSliceSlots, hi1, hbase']
  refine ⟨?_, ?_⟩
  · show (absProg fp).insnAt pc = _
    simp [absProg, fInsnAt, hslot, progOfSlice, hbase,
      hslot1, hslot2]
  · show (absProg fp).syscallAt pc = _
    simp [absProg, progOfSlice, lookup_eq_fSyscallAt]

/-- Trajectory agreement from the trace: if the two
    programs agree at every pc of the fuel-`n` trace,
    they agree along the whole trajectory within that
    fuel. The remaining hypothesis for a concrete
    execution is therefore a statement about its trace
    pcs only -- the object a kernel decide pins. -/
theorem agreeUpTo_of_trace_mem {p q : Prog} :
    ∀ (n : Nat) (s : State),
      (∀ pc, pc ∈ traceFuel p n s →
        ProgAgreeAt p q pc) →
      AgreeUpTo p q n s := by
  intro n
  induction n with
  | zero => intro s _; trivial
  | succ n ih =>
      intro s h
      refine ⟨h s.pc ?_, fun s' hstep => ih s' ?_⟩
      · rw [traceFuel_succ]
        exact List.mem_cons_self
      · intro pc hpc
        apply h
        rw [traceFuel_succ, hstep]
        exact List.mem_cons_of_mem _ hpc

/-- The composed slice statement at one fuel under
    trajectory agreement instead of the invariant
    package `P`: for a well-formed serialized entry
    under the destination bound, if the whole program
    and the slice agree along the trajectory the
    serialized entry state actually takes within fuel
    `n`, then at that fuel the fast, slice and
    whole-program executions share one outcome class,
    identical pc traces and identical sol_log_
    sequences, and the buffer deserializes to exactly
    the serialized triple. Nothing is assumed about
    other states, other fuels, or pcs the trajectory
    does not visit. -/
theorem serEntry_slice_outcome_trace_of_agreeUpTo
    {fp : FProg}
    {imageLen entryPc basePc n : Nat}
    {slots : List (List Nat)}
    {syscalls : List (Nat × Syscall)}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hagreeUpTo : AgreeUpTo (absProg fp)
      (progOfSlice basePc slots syscalls
        fp.textOffset fp.imageLen fp.textLen) n
      (serAbsEntry imageLen entryPc entries ix prog)) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ fOutcomeClass
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeClass
              (runFuel
                (progOfSlice basePc slots syscalls
                  fp.textOffset fp.imageLen fp.textLen)
                n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ outcomeClass
            (runFuel
              (progOfSlice basePc slots syscalls
                fp.textOffset fp.imageLen fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog))
          = outcomeClass
              (runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).2
          = traceFuel
              (progOfSlice basePc slots syscalls
                fp.textOffset fp.imageLen fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ traceFuel
            (progOfSlice basePc slots syscalls
              fp.textOffset fp.imageLen fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fOutcomeLogs
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeLogs
              (runFuel
                (progOfSlice basePc slots syscalls
                  fp.textOffset fp.imageLen fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ outcomeLogs
            (runFuel
              (progOfSlice basePc slots syscalls
                fp.textOffset fp.imageLen fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog))
          = outcomeLogs
              (runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)) := by
  obtain ⟨hdeser, hcorr⟩ :=
    serEntry_outcome_trace_correspondence hbound hWF
      hcount hix hprog
  obtain ⟨hfastClass, -, hfastTrace, -, hfastLogs, -⟩ :=
    hcorr n
  have hrun : runFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix prog)
      = runFuel
          (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen) n
          (serAbsEntry imageLen entryPc entries ix
            prog) :=
    runFuel_congr_of_agreeUpTo (p := absProg fp)
      (q := progOfSlice basePc slots syscalls
        fp.textOffset fp.imageLen fp.textLen)
      rfl rfl rfl n _ hagreeUpTo
  have htrace : traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix prog)
      = traceFuel
          (progOfSlice basePc slots syscalls
            fp.textOffset fp.imageLen fp.textLen) n
          (serAbsEntry imageLen entryPc entries ix
            prog) :=
    traceFuel_congr_of_agreeUpTo (p := absProg fp)
      (q := progOfSlice basePc slots syscalls
        fp.textOffset fp.imageLen fp.textLen)
      rfl rfl rfl n _ hagreeUpTo
  refine ⟨hdeser, ?_, by rw [← hrun], ?_, htrace.symm,
    ?_, by rw [← hrun]⟩
  · rw [← hrun]; exact hfastClass
  · rw [← htrace]; exact hfastTrace
  · rw [← hrun]; exact hfastLogs

/-- First-`N` exact slice, composed: the slice is
    `fpSliceSlots fp base (N + 1)` (the first `N` slots
    from `base` plus the lddw guard slot) with `fp`'s
    syscall table, and the only remaining hypothesis
    is that every pc of the whole-program trace from
    the serialized entry state at fuel `n` lies in
    `[base, base + N)` and inside the text. Agreement
    at those pcs is `fpSlice_agreeAt`, discharged, not
    assumed; a trace stepping outside the range is not
    covered. -/
theorem serEntry_fpSlice_outcome_trace_of_trace_bound
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (htrace : ∀ pc,
      pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      base ≤ pc ∧ pc < base + N
        ∧ pc < fp.slotCount) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ fOutcomeClass
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeClass
              (runFuel
                (progOfSlice base
                  (fpSliceSlots fp base (N + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ outcomeClass
            (runFuel
              (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog))
          = outcomeClass
              (runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).2
          = traceFuel
              (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ traceFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fOutcomeLogs
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeLogs
              (runFuel
                (progOfSlice base
                  (fpSliceSlots fp base (N + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ outcomeLogs
            (runFuel
              (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog))
          = outcomeLogs
              (runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)) :=
  serEntry_slice_outcome_trace_of_agreeUpTo hbound hWF
    hcount hix hprog
    (agreeUpTo_of_trace_mem n _ fun pc hpc =>
      let ⟨h1, h2, h3⟩ := htrace pc hpc
      fpSlice_agreeAt h1 (by omega) h3)

/-- Whole-text slice, composed: with `base = 0` and
    `N = fp.slotCount` the exact slice is the whole
    text plus its guard slot, and the only remaining
    hypothesis is that every pc of the whole-program
    trace at fuel `n` is inside the text. That bound is
    a property of the decided trace, not of the slice;
    an execution whose trace reaches a pc at or past
    the slot count (where the guard slot would decode
    in the slice but no instruction exists in the whole
    program) is not covered. -/
theorem serEntry_wholeSlice_outcome_trace_of_trace_bound
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (htrace : ∀ pc,
      pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      pc < fp.slotCount) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ fOutcomeClass
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeClass
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ traceFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fOutcomeLogs
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeLogs
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)) := by
  obtain ⟨hdeser, hclass, -, -, htraceEq, hlogs, -⟩ :=
    serEntry_fpSlice_outcome_trace_of_trace_bound
      (base := 0) (N := fp.slotCount) hbound hWF hcount
      hix hprog
      (fun pc hpc =>
        ⟨Nat.zero_le pc, by simpa using htrace pc hpc,
          htrace pc hpc⟩)
  exact ⟨hdeser, hclass, htraceEq, hlogs⟩

/- Shrinking the slice hypothesis P further: the trace
   bound left by the previous leg. That leg composed
   the first-N exact slice under "every trace pc lies
   in [base, base + N) and inside the text" and the
   whole-text slice under "every trace pc is below
   the slot count". Both bounds are stronger than
   agreement needs. Outside the text the whole
   program has no instruction, and outside the slice
   slots the slice program has none either, so the
   two agree at every out-of-text pc that is also
   outside the slice slots: an execution may jump
   clean out of the text (and fault pcOutOfText
   there, identically in both programs) without
   leaving the composed statement. For the whole-text
   slice that collapses the remaining hypothesis to
   a single pc: agreement holds at every pc except
   the guard slot pc `fp.slotCount` itself, where
   the slice decodes its guard slot and the whole
   program has no instruction, so agreement there
   fails for every fast program. Trajectory
   agreement for the whole-text slice is therefore
   exactly "the guard pc is not in the trace"
   (`wholeSlice_agreeUpTo_iff_guard_not_mem`), and
   that in turn is discharged whenever the outcome
   is not the guard pcOutOfText fault -- in
   particular whenever the outcome class is not
   fault. For a proper first-N slice the agreement
   set is characterized exactly
   (`fpSlice_agreeAt_iff`): in-slice in-text pcs,
   out-of-text pcs outside the slice slots, and
   possibly the guard pc `base + N` when it is
   inside the text and its decode does not read the
   following slot's immediate (the pinned ELF's
   entrypoint guard slot 794 is an exit, kernel
   decided by proof/sbpf_slice_guard.py). What
   remains assumed for a proper slice is stated
   exactly by that characterization; no theorem
   here shows a trace stays in a proper slice, the
   decided traces leave [282, 794) at step 4, and
   whole-program equivalence is not proved.
   Unvisited does not mean unreachable. -/

/-- The exact slice has exactly `len` slots. -/
theorem fpSliceSlots_length (fp : FProg)
    (base len : Nat) :
    (fpSliceSlots fp base len).length = len := by
  simp [fpSliceSlots]

/-- Slot `i` of the exact slice is the paged slot at
    `base + i`, whenever `i` is inside the slice. -/
theorem fpSliceSlots_get {fp : FProg}
    {base len i : Nat} (hi : i < len) :
    (fpSliceSlots fp base len)[i]?
      = some (pagedSlot fp.textPages fp.slotsPerPage
          (base + i)) := by
  simp [fpSliceSlots, hi]

/-- A slice program has no instruction below its base
    or at/after the end of its slot list. -/
theorem progOfSlice_insnAt_none {basePc pc : Nat}
    {slots : List (List Nat)}
    {syscalls : List (Nat × Syscall)}
    {textOffset imageLen textLen : Nat}
    (h : pc < basePc ∨ basePc + slots.length ≤ pc) :
    (progOfSlice basePc slots syscalls textOffset
      imageLen textLen).insnAt pc = none := by
  show (if basePc ≤ pc then
      (slots[pc - basePc]?).map (fun slot =>
        decodeSlot slot
          ((slots[pc - basePc + 1]?).getD []))
    else none) = none
  rcases h with h | h
  · rw [if_neg (by omega)]
  · rw [if_pos (by omega)]
    have hnone : slots[pc - basePc]? = none :=
      List.getElem?_eq_none_iff.mpr (by omega)
    rw [hnone]
    rfl

/-- Agreement discharged out of text: at a pc at or
    past the slot count that is also outside the
    slice slots (below the base, or at/after the
    guard slot's successor), the whole program and
    the exact slice both have no instruction and
    share the syscall table, so they agree. The
    previous trace bound excluded such pcs; they
    need no hypothesis. -/
theorem fpSlice_agreeAt_out_of_text {fp : FProg}
    {base len pc : Nat}
    (htext : fp.slotCount ≤ pc)
    (hout : pc < base ∨ base + len ≤ pc) :
    ProgAgreeAt (absProg fp)
      (progOfSlice base (fpSliceSlots fp base len)
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) pc := by
  refine ⟨?_, ?_⟩
  · show (absProg fp).insnAt pc = _
    have hwhole : (absProg fp).insnAt pc = none := by
      simp [absProg, fInsnAt, htext]
    have hslice := progOfSlice_insnAt_none
      (basePc := base) (pc := pc)
      (slots := fpSliceSlots fp base len)
      (syscalls := fp.syscalls)
      (textOffset := fp.textOffset)
      (imageLen := fp.imageLen)
      (textLen := fp.textLen)
      (by rw [fpSliceSlots_length]; exact hout)
    rw [hwhole, hslice]
  · show (absProg fp).syscallAt pc = _
    simp [absProg, progOfSlice, lookup_eq_fSyscallAt]

/-- Agreement at the guard slot of a proper slice,
    when the guard pc is inside the text and its
    decode is the same with an empty following slot
    as with the real following slot (a non-lddw
    guard slot, or an lddw whose following immediate
    is zero): the slice decodes the guard slot with
    no successor, the whole program with the real
    successor, and the stated decode equality is
    exactly what identifies them. -/
theorem fpSlice_agreeAt_guard {fp : FProg}
    {base len pc : Nat}
    (hbase : base ≤ pc)
    (hguard : pc + 1 = base + len)
    (hslot : pc < fp.slotCount)
    (hdecode :
      decodeSlot
          (pagedSlot fp.textPages fp.slotsPerPage pc)
          []
        = decodeSlot
            (pagedSlot fp.textPages fp.slotsPerPage pc)
            (pagedSlot fp.textPages fp.slotsPerPage
              (pc + 1))) :
    ProgAgreeAt (absProg fp)
      (progOfSlice base (fpSliceSlots fp base len)
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) pc := by
  have hi : pc - base < len := by omega
  have hslot1 := fpSliceSlots_get
    (fp := fp) (base := base) (len := len) hi
  have hnext :
      (fpSliceSlots fp base len)[pc - base + 1]?
        = none :=
    List.getElem?_eq_none_iff.mpr (by
      rw [fpSliceSlots_length]; omega)
  refine ⟨?_, ?_⟩
  · show (absProg fp).insnAt pc = _
    have hpc : base + (pc - base) = pc :=
      Nat.add_sub_cancel' hbase
    simp [absProg, fInsnAt, hslot, progOfSlice, hbase,
      hslot1, hnext, hpc, hdecode]
  · show (absProg fp).syscallAt pc = _
    simp [absProg, progOfSlice, lookup_eq_fSyscallAt]

/-- The exact agreement set of a first-`len` exact
    slice (guard slot included in `len`): agreement
    at a pc holds iff the pc is in the slice with a
    guard slot after it and inside the text, or out
    of the text and outside the slice slots, or the
    guard pc itself inside the text with a decode
    that does not read the following slot. Every
    other pc disagrees in instruction presence
    alone (one side has an instruction, the other
    has none), so the trace hypothesis of the
    composed first-N statement cannot shrink past
    this characterization. -/
theorem fpSlice_agreeAt_iff {fp : FProg}
    {base len pc : Nat} :
    ProgAgreeAt (absProg fp)
        (progOfSlice base (fpSliceSlots fp base len)
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) pc
      ↔ (base ≤ pc ∧ pc + 1 < base + len
            ∧ pc < fp.slotCount)
          ∨ (fp.slotCount ≤ pc
            ∧ (pc < base ∨ base + len ≤ pc))
          ∨ (base ≤ pc ∧ pc + 1 = base + len
            ∧ pc < fp.slotCount
            ∧ decodeSlot
                (pagedSlot fp.textPages
                  fp.slotsPerPage pc) []
              = decodeSlot
                  (pagedSlot fp.textPages
                    fp.slotsPerPage pc)
                  (pagedSlot fp.textPages
                    fp.slotsPerPage (pc + 1))) := by
  constructor
  · intro hagree
    by_cases htext : pc < fp.slotCount
    · by_cases hbase : base ≤ pc
      · by_cases hguard : pc + 1 < base + len
        · exact Or.inl ⟨hbase, hguard, htext⟩
        · by_cases heq : pc + 1 = base + len
          · refine Or.inr (Or.inr ⟨hbase, heq, htext, ?_⟩)
            have hi : pc - base < len := by omega
            have hslot1 := fpSliceSlots_get
              (fp := fp) (base := base) (len := len) hi
            have hnext :
                (fpSliceSlots fp base len)[pc - base + 1]?
                    = none :=
              List.getElem?_eq_none_iff.mpr (by
                rw [fpSliceSlots_length]; omega)
            have hpc : base + (pc - base) = pc :=
              Nat.add_sub_cancel' hbase
            have hwhole : (absProg fp).insnAt pc
                = some (decodeSlot
                    (pagedSlot fp.textPages
                      fp.slotsPerPage pc)
                    (pagedSlot fp.textPages
                      fp.slotsPerPage (pc + 1))) := by
              simp [absProg, fInsnAt, htext]
            have hslice :
                (progOfSlice base
                  (fpSliceSlots fp base len) fp.syscalls
                  fp.textOffset fp.imageLen
                  fp.textLen).insnAt pc
                = some (decodeSlot
                    (pagedSlot fp.textPages
                      fp.slotsPerPage pc) []) := by
              simp [progOfSlice, hbase, hslot1, hnext,
                hpc]
            have hinsn := hagree.1
            rw [hwhole, hslice] at hinsn
            exact (Option.some.inj hinsn).symm
          · exfalso
            have hslice := progOfSlice_insnAt_none
              (basePc := base) (pc := pc)
              (slots := fpSliceSlots fp base len)
              (syscalls := fp.syscalls)
              (textOffset := fp.textOffset)
              (imageLen := fp.imageLen)
              (textLen := fp.textLen)
              (Or.inr (by
                rw [fpSliceSlots_length]; omega))
            have hwhole : (absProg fp).insnAt pc
                = some (decodeSlot
                    (pagedSlot fp.textPages
                      fp.slotsPerPage pc)
                    (pagedSlot fp.textPages
                      fp.slotsPerPage (pc + 1))) := by
              simp [absProg, fInsnAt, htext]
            have hinsn := hagree.1
            rw [hwhole, hslice] at hinsn
            exact absurd hinsn (by simp)
      · exfalso
        have hslice := progOfSlice_insnAt_none
          (basePc := base) (pc := pc)
          (slots := fpSliceSlots fp base len)
          (syscalls := fp.syscalls)
          (textOffset := fp.textOffset)
          (imageLen := fp.imageLen)
          (textLen := fp.textLen)
          (Or.inl (by omega))
        have hwhole : (absProg fp).insnAt pc
            = some (decodeSlot
                (pagedSlot fp.textPages
                  fp.slotsPerPage pc)
                (pagedSlot fp.textPages
                  fp.slotsPerPage (pc + 1))) := by
          simp [absProg, fInsnAt, htext]
        have hinsn := hagree.1
        rw [hwhole, hslice] at hinsn
        exact absurd hinsn (by simp)
    · have htext' : fp.slotCount ≤ pc := by omega
      by_cases hout : pc < base ∨ base + len ≤ pc
      · exact Or.inr (Or.inl ⟨htext', hout⟩)
      · exfalso
        have hbase : base ≤ pc := by omega
        have hi : pc - base < len := by omega
        have hslot1 := fpSliceSlots_get
          (fp := fp) (base := base) (len := len) hi
        have hwhole : (absProg fp).insnAt pc
            = none := by
          simp [absProg, fInsnAt, htext']
        have hslice :
            (progOfSlice base
              (fpSliceSlots fp base len) fp.syscalls
              fp.textOffset fp.imageLen
              fp.textLen).insnAt pc
            = some (decodeSlot
                (pagedSlot fp.textPages
                  fp.slotsPerPage pc)
                (((fpSliceSlots fp base len)[pc - base + 1]?).getD [])) := by
          have hpc : base + (pc - base) = pc :=
            Nat.add_sub_cancel' hbase
          simp [progOfSlice, hbase, hslot1, hpc]
        have hinsn := hagree.1
        rw [hwhole, hslice] at hinsn
        exact absurd hinsn (by simp)
  · rintro (⟨hbase, hguard, htext⟩
      | ⟨htext, hout⟩
      | ⟨hbase, hguard, htext, hdecode⟩)
    · exact fpSlice_agreeAt hbase hguard htext
    · exact fpSlice_agreeAt_out_of_text htext hout
    · exact fpSlice_agreeAt_guard hbase hguard htext
        hdecode

/-- Whole-text slice agreement at every pc except
    the guard pc: inside the text by
    `fpSlice_agreeAt`, past the guard slot by
    `fpSlice_agreeAt_out_of_text`. The previous
    whole-text trace bound (every pc below the slot
    count) shrinks to guard avoidance alone. -/
theorem wholeSlice_agreeAt_of_ne {fp : FProg}
    {pc : Nat} (hpc : pc ≠ fp.slotCount) :
    ProgAgreeAt (absProg fp)
      (progOfSlice 0
        (fpSliceSlots fp 0 (fp.slotCount + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) pc := by
  by_cases htext : pc < fp.slotCount
  · exact fpSlice_agreeAt (Nat.zero_le pc)
      (by omega) htext
  · exact fpSlice_agreeAt_out_of_text (by omega)
      (Or.inr (by omega))

/-- The guard pc is genuinely exceptional, for
    every fast program: the whole program has no
    instruction at the slot count and the whole-text
    slice decodes its guard slot there, so they
    disagree at that pc whatever the slot bytes are.
    Guard avoidance cannot be dropped. -/
theorem wholeSlice_not_agreeAt_guard {fp : FProg} :
    ¬ ProgAgreeAt (absProg fp)
      (progOfSlice 0
        (fpSliceSlots fp 0 (fp.slotCount + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) fp.slotCount := by
  intro hagree
  have hwhole : (absProg fp).insnAt fp.slotCount
      = none := by
    simp [absProg, fInsnAt]
  have hslot1 := fpSliceSlots_get
    (fp := fp) (base := 0) (len := fp.slotCount + 1)
    (i := fp.slotCount) (by omega)
  have hslice :
      (progOfSlice 0
        (fpSliceSlots fp 0 (fp.slotCount + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen).insnAt fp.slotCount
      = some (decodeSlot
          (pagedSlot fp.textPages fp.slotsPerPage
            fp.slotCount)
          (((fpSliceSlots fp 0 (fp.slotCount + 1))[fp.slotCount + 1]?).getD [])) := by
    simp [progOfSlice, hslot1]
  have hinsn := hagree.1
  rw [hwhole, hslice] at hinsn
  exact absurd hinsn (by simp)

/-- Whole-text agreement characterized exactly:
    agreement at a pc iff the pc is not the guard
    slot pc. -/
theorem wholeSlice_agreeAt_iff {fp : FProg}
    {pc : Nat} :
    ProgAgreeAt (absProg fp)
        (progOfSlice 0
          (fpSliceSlots fp 0 (fp.slotCount + 1))
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) pc
      ↔ pc ≠ fp.slotCount :=
  ⟨fun hagree hpc => by
     rw [hpc] at hagree
     exact wholeSlice_not_agreeAt_guard hagree,
   wholeSlice_agreeAt_of_ne⟩

/-- Trajectory agreement is exactly agreement at
    every pc of the trace: the converse of
    `agreeUpTo_of_trace_mem`, so the trace form of
    the remaining hypothesis loses and gains
    nothing. -/
theorem agreeUpTo_iff_trace_mem {p q : Prog} :
    ∀ (n : Nat) (s : State),
      AgreeUpTo p q n s
        ↔ ∀ pc, pc ∈ traceFuel p n s →
            ProgAgreeAt p q pc := by
  intro n
  induction n with
  | zero =>
      intro s
      constructor
      · intro _ pc hpc
        simp [traceFuel] at hpc
      · intro _
        trivial
  | succ n ih =>
      intro s
      constructor
      · intro hs pc hpc
        obtain ⟨hagree, hnext⟩ := hs
        rw [traceFuel_succ] at hpc
        cases hstep : step p s with
        | running s' =>
            rw [hstep] at hpc
            rcases List.mem_cons.mp hpc with heq | htail
            · rw [heq]; exact hagree
            · exact (ih s').mp (hnext s' hstep) pc
                htail
        | halted r0 s' =>
            rw [hstep] at hpc
            rcases List.mem_cons.mp hpc with heq | htail
            · rw [heq]; exact hagree
            · cases htail
        | fault f s' =>
            rw [hstep] at hpc
            rcases List.mem_cons.mp hpc with heq | htail
            · rw [heq]; exact hagree
            · cases htail
      · intro h
        exact agreeUpTo_of_trace_mem (n + 1) s h

/-- Trajectory agreement for the whole-text slice
    is exactly guard avoidance: the remaining
    hypothesis of the composed whole-text statement
    is the single pc `fp.slotCount` not occurring
    in the trace, nothing about any other pc. -/
theorem wholeSlice_agreeUpTo_iff_guard_not_mem
    {fp : FProg} (n : Nat) (s : State) :
    AgreeUpTo (absProg fp)
        (progOfSlice 0
          (fpSliceSlots fp 0 (fp.slotCount + 1))
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) n s
      ↔ fp.slotCount ∉ traceFuel (absProg fp) n s := by
  rw [agreeUpTo_iff_trace_mem]
  constructor
  · intro h hmem
    exact wholeSlice_not_agreeAt_guard (h _ hmem)
  · intro h pc hpc
    exact wholeSlice_agreeAt_of_ne
      (fun heq => h (heq ▸ hpc))

/-- A trace that reaches the guard pc ends in the
    guard pcOutOfText fault: stepping at the slot
    count faults in the whole program, so the
    outcome at that fuel is that fault. -/
theorem guard_mem_trace_fault {fp : FProg} :
    ∀ (n : Nat) (s : State),
      fp.slotCount ∈ traceFuel (absProg fp) n s →
      ∃ s', runFuel (absProg fp) n s
        = .fault (.pcOutOfText fp.slotCount) s' := by
  intro n
  induction n with
  | zero =>
      intro s hmem
      simp [traceFuel] at hmem
  | succ n ih =>
      intro s hmem
      rw [traceFuel_succ] at hmem
      by_cases hpc : s.pc = fp.slotCount
      · refine ⟨s, ?_⟩
        have hinsn : (absProg fp).insnAt s.pc
            = none := by
          rw [hpc]
          simp [absProg, fInsnAt]
        show (match step (absProg fp) s with
              | .running s' =>
                  runFuel (absProg fp) n s'
              | o => o) = _
        have hstep : step (absProg fp) s
            = .fault (.pcOutOfText fp.slotCount) s := by
          unfold step
          rw [hinsn, hpc]
        rw [hstep]
      · cases hstep : step (absProg fp) s with
        | running s' =>
            rw [hstep] at hmem
            rcases List.mem_cons.mp hmem with heq | htail
            · exact absurd heq.symm hpc
            · obtain ⟨s'', hr⟩ := ih s' htail
              refine ⟨s'', ?_⟩
              show (match step (absProg fp) s with
                    | .running t =>
                        runFuel (absProg fp) n t
                    | o => o) = _
              rw [hstep]
              exact hr
        | halted r0 s' =>
            rw [hstep] at hmem
            rcases List.mem_cons.mp hmem with heq | htail
            · exact absurd heq.symm hpc
            · cases htail
        | fault f s' =>
            rw [hstep] at hmem
            rcases List.mem_cons.mp hmem with heq | htail
            · exact absurd heq.symm hpc
            · cases htail

/-- Guard avoidance discharged by the outcome: if
    the outcome class at fuel `n` is not fault
    (running at the fuel boundary, or halted), the
    guard pc is not in the trace. No trace
    hypothesis remains for such executions. -/
theorem wholeSlice_guard_not_mem_of_class_ne_fault
    {fp : FProg} {n : Nat} {s : State}
    (hclass :
      outcomeClass (runFuel (absProg fp) n s)
        ≠ .fault) :
    fp.slotCount ∉ traceFuel (absProg fp) n s := by
  intro hmem
  obtain ⟨s', hr⟩ := guard_mem_trace_fault n s hmem
  apply hclass
  rw [hr]
  rfl

/-- First-`N` exact slice, composed at the shrunk
    trace hypothesis: every pc of the whole-program
    trace at fuel `n` is either in `[base, base + N)`
    inside the text, or out of the text and outside
    the slice slots `[base, base + N]` (the guard
    pc `base + N` excluded from both, unless the
    guard-decode case of `fpSlice_agreeAt_iff`
    applies, which this statement does not use).
    Out-of-text excursions that fault identically
    in both programs are now covered; the previous
    statement required every trace pc in range. -/
theorem serEntry_fpSlice_outcome_trace_of_trace_mem_or_out
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (htrace : ∀ pc,
      pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      (base ≤ pc ∧ pc < base + N
          ∧ pc < fp.slotCount)
        ∨ (fp.slotCount ≤ pc
          ∧ (pc < base ∨ base + N + 1 ≤ pc))) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ fOutcomeClass
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeClass
              (runFuel
                (progOfSlice base
                  (fpSliceSlots fp base (N + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ outcomeClass
            (runFuel
              (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog))
          = outcomeClass
              (runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).2
          = traceFuel
              (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ traceFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fOutcomeLogs
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeLogs
              (runFuel
                (progOfSlice base
                  (fpSliceSlots fp base (N + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ outcomeLogs
              (runFuel
                (progOfSlice base
                  (fpSliceSlots fp base (N + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
          = outcomeLogs
              (runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)) :=
  serEntry_slice_outcome_trace_of_agreeUpTo hbound hWF
    hcount hix hprog
    (agreeUpTo_of_trace_mem n _ fun pc hpc =>
      match htrace pc hpc with
      | Or.inl ⟨h1, h2, h3⟩ =>
          fpSlice_agreeAt h1 (by omega) h3
      | Or.inr ⟨h1, h2⟩ =>
          fpSlice_agreeAt_out_of_text h1
            (by rcases h2 with h | h
                · exact Or.inl h
                · exact Or.inr (by omega)))

/-- Whole-text slice, composed at guard avoidance:
    the only remaining hypothesis is that the guard
    pc `fp.slotCount` does not occur in the
    whole-program trace at fuel `n`. Pcs past the
    guard slot, which the previous statement
    excluded, are covered: both programs fault
    pcOutOfText there identically. By
    `wholeSlice_agreeUpTo_iff_guard_not_mem` this
    hypothesis is also necessary for trajectory
    agreement, so it cannot shrink further. -/
theorem serEntry_wholeSlice_outcome_trace_of_guard_not_mem
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hguard : fp.slotCount ∉
      traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog)) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ fOutcomeClass
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeClass
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ traceFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fOutcomeLogs
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeLogs
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)) := by
  obtain ⟨hdeser, hclass, -, -, htraceEq, hlogs, -⟩ :=
    serEntry_slice_outcome_trace_of_agreeUpTo hbound
      hWF hcount hix hprog
      ((wholeSlice_agreeUpTo_iff_guard_not_mem n _).mpr
        hguard)
  exact ⟨hdeser, hclass, htraceEq, hlogs⟩

/-- Whole-text slice with the guard hypothesis
    discharged by the outcome class: for a
    well-formed serialized entry under the
    destination bound whose whole-program outcome
    at fuel `n` is not a fault (running at the fuel
    boundary or halted), the fast, whole-text-slice
    and whole-program executions share outcome
    class, pc trace and sol_log_ sequence, with no
    trace hypothesis at all. A faulting execution
    is covered by the guard-avoidance statement
    above exactly when its trace avoids the guard
    pc; equivalence for all inputs is not proved. -/
theorem serEntry_wholeSlice_outcome_trace_of_class_ne_fault
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hclass :
      outcomeClass
          (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog))
        ≠ .fault) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ fOutcomeClass
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeClass
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ traceFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fOutcomeLogs
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeLogs
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)) :=
  serEntry_wholeSlice_outcome_trace_of_guard_not_mem
    hbound hWF hcount hix hprog
    (wholeSlice_guard_not_mem_of_class_ne_fault
      hclass)


/- Pc characterization of traces. The previous legs
   left the remaining slice hypothesis as a statement
   about trace pcs (guard avoidance for the whole-text
   slice, the exact agreement set for a proper slice)
   without characterizing which pcs a trace can
   contain or where a halt/fault pc sits in it. This
   leg pins that down in both layers: a terminal
   step faults or halts in place
   (`step_pc_of_ne_running`, `fStep_pc_of_ne_running`),
   a trace at positive fuel starts at the entry pc,
   a still-running execution's trace length is its
   fuel, a halted/faulted execution's last trace pc
   is its outcome pc, every trace pc has an
   instruction or is the final pcOutOfText fault pc
   (fast form: below the slot count or that fault
   pc), pcOutOfText fault at a pc is equivalent to
   that pc occurring in the trace with no instruction
   there (guard membership equivalence for the
   whole-text guard pc), terminal traces are stable
   under extra fuel, and smaller-fuel traces are
   prefixes of larger-fuel traces. Composed at the
   serialized entry (`serEntry_pc_trace_correspondence`,
   `serEntry_wholeSlice_pc_of_class_ne_fault`): fast,
   whole-program and (non-fault) whole-text-slice
   executions share trace and outcome pc, head pc is
   the entry pc, and a non-fault outcome bounds every
   trace pc below the slot count. What remains
   assumed is unchanged and stated exactly: for a
   proper slice, trace pcs in the
   `fpSlice_agreeAt_iff` agreement set; no theorem
   here shows a trace stays in a proper slice (the
   decided traces leave the entrypoint slice at step
   4), a faulting whole-text execution still needs
   guard avoidance, unvisited does not mean
   unreachable, and whole-program equivalence is not
   proved. proof/sbpf_pc_trace.py kernel-decides the
   census over ninety-eight executions. -/

/-- Pc of the state an outcome carries, in all three
    classes: for a halt or fault this is the pc of
    the instruction that halted or faulted
    (`step_pc_of_ne_running`); for a running outcome
    at a fuel boundary it is the next pc to execute,
    which is not in the trace yet. -/
def outcomeStatePc : Outcome → Nat
  | .running s => s.pc
  | .halted _ s => s.pc
  | .fault _ s => s.pc
/-- Fast-layer form of `outcomeStatePc`. -/
def fOutcomeStatePc : FOutcome → Nat
  | .running s => s.pc
  | .halted _ s => s.pc
  | .fault _ s => s.pc
/-- A non-running load step faults in place: its
    outcome pc is the load pc. -/
theorem loadStep_pc_of_ne_running {s : State}
    {size dst addr : Nat}
    (h : outcomeClass (loadStep s size dst addr)
      ≠ .running) :
    outcomeStatePc (loadStep s size dst addr) = s.pc := by
  by_cases hc : accessOk s.regions addr size false
  · simp [loadStep, hc, outcomeClass] at h
  · simp [loadStep, hc, outcomeStatePc]
/-- A non-running store step faults in place. -/
theorem storeStep_pc_of_ne_running {s : State}
    {size addr value : Nat}
    (h : outcomeClass (storeStep s size addr value)
      ≠ .running) :
    outcomeStatePc (storeStep s size addr value)
      = s.pc := by
  by_cases hc : accessOk s.regions addr size true
  · simp [storeStep, hc, outcomeClass] at h
  · by_cases hc2 : accessOk s.regions addr size false
    · simp [storeStep, hc, hc2, outcomeStatePc]
    · simp [storeStep, hc, hc2, outcomeStatePc]
/-- A non-running call push is the call-depth fault
    in place. -/
theorem callTo_pc_of_ne_running {s : State}
    {target : Nat}
    (h : outcomeClass (callTo s target) ≠ .running) :
    outcomeStatePc (callTo s target) = s.pc := by
  by_cases hc : maxCallDepth ≤ s.stack.length
  · simp [callTo, hc, outcomeStatePc]
  · simp [callTo, hc, outcomeClass] at h
/-- A non-running syscall step faults in place
    (abort, unknown syscall, unmapped log/copy). -/
theorem syscallStep_pc_of_ne_running {s : State}
    {sys : Syscall}
    (h : outcomeClass (syscallStep s sys) ≠ .running) :
    outcomeStatePc (syscallStep s sys) = s.pc := by
  cases sys <;> unfold syscallStep at h ⊢ <;>
    simp only [] at h ⊢ <;> (try split) <;>
    simp_all [outcomeStatePc, outcomeClass]
/-- Terminal step pc: a halted or faulted step's
    outcome state is at the pc of the instruction
    that halted or faulted, in every instruction
    case. No running-step pc claim is made here:
    a running successor pc is pc + 1, pc + 2, a
    jump/call target or a frame return pc by case. -/
theorem step_pc_of_ne_running {prog : Prog} {s : State}
    (h : outcomeClass (step prog s) ≠ .running) :
    outcomeStatePc (step prog s) = s.pc := by
  cases hinsn : prog.insnAt s.pc with
  | none =>
      have hstep : step prog s
          = .fault (.pcOutOfText s.pc) s := by
        unfold step; rw [hinsn]
      rw [hstep]; rfl
  | some insn =>
      cases insn with
      | unsupported op =>
          have hstep : step prog s
              = .fault (.unsupportedOpcode op) s := by
            unfold step; rw [hinsn]
          rw [hstep]; rfl
      | exit =>
          cases hstack : s.stack with
          | nil =>
              have hstep : step prog s
                  = .halted (s.regs 0) s := by
                unfold step; rw [hinsn, hstack]
              rw [hstep]; rfl
          | cons frame rest =>
              simp [step, hinsn, hstack, outcomeClass] at h
      | alu wide code dst src imm useReg =>
          by_cases hcode : code = 8
          · simp [step, hinsn, hcode, outcomeClass] at h
          · cases halu : aluOp wide code (s.regs dst)
                (if useReg then s.regs src else u64 imm) with
            | none =>
                have hstep : step prog s
                    = .fault (.unsupportedAlu code) s := by
                  unfold step; rw [hinsn]
                  simp [hcode, halu]
                rw [hstep]; rfl
            | some value =>
                simp [step, hinsn, hcode, halu,
                  outcomeClass] at h
      | jump code dst src imm off useReg =>
          cases htaken : jumpTaken code (s.regs dst)
              (if useReg then s.regs src else u64 imm) with
          | none =>
              have hstep : step prog s
                  = .fault (.unsupportedJump code) s := by
                unfold step; rw [hinsn]; simp [htaken]
              rw [hstep]; rfl
          | some taken =>
              cases taken with
              | false =>
                  simp [step, hinsn, htaken,
                    outcomeClass] at h
              | true =>
                  cases hrel : relPc s.pc off with
                  | none =>
                      have hstep : step prog s
                          = .fault .badJump s := by
                        unfold step; rw [hinsn]
                        simp [htaken, hrel]
                      rw [hstep]; rfl
                  | some target =>
                      simp [step, hinsn, htaken, hrel,
                        outcomeClass] at h
      | load size dst src off =>
          have hstep : step prog s = loadStep s size dst
              ((s.regs src : Int) + off).toNat := by
            unfold step; rw [hinsn]
          rw [hstep] at h ⊢
          exact loadStep_pc_of_ne_running h
      | storeImm size dst off imm =>
          have hstep : step prog s = storeStep s size
              ((s.regs dst : Int) + off).toNat
              (u64 imm) := by
            unfold step; rw [hinsn]
          rw [hstep] at h ⊢
          exact storeStep_pc_of_ne_running h
      | storeReg size dst src off =>
          have hstep : step prog s = storeStep s size
              ((s.regs dst : Int) + off).toNat
              (s.regs src) := by
            unfold step; rw [hinsn]
          rw [hstep] at h ⊢
          exact storeStep_pc_of_ne_running h
      | lddw dst imm64 =>
          simp [step, hinsn, outcomeClass] at h
      | callImm imm =>
          cases hsys : prog.syscallAt s.pc with
          | some sys =>
              have hstep : step prog s
                  = syscallStep s sys := by
                unfold step; rw [hinsn, hsys]
              rw [hstep] at h ⊢
              exact syscallStep_pc_of_ne_running h
          | none =>
              cases hrel : relPc s.pc imm with
              | none =>
                  have hstep : step prog s
                      = .fault .badJump s := by
                    unfold step; rw [hinsn]
                    simp [hsys, hrel]
                  rw [hstep]; rfl
              | some target =>
                  have hstep : step prog s
                      = callTo s target := by
                    unfold step; rw [hinsn]
                    simp [hsys, hrel]
                  rw [hstep] at h ⊢
                  exact callTo_pc_of_ne_running h
      | callx reg =>
          by_cases h1 : programBase ≤ s.regs reg
              ∧ s.regs reg
                < programBase + prog.imageLen
          · have hstep : step prog s = callTo s
                ((s.regs reg - programBase
                  - prog.textOffset) / 8) := by
              unfold step; rw [hinsn]; simp [h1]
            rw [hstep] at h ⊢
            exact callTo_pc_of_ne_running h
          · by_cases h2 : s.regs reg < prog.textLen
            · have hstep : step prog s
                  = callTo s (s.regs reg / 8) := by
                unfold step; rw [hinsn]; simp [h1, h2]
              rw [hstep] at h ⊢
              exact callTo_pc_of_ne_running h
            · have hstep : step prog s
                  = .fault (.badCallx (s.regs reg)) s := by
                unfold step; rw [hinsn]; simp [h1, h2]
              rw [hstep]; rfl

/-- Fast load step faults in place. -/
theorem fLoadStep_pc_of_ne_running {s : FState}
    {size dst addr : Nat}
    (h : fOutcomeClass (fLoadStep s size dst addr)
      ≠ .running) :
    fOutcomeStatePc (fLoadStep s size dst addr)
      = s.pc := by
  by_cases hc : accessOk s.regions addr size false
  · simp [fLoadStep, hc, fOutcomeClass] at h
  · simp [fLoadStep, hc, fOutcomeStatePc]
/-- Fast store step faults in place. -/
theorem fStoreStep_pc_of_ne_running {s : FState}
    {size addr value : Nat}
    (h : fOutcomeClass (fStoreStep s size addr value)
      ≠ .running) :
    fOutcomeStatePc (fStoreStep s size addr value)
      = s.pc := by
  by_cases hc : accessOk s.regions addr size true
  · simp [fStoreStep, hc, fOutcomeClass] at h
  · by_cases hc2 : accessOk s.regions addr size false
    · simp [fStoreStep, hc, hc2, fOutcomeStatePc]
    · simp [fStoreStep, hc, hc2, fOutcomeStatePc]
/-- Fast call-depth fault is in place. -/
theorem fCallTo_pc_of_ne_running {s : FState}
    {target : Nat}
    (h : fOutcomeClass (fCallTo s target) ≠ .running) :
    fOutcomeStatePc (fCallTo s target) = s.pc := by
  by_cases hc : maxCallDepth ≤ s.stack.length
  · simp [fCallTo, hc, fOutcomeStatePc]
  · simp [fCallTo, hc, fOutcomeClass] at h
/-- Fast syscall step faults in place. -/
theorem fSyscallStep_pc_of_ne_running {s : FState}
    {sys : Syscall}
    (h : fOutcomeClass (fSyscallStep s sys)
      ≠ .running) :
    fOutcomeStatePc (fSyscallStep s sys) = s.pc := by
  cases sys <;> unfold fSyscallStep at h ⊢ <;>
    simp only [] at h ⊢ <;> (try split) <;>
    simp_all [fOutcomeStatePc, fOutcomeClass]
/-- Fast terminal step pc, the `fStep` form of
    `step_pc_of_ne_running`. -/
theorem fStep_pc_of_ne_running {fp : FProg} {s : FState}
    (h : fOutcomeClass (fStep fp s) ≠ .running) :
    fOutcomeStatePc (fStep fp s) = s.pc := by
  cases hinsn : fInsnAt fp s.pc with
  | none =>
      have hstep : fStep fp s
          = .fault (.pcOutOfText s.pc) s := by
        unfold fStep; rw [hinsn]
      rw [hstep]; rfl
  | some insn =>
      cases insn with
      | unsupported op =>
          have hstep : fStep fp s
              = .fault (.unsupportedOpcode op) s := by
            unfold fStep; rw [hinsn]
          rw [hstep]; rfl
      | exit =>
          cases hstack : s.stack with
          | nil =>
              have hstep : fStep fp s
                  = .halted (fReg s 0) s := by
                unfold fStep; rw [hinsn, hstack]
              rw [hstep]; rfl
          | cons frame rest =>
              simp [fStep, hinsn, hstack, fOutcomeClass] at h
      | alu wide code dst src imm useReg =>
          by_cases hcode : code = 8
          · simp [fStep, hinsn, hcode, fOutcomeClass] at h
          · cases halu : aluOp wide code (fReg s dst)
                (if useReg then fReg s src else u64 imm) with
            | none =>
                have hstep : fStep fp s
                    = .fault (.unsupportedAlu code) s := by
                  unfold fStep; rw [hinsn]
                  simp [hcode, halu]
                rw [hstep]; rfl
            | some value =>
                simp [fStep, hinsn, hcode, halu,
                  fOutcomeClass] at h
      | jump code dst src imm off useReg =>
          cases htaken : jumpTaken code (fReg s dst)
              (if useReg then fReg s src else u64 imm) with
          | none =>
              have hstep : fStep fp s
                  = .fault (.unsupportedJump code) s := by
                unfold fStep; rw [hinsn]; simp [htaken]
              rw [hstep]; rfl
          | some taken =>
              cases taken with
              | false =>
                  simp [fStep, hinsn, htaken,
                    fOutcomeClass] at h
              | true =>
                  cases hrel : relPc s.pc off with
                  | none =>
                      have hstep : fStep fp s
                          = .fault .badJump s := by
                        unfold fStep; rw [hinsn]
                        simp [htaken, hrel]
                      rw [hstep]; rfl
                  | some target =>
                      simp [fStep, hinsn, htaken, hrel,
                        fOutcomeClass] at h
      | load size dst src off =>
          have hstep : fStep fp s = fLoadStep s size dst
              ((fReg s src : Int) + off).toNat := by
            unfold fStep; rw [hinsn]
          rw [hstep] at h ⊢
          exact fLoadStep_pc_of_ne_running h
      | storeImm size dst off imm =>
          have hstep : fStep fp s = fStoreStep s size
              ((fReg s dst : Int) + off).toNat
              (u64 imm) := by
            unfold fStep; rw [hinsn]
          rw [hstep] at h ⊢
          exact fStoreStep_pc_of_ne_running h
      | storeReg size dst src off =>
          have hstep : fStep fp s = fStoreStep s size
              ((fReg s dst : Int) + off).toNat
              (fReg s src) := by
            unfold fStep; rw [hinsn]
          rw [hstep] at h ⊢
          exact fStoreStep_pc_of_ne_running h
      | lddw dst imm64 =>
          simp [fStep, hinsn, fOutcomeClass] at h
      | callImm imm =>
          cases hsys : fSyscallAt fp.syscalls s.pc with
          | some sys =>
              have hstep : fStep fp s
                  = fSyscallStep s sys := by
                unfold fStep; rw [hinsn, hsys]
              rw [hstep] at h ⊢
              exact fSyscallStep_pc_of_ne_running h
          | none =>
              cases hrel : relPc s.pc imm with
              | none =>
                  have hstep : fStep fp s
                      = .fault .badJump s := by
                    unfold fStep; rw [hinsn]
                    simp [hsys, hrel]
                  rw [hstep]; rfl
              | some target =>
                  have hstep : fStep fp s
                      = fCallTo s target := by
                    unfold fStep; rw [hinsn]
                    simp [hsys, hrel]
                  rw [hstep] at h ⊢
                  exact fCallTo_pc_of_ne_running h
      | callx reg =>
          by_cases h1 : programBase ≤ fReg s reg
              ∧ fReg s reg
                < programBase + fp.imageLen
          · have hstep : fStep fp s = fCallTo s
                ((fReg s reg - programBase
                  - fp.textOffset) / 8) := by
              unfold fStep; rw [hinsn]; simp [h1]
            rw [hstep] at h ⊢
            exact fCallTo_pc_of_ne_running h
          · by_cases h2 : fReg s reg < fp.textLen
            · have hstep : fStep fp s
                  = fCallTo s (fReg s reg / 8) := by
                unfold fStep; rw [hinsn]; simp [h1, h2]
              rw [hstep] at h ⊢
              exact fCallTo_pc_of_ne_running h
            · have hstep : fStep fp s
                  = .fault (.badCallx (fReg s reg)) s := by
                unfold fStep; rw [hinsn]; simp [h1, h2]
              rw [hstep]; rfl

/-- Trace head: at positive fuel the first trace pc
    is the entry state's pc. -/
theorem traceFuel_head? {prog : Prog} {n : Nat}
    (hn : 0 < n) (s : State) :
    (traceFuel prog n s).head? = some s.pc := by
  cases n with
  | zero => omega
  | succ n => rw [traceFuel_succ]; rfl
/-- A still-running outcome at fuel `n` took all
    `n` steps: its trace has length exactly `n`.
    The converse is false as stated (a halt or
    fault on the last fuel step also has trace
    length `n`); terminal traces are pinned by
    `traceFuel_getLast?_of_ne_running` instead. -/
theorem runFuel_running_trace_length {prog : Prog} :
    ∀ (n : Nat) (s : State),
      outcomeClass (runFuel prog n s) = .running →
      (traceFuel prog n s).length = n := by
  intro n
  induction n with
  | zero => intro s _; rfl
  | succ n ih =>
      intro s hclass
      rw [traceFuel_succ]
      cases hstep : step prog s with
      | running s' =>
          have hrun : runFuel prog (n + 1) s
              = runFuel prog n s' := by
            show (match step prog s with
                  | .running t => runFuel prog n t
                  | o => o) = _
            rw [hstep]
          rw [hrun] at hclass
          simp [ih s' hclass]
      | halted r s' =>
          have hrun : runFuel prog (n + 1) s
              = .halted r s' := by
            show (match step prog s with
                  | .running t => runFuel prog n t
                  | o => o) = _
            rw [hstep]
          rw [hrun] at hclass
          simp [outcomeClass] at hclass
      | fault f s' =>
          have hrun : runFuel prog (n + 1) s
              = .fault f s' := by
            show (match step prog s with
                  | .running t => runFuel prog n t
                  | o => o) = _
            rw [hstep]
          rw [hrun] at hclass
          simp [outcomeClass] at hclass
/-- Trace last pc: a halted or faulted execution's
    last trace pc is its outcome pc, the pc of the
    halting/faulting instruction. -/
theorem traceFuel_getLast?_of_ne_running
    {prog : Prog} :
    ∀ (n : Nat) (s : State),
      outcomeClass (runFuel prog n s) ≠ .running →
      (traceFuel prog n s).getLast?
        = some (outcomeStatePc (runFuel prog n s)) := by
  intro n
  induction n with
  | zero =>
      intro s hclass
      simp [runFuel, outcomeClass] at hclass
  | succ n ih =>
      intro s hclass
      rw [traceFuel_succ]
      cases hstep : step prog s with
      | running s' =>
          have hrun : runFuel prog (n + 1) s
              = runFuel prog n s' := by
            show (match step prog s with
                  | .running t => runFuel prog n t
                  | o => o) = _
            rw [hstep]
          rw [hrun] at hclass ⊢
          rw [List.getLast?_cons, ih s' hclass]
          rfl
      | halted r s' =>
          have hrun : runFuel prog (n + 1) s
              = .halted r s' := by
            show (match step prog s with
                  | .running t => runFuel prog n t
                  | o => o) = _
            rw [hstep]
          have hpc : s'.pc = s.pc := by
            have h1 := step_pc_of_ne_running
              (prog := prog) (s := s) (by
                rw [hstep]; simp [outcomeClass])
            rw [hstep] at h1
            exact h1
          rw [hrun]
          simp [hpc, outcomeStatePc]
      | fault f s' =>
          have hrun : runFuel prog (n + 1) s
              = .fault f s' := by
            show (match step prog s with
                  | .running t => runFuel prog n t
                  | o => o) = _
            rw [hstep]
          have hpc : s'.pc = s.pc := by
            have h1 := step_pc_of_ne_running
              (prog := prog) (s := s) (by
                rw [hstep]; simp [outcomeClass])
            rw [hstep] at h1
            exact h1
          rw [hrun]
          simp [hpc, outcomeStatePc]
/-- A trace pc with no instruction is the
    pcOutOfText fault pc: reaching it ends the
    execution in that fault, in a state at that pc.
    This generalizes `guard_mem_trace_fault` from
    the whole-text guard pc to any program and pc. -/
theorem mem_traceFuel_none_fault {prog : Prog} :
    ∀ (n : Nat) (s : State) (pc : Nat),
      pc ∈ traceFuel prog n s →
      prog.insnAt pc = none →
      ∃ s', runFuel prog n s
          = .fault (.pcOutOfText pc) s'
        ∧ s'.pc = pc := by
  intro n
  induction n with
  | zero => intro s pc hmem _; simp [traceFuel] at hmem
  | succ n ih =>
      intro s pc hmem hnone
      rw [traceFuel_succ] at hmem
      cases hstep : step prog s with
      | running s' =>
          rw [hstep] at hmem
          rcases List.mem_cons.mp hmem with heq | htail
          · exfalso
            have hfault : step prog s
                = .fault (.pcOutOfText s.pc) s := by
              unfold step; rw [← heq, hnone]
            rw [hstep] at hfault
            simp at hfault
          · obtain ⟨s'', hrun, hpc⟩ := ih s' pc htail hnone
            refine ⟨s'', ?_, hpc⟩
            show (match step prog s with
                  | .running t => runFuel prog n t
                  | o => o) = _
            rw [hstep]; exact hrun
      | halted r s' =>
          rw [hstep] at hmem
          rcases List.mem_cons.mp hmem with heq | htail
          · exfalso
            have hfault : step prog s
                = .fault (.pcOutOfText s.pc) s := by
              unfold step; rw [← heq, hnone]
            rw [hstep] at hfault
            simp at hfault
          · cases htail
      | fault f s' =>
          rw [hstep] at hmem
          rcases List.mem_cons.mp hmem with heq | htail
          · have hfault : step prog s
                = .fault (.pcOutOfText s.pc) s := by
              unfold step; rw [← heq, hnone]
            rw [hstep] at hfault
            injection hfault with hf hs
            refine ⟨s', ?_, ?_⟩
            · show (match step prog s with
                    | .running t => runFuel prog n t
                    | o => o) = _
              rw [hstep]; simp [hf, heq]
            · rw [hs, heq]
          · cases htail
/-- Every trace pc either has an instruction or is
    the final pcOutOfText fault pc (last in the
    trace). No other out-of-text pc can occur in
    a trace, and no pc after a fault occurs. -/
theorem mem_traceFuel_insn_or_pcOutOfText
    {prog : Prog} {n : Nat} {s : State} {pc : Nat}
    (hmem : pc ∈ traceFuel prog n s) :
    (∃ insn, prog.insnAt pc = some insn)
      ∨ (∃ s', runFuel prog n s
            = .fault (.pcOutOfText pc) s'
          ∧ s'.pc = pc
          ∧ (traceFuel prog n s).getLast? = some pc) := by
  cases hinsn : prog.insnAt pc with
  | some insn => exact Or.inl ⟨insn, rfl⟩
  | none =>
      obtain ⟨s', hrun, hpc⟩ :=
        mem_traceFuel_none_fault n s pc hmem hinsn
      refine Or.inr ⟨s', hrun, hpc, ?_⟩
      have hlast := traceFuel_getLast?_of_ne_running
        n s (by rw [hrun]; simp [outcomeClass])
      rw [hrun] at hlast
      simpa [outcomeStatePc, hpc] using hlast

/-- A pcOutOfText step fault identifies its pc:
    it is the stepping state's pc, the fault state
    is at that pc, and the program has no
    instruction there. -/
theorem step_pcOutOfText {prog : Prog} {s s' : State}
    {pc : Nat}
    (hstep : step prog s
      = .fault (.pcOutOfText pc) s') :
    pc = s.pc ∧ s'.pc = s.pc
      ∧ prog.insnAt pc = none := by
  cases hinsn : prog.insnAt s.pc with
  | none =>
      have h1 : step prog s
          = .fault (.pcOutOfText s.pc) s := by
        unfold step; rw [hinsn]
      rw [h1] at hstep
      injection hstep with hf hs
      injection hf with hpc
      exact ⟨hpc.symm, by rw [← hs],
        by rw [← hpc, hinsn]⟩
  | some insn =>
      exfalso
      cases insn <;>
        simp [step, hinsn, loadStep, storeStep,
          syscallStep, callTo] at hstep <;>
        (try split at hstep) <;> (try split at hstep) <;>
        (try split at hstep) <;> (try split at hstep) <;>
        (try split at hstep) <;> (try split at hstep) <;>
        cases hstep
/-- A pcOutOfText fault outcome identifies its pc
    in the trace: fault state at that pc, no
    instruction there, and that pc occurs in the
    trace (as its last pc, by
    `traceFuel_getLast?_of_ne_running`). -/
theorem runFuel_pcOutOfText_spec {prog : Prog} :
    ∀ (n : Nat) (s s' : State) (pc : Nat),
      runFuel prog n s
        = .fault (.pcOutOfText pc) s' →
      s'.pc = pc ∧ prog.insnAt pc = none
        ∧ pc ∈ traceFuel prog n s := by
  intro n
  induction n with
  | zero => intro s s' pc hrun; simp [runFuel] at hrun
  | succ n ih =>
      intro s s' pc hrun
      cases hstep : step prog s with
      | running t =>
          have hrun' : runFuel prog n t
              = .fault (.pcOutOfText pc) s' := by
            have h1 : runFuel prog (n + 1) s
                = runFuel prog n t := by
              show (match step prog s with
                    | .running u => runFuel prog n u
                    | o => o) = _
              rw [hstep]
            rw [h1] at hrun; exact hrun
          obtain ⟨hpc, hnone, hmem⟩ := ih t s' pc hrun'
          refine ⟨hpc, hnone, ?_⟩
          rw [traceFuel_succ, hstep]
          exact List.mem_cons_of_mem s.pc hmem
      | halted r t =>
          have h1 : runFuel prog (n + 1) s
              = .halted r t := by
            show (match step prog s with
                  | .running u => runFuel prog n u
                  | o => o) = _
            rw [hstep]
          rw [h1] at hrun; simp at hrun
      | fault f t =>
          have h1 : runFuel prog (n + 1) s
              = .fault f t := by
            show (match step prog s with
                  | .running u => runFuel prog n u
                  | o => o) = _
            rw [hstep]
          rw [h1] at hrun
          injection hrun with hf hs
          subst hf; subst hs
          obtain ⟨hpc1, hpc2, hnone⟩ :=
            step_pcOutOfText hstep
          refine ⟨hpc2.trans hpc1.symm, hnone, ?_⟩
          rw [traceFuel_succ]
          simp [hpc1]
/-- Guard membership equivalence, general form:
    the execution faults pcOutOfText at `pc` iff
    `pc` occurs in its trace and has no
    instruction. For the whole-text guard pc the
    second condition is automatic, so guard
    membership in the trace is exactly the guard
    fault (composed in
    `serEntry_pc_trace_correspondence`). -/
theorem runFuel_pcOutOfText_iff {prog : Prog}
    {n : Nat} {s : State} {pc : Nat} :
    (∃ s', runFuel prog n s
        = .fault (.pcOutOfText pc) s')
      ↔ pc ∈ traceFuel prog n s
        ∧ prog.insnAt pc = none := by
  constructor
  · rintro ⟨s', hrun⟩
    obtain ⟨-, hnone, hmem⟩ :=
      runFuel_pcOutOfText_spec n s s' pc hrun
    exact ⟨hmem, hnone⟩
  · rintro ⟨hmem, hnone⟩
    obtain ⟨s', hrun, -⟩ :=
      mem_traceFuel_none_fault n s pc hmem hnone
    exact ⟨s', hrun⟩
/-- Terminal trace stability: once halted or
    faulted within `m` fuel, extra fuel appends
    no trace pcs. -/
theorem traceFuel_append_terminal {prog : Prog} :
    ∀ (m k : Nat) (s : State),
      outcomeClass (runFuel prog m s) ≠ .running →
      traceFuel prog (m + k) s = traceFuel prog m s := by
  intro m
  induction m with
  | zero =>
      intro k s hclass
      simp [runFuel, outcomeClass] at hclass
  | succ m ih =>
      intro k s hclass
      cases hstep : step prog s with
      | running t =>
          have hrun : runFuel prog (m + 1) s
              = runFuel prog m t := by
            show (match step prog s with
                  | .running u => runFuel prog m u
                  | o => o) = _
            rw [hstep]
          rw [hrun] at hclass
          have h1 : m + 1 + k = (m + k) + 1 := by omega
          rw [h1, traceFuel_succ, traceFuel_succ, hstep]
          simp [ih k t hclass]
      | halted r t =>
          have h1 : m + 1 + k = (m + k) + 1 := by omega
          rw [h1, traceFuel_succ, traceFuel_succ, hstep]
      | fault f t =>
          have h1 : m + 1 + k = (m + k) + 1 := by omega
          rw [h1, traceFuel_succ, traceFuel_succ, hstep]
/-- Trace prefix monotonicity: the fuel-`m` trace
    is a prefix of every larger-fuel trace, by
    checkpoint append while running and by
    terminal stability after a halt or fault. -/
theorem traceFuel_prefix_of_le {prog : Prog}
    {m n : Nat} (hmn : m ≤ n) (s : State) :
    ∃ suffix, traceFuel prog n s
      = traceFuel prog m s ++ suffix := by
  obtain ⟨k, rfl⟩ : ∃ k, n = m + k :=
    ⟨n - m, by omega⟩
  cases hrun : runFuel prog m s with
  | running t =>
      exact ⟨traceFuel prog k t,
        traceFuel_append_running prog m k s t hrun⟩
  | halted r t =>
      refine ⟨[], ?_⟩
      rw [traceFuel_append_terminal m k s (by
        rw [hrun]; simp [outcomeClass])]
      simp
  | fault f t =>
      refine ⟨[], ?_⟩
      rw [traceFuel_append_terminal m k s (by
        rw [hrun]; simp [outcomeClass])]
      simp

/-- Fast trace head at positive fuel is the entry
    pc. -/
theorem runFastTraceFuel_head? {fp : FProg} {n : Nat}
    (hn : 0 < n) (s : FState) :
    (runFastTraceFuel fp n s).2.head? = some s.pc := by
  cases n with
  | zero => omega
  | succ n =>
      cases hfstep : fStep fp s <;>
        simp [runFastTraceFuel, hfstep]
/-- Fast still-running outcome took all its fuel:
    trace length equals fuel. -/
theorem runFastTraceFuel_running_length {fp : FProg} :
    ∀ (n : Nat) (s : FState),
      fOutcomeClass (runFastTraceFuel fp n s).1
        = .running →
      (runFastTraceFuel fp n s).2.length = n := by
  intro n
  induction n with
  | zero => intro s _; rfl
  | succ n ih =>
      intro s hclass
      cases hfstep : fStep fp s with
      | running t =>
          have h1 : runFastTraceFuel fp (n + 1) s
              = ((runFastTraceFuel fp n t).1,
                  s.pc :: (runFastTraceFuel fp n t).2) := by
            simp [runFastTraceFuel, hfstep]
          rw [h1] at hclass ⊢
          simp [ih t hclass]
      | halted r t =>
          have h1 : (runFastTraceFuel fp (n + 1) s).1
              = .halted r t := by
            simp [runFastTraceFuel, hfstep]
          rw [h1] at hclass
          simp [fOutcomeClass] at hclass
      | fault f t =>
          have h1 : (runFastTraceFuel fp (n + 1) s).1
              = .fault f t := by
            simp [runFastTraceFuel, hfstep]
          rw [h1] at hclass
          simp [fOutcomeClass] at hclass
/-- Fast halted/faulted execution's last trace pc
    is its outcome pc. -/
theorem runFastTraceFuel_getLast?_of_ne_running
    {fp : FProg} :
    ∀ (n : Nat) (s : FState),
      fOutcomeClass (runFastTraceFuel fp n s).1
        ≠ .running →
      (runFastTraceFuel fp n s).2.getLast?
        = some (fOutcomeStatePc
            (runFastTraceFuel fp n s).1) := by
  intro n
  induction n with
  | zero =>
      intro s hclass
      simp [runFastTraceFuel, fOutcomeClass] at hclass
  | succ n ih =>
      intro s hclass
      cases hfstep : fStep fp s with
      | running t =>
          have h1 : runFastTraceFuel fp (n + 1) s
              = ((runFastTraceFuel fp n t).1,
                  s.pc :: (runFastTraceFuel fp n t).2) := by
            simp [runFastTraceFuel, hfstep]
          rw [h1] at hclass ⊢
          rw [List.getLast?_cons, ih t hclass]
          rfl
      | halted r t =>
          have h1 : runFastTraceFuel fp (n + 1) s
              = (.halted r t, [s.pc]) := by
            simp [runFastTraceFuel, hfstep]
          have hpc : t.pc = s.pc := by
            have h2 := fStep_pc_of_ne_running
              (fp := fp) (s := s) (by
                rw [hfstep]; simp [fOutcomeClass])
            rw [hfstep] at h2
            exact h2
          rw [h1]
          simp [hpc, fOutcomeStatePc]
      | fault f t =>
          have h1 : runFastTraceFuel fp (n + 1) s
              = (.fault f t, [s.pc]) := by
            simp [runFastTraceFuel, hfstep]
          have hpc : t.pc = s.pc := by
            have h2 := fStep_pc_of_ne_running
              (fp := fp) (s := s) (by
                rw [hfstep]; simp [fOutcomeClass])
            rw [hfstep] at h2
            exact h2
          rw [h1]
          simp [hpc, fOutcomeStatePc]
/-- A fast trace pc at or past the slot count is
    the pcOutOfText fault pc, in a state at that
    pc. In particular the guard pc `fp.slotCount`
    can occur in a fast trace only as that fault. -/
theorem mem_runFastTraceFuel_none_fault {fp : FProg} :
    ∀ (n : Nat) (s : FState) (pc : Nat),
      pc ∈ (runFastTraceFuel fp n s).2 →
      ¬ pc < fp.slotCount →
      ∃ s', (runFastTraceFuel fp n s).1
          = .fault (.pcOutOfText pc) s'
        ∧ s'.pc = pc := by
  intro n
  induction n with
  | zero =>
      intro s pc hmem _
      simp [runFastTraceFuel] at hmem
  | succ n ih =>
      intro s pc hmem hlt
      cases hfstep : fStep fp s with
      | running t =>
          have h1 : runFastTraceFuel fp (n + 1) s
              = ((runFastTraceFuel fp n t).1,
                  s.pc :: (runFastTraceFuel fp n t).2) := by
            simp [runFastTraceFuel, hfstep]
          rw [h1] at hmem ⊢
          rcases List.mem_cons.mp hmem with heq | htail
          · exfalso
            have hfault : fStep fp s
                = .fault (.pcOutOfText s.pc) s := by
              unfold fStep
              rw [fInsnAt_none (by omega)]
            rw [hfstep] at hfault
            simp at hfault
          · obtain ⟨s'', hrun, hpc⟩ := ih t pc htail hlt
            exact ⟨s'', hrun, hpc⟩
      | halted r t =>
          have h1 : runFastTraceFuel fp (n + 1) s
              = (.halted r t, [s.pc]) := by
            simp [runFastTraceFuel, hfstep]
          rw [h1] at hmem
          rcases List.mem_cons.mp hmem with heq | htail
          · exfalso
            have hfault : fStep fp s
                = .fault (.pcOutOfText s.pc) s := by
              unfold fStep
              rw [fInsnAt_none (by omega)]
            rw [hfstep] at hfault
            simp at hfault
          · cases htail
      | fault f t =>
          have h1 : runFastTraceFuel fp (n + 1) s
              = (.fault f t, [s.pc]) := by
            simp [runFastTraceFuel, hfstep]
          rw [h1] at hmem ⊢
          rcases List.mem_cons.mp hmem with heq | htail
          · have hfault : fStep fp s
                = .fault (.pcOutOfText s.pc) s := by
              unfold fStep
              rw [fInsnAt_none (by omega)]
            rw [hfstep] at hfault
            injection hfault with hf hs
            exact ⟨t, by simp [hf, heq],
              by rw [hs, heq]⟩
          · cases htail
/-- Fast trace pc bound: every pc in a fast trace
    is below the slot count, or is the final
    pcOutOfText fault pc at or past it. There is
    no unconditional slot-count bound on trace
    pcs: a jump or call out of the text puts its
    target pc in the trace as the fault pc. -/
theorem mem_runFastTraceFuel_lt_or_pcOutOfText
    {fp : FProg} {n : Nat} {s : FState} {pc : Nat}
    (hmem : pc ∈ (runFastTraceFuel fp n s).2) :
    pc < fp.slotCount
      ∨ (∃ s', (runFastTraceFuel fp n s).1
            = .fault (.pcOutOfText pc) s'
          ∧ s'.pc = pc
          ∧ (runFastTraceFuel fp n s).2.getLast?
              = some pc) := by
  by_cases hlt : pc < fp.slotCount
  · exact Or.inl hlt
  · obtain ⟨s', hrun, hpc⟩ :=
      mem_runFastTraceFuel_none_fault n s pc hmem hlt
    refine Or.inr ⟨s', hrun, hpc, ?_⟩
    have hlast :=
      runFastTraceFuel_getLast?_of_ne_running n s (by
        rw [hrun]; simp [fOutcomeClass])
    rw [hrun] at hlast
    simpa [fOutcomeStatePc, hpc] using hlast
/-- Related fast/semantics outcomes carry states
    at the same pc, in all three classes. -/
theorem absOutcomeSim_outcomePc {o : FOutcome}
    {a : Outcome} (hsim : AbsOutcomeSim o a) :
    fOutcomeStatePc o = outcomeStatePc a := by
  cases o with
  | running s =>
      cases a with
      | running a =>
          obtain ⟨-, rfl⟩ := hsim; rfl
      | halted r a => simp [AbsOutcomeSim] at hsim
      | fault f a => simp [AbsOutcomeSim] at hsim
  | halted r s =>
      cases a with
      | running a => simp [AbsOutcomeSim] at hsim
      | halted r' a =>
          obtain ⟨-, rfl⟩ := hsim; rfl
      | fault f a => simp [AbsOutcomeSim] at hsim
  | fault f s =>
      cases a with
      | running a => simp [AbsOutcomeSim] at hsim
      | halted r a => simp [AbsOutcomeSim] at hsim
      | fault f' a =>
          obtain ⟨-, rfl⟩ := hsim; rfl

/-- Serialized-entry pc correspondence across the
    fast and whole-program executions at every
    fuel: identical pc traces, identical outcome
    pc, head pc is the entry pc at positive fuel,
    every trace pc is below the slot count or the
    final pcOutOfText fault pc, guard-pc trace
    membership is exactly the guard pcOutOfText
    fault, and a non-fault outcome bounds every
    trace pc below the slot count. The remaining
    slice hypothesis is unchanged: this bounds
    trace pcs against the whole text, it does not
    show a trace stays in a proper slice, and
    whole-program equivalence is not proved. -/
theorem serEntry_pc_trace_correspondence {fp : FProg}
    {imageLen entryPc : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ ∀ n : Nat,
          (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).2
            = traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries ix
                  prog)
          ∧ fOutcomeStatePc
              (runFastTraceFuel fp n
                (serFastEntry imageLen entryPc entries ix
                  prog)).1
            = outcomeStatePc
                (runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
          ∧ (0 < n →
              (runFastTraceFuel fp n
                  (serFastEntry imageLen entryPc entries
                    ix prog)).2.head?
                = some entryPc
              ∧ (traceFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)).head?
                = some entryPc)
          ∧ (∀ pc,
              pc ∈ (runFastTraceFuel fp n
                  (serFastEntry imageLen entryPc entries
                    ix prog)).2 →
              pc < fp.slotCount
                ∨ (∃ s',
                    (runFastTraceFuel fp n
                        (serFastEntry imageLen entryPc
                          entries ix prog)).1
                      = .fault (.pcOutOfText pc) s'
                    ∧ s'.pc = pc
                    ∧ (runFastTraceFuel fp n
                        (serFastEntry imageLen entryPc
                          entries ix prog)).2.getLast?
                      = some pc))
          ∧ (fp.slotCount ∈ traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries ix
                  prog)
              ↔ ∃ s', runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                = .fault (.pcOutOfText fp.slotCount) s')
          ∧ (outcomeClass
                (runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog))
              ≠ .fault →
              ∀ pc,
                pc ∈ (runFastTraceFuel fp n
                    (serFastEntry imageLen entryPc entries
                      ix prog)).2 →
                pc < fp.slotCount) := by
  obtain ⟨hdeser, hcorr⟩ :=
    serEntry_execution_absSim hbound hWF hcount hix hprog
  refine ⟨hdeser, fun n => ?_⟩
  obtain ⟨hsim, htrace⟩ := hcorr n
  refine ⟨htrace, absOutcomeSim_outcomePc hsim,
    fun hn => ⟨?_, ?_⟩,
    fun pc hmem =>
      mem_runFastTraceFuel_lt_or_pcOutOfText hmem,
    ?_, ?_⟩
  · have h := runFastTraceFuel_head? (fp := fp) hn
      (serFastEntry imageLen entryPc entries ix prog)
    exact h
  · have h := traceFuel_head? (prog := absProg fp) hn
      (serAbsEntry imageLen entryPc entries ix prog)
    exact h
  · have hnone : (absProg fp).insnAt fp.slotCount
        = none := by
      simp [absProg, fInsnAt]
    constructor
    · intro hmem
      exact (runFuel_pcOutOfText_iff).mpr ⟨hmem, hnone⟩
    · intro hfault
      exact ((runFuel_pcOutOfText_iff).mp hfault).1
  · intro hclass pc hmem
    rcases mem_runFastTraceFuel_lt_or_pcOutOfText hmem
      with hlt | ⟨s', hrun, -, -⟩
    · exact hlt
    · exfalso
      apply hclass
      have hclassEq := absOutcomeSim_class hsim
      rw [hrun] at hclassEq
      simp [fOutcomeClass] at hclassEq
      exact hclassEq.symm
/-- Whole-text slice pc correspondence with the
    guard hypothesis discharged by a non-fault
    outcome: fast, whole-text-slice and
    whole-program executions share the pc trace
    and the outcome pc, every trace pc is below
    the slot count, and the head pc is the entry
    pc at positive fuel. A faulting execution is
    covered only under guard avoidance
    (`serEntry_wholeSlice_outcome_trace_of_guard_not_mem`);
    equivalence for all inputs is not proved. -/
theorem serEntry_wholeSlice_pc_of_class_ne_fault
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hclass :
      outcomeClass
          (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog))
        ≠ .fault) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).2
          = traceFuel
              (progOfSlice 0
                (fpSliceSlots fp 0 (fp.slotCount + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ traceFuel
              (progOfSlice 0
                (fpSliceSlots fp 0 (fp.slotCount + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
          = traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fOutcomeStatePc
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeStatePc
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries ix
                  prog))
      ∧ outcomeStatePc
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries ix
                  prog))
          = outcomeStatePc
              (runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries ix
                  prog))
      ∧ (∀ pc,
          pc ∈ (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).2 →
          pc < fp.slotCount)
      ∧ (0 < n →
          (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).2.head?
            = some entryPc) := by
  obtain ⟨hdeser, -, htraceSlice, -⟩ :=
    serEntry_wholeSlice_outcome_trace_of_class_ne_fault
      hbound hWF hcount hix hprog hclass
  obtain ⟨-, hcorr⟩ :=
    serEntry_pc_trace_correspondence hbound hWF hcount
      hix hprog
  obtain ⟨htraceFast, hpcFast, hhead, -, -, hlt⟩ :=
    hcorr n
  have hguard : fp.slotCount ∉
      traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix prog) :=
    wholeSlice_guard_not_mem_of_class_ne_fault hclass
  have hagree : AgreeUpTo (absProg fp)
      (progOfSlice 0
        (fpSliceSlots fp 0 (fp.slotCount + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) n
      (serAbsEntry imageLen entryPc entries ix prog) :=
    (wholeSlice_agreeUpTo_iff_guard_not_mem n _).mpr
      hguard
  have houtcome : runFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix prog)
      = runFuel
          (progOfSlice 0
            (fpSliceSlots fp 0 (fp.slotCount + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) n
          (serAbsEntry imageLen entryPc entries ix
            prog) :=
    runFuel_congr_of_agreeUpTo (p := absProg fp)
      (q := progOfSlice 0
        (fpSliceSlots fp 0 (fp.slotCount + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) rfl rfl rfl n _ hagree
  refine ⟨hdeser, ?_, htraceSlice, ?_, ?_,
    hlt hclass, fun hn => (hhead hn).1⟩
  · rw [htraceFast, htraceSlice]
  · rw [hpcFast, houtcome]
  · rw [houtcome]


/- Guard discharge past the non-fault case. The
   previous legs left a faulting whole-text execution
   needing guard avoidance as a trace hypothesis, and
   discharged it only when the outcome class is not
   fault. Guard membership is exactly the guard
   pcOutOfText fault, so the hypothesis is discharged
   by every other outcome, faulting ones included:
   guard avoidance holds iff the outcome is not the
   guard fault (`wholeSlice_guard_not_mem_iff_ne_guard_fault`),
   in particular for a fault with any other fault
   value. The whole-text slice itself can never
   produce the guard fault, because it decodes an
   instruction at the guard pc
   (`wholeSlice_runFuel_ne_guard_fault`), so the
   composed serialized-entry correspondence for the
   whole-text slice holds iff the whole-program
   outcome is not the guard fault: that one outcome
   is the exact and only exception, and no trace
   hypothesis remains for any other outcome. Guard
   avoidance also splits across an arbitrary running
   checkpoint chain: the chain prefix trace avoids
   the guard pc outright (every segment ends
   running), and guard membership in the whole
   fast trace is exactly guard membership in the
   continuation trace from the chain end
   (`runningCheckpoints_guard_mem_iff`), so a
   chunked decide only has to discharge the
   continuation. What remains assumed is unchanged
   for a proper slice: trace pcs in the
   `fpSlice_agreeAt_iff` agreement set; no theorem
   here shows a trace stays in a proper slice,
   unvisited does not mean unreachable, and
   whole-program equivalence is not proved.
   proof/sbpf_guard_discharge.py kernel-decides the
   census over one hundred one executions. -/

/-- Guard avoidance discharged by any outcome other
    than the guard fault: if the whole-program
    outcome at fuel `n` is not the guard pcOutOfText
    fault, the guard pc is not in the trace. This
    covers faulting outcomes the non-fault discharge
    (`wholeSlice_guard_not_mem_of_class_ne_fault`)
    did not: a fault at any other pc, or with any
    other fault value, still avoids the guard pc. -/
theorem wholeSlice_guard_not_mem_of_ne_guard_fault
    {fp : FProg} {n : Nat} {s : State}
    (hne : ¬ ∃ s', runFuel (absProg fp) n s
        = .fault (.pcOutOfText fp.slotCount) s') :
    fp.slotCount ∉ traceFuel (absProg fp) n s :=
  fun hmem => hne (guard_mem_trace_fault n s hmem)

/-- Guard avoidance is exactly the outcome not
    being the guard fault: the remaining whole-text
    trace hypothesis and the outcome condition lose
    and gain nothing against each other. -/
theorem wholeSlice_guard_not_mem_iff_ne_guard_fault
    {fp : FProg} {n : Nat} {s : State} :
    fp.slotCount ∉ traceFuel (absProg fp) n s
      ↔ ¬ ∃ s', runFuel (absProg fp) n s
          = .fault (.pcOutOfText fp.slotCount) s' := by
  constructor
  · intro hguard hfault
    obtain ⟨s', hrun⟩ := hfault
    exact hguard
      ((runFuel_pcOutOfText_iff).mp ⟨s', hrun⟩).1
  · exact wholeSlice_guard_not_mem_of_ne_guard_fault

/-- Fault-case form: an outcome faulting with any
    fault value other than the guard pcOutOfText
    fault avoids the guard pc. -/
theorem wholeSlice_guard_not_mem_of_fault_ne
    {fp : FProg} {n : Nat} {s s' : State} {f : Fault}
    (hrun : runFuel (absProg fp) n s = .fault f s')
    (hf : f ≠ .pcOutOfText fp.slotCount) :
    fp.slotCount ∉ traceFuel (absProg fp) n s :=
  wholeSlice_guard_not_mem_of_ne_guard_fault
    (fun ⟨s'', hguard⟩ => by
      rw [hrun] at hguard
      injection hguard with hf' _hs
      exact hf hf')

/-- Fast-layer guard avoidance discharged by any
    outcome other than the guard fault. -/
theorem runFastTraceFuel_guard_not_mem_of_ne_guard_fault
    {fp : FProg} {n : Nat} {s : FState}
    (hne : ¬ ∃ s', (runFastTraceFuel fp n s).1
        = .fault (.pcOutOfText fp.slotCount) s') :
    fp.slotCount ∉ (runFastTraceFuel fp n s).2 :=
  fun hmem => hne (by
    obtain ⟨s', hrun, -⟩ :=
      mem_runFastTraceFuel_none_fault n s fp.slotCount
        hmem (by omega)
    exact ⟨s', hrun⟩)

/-- A fast pcOutOfText fault outcome identifies its
    pc in the trace: that pc occurs in the trace and
    the fault state is at it. Fast counterpart of
    the membership half of `runFuel_pcOutOfText_spec`. -/
theorem runFastTraceFuel_pcOutOfText_mem
    {fp : FProg} : ∀ (n : Nat) (s s' : FState)
      (pc : Nat),
      (runFastTraceFuel fp n s).1
        = .fault (.pcOutOfText pc) s' →
      pc ∈ (runFastTraceFuel fp n s).2 ∧ s'.pc = pc := by
  intro n
  induction n with
  | zero =>
      intro s s' pc hrun
      simp [runFastTraceFuel] at hrun
  | succ n ih =>
      intro s s' pc hrun
      cases hfstep : fStep fp s with
      | running t =>
          have h1 : runFastTraceFuel fp (n + 1) s
              = ((runFastTraceFuel fp n t).1,
                  s.pc :: (runFastTraceFuel fp n t).2) := by
            simp [runFastTraceFuel, hfstep]
          rw [h1] at hrun ⊢
          obtain ⟨hmem, hpc⟩ := ih t s' pc hrun
          exact ⟨List.mem_cons_of_mem s.pc hmem, hpc⟩
      | halted r t =>
          have h1 : (runFastTraceFuel fp (n + 1) s).1
              = .halted r t := by
            simp [runFastTraceFuel, hfstep]
          rw [h1] at hrun
          simp at hrun
      | fault f t =>
          have h1 : runFastTraceFuel fp (n + 1) s
              = (.fault f t, [s.pc]) := by
            simp [runFastTraceFuel, hfstep]
          rw [h1] at hrun ⊢
          injection hrun with hf hs
          subst hf; subst hs
          have htpc : t.pc = s.pc := by
            have h2 := fStep_pc_of_ne_running
              (fp := fp) (s := s) (by
                rw [hfstep]; simp [fOutcomeClass])
            rw [hfstep] at h2
            exact h2
          by_cases hpc : s.pc = pc
          · exact ⟨by simp [hpc], htpc.trans hpc⟩
          · exfalso
            have hnone : fInsnAt fp s.pc = none ∨
                pc = s.pc := by
              cases hinsn : fInsnAt fp s.pc with
              | none => exact Or.inl rfl
              | some insn =>
                  exfalso
                  cases insn <;>
                    simp [fStep, hinsn, fLoadStep,
                      fStoreStep, fSyscallStep,
                      fCallTo] at hfstep <;>
                    (try split at hfstep) <;>
                    (try split at hfstep) <;>
                    (try split at hfstep) <;>
                    (try split at hfstep) <;>
                    cases hfstep
            rcases hnone with hnone | hpc'
            · have hfault : fStep fp s
                  = .fault (.pcOutOfText s.pc) s := by
                unfold fStep; rw [hnone]
              rw [hfstep] at hfault
              injection hfault with hf' _hs
              injection hf' with hpc'
              exact hpc hpc'.symm
            · exact hpc hpc'.symm

/-- Guard avoidance across an arbitrary running
    checkpoint chain: the chain prefix trace avoids
    the guard pc outright, and for every continuation
    fuel, guard membership in the whole fast trace is
    exactly guard membership in the continuation
    trace from the chain end. A chunked decide
    therefore discharges guard avoidance segment by
    segment: the running segments contribute nothing,
    only the continuation can reach the guard pc, and
    it does so exactly when it ends in the guard
    fault. -/
theorem runningCheckpoints_guard_mem_iff
    {fp : FProg} {s send : FState} {ms : List Nat}
    (hchain : RunningCheckpoints fp s ms send)
    (k : Nat) :
    fp.slotCount ∉ (runFastTraceFuel fp ms.sum s).2
      ∧ (fp.slotCount
            ∈ (runFastTraceFuel fp (ms.sum + k) s).2
          ↔ fp.slotCount
            ∈ (runFastTraceFuel fp k send).2) := by
  have hwhole := runFastTraceFuel_runningCheckpoints_outcome
    hchain k
  have hprefix : (runFastTraceFuel fp ms.sum s).1
      = .running send := by
    have h := runFastTraceFuel_runningCheckpoints_outcome
      hchain 0
    rwa [Nat.add_zero] at h
  refine ⟨?_, ?_⟩
  · apply runFastTraceFuel_guard_not_mem_of_ne_guard_fault
    rintro ⟨s', hrun⟩
    rw [hprefix] at hrun
    simp at hrun
  · constructor
    · intro hmem
      obtain ⟨s', hrun, -⟩ :=
        mem_runFastTraceFuel_none_fault (ms.sum + k) s
          fp.slotCount hmem (by omega)
      rw [hwhole] at hrun
      exact (runFastTraceFuel_pcOutOfText_mem k send s'
        fp.slotCount hrun).1
    · intro hmem
      obtain ⟨s', hrun, -⟩ :=
        mem_runFastTraceFuel_none_fault k send
          fp.slotCount hmem (by omega)
      rw [← hwhole] at hrun
      exact (runFastTraceFuel_pcOutOfText_mem
        (ms.sum + k) s s' fp.slotCount hrun).1

/-- The whole-text slice has an instruction at the
    guard pc: it decodes its guard slot there. -/
theorem wholeSlice_insnAt_guard_ne_none {fp : FProg} :
    (progOfSlice 0
        (fpSliceSlots fp 0 (fp.slotCount + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen).insnAt fp.slotCount ≠ none := by
  have hslot1 := fpSliceSlots_get
    (fp := fp) (base := 0) (len := fp.slotCount + 1)
    (i := fp.slotCount) (by omega)
  simp [progOfSlice, hslot1]

/-- The whole-text slice can never produce the guard
    fault, at any fuel from any state: a pcOutOfText
    fault at the guard pc would need no instruction
    there, and the slice decodes its guard slot. The
    guard fault is therefore a genuine divergence
    between slice and whole program, not a case the
    correspondence statement could be extended over. -/
theorem wholeSlice_runFuel_ne_guard_fault {fp : FProg}
    (n : Nat) (s s' : State) :
    runFuel
        (progOfSlice 0
          (fpSliceSlots fp 0 (fp.slotCount + 1))
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) n s
      ≠ .fault (.pcOutOfText fp.slotCount) s' :=
  fun hrun => wholeSlice_insnAt_guard_ne_none
    (runFuel_pcOutOfText_spec n s s' fp.slotCount
      hrun).2.1

/-- Whole-text slice composed at the discharged
    guard hypothesis: for a well-formed serialized
    entry under the destination bound whose
    whole-program outcome at fuel `n` is not the
    guard pcOutOfText fault, the fast, whole-text
    slice and whole-program executions share outcome
    class, pc trace and sol_log_ sequence, the slice
    and whole-program outcomes are equal outright,
    and the guard pc is not in the trace. Every
    faulting outcome except the guard fault itself
    is covered; no trace hypothesis remains. -/
theorem serEntry_wholeSlice_outcome_trace_of_ne_guard_fault
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hne : ¬ ∃ s', runFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix prog)
        = .fault (.pcOutOfText fp.slotCount) s') :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ fOutcomeClass
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeClass
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ traceFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fOutcomeLogs
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeLogs
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ runFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fp.slotCount ∉ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) := by
  have hguard : fp.slotCount ∉
      traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) :=
    wholeSlice_guard_not_mem_of_ne_guard_fault hne
  obtain ⟨hdeser, hclass, htrace, hlogs⟩ :=
    serEntry_wholeSlice_outcome_trace_of_guard_not_mem
      hbound hWF hcount hix hprog hguard
  have hagree : AgreeUpTo (absProg fp)
      (progOfSlice 0
        (fpSliceSlots fp 0 (fp.slotCount + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) n
      (serAbsEntry imageLen entryPc entries ix prog) :=
    (wholeSlice_agreeUpTo_iff_guard_not_mem n _).mpr
      hguard
  have houtcome : runFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix prog)
      = runFuel
          (progOfSlice 0
            (fpSliceSlots fp 0 (fp.slotCount + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) n
          (serAbsEntry imageLen entryPc entries ix
            prog) :=
    runFuel_congr_of_agreeUpTo (p := absProg fp)
      (q := progOfSlice 0
        (fpSliceSlots fp 0 (fp.slotCount + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) rfl rfl rfl n _ hagree
  exact ⟨hdeser, hclass, htrace, hlogs,
    houtcome.symm, hguard⟩

/-- The composed whole-text correspondence holds iff
    the whole-program outcome is not the guard
    fault: the guard fault is the exact and only
    exception. Forward, outcome equality would make
    the slice produce the guard fault, which
    `wholeSlice_runFuel_ne_guard_fault` rules out;
    backward is the discharged statement above.
    Equivalence for all inputs is still not proved:
    this characterizes the whole-text slice against
    the whole program, not the model against the
    ELF. -/
theorem serEntry_wholeSlice_outcome_trace_iff_ne_guard_fault
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    (deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ fOutcomeClass
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeClass
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ traceFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fOutcomeLogs
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeLogs
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ runFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fp.slotCount ∉ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog))
      ↔ ¬ ∃ s', runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
          = .fault (.pcOutOfText fp.slotCount) s' := by
  constructor
  · rintro ⟨-, -, -, -, houtcome, -⟩ ⟨s', hrun⟩
    exact wholeSlice_runFuel_ne_guard_fault n _ s'
      (by rw [houtcome, hrun])
  · intro hne
    exact serEntry_wholeSlice_outcome_trace_of_ne_guard_fault
      hbound hWF hcount hix hprog hne

/-- Whole-text slice pc correspondence with the
    guard hypothesis discharged by any outcome other
    than the guard fault, faulting outcomes included:
    fast, whole-text-slice and whole-program
    executions share the pc trace and the outcome pc,
    the guard pc is not in the trace, every trace pc
    is below the slot count or is the final
    pcOutOfText fault pc (a fault past the guard
    slot is covered, unlike the non-fault statement),
    and the head pc is the entry pc at positive
    fuel. -/
theorem serEntry_wholeSlice_pc_of_ne_guard_fault
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hne : ¬ ∃ s', runFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix prog)
        = .fault (.pcOutOfText fp.slotCount) s') :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).2
          = traceFuel
              (progOfSlice 0
                (fpSliceSlots fp 0 (fp.slotCount + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ traceFuel
              (progOfSlice 0
                (fpSliceSlots fp 0 (fp.slotCount + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
          = traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fOutcomeStatePc
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeStatePc
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries ix
                  prog))
      ∧ outcomeStatePc
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries ix
                  prog))
          = outcomeStatePc
              (runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries ix
                  prog))
      ∧ fp.slotCount ∉ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
      ∧ (∀ pc,
          pc ∈ (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).2 →
          pc < fp.slotCount
            ∨ (∃ s',
                (runFastTraceFuel fp n
                    (serFastEntry imageLen entryPc entries
                      ix prog)).1
                  = .fault (.pcOutOfText pc) s'
                ∧ s'.pc = pc
                ∧ (runFastTraceFuel fp n
                    (serFastEntry imageLen entryPc entries
                      ix prog)).2.getLast?
                  = some pc))
      ∧ (0 < n →
          (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).2.head?
            = some entryPc) := by
  obtain ⟨hdeser, -, htraceSlice, -, houtcome,
      hguard⟩ :=
    serEntry_wholeSlice_outcome_trace_of_ne_guard_fault
      hbound hWF hcount hix hprog hne
  obtain ⟨-, hcorr⟩ :=
    serEntry_pc_trace_correspondence hbound hWF hcount
      hix hprog
  obtain ⟨htraceFast, hpcFast, hhead, hboundPc, -, -⟩ :=
    hcorr n
  refine ⟨hdeser, ?_, htraceSlice, ?_, ?_, hguard,
    hboundPc, fun hn => (hhead hn).1⟩
  · rw [htraceFast, htraceSlice]
  · rw [hpcFast, houtcome]
  · rw [houtcome]

/-- Checkpoint form of the discharged whole-text
    correspondence: an arbitrary fast checkpoint
    chain from the serialized entry, with a
    continuation from the chain end whose outcome is
    not the guard fault, composes at total fuel
    `ms.sum + k` with no trace hypothesis. The chain
    prefix and the continuation both avoid the guard
    pc, the whole trace avoids it, and the fast,
    whole-text-slice and whole-program executions
    share outcome class, pc trace and sol_log_
    sequence with slice and whole-program outcomes
    equal outright. Only the continuation outcome
    has to be checked: the running chain segments
    discharge themselves. -/
theorem serEntry_wholeSlice_checkpoint_of_continuation_ne_guard_fault
    {fp : FProg}
    {imageLen entryPc k : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    {send : FState} {ms : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hchain : RunningCheckpoints fp
      (serFastEntry imageLen entryPc entries ix prog)
      ms send)
    (hne : ¬ ∃ s', (runFastTraceFuel fp k send).1
        = .fault (.pcOutOfText fp.slotCount) s') :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ fp.slotCount ∉
          (runFastTraceFuel fp ms.sum
            (serFastEntry imageLen entryPc entries ix
              prog)).2
      ∧ fp.slotCount ∉ (runFastTraceFuel fp k send).2
      ∧ fp.slotCount ∉ traceFuel (absProg fp)
          (ms.sum + k)
          (serAbsEntry imageLen entryPc entries ix
            prog)
      ∧ fOutcomeClass
            (runFastTraceFuel fp (ms.sum + k)
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeClass
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) (ms.sum + k)
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ traceFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) (ms.sum + k)
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = traceFuel (absProg fp) (ms.sum + k)
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fOutcomeLogs
            (runFastTraceFuel fp (ms.sum + k)
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeLogs
              (runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) (ms.sum + k)
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ runFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) (ms.sum + k)
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = runFuel (absProg fp) (ms.sum + k)
              (serAbsEntry imageLen entryPc entries ix
                prog) := by
  have hwholeNe : ¬ ∃ s', runFuel (absProg fp)
        (ms.sum + k)
        (serAbsEntry imageLen entryPc entries ix prog)
        = .fault (.pcOutOfText fp.slotCount) s' := by
    rintro ⟨a', hrun⟩
    obtain ⟨s', hfast, -⟩ :=
      (absSim_runFuel_fault_iff hbound
        (absSim_serEntry imageLen entryPc entries ix
          prog)).mpr hrun
    have hcont :=
      runFastTraceFuel_runningCheckpoints_outcome
        hchain k
    rw [hcont] at hfast
    exact hne ⟨s', hfast⟩
  obtain ⟨hdeser, hclass, htrace, hlogs, houtcome,
      hguard⟩ :=
    serEntry_wholeSlice_outcome_trace_of_ne_guard_fault
      hbound hWF hcount hix hprog hwholeNe
  obtain ⟨hprefix, -⟩ :=
    runningCheckpoints_guard_mem_iff hchain k
  exact ⟨hdeser, hprefix,
    runFastTraceFuel_guard_not_mem_of_ne_guard_fault
      hne,
    hguard, hclass, htrace, hlogs, houtcome⟩

/- Fault characterization: what a fault outcome is, exactly,
   in both layers and across every composition the earlier
   legs built. A fault is the terminal `.fault` class and
   nothing else (`outcome_fault_boundary` /
   `fOutcome_fault_boundary`: non-fault is exactly running
   or halted), its kind is exactly one of the twelve
   `Fault` constructors (`faultTag_cases`, tag below 12 and
   each tag value iff that constructor form, so kinds are
   exhaustive and mutually exclusive), and the faulting
   step itself changes no state at all
   (`step_fault_state_eq` / `fStep_fault_state_eq`: the
   fault outcome carries the pre-step state, pc, logs,
   registers and memory included). Every faulting execution
   therefore decomposes at its last step
   (`runFuel_fault_last_step` /
   `runFastTraceFuel_fault_last_step`: a running prefix,
   then one faulting step from the state the fault
   carries, trace length one past the prefix, last trace
   pc the fault pc). Across a fuel split a fault is in
   exactly one segment (`runFuel_fault_append_iff` /
   `runFastTraceFuel_fault_append_iff`) and once reached
   it is stable under any extra fuel, outcome, trace, pc
   and logs unchanged (`runFuel_fault_stable` /
   `runFastTraceFuel_fault_stable`); across an arbitrary
   running checkpoint chain the whole run faults iff the
   continuation faults, with the same fault and state and
   the chain trace as a prefix
   (`runningCheckpoints_fault_iff`). Abstraction preserves
   the fault value and the fault state up to `absState`,
   with pc, trace and logs identical
   (`absOutcomeSim_fault_characterization`,
   `absSim_fault_trace_log`). At the serialized entry the
   fast, whole-program and whole-text-slice executions
   fault together with the same fault value, trace and
   logs, with the guard pcOutOfText fault the exact and
   only exception: there the fast and whole-program
   executions fault at the guard pc, which is in the
   trace, and the slice provably does not produce that
   outcome (`serEntry_wholeSlice_fault_characterization`,
   composing the guard discharge); the checkpoint form
   needs only the continuation fault checked
   (`serEntry_wholeSlice_checkpoint_fault`). This
   characterizes faults in the model; it does not prove
   the model matches the ELF, the interpreter or Agave on
   any input, unvisited does not mean unreachable, and
   whole-program equivalence is not proved.
   proof/sbpf_fault_char.py kernel-decides the census
   over one hundred four executions. -/

/-- Numeric tag of a fault kind, one per `Fault`
    constructor, in declaration order. -/
def faultTag : Fault → Nat
  | .pcOutOfText _ => 0
  | .unsupportedOpcode _ => 1
  | .unsupportedAlu _ => 2
  | .unsupportedJump _ => 3
  | .unknownSyscall _ => 4
  | .abort => 5
  | .callDepth => 6
  | .badJump => 7
  | .badCallx _ => 8
  | .unmappedRead _ _ => 9
  | .unmappedWrite _ _ => 10
  | .roWrite _ => 11

/-- The fault an outcome carries, if it faults. -/
def outcomeFault : Outcome → Option Fault
  | .fault f _ => some f
  | _ => none

/-- Fast-layer form of `outcomeFault`. -/
def fOutcomeFault : FOutcome → Option Fault
  | .fault f _ => some f
  | _ => none

/-- Fault kinds are exhaustive and exclusive: every
    fault's tag is below 12, and each tag value holds
    iff the fault has exactly that constructor form, so
    no fault is two kinds and none is a thirteenth. -/
theorem faultTag_cases (f : Fault) :
    faultTag f < 12
      ∧ (faultTag f = 0
          ↔ ∃ pc, f = .pcOutOfText pc)
      ∧ (faultTag f = 1
          ↔ ∃ op, f = .unsupportedOpcode op)
      ∧ (faultTag f = 2
          ↔ ∃ code, f = .unsupportedAlu code)
      ∧ (faultTag f = 3
          ↔ ∃ code, f = .unsupportedJump code)
      ∧ (faultTag f = 4
          ↔ ∃ hash, f = .unknownSyscall hash)
      ∧ (faultTag f = 5 ↔ f = .abort)
      ∧ (faultTag f = 6 ↔ f = .callDepth)
      ∧ (faultTag f = 7 ↔ f = .badJump)
      ∧ (faultTag f = 8
          ↔ ∃ target, f = .badCallx target)
      ∧ (faultTag f = 9
          ↔ ∃ addr size, f = .unmappedRead addr size)
      ∧ (faultTag f = 10
          ↔ ∃ addr size, f = .unmappedWrite addr size)
      ∧ (faultTag f = 11
          ↔ ∃ addr, f = .roWrite addr) := by
  cases f <;> simp [faultTag]

/-- Exact fault boundary for semantics outcomes: the
    fault class, a carried fault value, and the fault
    form are the same thing, with the outcome pc and
    logs read off the fault state; non-fault is exactly
    running or halted, no fourth case. -/
theorem outcome_fault_boundary (o : Outcome) :
    (outcomeClass o = .fault
        ↔ ∃ f s, o = .fault f s
            ∧ outcomeFault o = some f
            ∧ outcomeStatePc o = s.pc
            ∧ outcomeLogs o = s.logs)
      ∧ (outcomeClass o ≠ .fault
          ↔ (∃ s, o = .running s)
            ∨ (∃ r s, o = .halted r s)) := by
  constructor
  · constructor
    · intro h
      obtain ⟨f, s, hs⟩ :=
        (outcome_classification o).2.2.mp h
      exact ⟨f, s, hs, by rw [hs]; rfl,
        by rw [hs]; rfl, by rw [hs]; rfl⟩
    · rintro ⟨f, s, hs, -, -, -⟩
      rw [hs]
      rfl
  · constructor
    · intro h
      cases o with
      | running s => exact Or.inl ⟨s, rfl⟩
      | halted r s => exact Or.inr ⟨r, s, rfl⟩
      | fault f s => exact absurd rfl h
    · rintro (⟨s, hs⟩ | ⟨r, s, hs⟩) <;> rw [hs] <;>
        simp [outcomeClass]

/-- Exact fault boundary for fast outcomes, same
    reading. -/
theorem fOutcome_fault_boundary (o : FOutcome) :
    (fOutcomeClass o = .fault
        ↔ ∃ f s, o = .fault f s
            ∧ fOutcomeFault o = some f
            ∧ fOutcomeStatePc o = s.pc
            ∧ fOutcomeLogs o = s.logs)
      ∧ (fOutcomeClass o ≠ .fault
          ↔ (∃ s, o = .running s)
            ∨ (∃ r s, o = .halted r s)) := by
  constructor
  · constructor
    · intro h
      obtain ⟨f, s, hs⟩ :=
        (fOutcome_classification o).2.2.mp h
      exact ⟨f, s, hs, by rw [hs]; rfl,
        by rw [hs]; rfl, by rw [hs]; rfl⟩
    · rintro ⟨f, s, hs, -, -, -⟩
      rw [hs]
      rfl
  · constructor
    · intro h
      cases o with
      | running s => exact Or.inl ⟨s, rfl⟩
      | halted r s => exact Or.inr ⟨r, s, rfl⟩
      | fault f s => exact absurd rfl h
    · rintro (⟨s, hs⟩ | ⟨r, s, hs⟩) <;> rw [hs] <;>
        simp [fOutcomeClass]

/-- A faulting step changes no state: the fault
    outcome carries the pre-step state exactly, so pc,
    logs, registers, stack, memory and return data at
    the fault are the values before the faulting
    instruction, in every instruction, load, store,
    call and syscall case. -/
theorem step_fault_state_eq {prog : Prog}
    {s s' : State} {f : Fault}
    (h : step prog s = .fault f s') :
    s' = s ∧ s'.pc = s.pc ∧ s'.logs = s.logs := by
  have hload : ∀ (size dst addr : Nat) (f : Fault)
      (s' : State),
      loadStep s size dst addr = .fault f s' → s' = s := by
    intro size dst addr f s' hh
    unfold loadStep at hh
    split at hh
    · cases hh
    · injection hh with _ h2
      exact h2.symm
  have hstore : ∀ (size addr value : Nat) (f : Fault)
      (s' : State),
      storeStep s size addr value = .fault f s' →
      s' = s := by
    intro size addr value f s' hh
    unfold storeStep at hh
    split at hh
    · cases hh
    · split at hh <;> injection hh with _ h2 <;>
        exact h2.symm
  have hsys : ∀ (sys : Syscall) (f : Fault)
      (s' : State),
      syscallStep s sys = .fault f s' → s' = s := by
    intro sys f s' hh
    cases sys <;> unfold syscallStep at hh <;>
      (try dsimp only at hh) <;> (try split at hh) <;>
      (try dsimp only at hh) <;>
      first
        | (cases hh <;> rfl)
  have hcall : ∀ (target : Nat) (f : Fault)
      (s' : State),
      callTo s target = .fault f s' → s' = s := by
    intro target f s' hh
    unfold callTo at hh
    split at hh
    · injection hh with _ h2
      exact h2.symm
    · cases hh
  have hstate : s' = s := by
    cases hinsn : prog.insnAt s.pc with
    | none =>
        unfold step at h
        rw [hinsn] at h
        (try dsimp only at h)
        cases h <;> rfl
    | some insn =>
        cases insn <;> unfold step at h <;>
          rw [hinsn] at h <;> (try dsimp only at h) <;>
          (repeat' split at h) <;> (try dsimp only at h) <;>
          first
            | exact hload _ _ _ _ _ h
            | exact hstore _ _ _ _ _ h
            | exact hsys _ _ _ h
            | exact hcall _ _ _ h
            | (cases h <;> rfl)
  exact ⟨hstate, by rw [hstate], by rw [hstate]⟩

/-- Fast-layer form: a faulting fast step carries the
    pre-step fast state exactly. -/
theorem fStep_fault_state_eq {fp : FProg}
    {s s' : FState} {f : Fault}
    (h : fStep fp s = .fault f s') :
    s' = s ∧ s'.pc = s.pc ∧ s'.logs = s.logs := by
  have hload : ∀ (size dst addr : Nat) (f : Fault)
      (s' : FState),
      fLoadStep s size dst addr = .fault f s' →
      s' = s := by
    intro size dst addr f s' hh
    unfold fLoadStep at hh
    split at hh
    · cases hh
    · injection hh with _ h2
      exact h2.symm
  have hstore : ∀ (size addr value : Nat) (f : Fault)
      (s' : FState),
      fStoreStep s size addr value = .fault f s' →
      s' = s := by
    intro size addr value f s' hh
    unfold fStoreStep at hh
    split at hh
    · cases hh
    · split at hh <;> injection hh with _ h2 <;>
        exact h2.symm
  have hsys : ∀ (sys : Syscall) (f : Fault)
      (s' : FState),
      fSyscallStep s sys = .fault f s' → s' = s := by
    intro sys f s' hh
    cases sys <;> unfold fSyscallStep at hh <;>
      (try dsimp only at hh) <;> (try split at hh) <;>
      (try dsimp only at hh) <;>
      first
        | (cases hh <;> rfl)
  have hcall : ∀ (target : Nat) (f : Fault)
      (s' : FState),
      fCallTo s target = .fault f s' → s' = s := by
    intro target f s' hh
    unfold fCallTo at hh
    split at hh
    · injection hh with _ h2
      exact h2.symm
    · cases hh
  have hstate : s' = s := by
    cases hinsn : fInsnAt fp s.pc with
    | none =>
        unfold fStep at h
        rw [hinsn] at h
        (try dsimp only at h)
        cases h <;> rfl
    | some insn =>
        cases insn <;> unfold fStep at h <;>
          rw [hinsn] at h <;> (try dsimp only at h) <;>
          (repeat' split at h) <;> (try dsimp only at h) <;>
          first
            | exact hload _ _ _ _ _ h
            | exact hstore _ _ _ _ _ h
            | exact hsys _ _ _ h
            | exact hcall _ _ _ h
            | (cases h <;> rfl)
  exact ⟨hstate, by rw [hstate], by rw [hstate]⟩

/-- Last-step decomposition of a faulting execution:
    some running prefix of `m < n` steps reaches the
    state `t` the fault carries, one step from `t`
    faults with `f` leaving `t` unchanged, the trace
    has exactly `m + 1` pcs and its last pc is the
    fault pc `t.pc`. A fault is therefore always
    reached by a single faulting step, never by fuel
    exhaustion. -/
theorem runFuel_fault_last_step {prog : Prog} :
    ∀ {n : Nat} {s s' : State} {f : Fault},
      runFuel prog n s = .fault f s' →
      ∃ m t, m < n
        ∧ runFuel prog m s = .running t
        ∧ step prog t = .fault f s'
        ∧ s' = t
        ∧ (traceFuel prog n s).length = m + 1
        ∧ (traceFuel prog n s).getLast? = some t.pc := by
  intro n
  induction n with
  | zero =>
      intro s s' f h
      simp [runFuel] at h
  | succ n ih =>
      intro s s' f h
      cases hstep : step prog s with
      | running t =>
          have hrun : runFuel prog n t = .fault f s' := by
            have h' := h
            simp only [runFuel, hstep] at h'
            exact h'
          obtain ⟨m, t', hm, hpre, hlast, hs', hlen,
            hget⟩ := ih hrun
          refine ⟨m + 1, t', by omega, ?_, hlast, hs',
            ?_, ?_⟩
          · simp only [runFuel, hstep]
            exact hpre
          · have htrace : traceFuel prog (n + 1) s
                = s.pc :: traceFuel prog n t := by
              simp [traceFuel, hstep]
            rw [htrace, List.length_cons, hlen]
          · have htrace : traceFuel prog (n + 1) s
                = s.pc :: traceFuel prog n t := by
              simp [traceFuel, hstep]
            rw [htrace]
            cases htr : traceFuel prog n t with
            | nil => simp [htr] at hget
            | cons a l =>
                rw [htr] at hget
                exact hget
      | halted r t =>
          simp only [runFuel, hstep] at h
          cases h
      | fault f' t =>
          have h' := h
          simp only [runFuel, hstep] at h'
          injection h' with hf hs'
          have ht : t = s :=
            (step_fault_state_eq hstep).1
          refine ⟨0, t, by omega,
            by simp [runFuel, ht],
            by rw [ht, hstep, hf, hs'],
            hs'.symm, by simp [traceFuel, hstep],
            by simp [traceFuel, hstep, ht]⟩

/-- Fast-layer last-step decomposition, same reading
    over the fast trace. -/
theorem runFastTraceFuel_fault_last_step {fp : FProg} :
    ∀ {n : Nat} {s s' : FState} {f : Fault},
      (runFastTraceFuel fp n s).1 = .fault f s' →
      ∃ m t, m < n
        ∧ (runFastTraceFuel fp m s).1 = .running t
        ∧ fStep fp t = .fault f s'
        ∧ s' = t
        ∧ (runFastTraceFuel fp n s).2.length = m + 1
        ∧ (runFastTraceFuel fp n s).2.getLast?
            = some t.pc := by
  intro n
  induction n with
  | zero =>
      intro s s' f h
      simp [runFastTraceFuel] at h
  | succ n ih =>
      intro s s' f h
      cases hstep : fStep fp s with
      | running t =>
          have hrun : (runFastTraceFuel fp n t).1
              = .fault f s' := by
            have h' := h
            simp only [runFastTraceFuel, hstep] at h'
            exact h'
          obtain ⟨m, t', hm, hpre, hlast, hs', hlen,
            hget⟩ := ih hrun
          have hwhole : runFastTraceFuel fp (n + 1) s
              = ((runFastTraceFuel fp n t).1,
                  s.pc :: (runFastTraceFuel fp n t).2) := by
            simp [runFastTraceFuel, hstep]
          refine ⟨m + 1, t', by omega, ?_, hlast, hs',
            ?_, ?_⟩
          · have hpre' : runFastTraceFuel fp (m + 1) s
                = ((runFastTraceFuel fp m t).1,
                    s.pc :: (runFastTraceFuel fp m t).2) := by
              simp [runFastTraceFuel, hstep]
            rw [hpre']
            exact hpre
          · rw [hwhole]
            simp only [List.length_cons]
            omega
          · rw [hwhole]
            simp only []
            cases htr : (runFastTraceFuel fp n t).2 with
            | nil => simp [htr] at hget
            | cons a l =>
                rw [htr] at hget
                exact hget
      | halted r t =>
          simp only [runFastTraceFuel, hstep] at h
          cases h
      | fault f' t =>
          have h' := h
          simp only [runFastTraceFuel, hstep] at h'
          injection h' with hf hs'
          have ht : t = s :=
            (fStep_fault_state_eq hstep).1
          refine ⟨0, t, by omega,
            by simp [runFastTraceFuel, ht],
            by rw [ht, hstep, hf, hs'],
            hs'.symm, by simp [runFastTraceFuel, hstep],
            by simp [runFastTraceFuel, hstep, ht]⟩

/-- A fault across a fuel split is in exactly one
    segment: the whole `m + n` run faults with `f` in
    `s'` iff the first segment already faults so, or
    it ends running in some `t` and the continuation
    from `t` faults so. No fault is created or lost
    at the split. -/
theorem runFuel_fault_append_iff {prog : Prog}
    {m n : Nat} {s s' : State} {f : Fault} :
    runFuel prog (m + n) s = .fault f s'
      ↔ runFuel prog m s = .fault f s'
        ∨ ∃ t, runFuel prog m s = .running t
            ∧ runFuel prog n t = .fault f s' := by
  rw [runFuel_append]
  cases hfirst : runFuel prog m s with
  | running t =>
      constructor
      · intro h
        exact Or.inr ⟨t, rfl, h⟩
      · rintro (h | ⟨t', ht', h⟩)
        · cases h
        · injection ht' with ht'
          subst ht'
          exact h
  | halted r t =>
      constructor
      · intro h
        cases h
      · rintro (h | ⟨t', ht', -⟩)
        · cases h
        · cases ht'
  | fault f' t =>
      constructor
      · intro h
        injection h with hf hs'
        exact Or.inl (by rw [hf, hs'])
      · rintro (h | ⟨t', ht', -⟩)
        · exact h
        · cases ht'

/-- Fault stability under extra fuel: once a segment
    faults, every larger fuel bound gives the same
    fault outcome, the same trace, and so the same
    fault pc and log sequence. -/
theorem runFuel_fault_stable {prog : Prog}
    {m : Nat} {s s' : State} {f : Fault}
    (h : runFuel prog m s = .fault f s') (k : Nat) :
    runFuel prog (m + k) s = .fault f s'
      ∧ traceFuel prog (m + k) s = traceFuel prog m s
      ∧ outcomeStatePc (runFuel prog (m + k) s) = s'.pc
      ∧ outcomeLogs (runFuel prog (m + k) s)
          = s'.logs := by
  have hwhole : runFuel prog (m + k) s
      = .fault f s' := by
    rw [runFuel_append, h]
  refine ⟨hwhole, ?_, by rw [hwhole]; rfl,
    by rw [hwhole]; rfl⟩
  exact traceFuel_append_terminal m k s (by
    rw [h]
    simp [outcomeClass])

/-- Fast-layer fuel-split fault boundary, same
    reading: the fault is in the first segment or in
    the continuation from its running boundary state,
    exactly one of the two. -/
theorem runFastTraceFuel_fault_append_iff {fp : FProg}
    {m n : Nat} {s s' : FState} {f : Fault} :
    (runFastTraceFuel fp (m + n) s).1 = .fault f s'
      ↔ (runFastTraceFuel fp m s).1 = .fault f s'
        ∨ ∃ t, (runFastTraceFuel fp m s).1
              = .running t
            ∧ (runFastTraceFuel fp n t).1
                = .fault f s' := by
  cases hfirst : (runFastTraceFuel fp m s).1 with
  | running t =>
      have hsplit := runFastTraceFuel_append_running
        fp m n s t hfirst
      constructor
      · intro h
        refine Or.inr ⟨t, rfl, ?_⟩
        rw [hsplit] at h
        exact h
      · rintro (h | ⟨t', ht', h⟩)
        · cases h
        · injection ht' with ht'
          subst ht'
          rw [hsplit]
          exact h
  | halted r t =>
      have hsplit := runFastTraceFuel_append_halted
        fp m n s t r hfirst
      constructor
      · intro h
        rw [hsplit, hfirst] at h
        cases h
      · rintro (h | ⟨t', ht', -⟩)
        · cases h
        · cases ht'
  | fault f' t =>
      have hsplit := runFastTraceFuel_append_fault
        fp m n s t f' hfirst
      constructor
      · intro h
        rw [hsplit, hfirst] at h
        injection h with hf hs'
        exact Or.inl (by rw [hf, hs'])
      · rintro (h | ⟨t', ht', -⟩)
        · rw [hsplit, hfirst]
          exact h
        · cases ht'

/-- Fast fault stability under extra fuel: same
    outcome and same trace at every larger fuel
    bound, so the same fault pc and log sequence. -/
theorem runFastTraceFuel_fault_stable {fp : FProg}
    {m : Nat} {s s' : FState} {f : Fault}
    (h : (runFastTraceFuel fp m s).1 = .fault f s')
    (k : Nat) :
    runFastTraceFuel fp (m + k) s
        = runFastTraceFuel fp m s
      ∧ fOutcomeStatePc
            (runFastTraceFuel fp (m + k) s).1 = s'.pc
      ∧ fOutcomeLogs
            (runFastTraceFuel fp (m + k) s).1
          = s'.logs := by
  have hwhole := runFastTraceFuel_append_fault
    fp m k s s' f h
  refine ⟨hwhole, ?_, ?_⟩ <;> rw [hwhole, h] <;> rfl

/-- Fault across an arbitrary running checkpoint
    chain: the whole `ms.sum + k` run faults with `f`
    in `s'` iff the `k`-fuel continuation from the
    chain end faults so; the chain prefix ends running
    (it contains no fault), its trace of length
    exactly `ms.sum` prefixes the whole trace, and
    the whole fault pc and log sequence are the
    continuation's. -/
theorem runningCheckpoints_fault_iff {fp : FProg}
    {s send s' : FState} {ms : List Nat} {k : Nat}
    {f : Fault}
    (hchain : RunningCheckpoints fp s ms send) :
    ((runFastTraceFuel fp (ms.sum + k) s).1
        = .fault f s'
      ↔ (runFastTraceFuel fp k send).1 = .fault f s')
      ∧ fOutcomeClass
            (runFastTraceFuel fp ms.sum s).1 = .running
      ∧ ∃ pre : List Nat, pre.length = ms.sum
          ∧ (runFastTraceFuel fp (ms.sum + k) s).2
              = pre ++ (runFastTraceFuel fp k send).2
      ∧ fOutcomeLogs
            (runFastTraceFuel fp (ms.sum + k) s).1
          = fOutcomeLogs
              (runFastTraceFuel fp k send).1
      ∧ fOutcomeStatePc
            (runFastTraceFuel fp (ms.sum + k) s).1
          = fOutcomeStatePc
              (runFastTraceFuel fp k send).1 := by
  obtain ⟨pre, hlen, hwhole⟩ :=
    runFastTraceFuel_runningCheckpoints hchain k
  have houtcome :=
    runFastTraceFuel_runningCheckpoints_outcome
      hchain k
  exact ⟨by rw [houtcome],
    (runningCheckpoints_classification hchain).1,
    pre, hlen, by rw [hwhole], by rw [houtcome],
    by rw [houtcome]⟩

/-- Fault reading of the outcome simulation relation:
    a related fast fault is a semantics fault with the
    same fault value in the abstracted state, and a
    related semantics fault comes from a fast fault
    with the same value abstracting to its state; pc
    and log sequence agree in all classes. -/
theorem absOutcomeSim_fault_characterization
    {o : FOutcome} {a : Outcome}
    (h : AbsOutcomeSim o a) :
    (∀ (f : Fault) (s : FState), o = .fault f s →
        a = .fault f (absState s))
      ∧ (∀ (f : Fault) (t : State), a = .fault f t →
          ∃ s, o = .fault f s ∧ t = absState s)
      ∧ fOutcomeStatePc o = outcomeStatePc a
      ∧ fOutcomeLogs o = outcomeLogs a := by
  obtain ⟨rfl, -⟩ := absOutcomeSim_iff.mp h
  refine ⟨fun f s ho => by rw [ho]; rfl, ?_,
    absOutcomeSim_outcomePc h, absOutcomeSim_logs h⟩
  intro f t ha
  cases o with
  | running s =>
      simp [absOutcome] at ha
  | halted r s =>
      simp [absOutcome] at ha
  | fault f' s =>
      injection ha with hf ht
      exact ⟨s, by rw [hf], ht.symm⟩

/-- Fault correspondence across the abstraction at
    every fuel: under the destination bound, from
    related entry states the fast execution faults
    with `f` in `s'` iff the semantics execution
    faults with the same `f` in `absState s'`, the pc
    traces are identical, and in the fault case the
    fault pc and log sequence agree; the fault class
    itself is shared. -/
theorem absSim_fault_trace_log {fp : FProg}
    (hbound : fDstBoundOk fp = true)
    (n : Nat) (s : FState) (a : State)
    (hsim : AbsSim s a) :
    ((∀ (f : Fault) (s' : FState),
        (runFastTraceFuel fp n s).1 = .fault f s' →
        runFuel (absProg fp) n a
          = .fault f (absState s'))
      ∧ (∀ (f : Fault) (t : State),
          runFuel (absProg fp) n a = .fault f t →
          ∃ s', (runFastTraceFuel fp n s).1
              = .fault f s'
            ∧ t = absState s'))
      ∧ (runFastTraceFuel fp n s).2
          = traceFuel (absProg fp) n a
      ∧ (∀ (f : Fault) (s' : FState),
          (runFastTraceFuel fp n s).1 = .fault f s' →
          fOutcomeLogs (runFastTraceFuel fp n s).1
              = outcomeLogs
                  (runFuel (absProg fp) n a)
            ∧ fOutcomeStatePc
                  (runFastTraceFuel fp n s).1 = s'.pc
            ∧ outcomeStatePc
                  (runFuel (absProg fp) n a) = s'.pc)
      ∧ (fOutcomeClass (runFastTraceFuel fp n s).1
            = .fault
          ↔ outcomeClass (runFuel (absProg fp) n a)
              = .fault) := by
  obtain ⟨hout, htrace⟩ :=
    runFastTraceFuel_absSim_of_dstBoundOk hbound n s a
      hsim
  obtain ⟨hfwd, hbwd, _, hlogs⟩ :=
    absOutcomeSim_fault_characterization hout
  refine ⟨⟨hfwd, hbwd⟩, htrace, ?_,
    by rw [absSim_outcome_class hbound n s a hsim]⟩
  intro f s' hfast
  refine ⟨hlogs, by rw [hfast]; rfl, ?_⟩
  rw [hfwd f s' hfast]
  rfl

/-- Fault characterization at the serialized entry,
    whole-text slice: a whole-program fault with any
    fault value other than the guard pcOutOfText fault
    is a fast fault and a slice fault with the same
    value (the slice outcome equals the whole-program
    outcome outright), with identical pc traces and
    log sequences and the guard pc absent from the
    trace; the guard fault itself is the exact
    exception, where the fast execution faults at the
    guard pc, that pc is in the whole trace, and the
    slice outcome is not the whole-program outcome.
    Composes the guard discharge
    (`serEntry_wholeSlice_outcome_trace_of_ne_guard_fault`)
    with the abstraction fault correspondence. -/
theorem serEntry_wholeSlice_fault_characterization
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    (∀ (f : Fault) (s' : State),
        runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = .fault f s' →
        f ≠ .pcOutOfText fp.slotCount →
        (∃ t, (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1 = .fault f t
            ∧ s' = absState t)
          ∧ runFuel
              (progOfSlice 0
                (fpSliceSlots fp 0 (fp.slotCount + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
            = .fault f s'
          ∧ traceFuel
              (progOfSlice 0
                (fpSliceSlots fp 0 (fp.slotCount + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
            = traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
          ∧ (runFastTraceFuel fp n
                (serFastEntry imageLen entryPc entries
                  ix prog)).2
              = traceFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
          ∧ fOutcomeLogs
                (runFastTraceFuel fp n
                  (serFastEntry imageLen entryPc
                    entries ix prog)).1
              = outcomeLogs
                  (runFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc
                      entries ix prog))
          ∧ fp.slotCount ∉ traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
          ∧ outcomeStatePc
                (runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)) = s'.pc)
      ∧ (∀ s' : State,
          runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
            = .fault (.pcOutOfText fp.slotCount) s' →
          (∃ t, (runFastTraceFuel fp n
                (serFastEntry imageLen entryPc entries
                  ix prog)).1
              = .fault (.pcOutOfText fp.slotCount) t
              ∧ s' = absState t)
            ∧ runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
              ≠ runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
            ∧ fp.slotCount ∈ traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)) := by
  have hsim := absSim_serEntry imageLen entryPc
    entries ix prog
  constructor
  · intro f s' hwhole hf
    have hne : ¬ ∃ s'', runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
        = .fault (.pcOutOfText fp.slotCount) s'' :=
      fun ⟨s'', hguard⟩ => hf
        (Option.some.inj
          (congrArg outcomeFault
            (hwhole.symm.trans hguard)))
    have hdis :=
      serEntry_wholeSlice_outcome_trace_of_ne_guard_fault
        hbound hWF hcount hix hprog hne
    have htrace := hdis.2.2.1
    have hlogs := hdis.2.2.2.1
    have houtcome := hdis.2.2.2.2.1
    have hguard := hdis.2.2.2.2.2
    obtain ⟨t, hfast, ht⟩ :=
      (absSim_runFuel_fault_iff hbound hsim).mpr hwhole
    have hfastTrace :=
      (runFastTraceFuel_absSim_of_dstBoundOk hbound n
        (serFastEntry imageLen entryPc entries ix prog)
        (serAbsEntry imageLen entryPc entries ix prog)
        hsim).2
    exact ⟨⟨t, hfast, ht⟩, by rw [houtcome, hwhole],
      htrace, hfastTrace, by rw [hlogs, houtcome],
      hguard, by simp [hwhole, outcomeStatePc]⟩
  · intro s' hwhole
    obtain ⟨t, hfast, ht⟩ :=
      (absSim_runFuel_fault_iff hbound hsim).mpr hwhole
    exact ⟨⟨t, hfast, ht⟩,
      fun heq => wholeSlice_runFuel_ne_guard_fault
        n _ s' (by rw [heq, hwhole]),
      ((runFuel_pcOutOfText_iff).mp
        ⟨s', hwhole⟩).1⟩

/-- Checkpoint form at the serialized entry: an
    arbitrary fast checkpoint chain from the serialized
    entry whose continuation faults with a non-guard
    fault `f` in `t` makes the whole fast execution
    fault with `f` in `t`, and the whole-program and
    whole-text-slice executions fault with the same
    `f` in `absState t`, traces and logs identical and
    the guard pc absent. Only the continuation fault
    has to be checked; the running chain segments
    discharge themselves. -/
theorem serEntry_wholeSlice_checkpoint_fault
    {fp : FProg}
    {imageLen entryPc k : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    {send t : FState} {ms : List Nat} {f : Fault}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hchain : RunningCheckpoints fp
      (serFastEntry imageLen entryPc entries ix prog)
      ms send)
    (hcont : (runFastTraceFuel fp k send).1
        = .fault f t)
    (hf : f ≠ .pcOutOfText fp.slotCount) :
    (runFastTraceFuel fp (ms.sum + k)
        (serFastEntry imageLen entryPc entries ix
          prog)).1 = .fault f t
      ∧ runFuel (absProg fp) (ms.sum + k)
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = .fault f (absState t)
      ∧ runFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) (ms.sum + k)
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = .fault f (absState t)
      ∧ (runFastTraceFuel fp (ms.sum + k)
            (serFastEntry imageLen entryPc entries ix
              prog)).2
          = traceFuel (absProg fp) (ms.sum + k)
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fOutcomeLogs
            (runFastTraceFuel fp (ms.sum + k)
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeLogs
              (runFuel (absProg fp) (ms.sum + k)
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ fp.slotCount ∉ traceFuel (absProg fp)
            (ms.sum + k)
            (serAbsEntry imageLen entryPc entries ix
              prog) := by
  have hsim := absSim_serEntry imageLen entryPc
    entries ix prog
  have hfastWhole : (runFastTraceFuel fp (ms.sum + k)
        (serFastEntry imageLen entryPc entries ix
          prog)).1 = .fault f t := by
    rw [runFastTraceFuel_runningCheckpoints_outcome
      hchain k]
    exact hcont
  have hwhole : runFuel (absProg fp) (ms.sum + k)
        (serAbsEntry imageLen entryPc entries ix prog)
      = .fault f (absState t) :=
    (absSim_runFuel_fault_iff hbound hsim).mp
      ⟨t, hfastWhole, rfl⟩
  obtain ⟨-, -, -, -, -, hguardNot, -⟩ :=
    (serEntry_wholeSlice_fault_characterization
      hbound hWF hcount hix hprog).1 f (absState t)
      hwhole hf
  obtain ⟨-, hslice, -, hfastTrace, hlogs, -, -⟩ :=
    (serEntry_wholeSlice_fault_characterization
      hbound hWF hcount hix hprog).1 f (absState t)
      hwhole hf
  exact ⟨hfastWhole, hwhole, hslice, hfastTrace,
    hlogs, hguardNot⟩


/- Guard fault, characterized exactly, and the slice
   hypothesis composed away. The guard discharge
   (`wholeSlice_guard_not_mem_iff_ne_guard_fault`)
   says whole-text trajectory agreement is exactly
   the outcome not being the guard pcOutOfText
   fault, and the fault characterization
   (`serEntry_wholeSlice_fault_characterization`)
   says that fault is the exact exception to slice
   correspondence. This section characterizes the
   guard fault itself: at a step it is exactly
   stepping from the guard pc, state unchanged
   (`step_guard_fault_iff` / `fStep_guard_fault_iff`);
   at a fuel bound it is exactly a running prefix
   reaching a state at the guard pc, the guard pc
   occurring once, as the last trace pc, appended
   to the guard-free prefix trace
   (`runFuel_guard_fault_characterization` /
   `runFastTraceFuel_guard_fault_characterization`).
   The whole-text slice agrees with the whole
   program on that whole prefix and diverges
   exactly at the guard step, where it steps its
   decoded guard slot instead of faulting
   (`wholeSlice_guard_divergence`). For a proper
   first-N slice the remaining trace hypothesis
   shrinks to the in-text pcs alone: an
   out-of-text trace pc is the pcOutOfText fault
   pc, so the only out-of-text obstruction is that
   fault landing inside the slice slots, and
   excluding exactly that outcome discharges the
   rest (`serEntry_fpSlice_outcome_trace_of_inText_bound`);
   given the in-text bound the correspondence is
   therefore a dichotomy with no further
   hypothesis (`serEntry_fpSlice_dichotomy_of_inText_bound`).
   At base 0, N = slotCount the in-text bound is
   automatic, so the serialized whole-text
   statement is unconditional: either the
   non-guard correspondence holds outright, or the
   guard fault occurs with the exact divergence
   above (`serEntry_wholeSlice_unconditional`),
   and across a running checkpoint chain only the
   continuation decides which
   (`serEntry_wholeSlice_checkpoint_unconditional`).
   What remains assumed, plainly: for a proper
   slice, that every in-text pc of the trace lies
   in [base, base + N); no theorem here shows a
   trace stays in a proper slice (the decided
   traces leave the 512-slot entrypoint slice at
   step 4). This characterizes the guard fault in
   the model; it does not prove the model matches
   the ELF, the interpreter or Agave on any input,
   unvisited does not mean unreachable, and
   whole-program equivalence is not proved.
   proof/sbpf_guard_fault.py kernel-decides the
   census over one hundred seven executions. -/

/-- A fast pcOutOfText step fault identifies its pc:
    it is the stepping state's pc, the fault state
    is that state, and there is no instruction
    there. Fast form of `step_pcOutOfText`. -/
theorem fStep_pcOutOfText {fp : FProg}
    {s s' : FState} {pc : Nat}
    (hstep : fStep fp s
      = .fault (.pcOutOfText pc) s') :
    pc = s.pc ∧ s' = s
      ∧ fInsnAt fp pc = none := by
  cases hinsn : fInsnAt fp s.pc with
  | none =>
      have h1 : fStep fp s
          = .fault (.pcOutOfText s.pc) s := by
        unfold fStep; rw [hinsn]
      rw [h1] at hstep
      injection hstep with hf hs
      injection hf with hpc
      exact ⟨hpc.symm, hs.symm, by rw [← hpc, hinsn]⟩
  | some insn =>
      exfalso
      cases insn <;>
        simp [fStep, hinsn, fLoadStep, fStoreStep,
          fSyscallStep, fCallTo] at hstep <;>
        (try split at hstep) <;> (try split at hstep) <;>
        (try split at hstep) <;> (try split at hstep) <;>
        (try split at hstep) <;> (try split at hstep) <;>
        cases hstep

/-- The guard fault at a step, exactly: stepping
    the whole program faults with the guard
    pcOutOfText fault in `s'` iff the stepping
    state is at the guard pc and `s'` is that
    state unchanged. No other pc, and no changed
    state, produces it. -/
theorem step_guard_fault_iff {fp : FProg}
    {s s' : State} :
    step (absProg fp) s
        = .fault (.pcOutOfText fp.slotCount) s'
      ↔ s.pc = fp.slotCount ∧ s' = s := by
  constructor
  · intro hstep
    obtain ⟨hpc, -, -⟩ := step_pcOutOfText hstep
    exact ⟨hpc.symm, (step_fault_state_eq hstep).1⟩
  · rintro ⟨hpc, hs'⟩
    rw [hs']
    unfold step
    have hnone : (absProg fp).insnAt s.pc = none := by
      rw [hpc]
      simp [absProg, fInsnAt]
    rw [hnone, hpc]

/-- Fast form of the guard step fault: exactly
    stepping from the guard pc, state unchanged. -/
theorem fStep_guard_fault_iff {fp : FProg}
    {s s' : FState} :
    fStep fp s
        = .fault (.pcOutOfText fp.slotCount) s'
      ↔ s.pc = fp.slotCount ∧ s' = s := by
  constructor
  · intro hstep
    obtain ⟨hpc, hs, -⟩ := fStep_pcOutOfText hstep
    exact ⟨hpc.symm, hs⟩
  · rintro ⟨hpc, hs'⟩
    rw [hs']
    unfold fStep
    rw [fInsnAt_none (by omega), hpc]

/-- The guard fault at a fuel bound, exactly: the
    whole-program execution faults with the guard
    pcOutOfText fault in `s'` iff some running
    prefix of `m < n` steps reaches a state `t` at
    the guard pc with `s' = t`, the prefix trace
    avoids the guard pc, and the whole trace is
    that prefix trace with the guard pc appended
    once, as its last pc. The guard pc therefore
    occurs in a guard-faulting trace exactly once,
    at the end, and the fault state, pc and logs
    are the prefix state's. -/
theorem runFuel_guard_fault_characterization
    {fp : FProg} {n : Nat} {s s' : State} :
    runFuel (absProg fp) n s
        = .fault (.pcOutOfText fp.slotCount) s'
      ↔ ∃ m t, m < n
          ∧ runFuel (absProg fp) m s = .running t
          ∧ t.pc = fp.slotCount
          ∧ s' = t
          ∧ fp.slotCount
              ∉ traceFuel (absProg fp) m s
          ∧ traceFuel (absProg fp) n s
              = traceFuel (absProg fp) m s
                ++ [fp.slotCount]
          ∧ (traceFuel (absProg fp) n s).length
              = m + 1
          ∧ (traceFuel (absProg fp) n s).getLast?
              = some fp.slotCount := by
  constructor
  · intro hrun
    obtain ⟨m, t, hm, hpre, hlast, hs', hlen,
      hget⟩ := runFuel_fault_last_step hrun
    have htpc : t.pc = fp.slotCount :=
      (step_guard_fault_iff.mp hlast).1
    have hguardNot : fp.slotCount
        ∉ traceFuel (absProg fp) m s := by
      intro hmem
      obtain ⟨u, hu⟩ := guard_mem_trace_fault m s hmem
      rw [hpre] at hu
      cases hu
    have htrace : traceFuel (absProg fp) n s
        = traceFuel (absProg fp) m s
          ++ [fp.slotCount] := by
      obtain ⟨k, hk⟩ : ∃ k, n = m + (k + 1) :=
        ⟨n - m - 1, by omega⟩
      rw [hk, traceFuel_append_running _ m (k + 1)
        s t hpre]
      have hstep : step (absProg fp) t
          = .fault (.pcOutOfText fp.slotCount) t :=
        step_guard_fault_iff.mpr ⟨htpc, rfl⟩
      rw [traceFuel_succ, hstep]
      simp [htpc]
    exact ⟨m, t, hm, hpre, htpc, hs', hguardNot,
      htrace, hlen, by
        rw [hget]
        exact congrArg some htpc⟩
  · rintro ⟨m, t, hm, hpre, htpc, hs', -, -, -, -⟩
    rw [hs']
    obtain ⟨k, hk⟩ : ∃ k, n = m + (k + 1) :=
      ⟨n - m - 1, by omega⟩
    rw [hk, runFuel_append, hpre]
    show runFuel (absProg fp) (k + 1) t = _
    have hstep : step (absProg fp) t
        = .fault (.pcOutOfText fp.slotCount) t :=
      step_guard_fault_iff.mpr ⟨htpc, rfl⟩
    show (match step (absProg fp) t with
          | .running u => runFuel (absProg fp) k u
          | o => o) = _
    rw [hstep]

/-- Fast form of the guard fault characterization:
    a running prefix reaching the guard pc, the
    guard pc appended once to the guard-free
    prefix trace, fault state the prefix state. -/
theorem runFastTraceFuel_guard_fault_characterization
    {fp : FProg} {n : Nat} {s s' : FState} :
    (runFastTraceFuel fp n s).1
        = .fault (.pcOutOfText fp.slotCount) s'
      ↔ ∃ m t, m < n
          ∧ (runFastTraceFuel fp m s).1 = .running t
          ∧ t.pc = fp.slotCount
          ∧ s' = t
          ∧ fp.slotCount
              ∉ (runFastTraceFuel fp m s).2
          ∧ (runFastTraceFuel fp n s).2
              = (runFastTraceFuel fp m s).2
                ++ [fp.slotCount]
          ∧ (runFastTraceFuel fp n s).2.length
              = m + 1
          ∧ (runFastTraceFuel fp n s).2.getLast?
              = some fp.slotCount := by
  constructor
  · intro hrun
    obtain ⟨m, t, hm, hpre, hlast, hs', hlen,
      hget⟩ := runFastTraceFuel_fault_last_step hrun
    have htpc : t.pc = fp.slotCount :=
      (fStep_guard_fault_iff.mp hlast).1
    have hguardNot : fp.slotCount
        ∉ (runFastTraceFuel fp m s).2 := by
      intro hmem
      obtain ⟨u, hu, -⟩ :=
        mem_runFastTraceFuel_none_fault m s
          fp.slotCount hmem (by omega)
      rw [hpre] at hu
      cases hu
    have htrace : (runFastTraceFuel fp n s).2
        = (runFastTraceFuel fp m s).2
          ++ [fp.slotCount] := by
      obtain ⟨k, hk⟩ : ∃ k, n = m + (k + 1) :=
        ⟨n - m - 1, by omega⟩
      have hsplit := runFastTraceFuel_append_running
        fp m (k + 1) s t hpre
      have hstep : fStep fp t
          = .fault (.pcOutOfText fp.slotCount) t :=
        fStep_guard_fault_iff.mpr ⟨htpc, rfl⟩
      have htail : runFastTraceFuel fp (k + 1) t
          = (.fault (.pcOutOfText fp.slotCount) t,
              [fp.slotCount]) := by
        simp [runFastTraceFuel, hstep, htpc]
      rw [hk]
      have htr := congrArg Prod.snd hsplit
      simp only [] at htr
      rw [htr, htail]
    exact ⟨m, t, hm, hpre, htpc, hs', hguardNot,
      htrace, hlen, by
        rw [hget]
        exact congrArg some htpc⟩
  · rintro ⟨m, t, hm, hpre, htpc, hs', -, -, -, -⟩
    rw [hs']
    obtain ⟨k, hk⟩ : ∃ k, n = m + (k + 1) :=
      ⟨n - m - 1, by omega⟩
    have hsplit := runFastTraceFuel_append_running
      fp m (k + 1) s t hpre
    have hstep : fStep fp t
        = .fault (.pcOutOfText fp.slotCount) t :=
      fStep_guard_fault_iff.mpr ⟨htpc, rfl⟩
    have htail : (runFastTraceFuel fp (k + 1) t).1
        = .fault (.pcOutOfText fp.slotCount) t := by
      simp [runFastTraceFuel, hstep]
    rw [hk]
    have hout := congrArg Prod.fst hsplit
    simp only [] at hout
    rw [hout, htail]

/-- Guard fault outcome facts, both layers: class
    fault, carried fault exactly the guard
    pcOutOfText fault of tag 0, outcome pc the
    guard pc, logs the fault state's. -/
theorem guard_fault_outcome_facts {fp : FProg}
    {s : State} {t : FState} :
    outcomeClass
        (Outcome.fault (.pcOutOfText fp.slotCount) s)
        = .fault
      ∧ outcomeFault
          (Outcome.fault (.pcOutOfText fp.slotCount) s)
          = some (.pcOutOfText fp.slotCount)
      ∧ faultTag (.pcOutOfText fp.slotCount) = 0
      ∧ outcomeStatePc
          (Outcome.fault (.pcOutOfText fp.slotCount) s)
          = s.pc
      ∧ outcomeLogs
          (Outcome.fault (.pcOutOfText fp.slotCount) s)
          = s.logs
      ∧ fOutcomeClass
          (FOutcome.fault (.pcOutOfText fp.slotCount) t)
          = .fault
      ∧ fOutcomeFault
          (FOutcome.fault (.pcOutOfText fp.slotCount) t)
          = some (.pcOutOfText fp.slotCount)
      ∧ fOutcomeStatePc
          (FOutcome.fault (.pcOutOfText fp.slotCount) t)
          = t.pc
      ∧ fOutcomeLogs
          (FOutcome.fault (.pcOutOfText fp.slotCount) t)
          = t.logs :=
  ⟨rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl⟩

/-- Exact divergence at the guard fault: if the
    whole program guard-faults at fuel `n`, the
    whole-text slice agrees with it on the entire
    running prefix (same running state, same
    trace), and at the next step steps its decoded
    guard slot from that state instead of
    faulting: its trace there is the prefix trace
    with the guard pc appended, its step outcome
    is not the guard fault, and at fuel `n` its
    outcome is neither the guard fault nor the
    whole-program outcome. Divergence is at
    exactly one step, the guard step, nowhere
    earlier. -/
theorem wholeSlice_guard_divergence {fp : FProg}
    {n : Nat} {s s' : State}
    (hrun : runFuel (absProg fp) n s
      = .fault (.pcOutOfText fp.slotCount) s') :
    ∃ m t, m < n
      ∧ runFuel (absProg fp) m s = .running t
      ∧ t.pc = fp.slotCount
      ∧ s' = t
      ∧ fp.slotCount ∉ traceFuel (absProg fp) m s
      ∧ traceFuel (absProg fp) n s
          = traceFuel (absProg fp) m s
            ++ [fp.slotCount]
      ∧ runFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) m s
          = .running t
      ∧ traceFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) m s
          = traceFuel (absProg fp) m s
      ∧ runFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) (m + 1) s
          = step
              (progOfSlice 0
                (fpSliceSlots fp 0 (fp.slotCount + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) t
      ∧ traceFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) (m + 1) s
          = traceFuel (absProg fp) m s
            ++ [fp.slotCount]
      ∧ outcomeFault
            (step
              (progOfSlice 0
                (fpSliceSlots fp 0 (fp.slotCount + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) t)
          ≠ some (.pcOutOfText fp.slotCount)
      ∧ runFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n s
          ≠ .fault (.pcOutOfText fp.slotCount) s'
      ∧ runFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n s
          ≠ runFuel (absProg fp) n s := by
  obtain ⟨m, t, hm, hpre, htpc, hs', hguardNot,
    htrace, -, -⟩ :=
    runFuel_guard_fault_characterization.mp hrun
  have hagree : AgreeUpTo (absProg fp)
      (progOfSlice 0
        (fpSliceSlots fp 0 (fp.slotCount + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) m s :=
    (wholeSlice_agreeUpTo_iff_guard_not_mem m s).mpr
      hguardNot
  have hsliceRun : runFuel
        (progOfSlice 0
          (fpSliceSlots fp 0 (fp.slotCount + 1))
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) m s
      = .running t := by
    rw [← hpre]
    exact (runFuel_congr_of_agreeUpTo
      (p := absProg fp)
      (q := progOfSlice 0
        (fpSliceSlots fp 0 (fp.slotCount + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) rfl rfl rfl m s hagree).symm
  have hsliceTrace : traceFuel
        (progOfSlice 0
          (fpSliceSlots fp 0 (fp.slotCount + 1))
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) m s
      = traceFuel (absProg fp) m s :=
    (traceFuel_congr_of_agreeUpTo
      (p := absProg fp)
      (q := progOfSlice 0
        (fpSliceSlots fp 0 (fp.slotCount + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) rfl rfl rfl m s hagree).symm
  have hsliceSucc : runFuel
        (progOfSlice 0
          (fpSliceSlots fp 0 (fp.slotCount + 1))
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) (m + 1) s
      = step
          (progOfSlice 0
            (fpSliceSlots fp 0 (fp.slotCount + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) t := by
    rw [runFuel_append, hsliceRun]
    show runFuel _ (0 + 1) t = _
    show (match step _ t with
          | .running u => runFuel _ 0 u
          | o => o) = _
    cases hstep : step
        (progOfSlice 0
          (fpSliceSlots fp 0 (fp.slotCount + 1))
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) t with
    | running u => simp [runFuel]
    | halted r u => rfl
    | fault f u => rfl
  have hsliceTraceSucc : traceFuel
        (progOfSlice 0
          (fpSliceSlots fp 0 (fp.slotCount + 1))
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) (m + 1) s
      = traceFuel (absProg fp) m s
        ++ [fp.slotCount] := by
    rw [traceFuel_append_running _ m 1 s t hsliceRun,
      hsliceTrace]
    have hone : traceFuel
          (progOfSlice 0
            (fpSliceSlots fp 0 (fp.slotCount + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) 1 t
        = [fp.slotCount] := by
      rw [traceFuel_succ]
      cases hstep : step
          (progOfSlice 0
            (fpSliceSlots fp 0 (fp.slotCount + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) t <;> simp [hstep, htpc, traceFuel]
    rw [hone]
  refine ⟨m, t, hm, hpre, htpc, hs', hguardNot,
    htrace, hsliceRun, hsliceTrace, hsliceSucc,
    hsliceTraceSucc, ?_, ?_, ?_⟩
  · intro hfault
    have hstepFault : step
          (progOfSlice 0
            (fpSliceSlots fp 0 (fp.slotCount + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) t
        = .fault (.pcOutOfText fp.slotCount) t := by
      cases hstep : step
          (progOfSlice 0
            (fpSliceSlots fp 0 (fp.slotCount + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) t with
      | running u => simp [hstep, outcomeFault] at hfault
      | halted r u => simp [hstep, outcomeFault] at hfault
      | fault f u =>
          rw [hstep] at hfault
          simp only [outcomeFault] at hfault
          injection hfault with hf
          have hu : u = t :=
            (step_fault_state_eq hstep).1
          rw [hf, hu]
    obtain ⟨-, -, hnone⟩ :=
      step_pcOutOfText hstepFault
    exact wholeSlice_insnAt_guard_ne_none hnone
  · exact fun heq =>
      wholeSlice_runFuel_ne_guard_fault n s s' heq
  · intro heq
    rw [hrun] at heq
    exact wholeSlice_runFuel_ne_guard_fault n s s' heq

/-- A slice program decodes an instruction at
    every pc inside its slot range, guard slot
    included, whatever the slot bytes are. -/
theorem fpSlice_insnAt_some_of_mem_range
    {fp : FProg} {base len pc : Nat}
    (hbase : base ≤ pc) (hlen : pc < base + len) :
    ∃ insn, (progOfSlice base
        (fpSliceSlots fp base len)
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen).insnAt pc = some insn := by
  have hi : pc - base < len := by omega
  have hslot := fpSliceSlots_get
    (fp := fp) (base := base) (len := len) hi
  refine ⟨decodeSlot
    (pagedSlot fp.textPages fp.slotsPerPage
      (base + (pc - base)))
    (((fpSliceSlots fp base len)[pc - base + 1]?).getD
      []), ?_⟩
  simp [progOfSlice, hbase, hslot]

/-- A slice can never produce a pcOutOfText fault
    at a pc inside its slot range: it decodes a
    slot there. This is the proper-slice form of
    `wholeSlice_runFuel_ne_guard_fault`, and it
    makes a whole-program pcOutOfText fault
    inside the slice slots an exact divergence,
    as the guard fault is for the whole text. -/
theorem fpSlice_runFuel_ne_pcOutOfText_of_mem_range
    {fp : FProg} {base len pc n : Nat} {s s' : State}
    (hbase : base ≤ pc) (hlen : pc < base + len) :
    runFuel
        (progOfSlice base (fpSliceSlots fp base len)
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) n s
      ≠ .fault (.pcOutOfText pc) s' := by
  intro hrun
  obtain ⟨-, hnone, -⟩ :=
    runFuel_pcOutOfText_spec n s s' pc hrun
  obtain ⟨insn, hsome⟩ :=
    fpSlice_insnAt_some_of_mem_range hbase hlen
  rw [hsome] at hnone
  cases hnone

/-- Proper-slice hypothesis shrunk to the in-text
    trace pcs: if every in-text pc of the
    whole-program trace lies in [base, base + N),
    and the outcome is not a pcOutOfText fault
    inside the slice slots [base, base + N] at or
    past the slot count, then the fast, slice and
    whole-program executions correspond in class,
    trace and logs. The out-of-text half of the
    previous trace hypothesis is discharged by
    the fault characterization: an out-of-text
    trace pc is exactly that fault pc, so
    excluding the fault inside the slice slots
    excludes every out-of-text disagreement pc.
    What remains assumed is the in-text bound
    alone; no theorem shows a trace stays in a
    proper slice. -/
theorem serEntry_fpSlice_outcome_trace_of_inText_bound
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hin : ∀ pc,
      pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      pc < fp.slotCount →
      base ≤ pc ∧ pc < base + N)
    (hne : ¬ ∃ pc s', fp.slotCount ≤ pc
        ∧ base ≤ pc ∧ pc ≤ base + N
        ∧ runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = .fault (.pcOutOfText pc) s') :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ fOutcomeClass
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeClass
              (runFuel
                (progOfSlice base
                  (fpSliceSlots fp base (N + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ outcomeClass
            (runFuel
              (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog))
          = outcomeClass
              (runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).2
          = traceFuel
              (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ traceFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fOutcomeLogs
            (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeLogs
              (runFuel
                (progOfSlice base
                  (fpSliceSlots fp base (N + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ outcomeLogs
            (runFuel
              (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries ix
                prog))
          = outcomeLogs
              (runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog) := by
  have htrace : ∀ pc,
      pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      (base ≤ pc ∧ pc < base + N
          ∧ pc < fp.slotCount)
        ∨ (fp.slotCount ≤ pc
          ∧ (pc < base ∨ base + N + 1 ≤ pc)) := by
    intro pc hpc
    by_cases htext : pc < fp.slotCount
    · obtain ⟨h1, h2⟩ := hin pc hpc htext
      exact Or.inl ⟨h1, h2, htext⟩
    · refine Or.inr ⟨by omega, ?_⟩
      by_cases hout : pc < base ∨ base + N + 1 ≤ pc
      · exact hout
      exfalso
      have hbase : base ≤ pc := by omega
      have hle : pc ≤ base + N := by omega
      have hnone : (absProg fp).insnAt pc = none := by
        simp [absProg, fInsnAt, show ¬ pc < fp.slotCount
          from htext]
      obtain ⟨s', hrun⟩ :=
        (runFuel_pcOutOfText_iff).mpr ⟨hpc, hnone⟩
      exact hne ⟨pc, s', by omega, hbase,
        by omega, hrun⟩
  obtain ⟨hdeser, hclass, hclass2, hfastTrace,
    htraceEq, hlogs, hlogs2⟩ :=
    serEntry_fpSlice_outcome_trace_of_trace_mem_or_out
      hbound hWF hcount hix hprog htrace
  have hagree : AgreeUpTo (absProg fp)
      (progOfSlice base (fpSliceSlots fp base (N + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) n
      (serAbsEntry imageLen entryPc entries ix prog) :=
    agreeUpTo_of_trace_mem n _ fun pc hpc =>
      match htrace pc hpc with
      | Or.inl ⟨h1, h2, h3⟩ =>
          fpSlice_agreeAt h1 (by omega) h3
      | Or.inr ⟨h1, h2⟩ =>
          fpSlice_agreeAt_out_of_text h1
            (by rcases h2 with h | h
                · exact Or.inl h
                · exact Or.inr (by omega))
  have houtcome : runFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix prog)
      = runFuel
          (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) n
          (serAbsEntry imageLen entryPc entries ix
            prog) :=
    runFuel_congr_of_agreeUpTo
      (p := absProg fp)
      (q := progOfSlice base
        (fpSliceSlots fp base (N + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) rfl rfl rfl n _ hagree
  exact ⟨hdeser, hclass, hclass2, hfastTrace,
    htraceEq, hlogs, hlogs2, houtcome.symm⟩

/-- Proper-slice dichotomy given only the in-text
    trace bound: either the outcome is not a
    pcOutOfText fault inside the slice slots and
    the full fast/slice/whole correspondence
    holds, or it is exactly that fault, the fault
    pc is the last trace pc, and the slice
    outcome is neither that fault nor the
    whole-program outcome. No out-of-text trace
    hypothesis remains; the in-text bound is the
    exact remaining assumption for a proper
    slice. -/
theorem serEntry_fpSlice_dichotomy_of_inText_bound
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hin : ∀ pc,
      pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      pc < fp.slotCount →
      base ≤ pc ∧ pc < base + N) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ (((¬ ∃ pc s', fp.slotCount ≤ pc
              ∧ base ≤ pc ∧ pc ≤ base + N
              ∧ runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                = .fault (.pcOutOfText pc) s')
            ∧ runFuel
                (progOfSlice base
                  (fpSliceSlots fp base (N + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
              = runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
            ∧ traceFuel
                (progOfSlice base
                  (fpSliceSlots fp base (N + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
              = traceFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
            ∧ (runFastTraceFuel fp n
                  (serFastEntry imageLen entryPc entries
                    ix prog)).2
                = traceFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc entries
                      ix prog)
            ∧ fOutcomeLogs
                  (runFastTraceFuel fp n
                    (serFastEntry imageLen entryPc
                      entries ix prog)).1
                = outcomeLogs
                    (runFuel (absProg fp) n
                      (serAbsEntry imageLen entryPc
                        entries ix prog)))
          ∨ (∃ pc s', fp.slotCount ≤ pc
              ∧ base ≤ pc ∧ pc ≤ base + N
              ∧ runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                = .fault (.pcOutOfText pc) s'
              ∧ s'.pc = pc
              ∧ (traceFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc entries
                      ix prog)).getLast?
                  = some pc
              ∧ runFuel
                  (progOfSlice base
                    (fpSliceSlots fp base (N + 1))
                    fp.syscalls fp.textOffset
                    fp.imageLen fp.textLen) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                ≠ .fault (.pcOutOfText pc) s'
              ∧ runFuel
                  (progOfSlice base
                    (fpSliceSlots fp base (N + 1))
                    fp.syscalls fp.textOffset
                    fp.imageLen fp.textLen) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                ≠ runFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc entries
                      ix prog))) := by
  by_cases hne : ∃ pc s', fp.slotCount ≤ pc
      ∧ base ≤ pc ∧ pc ≤ base + N
      ∧ runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
        = .fault (.pcOutOfText pc) s'
  · obtain ⟨pc, s', htext, hbase, hle, hrun⟩ := hne
    obtain ⟨hdeser, -⟩ :=
      serEntry_execution_absSim (imageLen := imageLen)
        (entryPc := entryPc) hbound hWF hcount
        hix hprog
    obtain ⟨hpc, -, -⟩ :=
      runFuel_pcOutOfText_spec n _ s' pc hrun
    have hlast : (traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)).getLast? = some pc := by
      have h := traceFuel_getLast?_of_ne_running n
        (serAbsEntry imageLen entryPc entries ix prog)
        (by rw [hrun]; simp [outcomeClass])
      rw [hrun] at h
      simpa [outcomeStatePc, hpc] using h
    have hsliceNe : runFuel
          (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
        ≠ .fault (.pcOutOfText pc) s' :=
      fpSlice_runFuel_ne_pcOutOfText_of_mem_range
        hbase (by omega)
    exact ⟨hdeser, Or.inr ⟨pc, s', htext, hbase,
      hle, hrun, hpc, hlast, hsliceNe,
      fun heq => hsliceNe (by rw [heq, hrun])⟩⟩
  · obtain ⟨hdeser, -, -, hfastTrace, htraceEq,
      hlogs, hlogs2, houtcome⟩ :=
      serEntry_fpSlice_outcome_trace_of_inText_bound
        hbound hWF hcount hix hprog hin hne
    refine ⟨hdeser, Or.inl ⟨hne, houtcome,
      htraceEq, ?_, ?_⟩⟩
    · rw [hfastTrace, htraceEq]
    · exact hlogs.trans hlogs2

/-- Serialized whole-text statement, unconditional:
    for a well-formed serialized entry under the
    destination bound, at every fuel, either the
    outcome is not the guard fault and the fast,
    whole-text-slice and whole-program executions
    correspond outright (same outcome, trace and
    logs, guard pc absent), or the guard fault
    occurs exactly as characterized (running
    prefix to the guard pc, guard pc appended
    once as last trace pc, fast execution
    guard-faulting in the abstracted state, slice
    agreeing on the whole prefix and diverging
    exactly at the guard step). No trace or
    outcome hypothesis remains: the guard
    hypothesis P is composed away into this
    dichotomy. Equivalence for all inputs is not
    proved; this is the model against itself, not
    against the ELF or Agave. -/
theorem serEntry_wholeSlice_unconditional
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ (((¬ ∃ s', runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
            = .fault (.pcOutOfText fp.slotCount) s')
            ∧ runFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
              = runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
            ∧ traceFuel
                (progOfSlice 0
                  (fpSliceSlots fp 0 (fp.slotCount + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
              = traceFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
            ∧ (runFastTraceFuel fp n
                  (serFastEntry imageLen entryPc entries
                    ix prog)).2
                = traceFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc entries
                      ix prog)
            ∧ fOutcomeLogs
                  (runFastTraceFuel fp n
                    (serFastEntry imageLen entryPc
                      entries ix prog)).1
                = outcomeLogs
                    (runFuel (absProg fp) n
                      (serAbsEntry imageLen entryPc
                        entries ix prog))
            ∧ fp.slotCount ∉ traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
          ∨ (∃ m t s' u, m < n
              ∧ runFuel (absProg fp) m
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                = .running t
              ∧ t.pc = fp.slotCount
              ∧ runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                = .fault (.pcOutOfText fp.slotCount) s'
              ∧ s' = t
              ∧ (runFastTraceFuel fp n
                    (serFastEntry imageLen entryPc
                      entries ix prog)).1
                  = .fault (.pcOutOfText fp.slotCount) u
              ∧ s' = absState u
              ∧ (runFastTraceFuel fp n
                    (serFastEntry imageLen entryPc
                      entries ix prog)).2
                  = traceFuel (absProg fp) n
                      (serAbsEntry imageLen entryPc
                        entries ix prog)
              ∧ fp.slotCount
                  ∉ traceFuel (absProg fp) m
                      (serAbsEntry imageLen entryPc
                        entries ix prog)
              ∧ traceFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc entries
                      ix prog)
                  = traceFuel (absProg fp) m
                      (serAbsEntry imageLen entryPc
                        entries ix prog)
                    ++ [fp.slotCount]
              ∧ runFuel
                  (progOfSlice 0
                    (fpSliceSlots fp 0
                      (fp.slotCount + 1))
                    fp.syscalls fp.textOffset
                    fp.imageLen fp.textLen) m
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                = .running t
              ∧ traceFuel
                  (progOfSlice 0
                    (fpSliceSlots fp 0
                      (fp.slotCount + 1))
                    fp.syscalls fp.textOffset
                    fp.imageLen fp.textLen) (m + 1)
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                = traceFuel (absProg fp) m
                      (serAbsEntry imageLen entryPc
                        entries ix prog)
                    ++ [fp.slotCount]
              ∧ runFuel
                  (progOfSlice 0
                    (fpSliceSlots fp 0
                      (fp.slotCount + 1))
                    fp.syscalls fp.textOffset
                    fp.imageLen fp.textLen) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                ≠ runFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc entries
                      ix prog))) := by
  by_cases hguard : ∃ s', runFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix prog)
      = .fault (.pcOutOfText fp.slotCount) s'
  · obtain ⟨s', hrun⟩ := hguard
    obtain ⟨hdeser, -⟩ :=
      serEntry_execution_absSim (imageLen := imageLen)
        (entryPc := entryPc) hbound hWF hcount
        hix hprog
    obtain ⟨m, t, hm, hpre, htpc, hs', hguardNot,
      htrace, hsliceRun, -, -, hsliceTraceSucc,
      -, -, hsliceNe⟩ :=
      wholeSlice_guard_divergence hrun
    have hsim := absSim_serEntry imageLen entryPc
      entries ix prog
    obtain ⟨u, hfast, hu⟩ :=
      (absSim_runFuel_fault_iff hbound hsim).mpr hrun
    have hfastTrace : (runFastTraceFuel fp n
          (serFastEntry imageLen entryPc entries ix
            prog)).2
        = traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog) :=
      (runFastTraceFuel_absSim_of_dstBoundOk hbound n
        (serFastEntry imageLen entryPc entries ix prog)
        (serAbsEntry imageLen entryPc entries ix prog)
        hsim).2
    exact ⟨hdeser, Or.inr ⟨m, t, s', u, hm, hpre,
      htpc, hrun, hs', hfast, hu, hfastTrace,
      hguardNot, htrace, hsliceRun,
      hsliceTraceSucc, hsliceNe⟩⟩
  · obtain ⟨hdeser, -, htraceEq, hlogs, houtcome,
      hguardNot⟩ :=
      serEntry_wholeSlice_outcome_trace_of_ne_guard_fault
        hbound hWF hcount hix hprog hguard
    have hsim := absSim_serEntry imageLen entryPc
      entries ix prog
    have hfastTrace : (runFastTraceFuel fp n
          (serFastEntry imageLen entryPc entries ix
            prog)).2
        = traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog) :=
      (runFastTraceFuel_absSim_of_dstBoundOk hbound n
        (serFastEntry imageLen entryPc entries ix prog)
        (serAbsEntry imageLen entryPc entries ix prog)
        hsim).2
    refine ⟨hdeser, Or.inl ⟨hguard, houtcome,
      htraceEq, hfastTrace, ?_, hguardNot⟩⟩
    rw [← houtcome]
    exact hlogs

/-- Checkpoint form of the unconditional statement:
    across an arbitrary running checkpoint chain
    from the serialized entry, the chain prefix
    avoids the guard pc outright, and only the
    continuation decides the branch: a non-guard
    continuation gives the full correspondence at
    total fuel, a guard-faulting continuation
    gives the exact guard divergence at total
    fuel. No hypothesis on the chain segments or
    the total trace remains. -/
theorem serEntry_wholeSlice_checkpoint_unconditional
    {fp : FProg}
    {imageLen entryPc k : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    {send : FState} {ms : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hchain : RunningCheckpoints fp
      (serFastEntry imageLen entryPc entries ix prog)
      ms send) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ fp.slotCount ∉
          (runFastTraceFuel fp ms.sum
            (serFastEntry imageLen entryPc entries ix
              prog)).2
      ∧ (((¬ ∃ s', (runFastTraceFuel fp k send).1
                = .fault (.pcOutOfText fp.slotCount)
                    s')
              ∧ runFuel
                  (progOfSlice 0
                    (fpSliceSlots fp 0
                      (fp.slotCount + 1))
                    fp.syscalls fp.textOffset
                    fp.imageLen fp.textLen) (ms.sum + k)
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                = runFuel (absProg fp) (ms.sum + k)
                    (serAbsEntry imageLen entryPc
                      entries ix prog)
              ∧ fp.slotCount
                  ∉ traceFuel (absProg fp) (ms.sum + k)
                      (serAbsEntry imageLen entryPc
                        entries ix prog))
            ∨ (∃ s', (runFastTraceFuel fp k send).1
                  = .fault (.pcOutOfText fp.slotCount)
                      s')
              ∧ (∃ s', runFuel (absProg fp)
                    (ms.sum + k)
                    (serAbsEntry imageLen entryPc entries
                      ix prog)
                  = .fault (.pcOutOfText fp.slotCount)
                      s')
              ∧ fp.slotCount
                  ∈ traceFuel (absProg fp) (ms.sum + k)
                      (serAbsEntry imageLen entryPc
                        entries ix prog)
              ∧ runFuel
                  (progOfSlice 0
                    (fpSliceSlots fp 0
                      (fp.slotCount + 1))
                    fp.syscalls fp.textOffset
                    fp.imageLen fp.textLen) (ms.sum + k)
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                ≠ runFuel (absProg fp) (ms.sum + k)
                    (serAbsEntry imageLen entryPc
                      entries ix prog)) := by
  obtain ⟨hchainNot, -⟩ :=
    runningCheckpoints_guard_mem_iff hchain k
  obtain ⟨hdeser, hbranch⟩ :=
    serEntry_wholeSlice_unconditional hbound hWF
      hcount hix hprog (imageLen := imageLen)
      (entryPc := entryPc) (n := ms.sum + k)
  have hsim := absSim_serEntry imageLen entryPc
    entries ix prog
  have hcontIff : (∃ s', (runFastTraceFuel fp k
        send).1
        = .fault (.pcOutOfText fp.slotCount) s')
      ↔ ∃ s', runFuel (absProg fp) (ms.sum + k)
          (serAbsEntry imageLen entryPc entries ix
            prog)
        = .fault (.pcOutOfText fp.slotCount) s' := by
    constructor
    · rintro ⟨u, hcont⟩
      have hfastWhole : (runFastTraceFuel fp
            (ms.sum + k)
            (serFastEntry imageLen entryPc entries ix
              prog)).1
          = .fault (.pcOutOfText fp.slotCount) u := by
        rw [runFastTraceFuel_runningCheckpoints_outcome
          hchain k]
        exact hcont
      exact ⟨absState u,
        (absSim_runFuel_fault_iff hbound hsim).mp
          ⟨u, hfastWhole, rfl⟩⟩
    · rintro ⟨s', hwhole⟩
      obtain ⟨u, hfastWhole, -⟩ :=
        (absSim_runFuel_fault_iff hbound hsim).mpr
          hwhole
      refine ⟨u, ?_⟩
      have h := runFastTraceFuel_runningCheckpoints_outcome
        hchain k
      rw [h] at hfastWhole
      exact hfastWhole
  refine ⟨hdeser, hchainNot, ?_⟩
  rcases hbranch with
    ⟨hne, houtcome, -, -, -, hguardNot⟩
    | ⟨m, t, s', u, -, -, -, hrun, -, -, -, -,
       -, -, -, -, hsliceNe⟩
  · refine Or.inl ⟨fun hcont =>
      hne (hcontIff.mp hcont), houtcome, hguardNot⟩
  · refine Or.inr ⟨hcontIff.mpr ⟨s', hrun⟩,
      ⟨s', hrun⟩, ?_, hsliceNe⟩
    exact ((runFuel_pcOutOfText_iff).mp
      ⟨s', hrun⟩).1


/- Halted outcome, characterized exactly, and the
   outcome trichotomy composed with the guard
   dichotomy. Iteration 36 classified every outcome
   as exactly one of running / halted / fault,
   iteration 43 characterized the fault class
   exactly in both layers, and iteration 44
   characterized the guard pcOutOfText fault
   exactly and composed the slice hypothesis away
   into an unconditional whole-text dichotomy.
   This section does the same work for the halted
   class, the one terminal class not yet
   characterized: a halt carries its value and no
   fault (`outcome_halted_boundary` /
   `fOutcome_halted_boundary`: non-halted is
   exactly running or fault), a step halts iff it
   steps an `exit` instruction with an empty call
   stack, halting with r0 in the unchanged state
   (`step_halted_iff` / `fStep_halted_iff` -- no
   other instruction, syscall, load, store or call
   halts, and an `exit` with a frame returns
   instead), and every halting execution therefore
   decomposes at its last step
   (`runFuel_halted_last_step` /
   `runFastTraceFuel_halted_last_step`: a running
   prefix, then one exit step from the state the
   halt carries, that state stack-empty with the
   halt value in r0, trace the prefix trace plus
   the exit pc). Across a fuel split a halt is in
   exactly one segment and once reached is stable
   under any extra fuel, outcome, trace, halt
   value, pc and logs unchanged
   (`runFuel_halted_append_iff` /
   `runFuel_halted_stable` and fast forms); across
   an arbitrary running checkpoint chain the whole
   run halts iff the continuation halts, with the
   same value and state and the chain trace as a
   prefix (`runningCheckpoints_halted_iff`).
   Abstraction preserves the halt value and the
   halt state up to `absState`, with pc, trace and
   logs identical
   (`absOutcomeSim_halted_characterization`,
   `absSim_halted_trace_log`). At the serialized
   entry a halt is unconditionally in the
   non-guard branch of the iteration-44 dichotomy,
   so the fast, whole-program and whole-text-slice
   executions halt together with the same value,
   trace and logs and the guard pc absent, with no
   trace or outcome hypothesis beyond the halt
   itself (`serEntry_wholeSlice_halted_
   characterization`, checkpoint form
   `serEntry_wholeSlice_checkpoint_halted`).
   Finally the trichotomy and the guard dichotomy
   compose into one serialized-entry statement:
   the whole-program outcome is running, halted, a
   non-guard fault, or the guard fault, the first
   three correspond across fast / slice / whole
   outright, and the guard fault is the exact and
   only divergence
   (`serEntry_outcome_trichotomy_guard`). This
   characterizes halts in the model; it does not
   prove the model matches the ELF, the
   interpreter or Agave on any input, unvisited
   does not mean unreachable, and whole-program
   equivalence is not proved.
   proof/sbpf_halted_char.py kernel-decides the
   census over one hundred ten executions. -/

/-- The halt value an outcome carries, if it halts. -/
def outcomeHalt : Outcome → Option Nat
  | .halted r _ => some r
  | _ => none

/-- Fast-layer form of `outcomeHalt`. -/
def fOutcomeHalt : FOutcome → Option Nat
  | .halted r _ => some r
  | _ => none

/-- Exact halted boundary for semantics outcomes:
    the halted class, a carried halt value, and the
    halted form are the same thing, with no fault
    carried and the outcome pc and logs read off
    the halt state; non-halted is exactly running
    or fault, no fourth case. -/
theorem outcome_halted_boundary (o : Outcome) :
    (outcomeClass o = .halted
        ↔ ∃ r s, o = .halted r s
            ∧ outcomeHalt o = some r
            ∧ outcomeFault o = none
            ∧ outcomeStatePc o = s.pc
            ∧ outcomeLogs o = s.logs)
      ∧ (outcomeClass o ≠ .halted
          ↔ (∃ s, o = .running s)
            ∨ (∃ f s, o = .fault f s)) := by
  constructor
  · constructor
    · intro h
      obtain ⟨r, s, hs⟩ :=
        (outcome_classification o).2.1.mp h
      exact ⟨r, s, hs, by rw [hs]; rfl,
        by rw [hs]; rfl, by rw [hs]; rfl,
        by rw [hs]; rfl⟩
    · rintro ⟨r, s, hs, -, -, -, -⟩
      rw [hs]
      rfl
  · constructor
    · intro h
      cases o with
      | running s => exact Or.inl ⟨s, rfl⟩
      | halted r s => exact absurd rfl h
      | fault f s => exact Or.inr ⟨f, s, rfl⟩
    · rintro (⟨s, hs⟩ | ⟨f, s, hs⟩) <;> rw [hs] <;>
        simp [outcomeClass]

/-- Exact halted boundary for fast outcomes, same
    reading. -/
theorem fOutcome_halted_boundary (o : FOutcome) :
    (fOutcomeClass o = .halted
        ↔ ∃ r s, o = .halted r s
            ∧ fOutcomeHalt o = some r
            ∧ fOutcomeFault o = none
            ∧ fOutcomeStatePc o = s.pc
            ∧ fOutcomeLogs o = s.logs)
      ∧ (fOutcomeClass o ≠ .halted
          ↔ (∃ s, o = .running s)
            ∨ (∃ f s, o = .fault f s)) := by
  constructor
  · constructor
    · intro h
      obtain ⟨r, s, hs⟩ :=
        (fOutcome_classification o).2.1.mp h
      exact ⟨r, s, hs, by rw [hs]; rfl,
        by rw [hs]; rfl, by rw [hs]; rfl,
        by rw [hs]; rfl⟩
    · rintro ⟨r, s, hs, -, -, -, -⟩
      rw [hs]
      rfl
  · constructor
    · intro h
      cases o with
      | running s => exact Or.inl ⟨s, rfl⟩
      | halted r s => exact absurd rfl h
      | fault f s => exact Or.inr ⟨f, s, rfl⟩
    · rintro (⟨s, hs⟩ | ⟨f, s, hs⟩) <;> rw [hs] <;>
        simp [fOutcomeClass]

/-- A step halts exactly at a top-level exit: the
    instruction at the pc is `exit`, the call stack
    is empty, the halt value is r0, and the halt
    state is the stepping state unchanged. No
    other instruction, load, store, call or
    syscall halts, and an `exit` with a frame on
    the stack returns instead of halting. -/
theorem step_halted_iff {prog : Prog}
    {s s' : State} {r : Nat} :
    step prog s = .halted r s'
      ↔ prog.insnAt s.pc = some .exit
        ∧ s.stack = [] ∧ r = s.regs 0 ∧ s' = s := by
  have hload : ∀ (size dst addr : Nat) (r : Nat)
      (s' : State),
      loadStep s size dst addr ≠ .halted r s' := by
    intro size dst addr r s' hh
    unfold loadStep at hh
    split at hh <;> cases hh
  have hstore : ∀ (size addr value : Nat) (r : Nat)
      (s' : State),
      storeStep s size addr value ≠ .halted r s' := by
    intro size addr value r s' hh
    unfold storeStep at hh
    split at hh
    · cases hh
    · split at hh <;> cases hh
  have hsys : ∀ (sys : Syscall) (r : Nat)
      (s' : State),
      syscallStep s sys ≠ .halted r s' := by
    intro sys r s' hh
    cases sys <;> unfold syscallStep at hh <;>
      (try dsimp only at hh) <;> (try split at hh) <;>
      (try dsimp only at hh) <;> cases hh
  have hcall : ∀ (target : Nat) (r : Nat)
      (s' : State),
      callTo s target ≠ .halted r s' := by
    intro target r s' hh
    unfold callTo at hh
    split at hh <;> cases hh
  constructor
  · intro h
    cases hinsn : prog.insnAt s.pc with
    | none =>
        unfold step at h
        rw [hinsn] at h
        cases h
    | some insn =>
        cases insn with
        | exit =>
            cases hstack : s.stack with
            | nil =>
                unfold step at h
                rw [hinsn, hstack] at h
                injection h with hr hs'
                exact ⟨rfl, rfl, hr.symm, hs'.symm⟩
            | cons frame rest =>
                unfold step at h
                rw [hinsn, hstack] at h
                cases h
        | unsupported op =>
            unfold step at h
            rw [hinsn] at h
            cases h
        | alu wide code dst src imm useReg =>
            unfold step at h
            rw [hinsn] at h
            dsimp only at h
            split at h
            · cases h
            · split at h <;> cases h
        | jump code dst src imm off useReg =>
            unfold step at h
            rw [hinsn] at h
            dsimp only at h
            split at h
            · cases h
            · cases h
            · split at h <;> cases h
        | load size dst src off =>
            unfold step at h
            rw [hinsn] at h
            exact absurd h (hload _ _ _ _ _)
        | storeImm size dst off imm =>
            unfold step at h
            rw [hinsn] at h
            exact absurd h (hstore _ _ _ _ _)
        | storeReg size dst src off =>
            unfold step at h
            rw [hinsn] at h
            exact absurd h (hstore _ _ _ _ _)
        | lddw dst imm64 =>
            unfold step at h
            rw [hinsn] at h
            cases h
        | callImm imm =>
            unfold step at h
            rw [hinsn] at h
            dsimp only at h
            split at h
            · exact absurd h (hsys _ _ _)
            · split at h
              · cases h
              · exact absurd h (hcall _ _ _)
        | callx reg =>
            unfold step at h
            rw [hinsn] at h
            dsimp only at h
            split at h
            · exact absurd h (hcall _ _ _)
            · split at h
              · exact absurd h (hcall _ _ _)
              · cases h
  · rintro ⟨hinsn, hstack, hr, hs'⟩
    unfold step
    rw [hinsn, hstack, hr, hs']

/-- Fast-layer form: a fast step halts iff it steps
    an `exit` with an empty call stack, halting
    with r0 in the unchanged fast state. -/
theorem fStep_halted_iff {fp : FProg}
    {s s' : FState} {r : Nat} :
    fStep fp s = .halted r s'
      ↔ fInsnAt fp s.pc = some .exit
        ∧ s.stack = [] ∧ r = fReg s 0 ∧ s' = s := by
  have hload : ∀ (size dst addr : Nat) (r : Nat)
      (s' : FState),
      fLoadStep s size dst addr ≠ .halted r s' := by
    intro size dst addr r s' hh
    unfold fLoadStep at hh
    split at hh <;> cases hh
  have hstore : ∀ (size addr value : Nat) (r : Nat)
      (s' : FState),
      fStoreStep s size addr value ≠ .halted r s' := by
    intro size addr value r s' hh
    unfold fStoreStep at hh
    split at hh
    · cases hh
    · split at hh <;> cases hh
  have hsys : ∀ (sys : Syscall) (r : Nat)
      (s' : FState),
      fSyscallStep s sys ≠ .halted r s' := by
    intro sys r s' hh
    cases sys <;> unfold fSyscallStep at hh <;>
      (try dsimp only at hh) <;> (try split at hh) <;>
      (try dsimp only at hh) <;> cases hh
  have hcall : ∀ (target : Nat) (r : Nat)
      (s' : FState),
      fCallTo s target ≠ .halted r s' := by
    intro target r s' hh
    unfold fCallTo at hh
    split at hh <;> cases hh
  constructor
  · intro h
    cases hinsn : fInsnAt fp s.pc with
    | none =>
        unfold fStep at h
        rw [hinsn] at h
        cases h
    | some insn =>
        cases insn with
        | exit =>
            cases hstack : s.stack with
            | nil =>
                unfold fStep at h
                rw [hinsn, hstack] at h
                injection h with hr hs'
                exact ⟨rfl, rfl, hr.symm, hs'.symm⟩
            | cons frame rest =>
                unfold fStep at h
                rw [hinsn, hstack] at h
                cases h
        | unsupported op =>
            unfold fStep at h
            rw [hinsn] at h
            cases h
        | alu wide code dst src imm useReg =>
            unfold fStep at h
            rw [hinsn] at h
            dsimp only at h
            split at h
            · cases h
            · split at h <;> cases h
        | jump code dst src imm off useReg =>
            unfold fStep at h
            rw [hinsn] at h
            dsimp only at h
            split at h
            · cases h
            · cases h
            · split at h <;> cases h
        | load size dst src off =>
            unfold fStep at h
            rw [hinsn] at h
            exact absurd h (hload _ _ _ _ _)
        | storeImm size dst off imm =>
            unfold fStep at h
            rw [hinsn] at h
            exact absurd h (hstore _ _ _ _ _)
        | storeReg size dst src off =>
            unfold fStep at h
            rw [hinsn] at h
            exact absurd h (hstore _ _ _ _ _)
        | lddw dst imm64 =>
            unfold fStep at h
            rw [hinsn] at h
            cases h
        | callImm imm =>
            unfold fStep at h
            rw [hinsn] at h
            dsimp only at h
            split at h
            · exact absurd h (hsys _ _ _)
            · split at h
              · cases h
              · exact absurd h (hcall _ _ _)
        | callx reg =>
            unfold fStep at h
            rw [hinsn] at h
            dsimp only at h
            split at h
            · exact absurd h (hcall _ _ _)
            · split at h
              · exact absurd h (hcall _ _ _)
              · cases h
  · rintro ⟨hinsn, hstack, hr, hs'⟩
    unfold fStep
    rw [hinsn, hstack, hr, hs']

/-- Last-step decomposition of a halting execution:
    some running prefix of `m < n` steps reaches
    the state `t` the halt carries, one exit step
    from `t` halts with `r` leaving `t` unchanged,
    `t` is stack-empty with `r` in r0 and `exit`
    at its pc, and the trace is the prefix trace
    plus the exit pc, of length `m + 1` with last
    pc the exit pc. A halt is therefore always
    reached by a single top-level exit step, never
    by fuel exhaustion. -/
theorem runFuel_halted_last_step {prog : Prog} :
    ∀ {n : Nat} {s s' : State} {r : Nat},
      runFuel prog n s = .halted r s' →
      ∃ m t, m < n
        ∧ runFuel prog m s = .running t
        ∧ step prog t = .halted r s'
        ∧ s' = t
        ∧ t.stack = []
        ∧ r = t.regs 0
        ∧ prog.insnAt t.pc = some .exit
        ∧ traceFuel prog n s
            = traceFuel prog m s ++ [t.pc]
        ∧ (traceFuel prog n s).length = m + 1
        ∧ (traceFuel prog n s).getLast? = some t.pc := by
  intro n
  induction n with
  | zero =>
      intro s s' r h
      simp [runFuel] at h
  | succ n ih =>
      intro s s' r h
      cases hstep : step prog s with
      | running t =>
          have hrun : runFuel prog n t = .halted r s' := by
            have h' := h
            simp only [runFuel, hstep] at h'
            exact h'
          obtain ⟨m, t', hm, hpre, hlast, hs', hstack,
            hr, hexit, htrace, hlen, hget⟩ := ih hrun
          have hpreTrace : traceFuel prog (m + 1) s
              = s.pc :: traceFuel prog m t := by
            rw [traceFuel_succ, hstep]
          have hwholeTrace : traceFuel prog (n + 1) s
              = s.pc :: traceFuel prog n t := by
            rw [traceFuel_succ, hstep]
          refine ⟨m + 1, t', by omega, ?_, hlast, hs',
            hstack, hr, hexit, ?_, ?_, ?_⟩
          · simp only [runFuel, hstep]
            exact hpre
          · rw [hwholeTrace, htrace, hpreTrace]
            simp
          · rw [hwholeTrace]
            simp only [List.length_cons]
            omega
          · rw [hwholeTrace]
            cases htr : traceFuel prog n t with
            | nil => simp [htr] at hget
            | cons a l =>
                rw [htr] at hget
                exact hget
      | halted r' t =>
          have h' := h
          simp only [runFuel, hstep] at h'
          injection h' with hr' hs'
          obtain ⟨hexit, hstack, hr0, ht⟩ :=
            step_halted_iff.mp hstep
          refine ⟨0, t, by omega,
            by simp [runFuel, ht],
            by rw [ht, hstep, hr', hs'],
            hs'.symm, by rw [ht]; exact hstack,
            by rw [ht, ← hr']; exact hr0,
            by rw [ht]; exact hexit,
            by simp [traceFuel, hstep, ht],
            by simp [traceFuel, hstep],
            by simp [traceFuel, hstep, ht]⟩
      | fault f t =>
          simp only [runFuel, hstep] at h
          cases h

/-- Fast-layer last-step decomposition, same reading
    over the fast trace. -/
theorem runFastTraceFuel_halted_last_step
    {fp : FProg} :
    ∀ {n : Nat} {s s' : FState} {r : Nat},
      (runFastTraceFuel fp n s).1 = .halted r s' →
      ∃ m t, m < n
        ∧ (runFastTraceFuel fp m s).1 = .running t
        ∧ fStep fp t = .halted r s'
        ∧ s' = t
        ∧ t.stack = []
        ∧ r = fReg t 0
        ∧ fInsnAt fp t.pc = some .exit
        ∧ (runFastTraceFuel fp n s).2
            = (runFastTraceFuel fp m s).2 ++ [t.pc]
        ∧ (runFastTraceFuel fp n s).2.length = m + 1
        ∧ (runFastTraceFuel fp n s).2.getLast?
            = some t.pc := by
  intro n
  induction n with
  | zero =>
      intro s s' r h
      simp [runFastTraceFuel] at h
  | succ n ih =>
      intro s s' r h
      cases hstep : fStep fp s with
      | running t =>
          have hrun : (runFastTraceFuel fp n t).1
              = .halted r s' := by
            have h' := h
            simp only [runFastTraceFuel, hstep] at h'
            exact h'
          obtain ⟨m, t', hm, hpre, hlast, hs', hstack,
            hr, hexit, htrace, hlen, hget⟩ := ih hrun
          have hpre' : runFastTraceFuel fp (m + 1) s
              = ((runFastTraceFuel fp m t).1,
                  s.pc :: (runFastTraceFuel fp m t).2) := by
            simp [runFastTraceFuel, hstep]
          have hwhole : runFastTraceFuel fp (n + 1) s
              = ((runFastTraceFuel fp n t).1,
                  s.pc :: (runFastTraceFuel fp n t).2) := by
            simp [runFastTraceFuel, hstep]
          refine ⟨m + 1, t', by omega, ?_, hlast, hs',
            hstack, hr, hexit, ?_, ?_, ?_⟩
          · rw [hpre']
            exact hpre
          · rw [hwhole, htrace, hpre']
            simp
          · rw [hwhole]
            simp only [List.length_cons]
            omega
          · rw [hwhole]
            simp only []
            cases htr : (runFastTraceFuel fp n t).2 with
            | nil => simp [htr] at hget
            | cons a l =>
                rw [htr] at hget
                exact hget
      | halted r' t =>
          have h' := h
          simp only [runFastTraceFuel, hstep] at h'
          injection h' with hr' hs'
          obtain ⟨hexit, hstack, hr0, ht⟩ :=
            fStep_halted_iff.mp hstep
          refine ⟨0, t, by omega,
            by simp [runFastTraceFuel, ht],
            by rw [ht, hstep, hr', hs'],
            hs'.symm, by rw [ht]; exact hstack,
            by rw [ht, ← hr']; exact hr0,
            by rw [ht]; exact hexit,
            by simp [runFastTraceFuel, hstep, ht],
            by simp [runFastTraceFuel, hstep],
            by simp [runFastTraceFuel, hstep, ht]⟩
      | fault f t =>
          simp only [runFastTraceFuel, hstep] at h
          cases h

/-- A halt across a fuel split is in exactly one
    segment: the whole `m + n` run halts with `r`
    in `s'` iff the first segment already halts
    so, or it ends running in some `t` and the
    continuation from `t` halts so. No halt is
    created or lost at the split. -/
theorem runFuel_halted_append_iff {prog : Prog}
    {m n : Nat} {s s' : State} {r : Nat} :
    runFuel prog (m + n) s = .halted r s'
      ↔ runFuel prog m s = .halted r s'
        ∨ ∃ t, runFuel prog m s = .running t
            ∧ runFuel prog n t = .halted r s' := by
  rw [runFuel_append]
  cases hfirst : runFuel prog m s with
  | running t =>
      constructor
      · intro h
        exact Or.inr ⟨t, rfl, h⟩
      · rintro (h | ⟨t', ht', h⟩)
        · cases h
        · injection ht' with ht'
          subst ht'
          exact h
  | halted r' t =>
      constructor
      · intro h
        injection h with hr hs'
        exact Or.inl (by rw [hr, hs'])
      · rintro (h | ⟨t', ht', -⟩)
        · exact h
        · cases ht'
  | fault f t =>
      constructor
      · intro h
        cases h
      · rintro (h | ⟨t', ht', -⟩)
        · cases h
        · cases ht'

/-- Halt stability under extra fuel: once a segment
    halts, every larger fuel bound gives the same
    halt outcome, the same trace, and so the same
    halt value, exit pc and log sequence. -/
theorem runFuel_halted_stable {prog : Prog}
    {m : Nat} {s s' : State} {r : Nat}
    (h : runFuel prog m s = .halted r s') (k : Nat) :
    runFuel prog (m + k) s = .halted r s'
      ∧ traceFuel prog (m + k) s = traceFuel prog m s
      ∧ outcomeHalt (runFuel prog (m + k) s)
          = some r
      ∧ outcomeStatePc (runFuel prog (m + k) s)
          = s'.pc
      ∧ outcomeLogs (runFuel prog (m + k) s)
          = s'.logs := by
  have hwhole : runFuel prog (m + k) s
      = .halted r s' := by
    rw [runFuel_append, h]
  refine ⟨hwhole, ?_, by rw [hwhole]; rfl,
    by rw [hwhole]; rfl, by rw [hwhole]; rfl⟩
  exact traceFuel_append_terminal m k s (by
    rw [h]
    simp [outcomeClass])

/-- Fast-layer fuel-split halt boundary, same
    reading: the halt is in the first segment or
    in the continuation from its running boundary
    state, exactly one of the two. -/
theorem runFastTraceFuel_halted_append_iff
    {fp : FProg}
    {m n : Nat} {s s' : FState} {r : Nat} :
    (runFastTraceFuel fp (m + n) s).1 = .halted r s'
      ↔ (runFastTraceFuel fp m s).1 = .halted r s'
        ∨ ∃ t, (runFastTraceFuel fp m s).1
              = .running t
            ∧ (runFastTraceFuel fp n t).1
                = .halted r s' := by
  cases hfirst : (runFastTraceFuel fp m s).1 with
  | running t =>
      have hsplit := runFastTraceFuel_append_running
        fp m n s t hfirst
      constructor
      · intro h
        refine Or.inr ⟨t, rfl, ?_⟩
        rw [hsplit] at h
        exact h
      · rintro (h | ⟨t', ht', h⟩)
        · cases h
        · injection ht' with ht'
          subst ht'
          rw [hsplit]
          exact h
  | halted r' t =>
      have hsplit := runFastTraceFuel_append_halted
        fp m n s t r' hfirst
      constructor
      · intro h
        rw [hsplit, hfirst] at h
        injection h with hr hs'
        exact Or.inl (by rw [hr, hs'])
      · rintro (h | ⟨t', ht', -⟩)
        · rw [hsplit, hfirst]
          exact h
        · cases ht'
  | fault f t =>
      have hsplit := runFastTraceFuel_append_fault
        fp m n s t f hfirst
      constructor
      · intro h
        rw [hsplit, hfirst] at h
        cases h
      · rintro (h | ⟨t', ht', -⟩)
        · rw [hsplit, hfirst]
          exact h
        · cases ht'

/-- Fast halt stability under extra fuel: same
    outcome and same trace at every larger fuel
    bound, so the same halt value, exit pc and
    log sequence. -/
theorem runFastTraceFuel_halted_stable {fp : FProg}
    {m : Nat} {s s' : FState} {r : Nat}
    (h : (runFastTraceFuel fp m s).1 = .halted r s')
    (k : Nat) :
    runFastTraceFuel fp (m + k) s
        = runFastTraceFuel fp m s
      ∧ fOutcomeHalt
            (runFastTraceFuel fp (m + k) s).1
          = some r
      ∧ fOutcomeStatePc
            (runFastTraceFuel fp (m + k) s).1 = s'.pc
      ∧ fOutcomeLogs
            (runFastTraceFuel fp (m + k) s).1
          = s'.logs := by
  have hwhole := runFastTraceFuel_append_halted
    fp m k s s' r h
  refine ⟨hwhole, ?_, ?_, ?_⟩ <;> rw [hwhole, h] <;>
    rfl

/-- Halt across an arbitrary running checkpoint
    chain: the whole `ms.sum + k` run halts with
    `r` in `s'` iff the `k`-fuel continuation from
    the chain end halts so; the chain prefix ends
    running (it contains no halt), its trace of
    length exactly `ms.sum` prefixes the whole
    trace, and the whole halt value, exit pc and
    log sequence are the continuation's. -/
theorem runningCheckpoints_halted_iff {fp : FProg}
    {s send s' : FState} {ms : List Nat} {k r : Nat}
    (hchain : RunningCheckpoints fp s ms send) :
    ((runFastTraceFuel fp (ms.sum + k) s).1
        = .halted r s'
      ↔ (runFastTraceFuel fp k send).1
          = .halted r s')
      ∧ fOutcomeClass
            (runFastTraceFuel fp ms.sum s).1 = .running
      ∧ ∃ pre : List Nat, pre.length = ms.sum
          ∧ (runFastTraceFuel fp (ms.sum + k) s).2
              = pre ++ (runFastTraceFuel fp k send).2
      ∧ fOutcomeHalt
            (runFastTraceFuel fp (ms.sum + k) s).1
          = fOutcomeHalt
              (runFastTraceFuel fp k send).1
      ∧ fOutcomeLogs
            (runFastTraceFuel fp (ms.sum + k) s).1
          = fOutcomeLogs
              (runFastTraceFuel fp k send).1
      ∧ fOutcomeStatePc
            (runFastTraceFuel fp (ms.sum + k) s).1
          = fOutcomeStatePc
              (runFastTraceFuel fp k send).1 := by
  obtain ⟨pre, hlen, hwhole⟩ :=
    runFastTraceFuel_runningCheckpoints hchain k
  have houtcome :=
    runFastTraceFuel_runningCheckpoints_outcome
      hchain k
  exact ⟨by rw [houtcome],
    (runningCheckpoints_classification hchain).1,
    pre, hlen, by rw [hwhole], by rw [houtcome],
    by rw [houtcome], by rw [houtcome]⟩

/-- Halted reading of the outcome simulation
    relation: a related fast halt is a semantics
    halt with the same value in the abstracted
    state, and a related semantics halt comes from
    a fast halt with the same value abstracting to
    its state; halt value, fault absence, pc and
    log sequence agree in all classes. -/
theorem absOutcomeSim_halted_characterization
    {o : FOutcome} {a : Outcome}
    (h : AbsOutcomeSim o a) :
    (∀ (r : Nat) (s : FState), o = .halted r s →
        a = .halted r (absState s))
      ∧ (∀ (r : Nat) (t : State), a = .halted r t →
          ∃ s, o = .halted r s ∧ t = absState s)
      ∧ fOutcomeHalt o = outcomeHalt a
      ∧ fOutcomeFault o = outcomeFault a
      ∧ fOutcomeStatePc o = outcomeStatePc a
      ∧ fOutcomeLogs o = outcomeLogs a := by
  obtain ⟨rfl, -⟩ := absOutcomeSim_iff.mp h
  refine ⟨fun r s ho => by rw [ho]; rfl, ?_,
    by cases o <;> rfl, by cases o <;> rfl,
    absOutcomeSim_outcomePc h, absOutcomeSim_logs h⟩
  intro r t ha
  cases o with
  | running s =>
      simp [absOutcome] at ha
  | halted r' s =>
      injection ha with hr ht
      exact ⟨s, by rw [hr], ht.symm⟩
  | fault f s =>
      simp [absOutcome] at ha

/-- Halt correspondence across the abstraction at
    every fuel: under the destination bound, from
    related entry states the fast execution halts
    with `r` in `s'` iff the semantics execution
    halts with the same `r` in `absState s'`, the
    pc traces are identical, and in the halt case
    the halt value, exit pc and log sequence
    agree; the halted class itself is shared. -/
theorem absSim_halted_trace_log {fp : FProg}
    (hbound : fDstBoundOk fp = true)
    (n : Nat) (s : FState) (a : State)
    (hsim : AbsSim s a) :
    ((∀ (r : Nat) (s' : FState),
        (runFastTraceFuel fp n s).1 = .halted r s' →
        runFuel (absProg fp) n a
          = .halted r (absState s'))
      ∧ (∀ (r : Nat) (t : State),
          runFuel (absProg fp) n a = .halted r t →
          ∃ s', (runFastTraceFuel fp n s).1
              = .halted r s'
            ∧ t = absState s'))
      ∧ (runFastTraceFuel fp n s).2
          = traceFuel (absProg fp) n a
      ∧ (∀ (r : Nat) (s' : FState),
          (runFastTraceFuel fp n s).1 = .halted r s' →
          fOutcomeLogs (runFastTraceFuel fp n s).1
              = outcomeLogs
                  (runFuel (absProg fp) n a)
            ∧ fOutcomeHalt
                  (runFastTraceFuel fp n s).1 = some r
            ∧ outcomeHalt
                  (runFuel (absProg fp) n a) = some r
            ∧ fOutcomeStatePc
                  (runFastTraceFuel fp n s).1 = s'.pc
            ∧ outcomeStatePc
                  (runFuel (absProg fp) n a) = s'.pc)
      ∧ (fOutcomeClass (runFastTraceFuel fp n s).1
            = .halted
          ↔ outcomeClass (runFuel (absProg fp) n a)
              = .halted) := by
  obtain ⟨hout, htrace⟩ :=
    runFastTraceFuel_absSim_of_dstBoundOk hbound n s a
      hsim
  obtain ⟨hfwd, hbwd, -, -, -, hlogs⟩ :=
    absOutcomeSim_halted_characterization hout
  refine ⟨⟨hfwd, hbwd⟩, htrace, ?_,
    by rw [absSim_outcome_class hbound n s a hsim]⟩
  intro r s' hfast
  refine ⟨hlogs, by rw [hfast]; rfl, ?_,
    by rw [hfast]; rfl, ?_⟩
  · rw [hfwd r s' hfast]
    rfl
  · rw [hfwd r s' hfast]
    rfl

/-- Halt characterization at the serialized entry,
    whole-text slice, unconditional beyond the
    halt itself: a whole-program halt with value
    `r` in `s'` is a fast halt and a whole-text
    slice halt with the same value (the slice
    outcome equals the whole-program outcome
    outright), with identical pc traces and log
    sequences, the guard pc absent from the trace,
    `s'` stack-empty with `r` in r0 and `exit` at
    its pc, and no fault carried. A halt is never
    the guard fault, so it always takes the
    non-guard branch of the iteration-44
    dichotomy; no trace hypothesis remains. -/
theorem serEntry_wholeSlice_halted_characterization
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    ∀ (r : Nat) (s' : State),
      runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
        = .halted r s' →
      (∃ t, (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).1 = .halted r t
          ∧ s' = absState t)
        ∧ runFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = .halted r s'
        ∧ traceFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
                prog)
        ∧ (runFastTraceFuel fp n
              (serFastEntry imageLen entryPc entries
                ix prog)).2
            = traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
        ∧ fOutcomeLogs
              (runFastTraceFuel fp n
                (serFastEntry imageLen entryPc
                  entries ix prog)).1
            = outcomeLogs
                (runFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc
                      entries ix prog))
        ∧ fp.slotCount ∉ traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
        ∧ s'.stack = []
        ∧ r = s'.regs 0
        ∧ (absProg fp).insnAt s'.pc = some .exit
        ∧ outcomeHalt
              (runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)) = some r
        ∧ outcomeFault
              (runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)) = none := by
  intro r s' hwhole
  have hne : ¬ ∃ s'', runFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog)
      = .fault (.pcOutOfText fp.slotCount) s'' :=
    fun ⟨s'', hguard⟩ => by
      rw [hwhole] at hguard
      cases hguard
  obtain ⟨-, -, htrace, hlogs, houtcome, hguard⟩ :=
    serEntry_wholeSlice_outcome_trace_of_ne_guard_fault
      hbound hWF hcount hix hprog hne
  have hsim := absSim_serEntry imageLen entryPc
    entries ix prog
  obtain ⟨t, hfast, ht⟩ :=
    (absSim_runFuel_halted_iff hbound hsim).mpr
      hwhole
  have hfastTrace := (absSim_halted_trace_log hbound
    n (serFastEntry imageLen entryPc entries ix prog)
    (serAbsEntry imageLen entryPc entries ix prog)
    hsim).2.1
  obtain ⟨m, u, -, -, -, hu, hstack, hr, hexit,
    -, -, -⟩ := runFuel_halted_last_step hwhole
  exact ⟨⟨t, hfast, ht⟩, by rw [houtcome, hwhole],
    htrace, hfastTrace, by rw [hlogs, houtcome],
    hguard, by rw [hu]; exact hstack,
    by rw [hu]; exact hr, by rw [hu]; exact hexit,
    by rw [hwhole]; rfl, by rw [hwhole]; rfl⟩

/-- Checkpoint form at the serialized entry: an
    arbitrary fast checkpoint chain from the
    serialized entry whose continuation halts with
    `r` in `t` makes the whole fast execution halt
    with `r` in `t`, and the whole-program and
    whole-text-slice executions halt with the same
    `r` in `absState t`, traces and logs identical
    and the guard pc absent. Only the continuation
    halt has to be checked; the running chain
    segments discharge themselves, and a halt
    needs no non-guard side condition. -/
theorem serEntry_wholeSlice_checkpoint_halted
    {fp : FProg}
    {imageLen entryPc k : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    {send t : FState} {ms : List Nat} {r : Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hchain : RunningCheckpoints fp
      (serFastEntry imageLen entryPc entries ix prog)
      ms send)
    (hcont : (runFastTraceFuel fp k send).1
        = .halted r t) :
    (runFastTraceFuel fp (ms.sum + k)
        (serFastEntry imageLen entryPc entries ix
          prog)).1 = .halted r t
      ∧ runFuel (absProg fp) (ms.sum + k)
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = .halted r (absState t)
      ∧ runFuel
            (progOfSlice 0
              (fpSliceSlots fp 0 (fp.slotCount + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) (ms.sum + k)
            (serAbsEntry imageLen entryPc entries ix
              prog)
          = .halted r (absState t)
      ∧ (runFastTraceFuel fp (ms.sum + k)
            (serFastEntry imageLen entryPc entries ix
              prog)).2
          = traceFuel (absProg fp) (ms.sum + k)
              (serAbsEntry imageLen entryPc entries ix
                prog)
      ∧ fOutcomeLogs
            (runFastTraceFuel fp (ms.sum + k)
              (serFastEntry imageLen entryPc entries ix
                prog)).1
          = outcomeLogs
              (runFuel (absProg fp) (ms.sum + k)
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ fp.slotCount ∉ traceFuel (absProg fp)
            (ms.sum + k)
            (serAbsEntry imageLen entryPc entries ix
              prog) := by
  have hsim := absSim_serEntry imageLen entryPc
    entries ix prog
  have hfastWhole : (runFastTraceFuel fp (ms.sum + k)
        (serFastEntry imageLen entryPc entries ix
          prog)).1 = .halted r t := by
    rw [runFastTraceFuel_runningCheckpoints_outcome
      hchain k]
    exact hcont
  have hwhole : runFuel (absProg fp) (ms.sum + k)
        (serAbsEntry imageLen entryPc entries ix prog)
      = .halted r (absState t) :=
    (absSim_runFuel_halted_iff hbound hsim).mp
      ⟨t, hfastWhole, rfl⟩
  obtain ⟨-, hslice, -, hfastTrace, hlogs, hguardNot,
    -, -, -, -, -⟩ :=
    serEntry_wholeSlice_halted_characterization
      hbound hWF hcount hix hprog r (absState t)
      hwhole
  exact ⟨hfastWhole, hwhole, hslice, hfastTrace,
    hlogs, hguardNot⟩

/-- The outcome trichotomy composed with the guard
    dichotomy at the serialized entry: at every
    fuel the whole-program outcome is running,
    halted, a non-guard fault, or the guard fault
    (the iteration-36 trichotomy with the fault
    class refined by the iteration-43/44 fault
    characterization). In the running, halted and
    non-guard-fault cases the whole-text slice
    outcome equals the whole-program outcome
    outright, the fast trace and log sequence
    agree, and the guard pc is absent; in the
    guard-fault case the slice outcome differs
    from the whole-program outcome and the guard
    pc is in the trace. The guard fault is the
    exact and only divergence, and no trace or
    outcome hypothesis remains. Equivalence for
    all inputs is still not proved: this is the
    model against itself, not against the ELF. -/
theorem serEntry_outcome_trichotomy_guard
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ ((∃ s', runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries
                ix prog) = .running s')
          ∨ (∃ r s', runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries
                ix prog) = .halted r s')
          ∨ (∃ f s', runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries
                ix prog) = .fault f s'
              ∧ f ≠ .pcOutOfText fp.slotCount)
          ∨ (∃ s', runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries
                ix prog)
              = .fault (.pcOutOfText fp.slotCount)
                  s'))
      ∧ (∀ s', runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries
                ix prog) = .running s' →
          runFuel
              (progOfSlice 0
                (fpSliceSlots fp 0 (fp.slotCount + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries
                ix prog)
            = runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
            ∧ (runFastTraceFuel fp n
                  (serFastEntry imageLen entryPc
                    entries ix prog)).2
                = traceFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc
                      entries ix prog)
            ∧ fOutcomeLogs
                  (runFastTraceFuel fp n
                    (serFastEntry imageLen entryPc
                      entries ix prog)).1
                = outcomeLogs
                    (runFuel (absProg fp) n
                        (serAbsEntry imageLen entryPc
                          entries ix prog))
            ∧ fp.slotCount ∉ traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ (∀ (r : Nat) (s' : State),
          runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries
                ix prog) = .halted r s' →
          runFuel
              (progOfSlice 0
                (fpSliceSlots fp 0 (fp.slotCount + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries
                ix prog)
            = .halted r s'
            ∧ (∃ t, (runFastTraceFuel fp n
                  (serFastEntry imageLen entryPc
                    entries ix prog)).1
                = .halted r t ∧ s' = absState t)
            ∧ fp.slotCount ∉ traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ (∀ (f : Fault) (s' : State),
          runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries
                ix prog) = .fault f s' →
          f ≠ .pcOutOfText fp.slotCount →
          runFuel
              (progOfSlice 0
                (fpSliceSlots fp 0 (fp.slotCount + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries
                ix prog)
            = .fault f s'
            ∧ (∃ t, (runFastTraceFuel fp n
                  (serFastEntry imageLen entryPc
                    entries ix prog)).1
                = .fault f t ∧ s' = absState t)
            ∧ fp.slotCount ∉ traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog))
      ∧ (∀ s', runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries
                ix prog)
              = .fault (.pcOutOfText fp.slotCount)
                  s' →
          runFuel
              (progOfSlice 0
                (fpSliceSlots fp 0 (fp.slotCount + 1))
                fp.syscalls fp.textOffset fp.imageLen
                fp.textLen) n
              (serAbsEntry imageLen entryPc entries
                ix prog)
            ≠ runFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
            ∧ fp.slotCount ∈ traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)) := by
  obtain ⟨hdeser, -⟩ :=
    serEntry_wholeSlice_unconditional hbound hWF
      hcount hix hprog (imageLen := imageLen)
      (entryPc := entryPc) (n := n)
  have hsim := absSim_serEntry imageLen entryPc
    entries ix prog
  have hfastTrace : (runFastTraceFuel fp n
        (serFastEntry imageLen entryPc entries ix
          prog)).2
      = traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) :=
    (runFastTraceFuel_absSim_of_dstBoundOk hbound n
      (serFastEntry imageLen entryPc entries ix prog)
      (serAbsEntry imageLen entryPc entries ix prog)
      hsim).2
  have hlogs : fOutcomeLogs
        (runFastTraceFuel fp n
          (serFastEntry imageLen entryPc entries ix
            prog)).1
      = outcomeLogs
          (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)) :=
    absOutcomeSim_logs
      (runFastTraceFuel_absSim_of_dstBoundOk hbound n
        (serFastEntry imageLen entryPc entries ix
          prog)
        (serAbsEntry imageLen entryPc entries ix
          prog) hsim).1
  have hcases : (∃ s', runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running s')
      ∨ (∃ r s', runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) = .halted r s')
      ∨ (∃ f s', runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) = .fault f s'
          ∧ f ≠ .pcOutOfText fp.slotCount)
      ∨ (∃ s', runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
          = .fault (.pcOutOfText fp.slotCount) s') := by
    cases hwhole : runFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) with
    | running s' => exact Or.inl ⟨s', rfl⟩
    | halted r s' =>
        exact Or.inr (Or.inl ⟨r, s', rfl⟩)
    | fault f s' =>
        by_cases hf : f = .pcOutOfText fp.slotCount
        · exact Or.inr (Or.inr (Or.inr
            ⟨s', by rw [hf]⟩))
        · exact Or.inr (Or.inr (Or.inl
            ⟨f, s', rfl, hf⟩))
  refine ⟨hdeser, hcases, ?_, ?_, ?_, ?_⟩
  · intro s' hwhole
    have hne : ¬ ∃ s'', runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
        = .fault (.pcOutOfText fp.slotCount) s'' :=
      fun ⟨s'', hguard⟩ => by
        rw [hwhole] at hguard
        cases hguard
    obtain ⟨-, -, -, -, houtcome, hguard⟩ :=
      serEntry_wholeSlice_outcome_trace_of_ne_guard_fault
        hbound hWF hcount hix hprog hne
    exact ⟨houtcome, hfastTrace, hlogs, hguard⟩
  · intro r s' hwhole
    obtain ⟨hfast, hslice, -, -, -, hguard, -, -,
      -, -, -⟩ :=
      serEntry_wholeSlice_halted_characterization
        hbound hWF hcount hix hprog r s' hwhole
    exact ⟨hslice, hfast, hguard⟩
  · intro f s' hwhole hf
    obtain ⟨hfast, hslice, -, -, -, hguard, -⟩ :=
      (serEntry_wholeSlice_fault_characterization
        hbound hWF hcount hix hprog).1 f s' hwhole hf
    exact ⟨hslice, hfast, hguard⟩
  · intro s' hwhole
    obtain ⟨-, hsliceNe, hguardMem⟩ :=
      (serEntry_wholeSlice_fault_characterization
        hbound hWF hcount hix hprog).2 s' hwhole
    exact ⟨hsliceNe, hguardMem⟩



/- In-text bound reduced to entry plus static
   successor closure, and weakened at the guard
   slot. Iterations 44/45 left, for a proper
   slice [base, base + N), exactly one assumed
   trace property: every in-text pc of the trace
   lies in the slice. That is a dynamic property
   of one input at one fuel. This section
   replaces it with a static property of the
   program and the slice alone. A running step's
   successor pc is classified exactly
   (`step_running_pc_cases`): pc + 1, pc + 2 for
   lddw, a jump target, a call target, a callx
   target computed from a register, or the return
   pc of the top frame; the stack is unchanged,
   pushed with return pc pc + 1, or popped.
   Every successor except callx and the frame
   return is therefore determined by the
   instruction at the pc, and the frame return
   is the pc + 1 of an earlier call. So a pc set
   P that contains the entry pc, contains every
   static successor of its members (fallthrough,
   lddw + 2, jump and call targets, and the
   return pc + 1 of a call), and contains no
   callx pc, contains every pc of every trace
   from that entry at every fuel, whatever the
   registers and memory do (`PcClosed`,
   `step_running_invariant`,
   `traceFuel_mem_of_pcClosed`): the call stack
   invariant (every frame return pc in P) is
   preserved because a push stores pc + 1, which
   closure covers, and a pop returns to a frame
   the invariant already covers. Callx is the
   one genuinely dynamic successor, so closure
   excludes it outright rather than assuming a
   register value. Specialized to the slice
   predicate (in-text pcs lie in [base, base+N)),
   the in-text bound follows from entry in the
   slice plus static closure of that predicate
   (`inText_bound_of_pcClosed`), and the proper
   slice dichotomy follows with no trace
   hypothesis at all
   (`serEntry_fpSlice_dichotomy_of_pcClosed`).
   What remains assumed is exactly that static
   closure: a finite, input-independent check
   over the slice pcs (every jump/call target
   from an in-slice in-text pc lands in the
   slice or out of the text, no fallthrough or
   lddw step crosses the top edge in-text, no
   callx in the slice). It is not claimed for
   any particular proper slice of any particular
   program: the decided Memo traces leave the
   512-slot entrypoint slice at step 4, so that
   slice is not closed, and no theorem here
   shows a proper closed slice exists for Memo.
   Separately, the in-text bound itself is
   weakened at the guard slot: allowing the
   guard pc base + N in the trace, under the
   decode condition of `fpSlice_agreeAt_guard`,
   still gives the full dichotomy
   (`serEntry_fpSlice_dichotomy_of_inText_bound_guard`),
   so the bound in its weakest form is
   [base, base + N] with that one decode fact.
   Whole-program equivalence is not proved,
   unvisited does not mean unreachable, and this
   is the model against itself, not against the
   ELF or Agave. proof/sbpf_intext.py
   kernel-decides the census over one hundred
   thirteen executions. -/

/-- A running load step advances to pc + 1 with
    the stack unchanged. -/
theorem loadStep_running_pc_stack {s : State}
    {size dst addr : Nat} {s' : State}
    (h : loadStep s size dst addr = .running s') :
    s'.pc = s.pc + 1 ∧ s'.stack = s.stack := by
  unfold loadStep at h
  split at h
  · injection h with h'
    subst h'
    exact ⟨rfl, rfl⟩
  · cases h

/-- A running store step advances to pc + 1 with
    the stack unchanged. -/
theorem storeStep_running_pc_stack {s : State}
    {size addr value : Nat} {s' : State}
    (h : storeStep s size addr value = .running s') :
    s'.pc = s.pc + 1 ∧ s'.stack = s.stack := by
  unfold storeStep at h
  split at h
  · injection h with h'
    subst h'
    exact ⟨rfl, rfl⟩
  · split at h <;> cases h

/-- A running syscall step advances to pc + 1
    with the stack unchanged, for every syscall:
    the `next` wrapper is the only running exit. -/
theorem syscallStep_running_pc_stack {s : State}
    {sys : Syscall} {s' : State}
    (h : syscallStep s sys = .running s') :
    s'.pc = s.pc + 1 ∧ s'.stack = s.stack := by
  cases sys <;> unfold syscallStep at h <;>
    dsimp only at h <;>
    (try split at h) <;> (try split at h) <;>
    cases h <;> exact ⟨rfl, rfl⟩

/-- A running call push lands at the target with
    one frame pushed whose return pc is pc + 1. -/
theorem callTo_running_pc_stack {s : State}
    {target : Nat} {s' : State}
    (h : callTo s target = .running s') :
    s'.pc = target
      ∧ ∃ frame, s'.stack = frame :: s.stack
          ∧ frame.retPc = s.pc + 1 := by
  unfold callTo at h
  split at h
  · cases h
  · injection h with h'
    subst h'
    exact ⟨rfl, _, rfl, rfl⟩

/-- Successor-pc classification, exact: a running
    step's successor pc is pc + 1, pc + 2 (lddw),
    a jump target, a call-immediate target (no
    syscall at the pc), a callx target computed
    from the named register by one of the two
    address formulas, or the return pc of the top
    frame at an exit; and its stack is unchanged,
    pushed with return pc pc + 1, or popped to
    the frame's rest. Every successor except
    callx and the frame return is determined by
    the instruction at the pc alone. -/
theorem step_running_pc_cases {prog : Prog}
    {s s' : State}
    (h : step prog s = .running s') :
    (s'.pc = s.pc + 1 ∨ s'.pc = s.pc + 2
      ∨ (∃ code dst src imm off useReg target,
          prog.insnAt s.pc
            = some (.jump code dst src imm off
                useReg)
            ∧ relPc s.pc off = some target
            ∧ s'.pc = target)
      ∨ (∃ imm target,
          prog.insnAt s.pc = some (.callImm imm)
            ∧ prog.syscallAt s.pc = none
            ∧ relPc s.pc imm = some target
            ∧ s'.pc = target)
      ∨ (∃ reg, prog.insnAt s.pc = some (.callx reg)
            ∧ (s'.pc = (s.regs reg - programBase
                  - prog.textOffset) / 8
                ∨ s'.pc = s.regs reg / 8))
      ∨ (∃ frame rest,
          prog.insnAt s.pc = some .exit
            ∧ s.stack = frame :: rest
            ∧ s'.pc = frame.retPc))
    ∧ (s'.stack = s.stack
        ∨ (∃ frame, s'.stack = frame :: s.stack
            ∧ frame.retPc = s.pc + 1)
        ∨ (∃ frame rest, s.stack = frame :: rest
            ∧ s'.stack = rest)) := by
  cases hinsn : prog.insnAt s.pc with
  | none =>
      unfold step at h
      rw [hinsn] at h
      cases h
  | some insn =>
      cases insn with
      | unsupported op =>
          unfold step at h
          rw [hinsn] at h
          cases h
      | exit =>
          cases hstack : s.stack with
          | nil =>
              unfold step at h
              rw [hinsn, hstack] at h
              cases h
          | cons frame rest =>
              unfold step at h
              rw [hinsn, hstack] at h
              injection h with h'
              subst h'
              exact ⟨Or.inr (Or.inr (Or.inr (Or.inr
                  (Or.inr ⟨frame, rest, rfl,
                    rfl, rfl⟩)))),
                Or.inr (Or.inr ⟨frame, rest, rfl,
                  rfl⟩)⟩
      | alu wide code dst src imm useReg =>
          unfold step at h
          rw [hinsn] at h
          dsimp only at h
          split at h
          · injection h with h'
            subst h'
            exact ⟨Or.inl rfl, Or.inl rfl⟩
          · split at h
            · cases h
            · injection h with h'
              subst h'
              exact ⟨Or.inl rfl, Or.inl rfl⟩
      | jump code dst src imm off useReg =>
          unfold step at h
          rw [hinsn] at h
          dsimp only at h
          split at h
          · cases h
          · injection h with h'
            subst h'
            exact ⟨Or.inl rfl, Or.inl rfl⟩
          · split at h
            · cases h
            · rename_i target hrel
              injection h with h'
              subst h'
              exact ⟨Or.inr (Or.inr (Or.inl
                  ⟨code, dst, src, imm, off, useReg,
                    target, rfl, hrel, rfl⟩)),
                Or.inl rfl⟩
      | load size dst src off =>
          have hstep : step prog s = loadStep s size
              dst ((s.regs src : Int) + off).toNat := by
            unfold step; rw [hinsn]
          rw [hstep] at h
          obtain ⟨hpc, hstack⟩ :=
            loadStep_running_pc_stack h
          exact ⟨Or.inl hpc, Or.inl hstack⟩
      | storeImm size dst off imm =>
          have hstep : step prog s = storeStep s size
              ((s.regs dst : Int) + off).toNat
              (u64 imm) := by
            unfold step; rw [hinsn]
          rw [hstep] at h
          obtain ⟨hpc, hstack⟩ :=
            storeStep_running_pc_stack h
          exact ⟨Or.inl hpc, Or.inl hstack⟩
      | storeReg size dst src off =>
          have hstep : step prog s = storeStep s size
              ((s.regs dst : Int) + off).toNat
              (s.regs src) := by
            unfold step; rw [hinsn]
          rw [hstep] at h
          obtain ⟨hpc, hstack⟩ :=
            storeStep_running_pc_stack h
          exact ⟨Or.inl hpc, Or.inl hstack⟩
      | lddw dst imm64 =>
          unfold step at h
          rw [hinsn] at h
          injection h with h'
          subst h'
          exact ⟨Or.inr (Or.inl rfl), Or.inl rfl⟩
      | callImm imm =>
          cases hsys : prog.syscallAt s.pc with
          | some sys =>
              have hstep : step prog s
                  = syscallStep s sys := by
                unfold step; rw [hinsn, hsys]
              rw [hstep] at h
              obtain ⟨hpc, hstack⟩ :=
                syscallStep_running_pc_stack h
              exact ⟨Or.inl hpc, Or.inl hstack⟩
          | none =>
              cases hrel : relPc s.pc imm with
              | none =>
                  unfold step at h
                  rw [hinsn] at h
                  dsimp only at h
                  rw [hsys, hrel] at h
                  cases h
              | some target =>
                  have hstep : step prog s
                      = callTo s target := by
                    unfold step; rw [hinsn]
                    simp [hsys, hrel]
                  rw [hstep] at h
                  obtain ⟨hpc, frame, hstack, hret⟩ :=
                    callTo_running_pc_stack h
                  exact ⟨Or.inr (Or.inr (Or.inr
                      (Or.inl ⟨imm, target, rfl,
                        rfl, hrel, hpc⟩))),
                    Or.inr (Or.inl ⟨frame, hstack,
                      hret⟩)⟩
      | callx reg =>
          by_cases h1 : programBase ≤ s.regs reg
              ∧ s.regs reg
                < programBase + prog.imageLen
          · have hstep : step prog s = callTo s
                ((s.regs reg - programBase
                  - prog.textOffset) / 8) := by
              unfold step; rw [hinsn]; simp [h1]
            rw [hstep] at h
            obtain ⟨hpc, frame, hstack, hret⟩ :=
              callTo_running_pc_stack h
            exact ⟨Or.inr (Or.inr (Or.inr (Or.inr
                (Or.inl ⟨reg, rfl, Or.inl hpc⟩)))),
              Or.inr (Or.inl ⟨frame, hstack, hret⟩)⟩
          · by_cases h2 : s.regs reg < prog.textLen
            · have hstep : step prog s
                  = callTo s (s.regs reg / 8) := by
                unfold step; rw [hinsn]; simp [h1, h2]
              rw [hstep] at h
              obtain ⟨hpc, frame, hstack, hret⟩ :=
                callTo_running_pc_stack h
              exact ⟨Or.inr (Or.inr (Or.inr (Or.inr
                  (Or.inl ⟨reg, rfl,
                    Or.inr hpc⟩)))),
                Or.inr (Or.inl ⟨frame, hstack,
                  hret⟩)⟩
            · unfold step at h
              rw [hinsn] at h
              dsimp only at h
              simp [h1, h2] at h

/-- Static successor closure of a pc set: every
    static successor of a member pc is a member.
    Fallthrough pc + 1 for jump, call and the
    pc + 1 instructions, pc + 2 for lddw, jump
    and call targets, the call return pc + 1
    (the fallthrough clause of a call), no
    successor needed at an exit (the return pc
    is covered by the stack invariant), and at a
    callx the return pc + 1 plus every allowed
    callx target in `T`: the callx target itself
    is register-computed, so no static clause
    can cover it, and `T` is exactly where the
    remaining dynamic assumption lives (every
    callx step actually taken lands in `T`).
    With `T` the slice predicate itself that
    assumption is only that callx successors
    satisfy the bound. A pc with no instruction
    faults in place and needs no clause. The
    closure itself is a property of the program
    and the sets alone: no input, fuel, register
    or memory value occurs in it. -/
def PcClosed (prog : Prog) (P T : Nat → Prop) :
    Prop :=
  ∀ pc, P pc → ∀ insn, prog.insnAt pc = some insn →
    match insn with
    | .jump _ _ _ _ off _ =>
        P (pc + 1)
          ∧ ∀ target, relPc pc off = some target →
              P target
    | .callImm imm =>
        P (pc + 1)
          ∧ (prog.syscallAt pc = none →
              ∀ target, relPc pc imm = some target →
                P target)
    | .lddw _ _ => P (pc + 2)
    | .callx _ =>
        P (pc + 1)
          ∧ ∀ target, T target → P target
    | .exit => True
    | _ => P (pc + 1)

/-- The closure invariant is preserved by a
    running step: if the pc and every frame
    return pc are in a statically closed set,
    the successor pc and every successor frame
    return pc are too. The push case stores
    pc + 1, covered by the call clause; the pop
    case returns to the top frame, covered by
    the stack invariant; the callx case is the
    one dynamic input, that this callx step
    lands in the allowed target set `T`. -/
theorem step_running_invariant {prog : Prog}
    {P T : Nat → Prop} (hclosed : PcClosed prog P T)
    {s s' : State} (hpc : P s.pc)
    (hstack : ∀ frame ∈ s.stack, P frame.retPc)
    (hstep : step prog s = .running s')
    (hcallx : ∀ reg,
      prog.insnAt s.pc = some (.callx reg) →
      T s'.pc) :
    P s'.pc ∧ ∀ frame ∈ s'.stack, P frame.retPc := by
  cases hinsn : prog.insnAt s.pc with
  | none =>
      unfold step at hstep
      rw [hinsn] at hstep
      cases hstep
  | some insn =>
      have hclause := hclosed s.pc hpc insn hinsn
      cases insn with
      | unsupported op =>
          unfold step at hstep
          rw [hinsn] at hstep
          cases hstep
      | exit =>
          cases hstackEq : s.stack with
          | nil =>
              unfold step at hstep
              rw [hinsn, hstackEq] at hstep
              cases hstep
          | cons frame rest =>
              unfold step at hstep
              rw [hinsn, hstackEq] at hstep
              injection hstep with h'
              subst h'
              refine ⟨hstack frame ?_, fun f hf =>
                hstack f ?_⟩
              · rw [hstackEq]
                exact List.mem_cons_self
              · rw [hstackEq]
                exact List.mem_cons_of_mem _ hf
      | alu wide code dst src imm useReg =>
          unfold step at hstep
          rw [hinsn] at hstep
          dsimp only at hstep
          split at hstep
          · injection hstep with h'
            subst h'
            exact ⟨hclause, fun f hf => hstack f hf⟩
          · split at hstep
            · cases hstep
            · injection hstep with h'
              subst h'
              exact ⟨hclause, fun f hf => hstack f hf⟩
      | jump code dst src imm off useReg =>
          unfold step at hstep
          rw [hinsn] at hstep
          dsimp only at hstep
          split at hstep
          · cases hstep
          · injection hstep with h'
            subst h'
            exact ⟨hclause.1, fun f hf => hstack f hf⟩
          · split at hstep
            · cases hstep
            · rename_i target hrel
              injection hstep with h'
              subst h'
              exact ⟨hclause.2 target hrel,
                fun f hf => hstack f hf⟩
      | load size dst src off =>
          have hstepEq : step prog s = loadStep s
              size dst ((s.regs src : Int) + off).toNat := by
            unfold step; rw [hinsn]
          rw [hstepEq] at hstep
          obtain ⟨hpc', hstack'⟩ :=
            loadStep_running_pc_stack hstep
          exact ⟨hpc' ▸ hclause,
            hstack' ▸ hstack⟩
      | storeImm size dst off imm =>
          have hstepEq : step prog s = storeStep s
              size ((s.regs dst : Int) + off).toNat
              (u64 imm) := by
            unfold step; rw [hinsn]
          rw [hstepEq] at hstep
          obtain ⟨hpc', hstack'⟩ :=
            storeStep_running_pc_stack hstep
          exact ⟨hpc' ▸ hclause,
            hstack' ▸ hstack⟩
      | storeReg size dst src off =>
          have hstepEq : step prog s = storeStep s
              size ((s.regs dst : Int) + off).toNat
              (s.regs src) := by
            unfold step; rw [hinsn]
          rw [hstepEq] at hstep
          obtain ⟨hpc', hstack'⟩ :=
            storeStep_running_pc_stack hstep
          exact ⟨hpc' ▸ hclause,
            hstack' ▸ hstack⟩
      | lddw dst imm64 =>
          unfold step at hstep
          rw [hinsn] at hstep
          injection hstep with h'
          subst h'
          exact ⟨hclause, fun f hf => hstack f hf⟩
      | callImm imm =>
          cases hsys : prog.syscallAt s.pc with
          | some sys =>
              have hstepEq : step prog s
                  = syscallStep s sys := by
                unfold step; rw [hinsn, hsys]
              rw [hstepEq] at hstep
              obtain ⟨hpc', hstack'⟩ :=
                syscallStep_running_pc_stack hstep
              exact ⟨hpc' ▸ hclause.1,
                hstack' ▸ hstack⟩
          | none =>
              cases hrel : relPc s.pc imm with
              | none =>
                  unfold step at hstep
                  rw [hinsn] at hstep
                  dsimp only at hstep
                  rw [hsys, hrel] at hstep
                  cases hstep
              | some target =>
                  have hstepEq : step prog s
                      = callTo s target := by
                    unfold step; rw [hinsn]
                    simp [hsys, hrel]
                  rw [hstepEq] at hstep
                  obtain ⟨hpc', frame, hstack', hret⟩ :=
                    callTo_running_pc_stack hstep
                  refine ⟨hpc' ▸ hclause.2 hsys target
                      hrel, fun f hf => ?_⟩
                  rw [hstack'] at hf
                  cases hf with
                  | head => rw [hret]; exact hclause.1
                  | tail _ hf => exact hstack f hf
      | callx reg =>
          have htarget : T s'.pc := hcallx reg hinsn
          by_cases h1 : programBase ≤ s.regs reg
              ∧ s.regs reg
                < programBase + prog.imageLen
          · have hstepEq : step prog s = callTo s
                ((s.regs reg - programBase
                  - prog.textOffset) / 8) := by
              unfold step; rw [hinsn]; simp [h1]
            rw [hstepEq] at hstep
            obtain ⟨-, frame, hstack', hret⟩ :=
              callTo_running_pc_stack hstep
            refine ⟨hclause.2 s'.pc htarget,
              fun f hf => ?_⟩
            rw [hstack'] at hf
            cases hf with
            | head => rw [hret]; exact hclause.1
            | tail _ hf => exact hstack f hf
          · by_cases h2 : s.regs reg < prog.textLen
            · have hstepEq : step prog s
                  = callTo s (s.regs reg / 8) := by
                unfold step; rw [hinsn]; simp [h1, h2]
              rw [hstepEq] at hstep
              obtain ⟨-, frame, hstack', hret⟩ :=
                callTo_running_pc_stack hstep
              refine ⟨hclause.2 s'.pc htarget,
                fun f hf => ?_⟩
              rw [hstack'] at hf
              cases hf with
              | head => rw [hret]; exact hclause.1
              | tail _ hf => exact hstack f hf
            · unfold step at hstep
              rw [hinsn] at hstep
              dsimp only at hstep
              simp [h1, h2] at hstep

/-- Every pc of every trace from a member entry
    state of a statically closed set is a member,
    at every fuel: the trace is a connected
    successor chain (`step_running_pc_cases`)
    and the invariant (`step_running_invariant`)
    carries membership along it. No hypothesis
    on registers, memory, input or outcome. -/
theorem traceFuel_mem_of_pcClosed {prog : Prog}
    {P T : Nat → Prop}
    (hclosed : PcClosed prog P T) :
    ∀ (n : Nat) (s : State), P s.pc →
      (∀ frame ∈ s.stack, P frame.retPc) →
      (∀ (m : Nat) (t : State),
        runFuel prog m s = .running t →
        ∀ (reg : Nat) (t' : State),
          prog.insnAt t.pc = some (.callx reg) →
          step prog t = .running t' → T t'.pc) →
      ∀ pc ∈ traceFuel prog n s, P pc := by
  intro n
  induction n with
  | zero =>
      intro s _ _ _ pc hpc
      simp [traceFuel] at hpc
  | succ n ih =>
      intro s hpc0 hstack hcallx pc hpc
      rw [traceFuel_succ] at hpc
      cases hstep : step prog s with
      | running s' =>
          rw [hstep] at hpc
          cases hpc with
          | head => exact hpc0
          | tail _ hmem =>
              obtain ⟨hpc', hstack'⟩ :=
                step_running_invariant hclosed hpc0
                  hstack hstep
                  (fun reg hinsn => hcallx 0 s rfl reg
                    s' hinsn hstep)
              refine ih s' hpc' hstack' ?_ pc hmem
              intro m t hrun reg t' hinsn hstep'
              refine hcallx (m + 1) t ?_ reg t'
                hinsn hstep'
              simp only [runFuel, hstep]
              exact hrun
      | halted r s' =>
          rw [hstep] at hpc
          simp only [List.mem_cons, List.not_mem_nil,
            or_false] at hpc
          rw [hpc]
          exact hpc0
      | fault f s' =>
          rw [hstep] at hpc
          simp only [List.mem_cons, List.not_mem_nil,
            or_false] at hpc
          rw [hpc]
          exact hpc0

/-- The invariant at a running fuel boundary:
    a running outcome state of a closed-set
    entry is again a member with member return
    pcs, so closure composes across fuel splits
    and checkpoint chains. -/
theorem runFuel_running_invariant {prog : Prog}
    {P T : Nat → Prop}
    (hclosed : PcClosed prog P T) :
    ∀ (n : Nat) (s s' : State), P s.pc →
      (∀ frame ∈ s.stack, P frame.retPc) →
      (∀ (m : Nat) (t : State),
        runFuel prog m s = .running t →
        ∀ (reg : Nat) (t' : State),
          prog.insnAt t.pc = some (.callx reg) →
          step prog t = .running t' → T t'.pc) →
      runFuel prog n s = .running s' →
      P s'.pc ∧ ∀ frame ∈ s'.stack, P frame.retPc := by
  intro n
  induction n with
  | zero =>
      intro s s' hpc0 hstack _ hrun
      simp only [runFuel, Outcome.running.injEq]
        at hrun
      subst hrun
      exact ⟨hpc0, hstack⟩
  | succ n ih =>
      intro s s' hpc0 hstack hcallx hrun
      cases hstep : step prog s with
      | running t =>
          have hrun' : runFuel prog n t
              = .running s' := by
            have h := hrun
            simp only [runFuel, hstep] at h
            exact h
          obtain ⟨hpc', hstack'⟩ :=
            step_running_invariant hclosed hpc0
              hstack hstep
              (fun reg hinsn => hcallx 0 s rfl reg
                t hinsn hstep)
          refine ih t s' hpc' hstack' ?_ hrun'
          intro m u hrunU reg u' hinsn hstep'
          refine hcallx (m + 1) u ?_ reg u'
            hinsn hstep'
          simp only [runFuel, hstep]
          exact hrunU
      | halted r t =>
          simp only [runFuel, hstep] at hrun
          cases hrun
      | fault f t =>
          simp only [runFuel, hstep] at hrun
          cases hrun

/-- The slice predicate whose closure discharges
    the in-text bound: in-text pcs lie in
    [base, base + N); out-of-text pcs are
    unrestricted, as the guard characterization
    already handles them. -/
def InTextSlice (fp : FProg) (base N pc : Nat) :
    Prop :=
  pc < fp.slotCount → base ≤ pc ∧ pc < base + N

/-- The in-text bound from entry plus static
    closure: if the entry pc lies in
    [base, base + N) and the slice predicate is
    statically closed for the whole program,
    then every in-text pc of the serialized-entry
    trace, at every fuel and for every input,
    lies in the slice. The dynamic trace
    hypothesis of
    `serEntry_fpSlice_outcome_trace_of_inText_bound`
    is replaced by a finite static check over
    the slice pcs; whether that check passes
    for a given proper slice is not claimed. -/
theorem inText_bound_of_pcClosed {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {T : Nat → Prop}
    {entries : List SerEntry} {ix prog : List Nat}
    (hentry : base ≤ entryPc ∧ entryPc < base + N)
    (hclosed : PcClosed (absProg fp)
      (InTextSlice fp base N) T)
    (hcallx : ∀ (m : Nat) (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        T t'.pc) :
    ∀ pc, pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      pc < fp.slotCount →
      base ≤ pc ∧ pc < base + N := by
  intro pc hpc htext
  have hmem := traceFuel_mem_of_pcClosed hclosed n
    (serAbsEntry imageLen entryPc entries ix prog)
    (fun _ => hentry) (fun frame hf => by
      simp [serAbsEntry, initState] at hf)
    hcallx pc hpc
  exact hmem htext

/-- Proper-slice dichotomy from entry plus
    static closure: entry in the slice, static
    closure of the slice predicate, and callx
    steps landing in `T` give the full dichotomy
    of `serEntry_fpSlice_dichotomy_of_inText_bound`
    at every fuel. What remains assumed is
    exactly the static closure and the
    callx-target condition (and the
    serialized-entry well-formedness and
    destination bound); no theorem here shows
    closure holds for a particular proper slice
    of a particular program, and for the pinned
    Memo ELF it fails for every proper interval
    slice containing the entry pc. -/
theorem serEntry_fpSlice_dichotomy_of_pcClosed
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {T : Nat → Prop}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hentry : base ≤ entryPc ∧ entryPc < base + N)
    (hclosed : PcClosed (absProg fp)
      (InTextSlice fp base N) T)
    (hcallx : ∀ (m : Nat) (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        T t'.pc) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ (((¬ ∃ pc s', fp.slotCount ≤ pc
              ∧ base ≤ pc ∧ pc ≤ base + N
              ∧ runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                = .fault (.pcOutOfText pc) s')
            ∧ runFuel
                (progOfSlice base
                  (fpSliceSlots fp base (N + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
              = runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
            ∧ traceFuel
                (progOfSlice base
                  (fpSliceSlots fp base (N + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
              = traceFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
            ∧ (runFastTraceFuel fp n
                  (serFastEntry imageLen entryPc entries
                    ix prog)).2
                = traceFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc entries
                      ix prog)
            ∧ fOutcomeLogs
                  (runFastTraceFuel fp n
                    (serFastEntry imageLen entryPc
                      entries ix prog)).1
                = outcomeLogs
                    (runFuel (absProg fp) n
                      (serAbsEntry imageLen entryPc
                        entries ix prog)))
          ∨ (∃ pc s', fp.slotCount ≤ pc
              ∧ base ≤ pc ∧ pc ≤ base + N
              ∧ runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                = .fault (.pcOutOfText pc) s'
              ∧ s'.pc = pc
              ∧ (traceFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc entries
                      ix prog)).getLast?
                  = some pc
              ∧ runFuel
                  (progOfSlice base
                    (fpSliceSlots fp base (N + 1))
                    fp.syscalls fp.textOffset
                    fp.imageLen fp.textLen) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                ≠ .fault (.pcOutOfText pc) s'
              ∧ runFuel
                  (progOfSlice base
                    (fpSliceSlots fp base (N + 1))
                    fp.syscalls fp.textOffset
                    fp.imageLen fp.textLen) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                ≠ runFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc entries
                      ix prog))) :=
  serEntry_fpSlice_dichotomy_of_inText_bound
    hbound hWF hcount hix hprog
    (inText_bound_of_pcClosed hentry hclosed
      hcallx)

/-- The in-text bound weakened at the guard
    slot: in-text trace pcs may lie in
    [base, base + N], the guard pc base + N
    included, provided the guard slot decodes
    the same with and without the following
    slot's immediate (the condition of
    `fpSlice_agreeAt_guard`). The dichotomy is
    otherwise unchanged. This is the weakest
    form of the bound the agreement
    characterization (`fpSlice_agreeAt_iff`)
    allows: one pc past the slice, exactly when
    its decode does not read past the slice. -/
theorem serEntry_fpSlice_dichotomy_of_inText_bound_guard
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hin : ∀ pc,
      pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      pc < fp.slotCount →
      base ≤ pc ∧ pc ≤ base + N)
    (hguardDecode :
      decodeSlot
          (pagedSlot fp.textPages fp.slotsPerPage
            (base + N)) []
        = decodeSlot
            (pagedSlot fp.textPages fp.slotsPerPage
              (base + N))
            (pagedSlot fp.textPages fp.slotsPerPage
              (base + N + 1))) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ (((¬ ∃ pc s', fp.slotCount ≤ pc
              ∧ base ≤ pc ∧ pc ≤ base + N
              ∧ runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                = .fault (.pcOutOfText pc) s')
            ∧ runFuel
                (progOfSlice base
                  (fpSliceSlots fp base (N + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
              = runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
            ∧ traceFuel
                (progOfSlice base
                  (fpSliceSlots fp base (N + 1))
                  fp.syscalls fp.textOffset fp.imageLen
                  fp.textLen) n
                (serAbsEntry imageLen entryPc entries
                  ix prog)
              = traceFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
            ∧ (runFastTraceFuel fp n
                  (serFastEntry imageLen entryPc entries
                    ix prog)).2
                = traceFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc entries
                      ix prog)
            ∧ fOutcomeLogs
                  (runFastTraceFuel fp n
                    (serFastEntry imageLen entryPc
                      entries ix prog)).1
                = outcomeLogs
                    (runFuel (absProg fp) n
                      (serAbsEntry imageLen entryPc
                        entries ix prog)))
          ∨ (∃ pc s', fp.slotCount ≤ pc
              ∧ base ≤ pc ∧ pc ≤ base + N
              ∧ runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                = .fault (.pcOutOfText pc) s'
              ∧ s'.pc = pc
              ∧ (traceFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc entries
                      ix prog)).getLast?
                  = some pc
              ∧ runFuel
                  (progOfSlice base
                    (fpSliceSlots fp base (N + 1))
                    fp.syscalls fp.textOffset
                    fp.imageLen fp.textLen) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                ≠ .fault (.pcOutOfText pc) s'
              ∧ runFuel
                  (progOfSlice base
                    (fpSliceSlots fp base (N + 1))
                    fp.syscalls fp.textOffset
                    fp.imageLen fp.textLen) n
                  (serAbsEntry imageLen entryPc entries
                    ix prog)
                ≠ runFuel (absProg fp) n
                    (serAbsEntry imageLen entryPc entries
                      ix prog))) := by
  by_cases hne : ∃ pc s', fp.slotCount ≤ pc
      ∧ base ≤ pc ∧ pc ≤ base + N
      ∧ runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
        = .fault (.pcOutOfText pc) s'
  · obtain ⟨pc, s', htext, hbase, hle, hrun⟩ := hne
    obtain ⟨hdeser, -⟩ :=
      serEntry_execution_absSim (imageLen := imageLen)
        (entryPc := entryPc) hbound hWF hcount
        hix hprog
    obtain ⟨hpc, -, -⟩ :=
      runFuel_pcOutOfText_spec n _ s' pc hrun
    have hlast : (traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)).getLast? = some pc := by
      have h := traceFuel_getLast?_of_ne_running n
        (serAbsEntry imageLen entryPc entries ix prog)
        (by rw [hrun]; simp [outcomeClass])
      rw [hrun] at h
      simpa [outcomeStatePc, hpc] using h
    have hsliceNe : runFuel
          (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
        ≠ .fault (.pcOutOfText pc) s' :=
      fpSlice_runFuel_ne_pcOutOfText_of_mem_range
        hbase (by omega)
    exact ⟨hdeser, Or.inr ⟨pc, s', htext, hbase,
      hle, hrun, hpc, hlast, hsliceNe,
      fun heq => hsliceNe (by rw [heq, hrun])⟩⟩
  · have hagree : AgreeUpTo (absProg fp)
        (progOfSlice base (fpSliceSlots fp base (N + 1))
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) n
        (serAbsEntry imageLen entryPc entries ix
          prog) := by
      apply agreeUpTo_of_trace_mem
      intro pc hpc
      by_cases htext : pc < fp.slotCount
      · obtain ⟨hbase, hle⟩ := hin pc hpc htext
        by_cases hlt : pc < base + N
        · exact fpSlice_agreeAt hbase (by omega)
            htext
        · have hpcEq : pc = base + N := by omega
          subst hpcEq
          exact fpSlice_agreeAt_guard hbase (by omega)
            htext hguardDecode
      · by_cases hout : pc < base ∨ base + N + 1 ≤ pc
        · exact fpSlice_agreeAt_out_of_text
            (by omega)
            (by rcases hout with h | h
                · exact Or.inl h
                · exact Or.inr (by omega))
        · exfalso
          have hnone : (absProg fp).insnAt pc = none := by
            simp [absProg, fInsnAt, htext]
          obtain ⟨s', hrun⟩ :=
            runFuel_pcOutOfText_iff.mpr ⟨hpc, hnone⟩
          exact hne ⟨pc, s', by omega, by omega,
            by omega, hrun⟩
    obtain ⟨hdeser, -, -, hfastTrace, htraceEq,
      hlogs, hlogs2⟩ :=
      serEntry_slice_outcome_trace_of_agreeUpTo
        hbound hWF hcount hix hprog hagree
    have houtcome : runFuel
          (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
        = runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog) :=
      (runFuel_congr_of_agreeUpTo
        (p := absProg fp)
        (q := progOfSlice base
          (fpSliceSlots fp base (N + 1))
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) rfl rfl rfl n _ hagree).symm
    refine ⟨hdeser, Or.inl ⟨hne, houtcome,
      htraceEq, ?_, ?_⟩⟩
    · rw [hfastTrace, htraceEq]
    · exact hlogs.trans hlogs2


/- Single composed serialized-entry statement.
   Iterations 36-46 proved the pieces separately:
   outcome classification (36), trace/log
   correspondence across fast, whole-program,
   direct-entry and slice layers (37/38), the
   slice hypothesis shrunk to guard avoidance and
   then to the in-text bound (39-42), exact fault
   (43), guard-fault (44) and halted (45)
   characterizations, and the in-text bound
   reduced to entry plus static successor closure
   with the callx-target condition, weakened at
   the guard slot (46). This section composes
   them into one statement,
   `SerEntryComposed`: the serialized buffer
   deserializes to the serialized triple; the
   whole-program outcome is running, halted or
   fault, no fourth case; outcome class, pc
   trace and sol_log_ sequence are identical
   across the fast, whole-program and
   direct-entry executions unconditionally; and
   either the slice execution is identical to
   the whole-program execution in outcome,
   class, trace and logs, with the running /
   halted / fault / guard characterizations
   stated exactly, or the one divergence occurs:
   a pcOutOfText fault at a pc at or past the
   slot count inside [base, base + N], last trace
   pc that pc, the slice outcome neither that
   fault nor the whole-program outcome, while
   fast, whole-program and direct-entry still
   agree. What remains assumed is stated exactly
   in each form and is shrunk where possible:
   the guard form
   (`serEntry_composed_of_inText_bound_guard`)
   assumes the in-text bound in its weakest
   iteration-46 form, in-text trace pcs in
   [base, base + N], and the guard-slot decode
   fact only when the guard pc is actually in
   the trace and in the text (strictly weaker
   than iteration 46's unconditional decode
   hypothesis, via
   `serEntry_fpSlice_dichotomy_of_inText_bound_guard_mem`);
   the closure form
   (`serEntry_composed_of_pcClosed`) assumes
   entry in [base, base + N), static successor
   closure of the slice predicate, and callx
   steps landing in the allowed target set only
   at fuels m < n (strictly weaker than
   iteration 46's all-fuels callx condition: a
   callx step at or after the fuel bound cannot
   occur in the fuel-n trace, via
   `traceFuel_mem_of_pcClosed_bounded` and
   `inText_bound_of_pcClosed_bounded`). The
   whole-text instance needs no hypothesis at
   all (`serEntry_composed_wholeSlice`): the
   bound holds trivially at base 0,
   N = slotCount, and the conditional decode
   fact is vacuous. For a proper slice of the
   pinned Memo ELF neither remaining hypothesis
   is discharged here: static closure fails for
   every proper interval slice containing the
   entry pc (iteration 46), so the bound still
   rests on the decided traces. This is the
   model against itself; it does not prove the
   model matches the ELF, the interpreter or
   Agave on any input, unvisited does not mean
   unreachable, and whole-program equivalence
   is not proved. proof/sbpf_composed.py
   kernel-decides the census over one hundred
   sixteen executions. -/

/-- Trace membership under static closure with the
    callx-target condition only at fuels below
    the trace fuel: a callx step at or after the
    fuel bound cannot occur in the trace, so the
    all-fuels condition of
    `traceFuel_mem_of_pcClosed` is shrunk to
    m < n. -/
theorem traceFuel_mem_of_pcClosed_bounded
    {prog : Prog} {P T : Nat → Prop}
    (hclosed : PcClosed prog P T) :
    ∀ (n : Nat) (s : State), P s.pc →
      (∀ frame ∈ s.stack, P frame.retPc) →
      (∀ (m : Nat), m < n → ∀ (t : State),
        runFuel prog m s = .running t →
        ∀ (reg : Nat) (t' : State),
          prog.insnAt t.pc = some (.callx reg) →
          step prog t = .running t' → T t'.pc) →
      ∀ pc ∈ traceFuel prog n s, P pc := by
  intro n
  induction n with
  | zero =>
      intro s _ _ _ pc hpc
      simp [traceFuel] at hpc
  | succ n ih =>
      intro s hpc0 hstack hcallx pc hpc
      rw [traceFuel_succ] at hpc
      cases hstep : step prog s with
      | running s' =>
          rw [hstep] at hpc
          cases hpc with
          | head => exact hpc0
          | tail _ hmem =>
              obtain ⟨hpc', hstack'⟩ :=
                step_running_invariant hclosed hpc0
                  hstack hstep
                  (fun reg hinsn => hcallx 0
                    (Nat.zero_lt_succ n) s rfl reg
                    s' hinsn hstep)
              refine ih s' hpc' hstack' ?_ pc hmem
              intro m hm t hrun reg t' hinsn hstep'
              refine hcallx (m + 1) (by omega) t ?_
                reg t' hinsn hstep'
              simp only [runFuel, hstep]
              exact hrun
      | halted r s' =>
          rw [hstep] at hpc
          simp only [List.mem_cons, List.not_mem_nil,
            or_false] at hpc
          rw [hpc]
          exact hpc0
      | fault f s' =>
          rw [hstep] at hpc
          simp only [List.mem_cons, List.not_mem_nil,
            or_false] at hpc
          rw [hpc]
          exact hpc0

/-- The in-text bound from entry plus static
    closure with the callx-target condition only
    at fuels m < n, the fuel of the bound: the
    bounded form of `inText_bound_of_pcClosed`. -/
theorem inText_bound_of_pcClosed_bounded
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {T : Nat → Prop}
    {entries : List SerEntry} {ix prog : List Nat}
    (hentry : base ≤ entryPc ∧ entryPc < base + N)
    (hclosed : PcClosed (absProg fp)
      (InTextSlice fp base N) T)
    (hcallx : ∀ (m : Nat), m < n → ∀ (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        T t'.pc) :
    ∀ pc, pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      pc < fp.slotCount →
      base ≤ pc ∧ pc < base + N := by
  intro pc hpc htext
  have hmem := traceFuel_mem_of_pcClosed_bounded
    hclosed n
    (serAbsEntry imageLen entryPc entries ix prog)
    (fun _ => hentry) (fun frame hf => by
      simp [serAbsEntry, initState] at hf)
    hcallx pc hpc
  exact hmem htext

/-- Proper-slice dichotomy under the weakest
    in-text bound, with the guard-slot decode
    fact assumed only when the guard pc is in
    the trace and in the text: the decode fact
    of iteration 46 is used at exactly that pc,
    so assuming it unconditionally was stronger
    than needed. The conclusion is the dichotomy
    of `serEntry_fpSlice_dichotomy_of_inText_bound`
    verbatim. -/
theorem serEntry_fpSlice_dichotomy_of_inText_bound_guard_mem
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hin : ∀ pc,
      pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      pc < fp.slotCount →
      base ≤ pc ∧ pc ≤ base + N)
    (hguardDecode :
      base + N ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      base + N < fp.slotCount →
      decodeSlot
          (pagedSlot fp.textPages fp.slotsPerPage
            (base + N)) []
        = decodeSlot
            (pagedSlot fp.textPages fp.slotsPerPage
              (base + N))
            (pagedSlot fp.textPages fp.slotsPerPage
              (base + N + 1))) :
    deserializeInput (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ (((¬ ∃ pc s', fp.slotCount ≤ pc
              ∧ base ≤ pc ∧ pc ≤ base + N
              ∧ runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
                = .fault (.pcOutOfText pc) s')
            ∧ runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
              = runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
            ∧ traceFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
              = traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
            ∧ (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).2
                = traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
            ∧ fOutcomeLogs (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).1
                = outcomeLogs (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)))
          ∨ (∃ pc s', fp.slotCount ≤ pc
              ∧ base ≤ pc ∧ pc ≤ base + N
              ∧ runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
                = .fault (.pcOutOfText pc) s'
              ∧ s'.pc = pc
              ∧ (traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)).getLast?
                  = some pc
              ∧ runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
                ≠ .fault (.pcOutOfText pc) s'
              ∧ runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
                ≠ runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog))) := by
  by_cases hne : ∃ pc s', fp.slotCount ≤ pc
      ∧ base ≤ pc ∧ pc ≤ base + N
      ∧ runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
        = .fault (.pcOutOfText pc) s'
  · obtain ⟨pc, s', htext, hbase, hle, hrun⟩ := hne
    obtain ⟨hdeser, -⟩ :=
      serEntry_execution_absSim (imageLen := imageLen)
        (entryPc := entryPc) hbound hWF hcount
        hix hprog
    obtain ⟨hpc, -, -⟩ :=
      runFuel_pcOutOfText_spec n _ s' pc hrun
    have hlast : (traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)).getLast? = some pc := by
      have h := traceFuel_getLast?_of_ne_running n
        (serAbsEntry imageLen entryPc entries ix prog)
        (by rw [hrun]; simp [outcomeClass])
      rw [hrun] at h
      simpa [outcomeStatePc, hpc] using h
    have hsliceNe : runFuel
          (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
        ≠ .fault (.pcOutOfText pc) s' :=
      fpSlice_runFuel_ne_pcOutOfText_of_mem_range
        hbase (by omega)
    exact ⟨hdeser, Or.inr ⟨pc, s', htext, hbase,
      hle, hrun, hpc, hlast, hsliceNe,
      fun heq => hsliceNe (by rw [heq, hrun])⟩⟩
  · have hagree : AgreeUpTo (absProg fp)
        (progOfSlice base (fpSliceSlots fp base (N + 1))
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) n
        (serAbsEntry imageLen entryPc entries ix
          prog) := by
      apply agreeUpTo_of_trace_mem
      intro pc hpc
      by_cases htext : pc < fp.slotCount
      · obtain ⟨hbase, hle⟩ := hin pc hpc htext
        by_cases hlt : pc < base + N
        · exact fpSlice_agreeAt hbase (by omega)
            htext
        · have hpcEq : pc = base + N := by omega
          subst hpcEq
          exact fpSlice_agreeAt_guard hbase (by omega)
            htext (hguardDecode hpc htext)
      · by_cases hout : pc < base ∨ base + N + 1 ≤ pc
        · exact fpSlice_agreeAt_out_of_text
            (by omega)
            (by rcases hout with h | h
                · exact Or.inl h
                · exact Or.inr (by omega))
        · exfalso
          have hnone : (absProg fp).insnAt pc = none := by
            simp [absProg, fInsnAt, htext]
          obtain ⟨s', hrun⟩ :=
            runFuel_pcOutOfText_iff.mpr ⟨hpc, hnone⟩
          exact hne ⟨pc, s', by omega, by omega,
            by omega, hrun⟩
    obtain ⟨hdeser, -, -, hfastTrace, htraceEq,
      hlogs, hlogs2⟩ :=
      serEntry_slice_outcome_trace_of_agreeUpTo
        hbound hWF hcount hix hprog hagree
    have houtcome : runFuel
          (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
        = runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog) :=
      (runFuel_congr_of_agreeUpTo
        (p := absProg fp)
        (q := progOfSlice base
          (fpSliceSlots fp base (N + 1))
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) rfl rfl rfl n _ hagree).symm
    refine ⟨hdeser, Or.inl ⟨hne, houtcome,
      htraceEq, ?_, ?_⟩⟩
    · rw [hfastTrace, htraceEq]
    · exact hlogs.trans hlogs2

/-- The single composed serialized-entry
    statement. Fast, whole-program and
    direct-entry executions agree in outcome
    class, pc trace and sol_log_ sequence
    outright; the slice execution either agrees
    with the whole-program execution in outcome,
    class, trace and logs, with the running,
    halted, fault and guard characterizations
    exact, or diverges in exactly the
    characterized way, a pcOutOfText fault
    inside the slice slots at or past the slot
    count. No hypothesis is inside the
    definition: each theorem concluding it states
    exactly what it assumes. -/
def SerEntryComposed (fp : FProg)
    (imageLen entryPc base N n : Nat)
    (entries : List SerEntry) (ix prog : List Nat) :
    Prop :=
  deserializeInput (serializeInput entries ix prog)
      = some (entries, ix, prog)
    ∧ ((∃ s', runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog) = .running s')
        ∨ (∃ r s', runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog) = .halted r s')
        ∨ (∃ f s', runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog) = .fault f s'))
    ∧ fOutcomeClass (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).1
        = outcomeClass (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog))
    ∧ outcomeClass (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog))
        = outcomeClass (runFuel (absProg fp) n
            { initState imageLen
                (serializeInput entries ix prog).length
                (listMem inputBase
                  (serializeInput entries ix prog))
              with pc := entryPc })
    ∧ (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).2 = traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
    ∧ traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog) = traceFuel (absProg fp) n
            { initState imageLen
                (serializeInput entries ix prog).length
                (listMem inputBase
                  (serializeInput entries ix prog))
              with pc := entryPc }
    ∧ fOutcomeLogs (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).1
        = outcomeLogs (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog))
    ∧ outcomeLogs (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog))
        = outcomeLogs (runFuel (absProg fp) n
            { initState imageLen
                (serializeInput entries ix prog).length
                (listMem inputBase
                  (serializeInput entries ix prog))
              with pc := entryPc })
    ∧ (((¬ ∃ pc s', fp.slotCount ≤ pc
            ∧ base ≤ pc ∧ pc ≤ base + N
            ∧ runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
              = .fault (.pcOutOfText pc) s')
          ∧ runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog) = runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          ∧ traceFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog) = traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
          ∧ outcomeClass (runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog))
              = outcomeClass (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog))
          ∧ outcomeLogs (runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog))
              = outcomeLogs (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog))
          ∧ (∀ s', runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog) = .running s' →
              runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog) = .running s'
                ∧ ∃ t, (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).1 = .running t
                    ∧ AbsSim t s')
          ∧ (∀ (r : Nat) (s' : State),
              runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog) = .halted r s' →
              runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog) = .halted r s'
                ∧ (∃ t, (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).1 = .halted r t
                      ∧ s' = absState t)
                ∧ outcomeClass (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)) = .halted
                ∧ outcomeHalt (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)) = some r
                ∧ outcomeFault (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)) = none
                ∧ fOutcomeHalt (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).1 = some r
                ∧ ∃ m t, m < n
                    ∧ runFuel (absProg fp) m
            (serAbsEntry imageLen entryPc entries ix
              prog) = .running t
                    ∧ step (absProg fp) t
                        = .halted r s'
                    ∧ s' = t ∧ t.stack = []
                    ∧ r = t.regs 0
                    ∧ (absProg fp).insnAt t.pc
                        = some .exit
                    ∧ traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
                        = traceFuel (absProg fp) m
            (serAbsEntry imageLen entryPc entries ix
              prog) ++ [t.pc]
                    ∧ (traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)).length = m + 1
                    ∧ (traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)).getLast? = some t.pc)
          ∧ (∀ (f : Fault) (s' : State),
              runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog) = .fault f s' →
              runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog) = .fault f s'
                ∧ (∃ t, (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).1 = .fault f t
                      ∧ s' = absState t)
                ∧ outcomeClass (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)) = .fault
                ∧ outcomeFault (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)) = some f
                ∧ outcomeHalt (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)) = none
                ∧ fOutcomeFault (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).1 = some f
                ∧ faultTag f < 12
                ∧ ∃ m t, m < n
                    ∧ runFuel (absProg fp) m
            (serAbsEntry imageLen entryPc entries ix
              prog) = .running t
                    ∧ step (absProg fp) t
                        = .fault f s'
                    ∧ s' = t
                    ∧ (traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)).length = m + 1
                    ∧ (traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)).getLast?
                        = some t.pc)
          ∧ (∀ s',
              runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
                = .fault (.pcOutOfText fp.slotCount)
                    s' →
              ¬ (base ≤ fp.slotCount
                  ∧ fp.slotCount ≤ base + N)
                ∧ fp.slotCount ∈ traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
                ∧ (traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)).getLast?
                    = some fp.slotCount
                ∧ ∃ m t, m < n
                    ∧ runFuel (absProg fp) m
            (serAbsEntry imageLen entryPc entries ix
              prog) = .running t
                    ∧ t.pc = fp.slotCount
                    ∧ s' = t
                    ∧ fp.slotCount ∉ traceFuel (absProg fp) m
            (serAbsEntry imageLen entryPc entries ix
              prog)
                    ∧ traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
                        = traceFuel (absProg fp) m
            (serAbsEntry imageLen entryPc entries ix
              prog)
                          ++ [fp.slotCount]
                    ∧ (traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)).length = m + 1
                    ∧ (traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)).getLast?
                        = some fp.slotCount))
        ∨ (∃ pc s', fp.slotCount ≤ pc
            ∧ base ≤ pc ∧ pc ≤ base + N
            ∧ runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
              = .fault (.pcOutOfText pc) s'
            ∧ s'.pc = pc
            ∧ (traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)).getLast? = some pc
            ∧ pc ∈ traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
            ∧ outcomeClass (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)) = .fault
            ∧ outcomeFault (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog))
                = some (.pcOutOfText pc)
            ∧ outcomeHalt (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)) = none
            ∧ faultTag (.pcOutOfText pc) = 0
            ∧ (∃ t,
                (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).1
                  = .fault (.pcOutOfText pc) t
                  ∧ s' = absState t)
            ∧ runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
              ≠ .fault (.pcOutOfText pc) s'
            ∧ runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog) ≠ runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)))

/-- Composition step: a proper-slice dichotomy
    in the iteration-44/46 form, plus the
    serialized-entry well-formedness and
    destination bound, gives the single composed
    statement. Fast, whole-program and
    direct-entry agreement is unconditional
    (`serEntry_outcome_trace_correspondence`);
    the halted and fault characterizations are
    the last-step decompositions of iterations
    45 and 43 with the fast-layer existential
    forms; the guard characterization is
    iteration 44's, with the slice-range
    exclusion the dichotomy's left branch
    forces. -/
theorem serEntry_composed_of_dichotomy
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hDich :
      deserializeInput
          (serializeInput entries ix prog)
          = some (entries, ix, prog)
        ∧ (((¬ ∃ pc s', fp.slotCount ≤ pc
                ∧ base ≤ pc ∧ pc ≤ base + N
                ∧ runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
                  = .fault (.pcOutOfText pc) s')
              ∧ runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog) = runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
              ∧ traceFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog) = traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
              ∧ (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).2 = traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
              ∧ fOutcomeLogs (runFastTraceFuel fp n
            (serFastEntry imageLen entryPc entries ix
              prog)).1
                  = outcomeLogs (runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)))
            ∨ (∃ pc s', fp.slotCount ≤ pc
                ∧ base ≤ pc ∧ pc ≤ base + N
                ∧ runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
                  = .fault (.pcOutOfText pc) s'
                ∧ s'.pc = pc
                ∧ (traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)).getLast? = some pc
                ∧ runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog)
                  ≠ .fault (.pcOutOfText pc) s'
                ∧ runFuel
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) n
            (serAbsEntry imageLen entryPc entries ix
              prog) ≠ runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries ix
              prog)))) :
    SerEntryComposed fp imageLen entryPc base N n
      entries ix prog := by
  obtain ⟨hdeser, hbranch⟩ := hDich
  obtain ⟨-, hcorr⟩ :=
    serEntry_outcome_trace_correspondence
      hbound hWF hcount hix hprog
  obtain ⟨hclassF, hclassD, htraceF, htraceD,
    hlogsF, hlogsD⟩ := hcorr n
  have htri : (∃ s', runFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) = .running s')
      ∨ (∃ r s', runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) = .halted r s')
      ∨ (∃ f s', runFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) = .fault f s') := by
    cases hW : runFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) with
    | running s' => exact Or.inl ⟨s', rfl⟩
    | halted r s' =>
        exact Or.inr (Or.inl ⟨r, s', rfl⟩)
    | fault f s' =>
        exact Or.inr (Or.inr ⟨f, s', rfl⟩)
  refine ⟨hdeser, htri, hclassF, hclassD, htraceF,
    htraceD, hlogsF, hlogsD, ?_⟩
  rcases hbranch with
    ⟨hne, hSW, hTS, -, -⟩ |
    ⟨pc, s', htext, hbase, hle, hW, hpc, hlast,
      hSne, hSWne⟩
  · refine Or.inl ⟨hne, hSW, hTS, by rw [hSW],
      by rw [hSW], ?_, ?_, ?_, ?_⟩
    · intro s' hW
      exact ⟨by rw [hSW, hW],
        (serEntry_runFuel_running_iff hbound).mpr hW⟩
    · intro r s' hW
      obtain ⟨t, ht, hst⟩ :=
        (serEntry_runFuel_halted_iff hbound).mpr hW
      refine ⟨by rw [hSW, hW], ⟨t, ht, hst⟩,
        by rw [hW]; rfl, by rw [hW]; rfl,
        by rw [hW]; rfl, by rw [ht]; rfl,
        runFuel_halted_last_step hW⟩
    · intro f s' hW
      obtain ⟨t, ht, hst⟩ :=
        (serEntry_runFuel_fault_iff hbound).mpr hW
      refine ⟨by rw [hSW, hW], ⟨t, ht, hst⟩,
        by rw [hW]; rfl, by rw [hW]; rfl,
        by rw [hW]; rfl, by rw [ht]; rfl,
        (faultTag_cases f).1,
        runFuel_fault_last_step hW⟩
    · intro s' hW
      obtain ⟨m, t, hm, hrun, hpcT, hs', hnotmem,
        htraceEq, hlen, hlast⟩ :=
        runFuel_guard_fault_characterization.mp hW
      refine ⟨fun hrange => hne
          ⟨fp.slotCount, s', Nat.le_refl _, hrange.1,
            hrange.2, hW⟩, ?_, hlast,
        m, t, hm, hrun, hpcT, hs', hnotmem,
        htraceEq, hlen, hlast⟩
      rw [htraceEq]
      simp
  · obtain ⟨t, ht, hst⟩ :=
      (serEntry_runFuel_fault_iff hbound).mpr hW
    have hmem : pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) := by
      obtain ⟨m, t', -, -, -, hs'eq, -, hget⟩ :=
        runFuel_fault_last_step hW
      have hpcT : t'.pc = pc := by
        rw [← hs'eq]; exact hpc
      rw [hpcT] at hget
      exact List.mem_of_getLast? hget
    exact Or.inr ⟨pc, s', htext, hbase, hle, hW,
      hpc, hlast, hmem, by rw [hW]; rfl,
      by rw [hW]; rfl, by rw [hW]; rfl, rfl,
      ⟨t, ht, hst⟩, hSne, hSWne⟩

/-- The composed statement under the weakest
    remaining hypothesis: the in-text bound in
    its guard-weakened form (in-text trace pcs
    in [base, base + N]) plus the guard-slot
    decode fact only when the guard pc is traced
    and in the text. Nothing else about the
    trace, registers, memory or outcome is
    assumed; whether the bound holds for a
    proper slice of a given program is not
    claimed. -/
theorem serEntry_composed_of_inText_bound_guard
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hin : ∀ pc,
      pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      pc < fp.slotCount →
      base ≤ pc ∧ pc ≤ base + N)
    (hguardDecode :
      base + N ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      base + N < fp.slotCount →
      decodeSlot
          (pagedSlot fp.textPages fp.slotsPerPage
            (base + N)) []
        = decodeSlot
            (pagedSlot fp.textPages fp.slotsPerPage
              (base + N))
            (pagedSlot fp.textPages fp.slotsPerPage
              (base + N + 1))) :
    SerEntryComposed fp imageLen entryPc base N n
      entries ix prog :=
  serEntry_composed_of_dichotomy hbound hWF hcount
    hix hprog
    (serEntry_fpSlice_dichotomy_of_inText_bound_guard_mem
      hbound hWF hcount hix hprog hin hguardDecode)

/-- The composed statement from entry plus static
    successor closure: entry in [base, base + N),
    static closure of the slice predicate, and
    callx steps landing in the allowed target
    set at fuels m < n only. No trace hypothesis
    remains; what is assumed is exactly that
    static closure and bounded callx condition,
    and for the pinned Memo ELF closure fails
    for every proper interval slice containing
    the entry pc. -/
theorem serEntry_composed_of_pcClosed
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {T : Nat → Prop}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hentry : base ≤ entryPc ∧ entryPc < base + N)
    (hclosed : PcClosed (absProg fp)
      (InTextSlice fp base N) T)
    (hcallx : ∀ (m : Nat), m < n → ∀ (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        T t'.pc) :
    SerEntryComposed fp imageLen entryPc base N n
      entries ix prog := by
  have hin := inText_bound_of_pcClosed_bounded
    hentry hclosed hcallx
  exact serEntry_composed_of_dichotomy hbound hWF
    hcount hix hprog
    (serEntry_fpSlice_dichotomy_of_inText_bound
      hbound hWF hcount hix hprog hin)

/-- The composed statement for the whole-text
    slice, unconditional: at base 0 with
    N = slotCount the in-text bound holds
    trivially and the conditional guard-decode
    fact is vacuous, so no trace, closure or
    decode hypothesis remains. The slice is the
    whole-text slice
    `progOfSlice 0 (fpSliceSlots fp 0
    (fp.slotCount + 1))`, and the only possible
    divergence is the guard fault itself. -/
theorem serEntry_composed_wholeSlice
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    SerEntryComposed fp imageLen entryPc 0
      fp.slotCount n entries ix prog :=
  serEntry_composed_of_inText_bound_guard
    hbound hWF hcount hix hprog
    (fun pc _ htext => ⟨Nat.zero_le pc,
      by omega⟩)
    (fun _ hlt => absurd hlt (by omega))


/- Callx step characterized exactly, and the
   callx-target hypothesis shrunk to a register
   condition. Iteration 47's composed statement
   still assumed, for a proper slice, that every
   callx step at a fuel below the trace fuel
   lands in the allowed target set `T`
   (`serEntry_composed_of_pcClosed`). That
   hypothesis mentions the successor pc, which
   the register value already determines. This
   section states the callx step exactly in both
   layers: a callx step is running iff the call
   depth is below `maxCallDepth` and the
   register value lies in the image window
   `[programBase, programBase + imageLen)` or
   below `textLen`, the successor pc is
   `(v - programBase - textOffset) / 8` in the
   first case and `v / 8` in the second, the
   pushed frame is exactly the return pc
   `pc + 1` with `r6`-`r9` and `r10` saved,
   `r10` advances by one gapped frame and no
   other register, memory, region, log or
   return-data field changes; it faults iff the
   value is in neither window (`badCallx v`,
   checked before the depth, so an invalid
   target faults `badCallx` even at full depth)
   or the value is in a window at full depth
   (`callDepth`), in place in both cases; it
   never halts. Conversely a `badCallx v` fault
   occurs iff the instruction is a callx whose
   register holds `v` outside both windows, in
   both layers, so that fault names the callx
   step exactly. The successor pc lies in a
   slice `[base, base + N)` iff the register
   value lies in the corresponding address
   interval (image window, given the value is
   at or past the text start; small window
   unconditionally), so the bounded
   callx-target hypothesis for the slice
   predicate follows from a condition on the
   register value at the callx step alone
   (`hcallx_of_reg_mem_slice`), and the
   composed statement follows from entry plus
   static closure plus that register condition
   (`serEntry_composed_of_pcClosed_reg`). What
   remains assumed is stated exactly there:
   static closure of the slice predicate, and
   that each callx register value taken below
   the trace fuel lies in one of the two slice
   address intervals. Neither is discharged
   for a proper slice of the pinned Memo ELF:
   closure already fails for every proper
   interval slice containing the entry pc
   (iteration 46), and the register condition
   is a property of the execution, checked
   here only for the decided traces
   (proof/sbpf_callx.py extracts their callx
   edges and kernel-decides the concrete
   callx site/register list of the pinned
   text). Note the image window is wider than
   the text: a value in the image past the
   text end lands past the slot count, and a
   value in the image before the text start
   lands at pc 0 by truncated subtraction, so
   "in the image" alone does not put the
   successor in the text; the interval form
   above is the exact condition. This is the
   model against itself; it does not prove the
   model matches the ELF, the interpreter or
   Agave on any input, unvisited does not mean
   unreachable, and whole-program equivalence
   is not proved. proof/sbpf_callx.py
   kernel-decides the census over one hundred
   nineteen executions. -/

/-- A call push is running iff the depth is
    below `maxCallDepth`, and then the successor
    is exact: pc is the target, the pushed frame
    is the return pc `pc + 1` with `r6`-`r9` and
    `r10` saved, `r10` advances by one gapped
    frame, every other register and the memory,
    regions, logs and return data are
    unchanged. -/
theorem callTo_running_iff {s : State}
    {target : Nat} {s' : State} :
    callTo s target = .running s' ↔
      s.stack.length < maxCallDepth
        ∧ s'.pc = target
        ∧ s'.stack
          = { retPc := s.pc + 1
              saved6 := s.regs 6
              saved7 := s.regs 7
              saved8 := s.regs 8
              saved9 := s.regs 9
              saved10 := s.regs 10 } :: s.stack
        ∧ s'.regs = (fun j =>
            if j = 10 then
              s.regs 10 + stackFrame + stackGap
            else s.regs j)
        ∧ s'.mem = s.mem
        ∧ s'.regions = s.regions
        ∧ s'.logs = s.logs
        ∧ s'.returnData = s.returnData := by
  unfold callTo
  by_cases h : maxCallDepth ≤ s.stack.length
  · rw [ite_eq_left h]
    simp only [reduceCtorEq, false_iff]
    omega
  · have hlt : s.stack.length < maxCallDepth :=
      Nat.lt_of_not_le h
    rw [ite_eq_right h]
    simp only [Outcome.running.injEq]
    constructor
    · intro hh
      subst hh
      exact ⟨hlt, rfl, rfl, rfl, rfl, rfl, rfl,
        rfl⟩
    · rintro ⟨-, hpc, hstack, hregs, hmem,
        hregions, hlogs, hret⟩
      cases s'
      simp only [setReg] at *
      simp [hpc, hstack, hregs, hmem, hregions,
        hlogs, hret]

/-- A call push faults iff the depth is at
    `maxCallDepth`, with `callDepth` in place;
    it never halts and never faults otherwise. -/
theorem callTo_fault_iff {s : State}
    {target : Nat} {f : Fault} {s' : State} :
    callTo s target = .fault f s' ↔
      maxCallDepth ≤ s.stack.length
        ∧ f = .callDepth ∧ s' = s := by
  unfold callTo
  by_cases h : maxCallDepth ≤ s.stack.length
  · rw [ite_eq_left h]
    simp only [Outcome.fault.injEq]
    constructor
    · rintro ⟨hf, hs⟩
      exact ⟨h, hf.symm, hs.symm⟩
    · rintro ⟨-, hf, hs⟩
      exact ⟨hf.symm, hs.symm⟩
  · rw [ite_eq_right h]
    simp only [reduceCtorEq, false_iff]
    rintro ⟨hdepth, -⟩
    exact h hdepth

theorem callTo_ne_halted {s : State}
    {target r : Nat} {s' : State} :
    callTo s target ≠ .halted r s' := by
  unfold callTo
  split <;> simp

/-- The callx step, running case, exact: at a
    callx instruction the step is running iff
    the depth is below `maxCallDepth` and the
    register value is in the image window or
    (outside it) below `textLen`; the successor
    pc is the corresponding address formula and
    the frame push is the exact `callTo` push. -/
theorem step_callx_running_iff {prog : Prog}
    {s s' : State} {reg : Nat}
    (hinsn : prog.insnAt s.pc = some (.callx reg)) :
    step prog s = .running s' ↔
      s.stack.length < maxCallDepth
        ∧ ((programBase ≤ s.regs reg
              ∧ s.regs reg
                < programBase + prog.imageLen
              ∧ s'.pc = (s.regs reg - programBase
                  - prog.textOffset) / 8)
            ∨ (¬ (programBase ≤ s.regs reg
                  ∧ s.regs reg
                    < programBase + prog.imageLen)
                ∧ s.regs reg < prog.textLen
                ∧ s'.pc = s.regs reg / 8))
        ∧ s'.stack
          = { retPc := s.pc + 1
              saved6 := s.regs 6
              saved7 := s.regs 7
              saved8 := s.regs 8
              saved9 := s.regs 9
              saved10 := s.regs 10 } :: s.stack
        ∧ s'.regs = (fun j =>
            if j = 10 then
              s.regs 10 + stackFrame + stackGap
            else s.regs j)
        ∧ s'.mem = s.mem
        ∧ s'.regions = s.regions
        ∧ s'.logs = s.logs
        ∧ s'.returnData = s.returnData := by
  have hstep : step prog s
      = if programBase ≤ s.regs reg
            ∧ s.regs reg
              < programBase + prog.imageLen then
          callTo s ((s.regs reg - programBase
            - prog.textOffset) / 8)
        else if s.regs reg < prog.textLen then
          callTo s (s.regs reg / 8)
        else .fault (.badCallx (s.regs reg)) s := by
    unfold step
    rw [hinsn]
  rw [hstep]
  by_cases h1 : programBase ≤ s.regs reg
      ∧ s.regs reg < programBase + prog.imageLen
  · rw [ite_eq_left h1, callTo_running_iff]
    constructor
    · rintro ⟨hlt, hpc, hstack, hregs, hmem,
        hregions, hlogs, hret⟩
      exact ⟨hlt, Or.inl ⟨h1.1, h1.2, hpc⟩,
        hstack, hregs, hmem, hregions, hlogs,
        hret⟩
    · rintro ⟨hlt, hcase, hstack, hregs, hmem,
        hregions, hlogs, hret⟩
      cases hcase with
      | inl hcase =>
          exact ⟨hlt, hcase.2.2, hstack, hregs,
            hmem, hregions, hlogs, hret⟩
      | inr hcase => exact absurd h1 hcase.1
  · by_cases h2 : s.regs reg < prog.textLen
    · rw [ite_eq_right h1, ite_eq_left h2, callTo_running_iff]
      constructor
      · rintro ⟨hlt, hpc, hstack, hregs, hmem,
          hregions, hlogs, hret⟩
        exact ⟨hlt, Or.inr ⟨h1, h2, hpc⟩, hstack,
          hregs, hmem, hregions, hlogs, hret⟩
      · rintro ⟨hlt, hcase, hstack, hregs, hmem,
          hregions, hlogs, hret⟩
        cases hcase with
        | inl hcase =>
            exact absurd ⟨hcase.1, hcase.2.1⟩ h1
        | inr hcase =>
            exact ⟨hlt, hcase.2.2, hstack, hregs,
              hmem, hregions, hlogs, hret⟩
    · rw [ite_eq_right h1, ite_eq_right h2]
      constructor
      · intro h
        cases h
      · rintro ⟨-, hcase, -⟩
        cases hcase with
        | inl hcase =>
            exact (h1 ⟨hcase.1, hcase.2.1⟩).elim
        | inr hcase => exact (h2 hcase.2.1).elim

/-- The callx step, fault case, exact: it faults
    iff the register value is in neither window
    (`badCallx` of the value, at any depth: the
    target check precedes the depth check) or
    the value is in a window at full depth
    (`callDepth`); the fault state is the
    pre-state in both cases. -/
theorem step_callx_fault_iff {prog : Prog}
    {s s' : State} {reg : Nat} {f : Fault}
    (hinsn : prog.insnAt s.pc = some (.callx reg)) :
    step prog s = .fault f s' ↔
      s' = s
        ∧ ((¬ (programBase ≤ s.regs reg
                ∧ s.regs reg
                  < programBase + prog.imageLen)
              ∧ ¬ s.regs reg < prog.textLen
              ∧ f = .badCallx (s.regs reg))
            ∨ ((programBase ≤ s.regs reg
                  ∧ s.regs reg
                    < programBase + prog.imageLen
                  ∨ s.regs reg < prog.textLen)
                ∧ maxCallDepth ≤ s.stack.length
                ∧ f = .callDepth)) := by
  have hstep : step prog s
      = if programBase ≤ s.regs reg
            ∧ s.regs reg
              < programBase + prog.imageLen then
          callTo s ((s.regs reg - programBase
            - prog.textOffset) / 8)
        else if s.regs reg < prog.textLen then
          callTo s (s.regs reg / 8)
        else .fault (.badCallx (s.regs reg)) s := by
    unfold step
    rw [hinsn]
  rw [hstep]
  by_cases h1 : programBase ≤ s.regs reg
      ∧ s.regs reg < programBase + prog.imageLen
  · rw [ite_eq_left h1, callTo_fault_iff]
    constructor
    · rintro ⟨hdepth, hf, hs'⟩
      exact ⟨hs', Or.inr ⟨Or.inl h1, hdepth,
        hf⟩⟩
    · rintro ⟨hs', hcase⟩
      cases hcase with
      | inl hcase => exact absurd h1 hcase.1
      | inr hcase =>
          exact ⟨hcase.2.1, hcase.2.2, hs'⟩
  · by_cases h2 : s.regs reg < prog.textLen
    · rw [ite_eq_right h1, ite_eq_left h2, callTo_fault_iff]
      constructor
      · rintro ⟨hdepth, hf, hs'⟩
        exact ⟨hs', Or.inr ⟨Or.inr h2, hdepth,
          hf⟩⟩
      · rintro ⟨hs', hcase⟩
        cases hcase with
        | inl hcase => exact absurd h2 hcase.2.1
        | inr hcase =>
            exact ⟨hcase.2.1, hcase.2.2, hs'⟩
    · rw [ite_eq_right h1, ite_eq_right h2]
      simp only [Outcome.fault.injEq]
      constructor
      · rintro ⟨hf, hs'⟩
        exact ⟨hs'.symm, Or.inl ⟨h1, h2,
          hf.symm⟩⟩
      · rintro ⟨hs', hcase⟩
        cases hcase with
        | inl hcase =>
            exact ⟨hcase.2.2.symm, hs'.symm⟩
        | inr hcase =>
            cases hcase.1 with
            | inl hwin => exact absurd hwin h1
            | inr hwin => exact absurd hwin h2

/-- A callx step never halts. -/
theorem step_callx_ne_halted {prog : Prog}
    {s s' : State} {reg r : Nat}
    (hinsn : prog.insnAt s.pc = some (.callx reg)) :
    step prog s ≠ .halted r s' := by
  intro h
  have hstep : step prog s
      = if programBase ≤ s.regs reg
            ∧ s.regs reg
              < programBase + prog.imageLen then
          callTo s ((s.regs reg - programBase
            - prog.textOffset) / 8)
        else if s.regs reg < prog.textLen then
          callTo s (s.regs reg / 8)
        else .fault (.badCallx (s.regs reg)) s := by
    unfold step
    rw [hinsn]
  rw [hstep] at h
  split at h
  · exact callTo_ne_halted h
  · split at h
    · exact callTo_ne_halted h
    · cases h

/-- A `badCallx v` fault names the callx step
    exactly: it occurs iff the instruction at
    the pc is a callx whose register holds `v`
    outside both windows, faulting in place.
    No other instruction faults `badCallx`. -/
theorem step_fault_badCallx_iff {prog : Prog}
    {s s' : State} {v : Nat} :
    step prog s = .fault (.badCallx v) s' ↔
      s' = s ∧ ∃ reg,
        prog.insnAt s.pc = some (.callx reg)
          ∧ s.regs reg = v
          ∧ ¬ (programBase ≤ v
              ∧ v < programBase + prog.imageLen)
          ∧ ¬ v < prog.textLen := by
  constructor
  · intro h
    have hs' : s' = s := (step_fault_state_eq h).1
    refine ⟨hs', ?_⟩
    cases hinsn : prog.insnAt s.pc with
    | none =>
        unfold step at h
        rw [hinsn] at h
        cases h
    | some insn =>
        cases insn with
        | callx reg =>
            have hf := (step_callx_fault_iff
              hinsn).mp h
            cases hf.2 with
            | inl hcase =>
                injection hcase.2.2 with hv
                exact ⟨reg, rfl, hv.symm,
                  by rw [hv]; exact hcase.1,
                  by rw [hv]; exact hcase.2.1⟩
            | inr hcase => cases hcase.2.2
        | unsupported op =>
            unfold step at h
            rw [hinsn] at h
            cases h
        | exit =>
            cases hstack : s.stack with
            | nil =>
                unfold step at h
                rw [hinsn, hstack] at h
                cases h
            | cons frame rest =>
                unfold step at h
                rw [hinsn, hstack] at h
                cases h
        | alu wide code dst src imm useReg =>
            unfold step at h
            rw [hinsn] at h
            dsimp only at h
            split at h
            · cases h
            · split at h <;> cases h
        | jump code dst src imm off useReg =>
            unfold step at h
            rw [hinsn] at h
            dsimp only at h
            split at h <;> (try split at h) <;>
              cases h
        | load size dst src off =>
            have hstep : step prog s
                = loadStep s size dst
                    ((s.regs src : Int)
                      + off).toNat := by
              unfold step; rw [hinsn]
            rw [hstep] at h
            unfold loadStep at h
            split at h <;> cases h
        | storeImm size dst off imm =>
            have hstep : step prog s
                = storeStep s size
                    ((s.regs dst : Int)
                      + off).toNat (u64 imm) := by
              unfold step; rw [hinsn]
            rw [hstep] at h
            unfold storeStep at h
            split at h
            · cases h
            · split at h <;> cases h
        | storeReg size dst src off =>
            have hstep : step prog s
                = storeStep s size
                    ((s.regs dst : Int)
                      + off).toNat (s.regs src) := by
              unfold step; rw [hinsn]
            rw [hstep] at h
            unfold storeStep at h
            split at h
            · cases h
            · split at h <;> cases h
        | lddw dst imm64 =>
            unfold step at h
            rw [hinsn] at h
            cases h
        | callImm imm =>
            cases hsys : prog.syscallAt s.pc with
            | some sys =>
                have hstep : step prog s
                    = syscallStep s sys := by
                  unfold step; rw [hinsn, hsys]
                rw [hstep] at h
                cases sys <;>
                  unfold syscallStep at h <;>
                  dsimp only at h <;>
                  (try split at h) <;>
                  (try split at h) <;> cases h
            | none =>
                cases hrel : relPc s.pc imm with
                | none =>
                    unfold step at h
                    rw [hinsn] at h
                    dsimp only at h
                    rw [hsys, hrel] at h
                    cases h
                | some target =>
                    have hstep : step prog s
                        = callTo s target := by
                      unfold step; rw [hinsn]
                      simp [hsys, hrel]
                    rw [hstep] at h
                    have hf := callTo_fault_iff.mp h
                    cases hf.2.1
  · rintro ⟨hs', reg, hinsn, hv, h1, h2⟩
    subst hs'
    have hf := (step_callx_fault_iff hinsn).mpr
      ⟨rfl, Or.inl ⟨by rwa [hv], by rwa [hv],
        by rw [hv]⟩⟩
    exact hf

/-- Fast call push, running case, exact: the
    `fCallTo` form of `callTo_running_iff`, with
    `r10` written by list update and the write
    overlay and base memory unchanged. -/
theorem fCallTo_running_iff {s : FState}
    {target : Nat} {s' : FState} :
    fCallTo s target = .running s' ↔
      s.stack.length < maxCallDepth
        ∧ s'.pc = target
        ∧ s'.stack
          = { retPc := s.pc + 1
              saved6 := fReg s 6
              saved7 := fReg s 7
              saved8 := fReg s 8
              saved9 := fReg s 9
              saved10 := fReg s 10 } :: s.stack
        ∧ s'.regs = s.regs.set 10
            (fReg s 10 + stackFrame + stackGap)
        ∧ s'.writes = s.writes
        ∧ s'.baseMem = s.baseMem
        ∧ s'.regions = s.regions
        ∧ s'.logs = s.logs
        ∧ s'.returnData = s.returnData := by
  unfold fCallTo
  by_cases h : maxCallDepth ≤ s.stack.length
  · rw [ite_eq_left h]
    simp only [reduceCtorEq, false_iff]
    omega
  · have hlt : s.stack.length < maxCallDepth :=
      Nat.lt_of_not_le h
    rw [ite_eq_right h]
    simp only [FOutcome.running.injEq]
    constructor
    · intro hh
      subst hh
      exact ⟨hlt, rfl, rfl, rfl, rfl, rfl, rfl,
        rfl, rfl⟩
    · rintro ⟨-, hpc, hstack, hregs, hwrites,
        hbase, hregions, hlogs, hret⟩
      cases s'
      simp only [fSetReg] at *
      simp [hpc, hstack, hregs, hwrites, hbase,
        hregions, hlogs, hret]

/-- Fast call push, fault case, exact: the
    `fCallTo` form of `callTo_fault_iff`. -/
theorem fCallTo_fault_iff {s : FState}
    {target : Nat} {f : Fault} {s' : FState} :
    fCallTo s target = .fault f s' ↔
      maxCallDepth ≤ s.stack.length
        ∧ f = .callDepth ∧ s' = s := by
  unfold fCallTo
  by_cases h : maxCallDepth ≤ s.stack.length
  · rw [ite_eq_left h]
    simp only [FOutcome.fault.injEq]
    constructor
    · rintro ⟨hf, hs⟩
      exact ⟨h, hf.symm, hs.symm⟩
    · rintro ⟨-, hf, hs⟩
      exact ⟨hf.symm, hs.symm⟩
  · rw [ite_eq_right h]
    simp only [reduceCtorEq, false_iff]
    rintro ⟨hdepth, -⟩
    exact h hdepth

/-- The fast callx step, running case, exact:
    the `fStep` form of
    `step_callx_running_iff`. -/
theorem fStep_callx_running_iff {fp : FProg}
    {s s' : FState} {reg : Nat}
    (hinsn : fInsnAt fp s.pc = some (.callx reg)) :
    fStep fp s = .running s' ↔
      s.stack.length < maxCallDepth
        ∧ ((programBase ≤ fReg s reg
              ∧ fReg s reg
                < programBase + fp.imageLen
              ∧ s'.pc = (fReg s reg - programBase
                  - fp.textOffset) / 8)
            ∨ (¬ (programBase ≤ fReg s reg
                  ∧ fReg s reg
                    < programBase + fp.imageLen)
                ∧ fReg s reg < fp.textLen
                ∧ s'.pc = fReg s reg / 8))
        ∧ s'.stack
          = { retPc := s.pc + 1
              saved6 := fReg s 6
              saved7 := fReg s 7
              saved8 := fReg s 8
              saved9 := fReg s 9
              saved10 := fReg s 10 } :: s.stack
        ∧ s'.regs = s.regs.set 10
            (fReg s 10 + stackFrame + stackGap)
        ∧ s'.writes = s.writes
        ∧ s'.baseMem = s.baseMem
        ∧ s'.regions = s.regions
        ∧ s'.logs = s.logs
        ∧ s'.returnData = s.returnData := by
  have hstep : fStep fp s
      = if programBase ≤ fReg s reg
            ∧ fReg s reg
              < programBase + fp.imageLen then
          fCallTo s ((fReg s reg - programBase
            - fp.textOffset) / 8)
        else if fReg s reg < fp.textLen then
          fCallTo s (fReg s reg / 8)
        else .fault (.badCallx (fReg s reg)) s := by
    unfold fStep
    rw [hinsn]
  rw [hstep]
  by_cases h1 : programBase ≤ fReg s reg
      ∧ fReg s reg < programBase + fp.imageLen
  · rw [ite_eq_left h1, fCallTo_running_iff]
    constructor
    · rintro ⟨hlt, hpc, hstack, hregs, hwrites,
        hbase, hregions, hlogs, hret⟩
      exact ⟨hlt, Or.inl ⟨h1.1, h1.2, hpc⟩,
        hstack, hregs, hwrites, hbase, hregions,
        hlogs, hret⟩
    · rintro ⟨hlt, hcase, hstack, hregs, hwrites,
        hbase, hregions, hlogs, hret⟩
      cases hcase with
      | inl hcase =>
          exact ⟨hlt, hcase.2.2, hstack, hregs,
            hwrites, hbase, hregions, hlogs, hret⟩
      | inr hcase => exact absurd h1 hcase.1
  · by_cases h2 : fReg s reg < fp.textLen
    · rw [ite_eq_right h1, ite_eq_left h2, fCallTo_running_iff]
      constructor
      · rintro ⟨hlt, hpc, hstack, hregs, hwrites,
          hbase, hregions, hlogs, hret⟩
        exact ⟨hlt, Or.inr ⟨h1, h2, hpc⟩, hstack,
          hregs, hwrites, hbase, hregions, hlogs,
          hret⟩
      · rintro ⟨hlt, hcase, hstack, hregs,
          hwrites, hbase, hregions, hlogs, hret⟩
        cases hcase with
        | inl hcase =>
            exact absurd ⟨hcase.1, hcase.2.1⟩ h1
        | inr hcase =>
            exact ⟨hlt, hcase.2.2, hstack, hregs,
              hwrites, hbase, hregions, hlogs,
              hret⟩
    · rw [ite_eq_right h1, ite_eq_right h2]
      constructor
      · intro h
        cases h
      · rintro ⟨-, hcase, -⟩
        cases hcase with
        | inl hcase =>
            exact (h1 ⟨hcase.1, hcase.2.1⟩).elim
        | inr hcase => exact (h2 hcase.2.1).elim

/-- The fast callx step, fault case, exact: the
    `fStep` form of `step_callx_fault_iff`,
    including `badCallx` before `callDepth`. -/
theorem fStep_callx_fault_iff {fp : FProg}
    {s s' : FState} {reg : Nat} {f : Fault}
    (hinsn : fInsnAt fp s.pc = some (.callx reg)) :
    fStep fp s = .fault f s' ↔
      s' = s
        ∧ ((¬ (programBase ≤ fReg s reg
                ∧ fReg s reg
                  < programBase + fp.imageLen)
              ∧ ¬ fReg s reg < fp.textLen
              ∧ f = .badCallx (fReg s reg))
            ∨ ((programBase ≤ fReg s reg
                  ∧ fReg s reg
                    < programBase + fp.imageLen
                  ∨ fReg s reg < fp.textLen)
                ∧ maxCallDepth ≤ s.stack.length
                ∧ f = .callDepth)) := by
  have hstep : fStep fp s
      = if programBase ≤ fReg s reg
            ∧ fReg s reg
              < programBase + fp.imageLen then
          fCallTo s ((fReg s reg - programBase
            - fp.textOffset) / 8)
        else if fReg s reg < fp.textLen then
          fCallTo s (fReg s reg / 8)
        else .fault (.badCallx (fReg s reg)) s := by
    unfold fStep
    rw [hinsn]
  rw [hstep]
  by_cases h1 : programBase ≤ fReg s reg
      ∧ fReg s reg < programBase + fp.imageLen
  · rw [ite_eq_left h1, fCallTo_fault_iff]
    constructor
    · rintro ⟨hdepth, hf, hs'⟩
      exact ⟨hs', Or.inr ⟨Or.inl h1, hdepth,
        hf⟩⟩
    · rintro ⟨hs', hcase⟩
      cases hcase with
      | inl hcase => exact absurd h1 hcase.1
      | inr hcase =>
          exact ⟨hcase.2.1, hcase.2.2, hs'⟩
  · by_cases h2 : fReg s reg < fp.textLen
    · rw [ite_eq_right h1, ite_eq_left h2, fCallTo_fault_iff]
      constructor
      · rintro ⟨hdepth, hf, hs'⟩
        exact ⟨hs', Or.inr ⟨Or.inr h2, hdepth,
          hf⟩⟩
      · rintro ⟨hs', hcase⟩
        cases hcase with
        | inl hcase => exact absurd h2 hcase.2.1
        | inr hcase =>
            exact ⟨hcase.2.1, hcase.2.2, hs'⟩
    · rw [ite_eq_right h1, ite_eq_right h2]
      simp only [FOutcome.fault.injEq]
      constructor
      · rintro ⟨hf, hs'⟩
        exact ⟨hs'.symm, Or.inl ⟨h1, h2,
          hf.symm⟩⟩
      · rintro ⟨hs', hcase⟩
        cases hcase with
        | inl hcase =>
            exact ⟨hcase.2.2.symm, hs'.symm⟩
        | inr hcase =>
            cases hcase.1 with
            | inl hwin => exact absurd hwin h1
            | inr hwin => exact absurd hwin h2

/-- A fast `badCallx v` fault names the fast
    callx step exactly: the `fStep` form of
    `step_fault_badCallx_iff`. -/
theorem fStep_fault_badCallx_iff {fp : FProg}
    {s s' : FState} {v : Nat} :
    fStep fp s = .fault (.badCallx v) s' ↔
      s' = s ∧ ∃ reg,
        fInsnAt fp s.pc = some (.callx reg)
          ∧ fReg s reg = v
          ∧ ¬ (programBase ≤ v
              ∧ v < programBase + fp.imageLen)
          ∧ ¬ v < fp.textLen := by
  constructor
  · intro h
    have hs' : s' = s := (fStep_fault_state_eq h).1
    refine ⟨hs', ?_⟩
    cases hinsn : fInsnAt fp s.pc with
    | none =>
        unfold fStep at h
        rw [hinsn] at h
        cases h
    | some insn =>
        cases insn with
        | callx reg =>
            have hf := (fStep_callx_fault_iff
              hinsn).mp h
            cases hf.2 with
            | inl hcase =>
                injection hcase.2.2 with hv
                exact ⟨reg, rfl, hv.symm,
                  by rw [hv]; exact hcase.1,
                  by rw [hv]; exact hcase.2.1⟩
            | inr hcase => cases hcase.2.2
        | unsupported op =>
            unfold fStep at h
            rw [hinsn] at h
            cases h
        | exit =>
            cases hstack : s.stack with
            | nil =>
                unfold fStep at h
                rw [hinsn, hstack] at h
                cases h
            | cons frame rest =>
                unfold fStep at h
                rw [hinsn, hstack] at h
                cases h
        | alu wide code dst src imm useReg =>
            unfold fStep at h
            rw [hinsn] at h
            dsimp only at h
            split at h
            · cases h
            · split at h <;> cases h
        | jump code dst src imm off useReg =>
            unfold fStep at h
            rw [hinsn] at h
            dsimp only at h
            split at h <;> (try split at h) <;>
              cases h
        | load size dst src off =>
            have hstep : fStep fp s
                = fLoadStep s size dst
                    ((fReg s src : Int)
                      + off).toNat := by
              unfold fStep; rw [hinsn]
            rw [hstep] at h
            unfold fLoadStep at h
            split at h <;> cases h
        | storeImm size dst off imm =>
            have hstep : fStep fp s
                = fStoreStep s size
                    ((fReg s dst : Int)
                      + off).toNat (u64 imm) := by
              unfold fStep; rw [hinsn]
            rw [hstep] at h
            unfold fStoreStep at h
            split at h
            · cases h
            · split at h <;> cases h
        | storeReg size dst src off =>
            have hstep : fStep fp s
                = fStoreStep s size
                    ((fReg s dst : Int)
                      + off).toNat (fReg s src) := by
              unfold fStep; rw [hinsn]
            rw [hstep] at h
            unfold fStoreStep at h
            split at h
            · cases h
            · split at h <;> cases h
        | lddw dst imm64 =>
            unfold fStep at h
            rw [hinsn] at h
            cases h
        | callImm imm =>
            cases hsys : fSyscallAt fp.syscalls
                s.pc with
            | some sys =>
                have hstep : fStep fp s
                    = fSyscallStep s sys := by
                  unfold fStep; rw [hinsn, hsys]
                rw [hstep] at h
                cases sys <;>
                  unfold fSyscallStep at h <;>
                  dsimp only at h <;>
                  (try split at h) <;>
                  (try split at h) <;> cases h
            | none =>
                cases hrel : relPc s.pc imm with
                | none =>
                    unfold fStep at h
                    rw [hinsn] at h
                    dsimp only at h
                    rw [hsys, hrel] at h
                    cases h
                | some target =>
                    have hstep : fStep fp s
                        = fCallTo s target := by
                      unfold fStep; rw [hinsn]
                      simp [hsys, hrel]
                    rw [hstep] at h
                    have hf := fCallTo_fault_iff.mp h
                    cases hf.2.1
  · rintro ⟨hs', reg, hinsn, hv, h1, h2⟩
    subst hs'
    exact (fStep_callx_fault_iff hinsn).mpr
      ⟨rfl, Or.inl ⟨by rwa [hv], by rwa [hv],
        by rw [hv]⟩⟩

/-- Image-window successor in a slice, exact:
    for a value at or past the text start, the
    image formula lands in `[base, base + N)`
    iff the value lies in the slice's address
    interval. The text-start side condition is
    needed: below it the truncated subtraction
    lands at pc 0 whatever the slice. -/
theorem callx_image_pc_mem_slice_iff
    {prog : Prog} {v base N : Nat}
    (hstart : programBase + prog.textOffset ≤ v) :
    (base ≤ (v - programBase - prog.textOffset) / 8
      ∧ (v - programBase - prog.textOffset) / 8
        < base + N)
    ↔ programBase + prog.textOffset + 8 * base ≤ v
        ∧ v < programBase + prog.textOffset
            + 8 * (base + N) := by
  omega

/-- Small-window successor in a slice, exact:
    `v / 8` lands in `[base, base + N)` iff `v`
    lies in `[8 * base, 8 * (base + N))`. -/
theorem callx_small_pc_mem_slice_iff
    {v base N : Nat} :
    (base ≤ v / 8 ∧ v / 8 < base + N)
    ↔ 8 * base ≤ v ∧ v < 8 * (base + N) := by
  omega

/-- A running callx step lands in the slice
    when the register value lies in one of the
    slice's two address intervals and in the
    corresponding window: the target-in-slice
    fact derived from a register-value
    condition, with no hypothesis on the
    successor pc. -/
theorem step_callx_pc_mem_slice_of_reg_mem
    {prog : Prog} {s s' : State} {reg base N : Nat}
    (hinsn : prog.insnAt s.pc = some (.callx reg))
    (hstep : step prog s = .running s')
    (hreg : (programBase + prog.textOffset
              + 8 * base ≤ s.regs reg
              ∧ s.regs reg < programBase
                  + prog.textOffset
                  + 8 * (base + N)
              ∧ s.regs reg
                  < programBase + prog.imageLen)
            ∨ (8 * base ≤ s.regs reg
                ∧ s.regs reg < 8 * (base + N)
                ∧ s.regs reg < prog.textLen
                ∧ ¬ (programBase ≤ s.regs reg
                    ∧ s.regs reg < programBase
                        + prog.imageLen))) :
    base ≤ s'.pc ∧ s'.pc < base + N := by
  have hrun := (step_callx_running_iff hinsn).mp
    hstep
  cases hrun.2.1 with
  | inl hcase =>
      rw [hcase.2.2]
      cases hreg with
      | inl hreg =>
          exact (callx_image_pc_mem_slice_iff
            (by omega)).mpr ⟨hreg.1, hreg.2.1⟩
      | inr hreg =>
          exact absurd ⟨hcase.1, hcase.2.1⟩
            hreg.2.2.2
  | inr hcase =>
      rw [hcase.2.2]
      cases hreg with
      | inl hreg =>
          exact absurd
            ⟨by omega, hreg.2.2⟩ hcase.1
      | inr hreg =>
          exact callx_small_pc_mem_slice_iff.mpr
            ⟨hreg.1, hreg.2.1⟩

/-- The bounded callx-target hypothesis of
    iteration 47 for the slice predicate,
    derived from a register-value condition at
    each callx step below the trace fuel: the
    successor-pc membership is no longer
    assumed, only that the register taken holds
    an address in one of the slice's two
    intervals (and its window). The condition
    still quantifies over the states the trace
    reaches; it is not a static check. -/
theorem hcallx_of_reg_mem_slice
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hreg : ∀ (m : Nat), m < n → ∀ (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        (programBase + fp.textOffset + 8 * base
            ≤ t.regs reg
          ∧ t.regs reg < programBase
              + fp.textOffset + 8 * (base + N)
          ∧ t.regs reg
              < programBase + fp.imageLen)
        ∨ (8 * base ≤ t.regs reg
            ∧ t.regs reg < 8 * (base + N)
            ∧ t.regs reg < fp.textLen
            ∧ ¬ (programBase ≤ t.regs reg
                ∧ t.regs reg
                  < programBase + fp.imageLen))) :
    ∀ (m : Nat), m < n → ∀ (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        InTextSlice fp base N t'.pc := by
  intro m hm t hrun reg t' hinsn hstep
  have hmem := step_callx_pc_mem_slice_of_reg_mem
    hinsn hstep (hreg m hm t hrun reg t' hinsn
      hstep)
  intro _
  exact hmem

/-- The composed serialized-entry statement
    from entry plus static closure plus the
    register condition: iteration 47's
    `serEntry_composed_of_pcClosed` with its
    successor-pc hypothesis replaced by the
    register-value condition of
    `hcallx_of_reg_mem_slice`. What remains
    assumed is exactly the static closure of
    the slice predicate and that condition on
    the callx registers taken below the trace
    fuel; neither is discharged here for a
    proper slice of any particular program. -/
theorem serEntry_composed_of_pcClosed_reg
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hentry : base ≤ entryPc ∧ entryPc < base + N)
    (hclosed : PcClosed (absProg fp)
      (InTextSlice fp base N)
      (InTextSlice fp base N))
    (hreg : ∀ (m : Nat), m < n → ∀ (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        (programBase + fp.textOffset + 8 * base
            ≤ t.regs reg
          ∧ t.regs reg < programBase
              + fp.textOffset + 8 * (base + N)
          ∧ t.regs reg
              < programBase + fp.imageLen)
        ∨ (8 * base ≤ t.regs reg
            ∧ t.regs reg < 8 * (base + N)
            ∧ t.regs reg < fp.textLen
            ∧ ¬ (programBase ≤ t.regs reg
                ∧ t.regs reg
                  < programBase + fp.imageLen))) :
    SerEntryComposed fp imageLen entryPc base N n
      entries ix prog :=
  serEntry_composed_of_pcClosed hbound hWF
    hcount hix hprog hentry hclosed
    (hcallx_of_reg_mem_slice hreg)

/-- The callx register of an instruction, if it
    is a callx. -/
def insnCallxReg : Insn → Option Nat
  | .callx reg => some reg
  | _ => none

/-- Every callx site of a fast program with its
    register, in pc order: the concrete list
    proof/sbpf_callx.py kernel-decides for the
    pinned Memo text. -/
def callxSites (fp : FProg) : List (Nat × Nat) :=
  (List.range fp.slotCount).filterMap fun pc =>
    (fInsnAt fp pc).bind fun insn =>
      (insnCallxReg insn).map fun reg => (pc, reg)

/-- Membership in `callxSites` is exact: a pair
    is listed iff its pc is in the text and the
    instruction there is a callx on that
    register. -/
theorem mem_callxSites_iff {fp : FProg}
    {pc reg : Nat} :
    (pc, reg) ∈ callxSites fp ↔
      pc < fp.slotCount
        ∧ fInsnAt fp pc = some (.callx reg) := by
  unfold callxSites
  simp only [List.mem_filterMap, List.mem_range]
  constructor
  · rintro ⟨q, hq, hsome⟩
    cases hinsn : fInsnAt fp q with
    | none => simp [hinsn] at hsome
    | some insn =>
        cases insn with
        | callx r =>
            simp [hinsn, insnCallxReg] at hsome
            obtain ⟨rfl, rfl⟩ := hsome
            exact ⟨hq, hinsn⟩
        | alu a b c d e f =>
            simp [hinsn, insnCallxReg] at hsome
        | jump a b c d e f =>
            simp [hinsn, insnCallxReg] at hsome
        | load a b c d =>
            simp [hinsn, insnCallxReg] at hsome
        | storeImm a b c d =>
            simp [hinsn, insnCallxReg] at hsome
        | storeReg a b c d =>
            simp [hinsn, insnCallxReg] at hsome
        | lddw a b =>
            simp [hinsn, insnCallxReg] at hsome
        | callImm a =>
            simp [hinsn, insnCallxReg] at hsome
        | exit =>
            simp [hinsn, insnCallxReg] at hsome
        | unsupported a =>
            simp [hinsn, insnCallxReg] at hsome
  · rintro ⟨hpc, hinsn⟩
    exact ⟨pc, hpc, by
      simp [hinsn, insnCallxReg]⟩


/- Guard-slot decode hypothesis characterized
   exactly, and shrunk to an opcode condition.
   Iteration 47's composed statement still
   assumed, when the guard pc `base + N` is
   traced and in the text, the decode equality
   `decodeSlot guardSlot [] = decodeSlot
   guardSlot nextSlot`: the slice decodes its
   last slot with no successor, the whole
   program with the real successor. That
   equality is not an opaque fact about two
   decodes. `decode` reads the following
   slot's immediate in exactly one branch, the
   lddw branch `op = 0x18`
   (`decode_nextImm_irrel_of_op_ne`,
   `decodeSlot_next_irrel_of_opcode_ne`), and
   an empty following slot has immediate 0
   (`slotImm_nil`), so the equality holds iff
   the guard slot's opcode byte is not 0x18,
   or it is an lddw whose following slot's
   immediate contributes zero to the high half
   (`decodeSlot_empty_next_eq_iff`). Agreement
   at a guard pc is therefore exactly that
   opcode condition
   (`fpSlice_agreeAt_guard_of_opcode_ne`,
   `fpSlice_agreeAt_guard_iff`), and the
   composed serialized-entry statement follows
   under the opcode condition in place of the
   decode equality
   (`serEntry_composed_of_inText_bound_guard_opcode`):
   the hypothesis now mentions only the guard
   slot's opcode byte and, for an lddw guard
   slot, the following immediate's high half.
   `guardDecodeOk` packages the condition as a
   decidable per-pc check, with
   `guardDecodeOkSites` / `guardDecodeFailSites`
   the exact site lists
   (`mem_guardDecodeOkSites_iff`,
   `mem_guardDecodeFailSites_iff`, lengths
   summing to the slot count);
   proof/sbpf_guard_decode.py kernel-decides
   the failing list of the pinned Memo text
   (204 lddw sites with a nonzero following
   immediate, so 7,029 of 7,233 slots pass) and
   the entrypoint guard slot 794, whose opcode
   0x95 (exit) is not 0x18, so that slice's
   guard hypothesis is discharged outright.
   What remains assumed for a proper slice is
   unchanged in kind: the in-text bound (or
   entry plus static closure plus the callx
   register condition, iteration 48), which
   still fails / is execution-dependent for
   proper Memo slices, and now the guard
   opcode condition only when the guard pc is
   actually traced in the text. This is the
   model against itself; it does not prove the
   model matches the ELF, the interpreter or
   Agave on any input, unvisited does not mean
   unreachable, and whole-program equivalence
   is not proved. proof/sbpf_guard_decode.py
   kernel-decides the census over one hundred
   twenty-two executions. -/

/-- The following slot's immediate is read by
    `decode` only in the lddw branch: at any
    other opcode the decode does not depend on
    it at all. -/
theorem decode_nextImm_irrel_of_op_ne
    {op dst src : Nat} {off imm a b : Int}
    (h : op ≠ 0x18) :
    decode op dst src off imm a
      = decode op dst src off imm b := by
  unfold decode
  split <;> simp_all

/-- An empty following slot has immediate 0:
    every byte reads 0 past the end. -/
theorem slotImm_nil : slotImm [] = 0 := by decide

/-- A non-lddw slot decodes the same whatever
    follows it: the following slot is read only
    to complete an lddw. -/
theorem decodeSlot_next_irrel_of_opcode_ne
    {slot next next' : List Nat}
    (h : byteAt slot 0 ≠ 0x18) :
    decodeSlot slot next
      = decodeSlot slot next' :=
  decode_nextImm_irrel_of_op_ne h

/-- The guard-slot decode equality, exact: a
    slot decodes the same with an empty
    following slot as with the real following
    slot iff its opcode byte is not 0x18, or it
    is an lddw whose following immediate
    contributes zero to the high half of the
    64-bit immediate. No other slot content
    matters. -/
theorem decodeSlot_empty_next_eq_iff
    {slot next : List Nat} :
    decodeSlot slot [] = decodeSlot slot next
      ↔ byteAt slot 0 ≠ 0x18
        ∨ u64 (slotImm next) % 2 ^ 32 = 0 := by
  by_cases hop : byteAt slot 0 = 0x18
  · have hdec : ∀ n : List Nat,
        decodeSlot slot n
          = .lddw (byteAt slot 1 % 16)
              ((u64 (slotImm n) % 2 ^ 32) * 2 ^ 32
                + u64 (slotImm slot) % 2 ^ 32) := by
      intro n
      simp [decodeSlot, decode, hop]
    constructor
    · intro heq
      right
      rw [hdec [], hdec next, slotImm_nil] at heq
      have hlow : u64 (slotImm slot) % 2 ^ 32
          < 2 ^ 32 :=
        Nat.mod_lt _ (by decide)
      have hx : u64 (slotImm next) % 2 ^ 32
          < 2 ^ 32 :=
        Nat.mod_lt _ (by decide)
      rw [show u64 (0 : Int) = 0 from rfl] at heq
      simp only [Insn.lddw.injEq] at heq
      omega
    · rintro (h | h)
      · exact absurd hop h
      · rw [hdec [], hdec next, slotImm_nil]
        rw [show u64 (0 : Int) = 0 from rfl, h]
  · exact ⟨fun _ => Or.inl hop,
      fun _ => decodeSlot_next_irrel_of_opcode_ne
        hop⟩

/-- Agreement at the guard slot of a proper
    slice from the opcode byte alone: when the
    guard pc is inside the text and its opcode
    is not 0x18, no decode equality needs to be
    assumed. -/
theorem fpSlice_agreeAt_guard_of_opcode_ne
    {fp : FProg} {base len pc : Nat}
    (hbase : base ≤ pc)
    (hguard : pc + 1 = base + len)
    (hslot : pc < fp.slotCount)
    (hop : byteAt
        (pagedSlot fp.textPages fp.slotsPerPage
          pc) 0 ≠ 0x18) :
    ProgAgreeAt (absProg fp)
      (progOfSlice base (fpSliceSlots fp base len)
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) pc :=
  fpSlice_agreeAt_guard hbase hguard hslot
    (decodeSlot_next_irrel_of_opcode_ne hop)

/-- Agreement at a guard pc, exact: for a pc
    that is the last slot of the slice and
    inside the text, whole-program / slice
    agreement holds iff the guard slot's opcode
    is not 0x18 or its following immediate
    contributes zero to the lddw high half.
    The guard hypothesis of the composed
    statement cannot shrink past this
    condition. -/
theorem fpSlice_agreeAt_guard_iff
    {fp : FProg} {base len pc : Nat}
    (hbase : base ≤ pc)
    (hguard : pc + 1 = base + len)
    (hslot : pc < fp.slotCount) :
    ProgAgreeAt (absProg fp)
        (progOfSlice base
          (fpSliceSlots fp base len) fp.syscalls
          fp.textOffset fp.imageLen fp.textLen) pc
      ↔ byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage pc) 0 ≠ 0x18
          ∨ u64 (slotImm
              (pagedSlot fp.textPages
                fp.slotsPerPage (pc + 1)))
              % 2 ^ 32 = 0 := by
  rw [fpSlice_agreeAt_iff]
  constructor
  · rintro (⟨-, h, -⟩ | ⟨h, -⟩ | ⟨-, -, -, hdec⟩)
    · omega
    · omega
    · exact decodeSlot_empty_next_eq_iff.mp hdec
  · intro h
    exact Or.inr (Or.inr ⟨hbase, hguard, hslot,
      decodeSlot_empty_next_eq_iff.mpr h⟩)

/-- The composed serialized-entry statement
    with the guard hypothesis shrunk to the
    opcode condition: the in-text bound in its
    guard-weakened form, plus, only when the
    guard pc is traced and in the text, that
    the guard slot's opcode is not 0x18 or its
    following immediate contributes zero to the
    lddw high half. The decode equality of
    iteration 47 is derived, no longer assumed;
    whether the bound or the opcode condition
    holds for a proper slice of a given program
    is not claimed. -/
theorem serEntry_composed_of_inText_bound_guard_opcode
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hin : ∀ pc,
      pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      pc < fp.slotCount →
      base ≤ pc ∧ pc ≤ base + N)
    (hguardOpcode :
      base + N ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      base + N < fp.slotCount →
      byteAt
          (pagedSlot fp.textPages fp.slotsPerPage
            (base + N)) 0 ≠ 0x18
        ∨ u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N + 1)))
            % 2 ^ 32 = 0) :
    SerEntryComposed fp imageLen entryPc base N n
      entries ix prog :=
  serEntry_composed_of_inText_bound_guard
    hbound hWF hcount hix hprog hin
    (fun hmem htext =>
      decodeSlot_empty_next_eq_iff.mpr
        (hguardOpcode hmem htext))

/-- The guard condition at one pc as a decidable
    check: the slot there decodes the same with
    an empty following slot as with the real
    following slot, so a slice ending at that
    pc needs no guard hypothesis. -/
def guardDecodeOk (fp : FProg) (pc : Nat) :
    Bool :=
  decide (decodeSlot
      (pagedSlot fp.textPages fp.slotsPerPage pc)
      []
    = decodeSlot
        (pagedSlot fp.textPages fp.slotsPerPage pc)
        (pagedSlot fp.textPages fp.slotsPerPage
          (pc + 1)))

/-- The guard check is exactly the opcode
    condition: it passes iff the slot's opcode
    is not 0x18 or the following immediate
    contributes zero to the lddw high half. -/
theorem guardDecodeOk_iff {fp : FProg}
    {pc : Nat} :
    guardDecodeOk fp pc = true
      ↔ byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage pc) 0 ≠ 0x18
          ∨ u64 (slotImm
              (pagedSlot fp.textPages
                fp.slotsPerPage (pc + 1)))
              % 2 ^ 32 = 0 := by
  unfold guardDecodeOk
  rw [decide_eq_true_eq]
  exact decodeSlot_empty_next_eq_iff

/-- Every non-lddw slot passes the guard check,
    whatever follows it. -/
theorem guardDecodeOk_of_opcode_ne {fp : FProg}
    {pc : Nat}
    (hop : byteAt
        (pagedSlot fp.textPages fp.slotsPerPage
          pc) 0 ≠ 0x18) :
    guardDecodeOk fp pc = true :=
  guardDecodeOk_iff.mpr (Or.inl hop)

/-- Every pc in the text passing the guard
    check, in pc order: the concrete list
    proof/sbpf_guard_decode.py kernel-decides
    the length of for the pinned Memo text. -/
def guardDecodeOkSites (fp : FProg) :
    List Nat :=
  (List.range fp.slotCount).filter
    (guardDecodeOk fp)

/-- Every pc in the text failing the guard
    check, in pc order: exactly the lddw sites
    whose following immediate is nonzero in the
    high half. -/
def guardDecodeFailSites (fp : FProg) :
    List Nat :=
  (List.range fp.slotCount).filter
    (fun pc => !guardDecodeOk fp pc)

/-- Membership in `guardDecodeOkSites` is
    exact: a pc is listed iff it is in the text
    and its opcode is not 0x18 or its following
    immediate contributes zero to the lddw high
    half. -/
theorem mem_guardDecodeOkSites_iff {fp : FProg}
    {pc : Nat} :
    pc ∈ guardDecodeOkSites fp
      ↔ pc < fp.slotCount
        ∧ (byteAt
              (pagedSlot fp.textPages
                fp.slotsPerPage pc) 0 ≠ 0x18
            ∨ u64 (slotImm
                (pagedSlot fp.textPages
                  fp.slotsPerPage (pc + 1)))
                % 2 ^ 32 = 0) := by
  simp [guardDecodeOkSites, guardDecodeOk_iff]

/-- Membership in `guardDecodeFailSites` is
    exact: a pc is listed iff it is in the text,
    its opcode is 0x18, and its following
    immediate contributes a nonzero high half,
    so a slice ending there genuinely decodes
    differently from the whole program. -/
theorem mem_guardDecodeFailSites_iff
    {fp : FProg} {pc : Nat} :
    pc ∈ guardDecodeFailSites fp
      ↔ pc < fp.slotCount
        ∧ byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage pc) 0 = 0x18
        ∧ u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (pc + 1)))
            % 2 ^ 32 ≠ 0 := by
  simp only [guardDecodeFailSites,
    List.mem_filter, List.mem_range]
  constructor
  · rintro ⟨hpc, hfail⟩
    have hnot : ¬ (byteAt
          (pagedSlot fp.textPages
            fp.slotsPerPage pc) 0 ≠ 0x18
        ∨ u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (pc + 1)))
            % 2 ^ 32 = 0) := by
      intro h
      rw [guardDecodeOk_iff.mpr h] at hfail
      simp at hfail
    have hop : byteAt
          (pagedSlot fp.textPages
            fp.slotsPerPage pc) 0 = 0x18 := by
      by_cases h : byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage pc) 0 = 0x18
      · exact h
      · exact absurd (Or.inl h) hnot
    have hne : u64 (slotImm
          (pagedSlot fp.textPages
            fp.slotsPerPage (pc + 1)))
          % 2 ^ 32 ≠ 0 :=
      fun h => hnot (Or.inr h)
    exact ⟨hpc, hop, hne⟩
  · rintro ⟨hpc, hop, hne⟩
    refine ⟨hpc, ?_⟩
    by_cases hok : guardDecodeOk fp pc = true
    · rcases guardDecodeOk_iff.mp hok with h | h
      · exact absurd hop h
      · exact absurd h hne
    · simp [hok]

/-- The guard site lists partition the text:
    passing plus failing sites is the slot
    count, so a kernel-decided failing list
    pins the passing count. -/
theorem guardDecodeOkSites_length_add_fail
    (fp : FProg) :
    (guardDecodeOkSites fp).length
        + (guardDecodeFailSites fp).length
      = fp.slotCount := by
  have aux : ∀ l : List Nat,
      (l.filter (guardDecodeOk fp)).length
          + (l.filter
              (fun pc => !guardDecodeOk fp pc)).length
        = l.length := by
    intro l
    induction l with
    | nil => rfl
    | cons a rest ih =>
        by_cases h : guardDecodeOk fp a = true
          <;> simp [List.filter, h] <;> omega
  unfold guardDecodeOkSites guardDecodeFailSites
  rw [aux]
  simp


/- The callx register condition bounded
   exactly, as a decidable check, and split by
   site. Iteration 48 shrunk the bounded
   callx-target hypothesis to a register-value
   condition over the states a trace reaches
   (`hcallx_of_reg_mem_slice`), and iteration
   49 shrunk the guard hypothesis to an opcode
   condition (`guardDecodeOk`); neither
   discharges the other. The register
   condition is now packaged as the decidable
   per-value check `callxRegInSlice`, exact by
   `callxRegInSlice_iff`, and it is not merely
   sufficient: for a running callx step the
   successor pc lies in `[base, base + N)` iff
   the check passes on the register value taken
   or the value is in the image before the text
   start and the slice starts at 0, landing at
   pc 0 by truncated subtraction
   (`step_callx_pc_mem_slice_iff`). That
   pre-text corner is the only place the
   register condition is stronger than
   successor membership, so the hypothesis
   cannot shrink past it in general. The
   bounded hypothesis and the composed
   statement follow from the check at each
   reached callx step
   (`hcallx_of_callxRegInSlice`,
   `serEntry_composed_of_pcClosed_callxRegInSlice`),
   and the check needs assuming only at listed
   sites when no callx step outside the list
   is reached
   (`hcallx_of_callxRegInSlice_sites`,
   `serEntry_composed_of_pcClosed_callxRegInSlice_sites`):
   for the pinned Memo text
   proof/sbpf_callx_reg.py kernel-decides the
   37 callx sites split into the 10 visited by
   the decided executions and the 27 unvisited,
   and the observed callx edges of those
   executions, every target in the text and
   none at pc 0, so by the exact iff the
   register check held at every callx step
   those executions took. That discharges the
   condition over that decided execution set
   only: a site visited before can hold a
   different register value on another input,
   the 27 unvisited sites are unvisited, not
   unreachable, static closure still fails for
   every proper Memo interval slice, and
   whole-program equivalence is not proved.
   `callxEdgesInSlice` packages an observed
   edge list as a decidable check, exact by
   `callxEdgesInSlice_iff`, and the canonical
   image value of an in-slice target passes
   the register check when it stays in the
   image (`callxRegInSlice_canonical`,
   `callxEdgesInSlice_canonical_reg`). -/

/-- The iteration-48 register condition at one
    value, as a decidable check: the value lies
    in the slice's image interval inside the
    image window, or in its small interval
    below `textLen` outside that window. -/
def callxRegInSlice (fp : FProg)
    (base N v : Nat) : Bool :=
  decide ((programBase + fp.textOffset
              + 8 * base ≤ v
            ∧ v < programBase + fp.textOffset
                + 8 * (base + N)
            ∧ v < programBase + fp.imageLen)
          ∨ (8 * base ≤ v
              ∧ v < 8 * (base + N)
              ∧ v < fp.textLen
              ∧ ¬ (programBase ≤ v
                  ∧ v < programBase
                      + fp.imageLen)))

/-- The register check is exactly the
    register-value condition of
    `hcallx_of_reg_mem_slice`. -/
theorem callxRegInSlice_iff {fp : FProg}
    {base N v : Nat} :
    callxRegInSlice fp base N v = true
      ↔ (programBase + fp.textOffset
            + 8 * base ≤ v
          ∧ v < programBase + fp.textOffset
              + 8 * (base + N)
          ∧ v < programBase + fp.imageLen)
        ∨ (8 * base ≤ v
            ∧ v < 8 * (base + N)
            ∧ v < fp.textLen
            ∧ ¬ (programBase ≤ v
                ∧ v < programBase
                    + fp.imageLen)) := by
  unfold callxRegInSlice
  rw [decide_eq_true_eq]

/-- Successor membership for a running callx
    step, exact: the successor pc lies in
    `[base, base + N)` iff the register check
    passes on the value taken, or the value is
    in the image before the text start and the
    slice starts at 0 with `0 < N`, landing at
    pc 0 by truncated subtraction. The
    pre-text corner is the only gap between
    the register condition and successor
    membership. -/
theorem step_callx_pc_mem_slice_iff
    {fp : FProg} {s s' : State}
    {reg base N : Nat}
    (hinsn : (absProg fp).insnAt s.pc
      = some (.callx reg))
    (hstep : step (absProg fp) s
      = .running s') :
    (base ≤ s'.pc ∧ s'.pc < base + N)
      ↔ callxRegInSlice fp base N (s.regs reg)
            = true
          ∨ (base = 0 ∧ 0 < N
              ∧ programBase ≤ s.regs reg
              ∧ s.regs reg
                  < programBase + fp.textOffset
              ∧ s.regs reg
                  < programBase + fp.imageLen) := by
  have hrun := (step_callx_running_iff
    hinsn).mp hstep
  cases hrun.2.1 with
  | inl hcase =>
      by_cases htext : programBase + fp.textOffset
          ≤ s.regs reg
      · constructor
        · intro hmem
          left
          rw [callxRegInSlice_iff]
          left
          have hiff :=
            (callx_image_pc_mem_slice_iff
              (prog := absProg fp) (base := base)
              (N := N) htext).mp
          rw [hcase.2.2] at hmem
          have hinterval := hiff hmem
          exact ⟨hinterval.1, hinterval.2,
            hcase.2.1⟩
        · rintro (hcheck | hpre)
          · rw [callxRegInSlice_iff] at hcheck
            cases hcheck with
            | inl hreg =>
                rw [hcase.2.2]
                exact
                  (callx_image_pc_mem_slice_iff
                    (prog := absProg fp)
                    (base := base) (N := N)
                    htext).mpr
                    ⟨hreg.1, hreg.2.1⟩
            | inr hreg =>
                exact absurd ⟨hcase.1,
                  hcase.2.1⟩ hreg.2.2.2
          · omega
      · have hpc : s'.pc = 0 := by
          rw [hcase.2.2]
          have hzero : s.regs reg - programBase
              - (absProg fp).textOffset = 0 := by
            show s.regs reg - programBase
              - fp.textOffset = 0
            omega
          rw [hzero]
        constructor
        · intro hmem
          right
          rw [hpc] at hmem
          exact ⟨by omega, by omega, hcase.1,
            by omega, hcase.2.1⟩
        · rintro (hcheck | hpre)
          · rw [callxRegInSlice_iff] at hcheck
            cases hcheck with
            | inl hreg => omega
            | inr hreg =>
                exact absurd ⟨hcase.1,
                  hcase.2.1⟩ hreg.2.2.2
          · rw [hpc]
            omega
  | inr hcase =>
      constructor
      · intro hmem
        left
        rw [callxRegInSlice_iff]
        right
        rw [hcase.2.2] at hmem
        have hinterval :=
          callx_small_pc_mem_slice_iff.mp hmem
        exact ⟨hinterval.1, hinterval.2,
          hcase.2.1, hcase.1⟩
      · rintro (hcheck | hpre)
        · rw [callxRegInSlice_iff] at hcheck
          cases hcheck with
          | inl hreg =>
              exact absurd ⟨by omega, hreg.2.2⟩
                hcase.1
          | inr hreg =>
              rw [hcase.2.2]
              exact callx_small_pc_mem_slice_iff.mpr
                ⟨hreg.1, hreg.2.1⟩
        · exact absurd ⟨hpre.2.2.1, hpre.2.2.2.2⟩
            hcase.1

/-- The bounded callx-target hypothesis from
    the decidable register check at each callx
    step below the trace fuel: the same
    condition as `hcallx_of_reg_mem_slice`,
    stated as a check on the value taken. -/
theorem hcallx_of_callxRegInSlice
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hcheck : ∀ (m : Nat), m < n → ∀ (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        callxRegInSlice fp base N (t.regs reg)
          = true) :
    ∀ (m : Nat), m < n → ∀ (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        InTextSlice fp base N t'.pc :=
  hcallx_of_reg_mem_slice
    (fun m hm t hrun reg t' hinsn hstep =>
      callxRegInSlice_iff.mp
        (hcheck m hm t hrun reg t' hinsn hstep))

/-- The bounded callx-target hypothesis with
    the register check assumed only at listed
    sites, plus that no callx step outside the
    list is reached below the trace fuel. With
    the list the sites a decided execution set
    visited, the first hypothesis is the check
    at those sites on the input at hand (past
    visits do not discharge it for a new
    input) and the second is exactly that the
    unlisted sites are not reached. -/
theorem hcallx_of_callxRegInSlice_sites
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    {sites : List Nat}
    (hcheck : ∀ (m : Nat), m < n → ∀ (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        t.pc ∈ sites →
        callxRegInSlice fp base N (t.regs reg)
          = true)
    (hnoOutside : ∀ (m : Nat), m < n →
      ∀ (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        t.pc ∉ sites → False) :
    ∀ (m : Nat), m < n → ∀ (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        InTextSlice fp base N t'.pc :=
  hcallx_of_callxRegInSlice
    (fun m hm t hrun reg t' hinsn hstep => by
      by_cases hmem : t.pc ∈ sites
      · exact hcheck m hm t hrun reg t' hinsn
          hstep hmem
      · exact (hnoOutside m hm t hrun reg t'
          hinsn hstep hmem).elim)

/-- The composed serialized-entry statement
    from entry plus static closure plus the
    decidable register check at each reached
    callx step: iteration 48's
    `serEntry_composed_of_pcClosed_reg` with
    its register condition stated as the check.
    What remains assumed is exactly the static
    closure and that check on the values taken
    below the trace fuel. -/
theorem serEntry_composed_of_pcClosed_callxRegInSlice
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hentry : base ≤ entryPc ∧ entryPc < base + N)
    (hclosed : PcClosed (absProg fp)
      (InTextSlice fp base N)
      (InTextSlice fp base N))
    (hcheck : ∀ (m : Nat), m < n → ∀ (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        callxRegInSlice fp base N (t.regs reg)
          = true) :
    SerEntryComposed fp imageLen entryPc base N n
      entries ix prog :=
  serEntry_composed_of_pcClosed_reg hbound hWF
    hcount hix hprog hentry hclosed
    (fun m hm t hrun reg t' hinsn hstep =>
      callxRegInSlice_iff.mp
        (hcheck m hm t hrun reg t' hinsn hstep))

/-- The composed statement with the register
    check assumed only at listed sites and no
    callx step outside the list reached: with
    the list the visited sites of a decided
    execution set, what remains assumed for
    another input is the check at those sites
    on that input, that the unlisted sites are
    not reached, and static closure. -/
theorem serEntry_composed_of_pcClosed_callxRegInSlice_sites
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    {sites : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hentry : base ≤ entryPc ∧ entryPc < base + N)
    (hclosed : PcClosed (absProg fp)
      (InTextSlice fp base N)
      (InTextSlice fp base N))
    (hcheck : ∀ (m : Nat), m < n → ∀ (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        t.pc ∈ sites →
        callxRegInSlice fp base N (t.regs reg)
          = true)
    (hnoOutside : ∀ (m : Nat), m < n →
      ∀ (t : State),
      runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog) = .running t →
      ∀ (reg : Nat) (t' : State),
        (absProg fp).insnAt t.pc
            = some (.callx reg) →
        step (absProg fp) t = .running t' →
        t.pc ∉ sites → False) :
    SerEntryComposed fp imageLen entryPc base N n
      entries ix prog :=
  serEntry_composed_of_pcClosed hbound hWF
    hcount hix hprog hentry hclosed
    (hcallx_of_callxRegInSlice_sites hcheck
      hnoOutside)

/-- An observed callx edge list lands in the
    slice, as a decidable check on the target
    pcs: the form proof/sbpf_callx_reg.py
    kernel-decides for the decided executions'
    observed edges. -/
def callxEdgesInSlice
    (edges : List (Nat × Nat)) (base N : Nat) :
    Bool :=
  edges.all fun e =>
    decide (base ≤ e.2 ∧ e.2 < base + N)

/-- The edge check is exact: it passes iff
    every listed target lies in the slice. -/
theorem callxEdgesInSlice_iff
    {edges : List (Nat × Nat)} {base N : Nat} :
    callxEdgesInSlice edges base N = true
      ↔ ∀ e ∈ edges,
          base ≤ e.2 ∧ e.2 < base + N := by
  simp [callxEdgesInSlice]

/-- The canonical image value of an in-slice
    target passes the register check when it
    stays inside the image window. -/
theorem callxRegInSlice_canonical {fp : FProg}
    {base N target : Nat}
    (hmem : base ≤ target ∧ target < base + N)
    (himage : programBase + fp.textOffset
        + 8 * target
      < programBase + fp.imageLen) :
    callxRegInSlice fp base N
        (programBase + fp.textOffset
          + 8 * target) = true :=
  callxRegInSlice_iff.mpr (Or.inl
    ⟨by omega, by omega, himage⟩)

/-- Every target of an edge list passing the
    edge check has its canonical image value
    passing the register check, when those
    values stay inside the image window. -/
theorem callxEdgesInSlice_canonical_reg
    {fp : FProg} {edges : List (Nat × Nat)}
    {base N : Nat}
    (hedges : callxEdgesInSlice edges base N
      = true)
    (himage : ∀ e ∈ edges,
      programBase + fp.textOffset + 8 * e.2
        < programBase + fp.imageLen) :
    ∀ e ∈ edges,
      callxRegInSlice fp base N
          (programBase + fp.textOffset
            + 8 * e.2) = true :=
  fun e he => callxRegInSlice_canonical
    (callxEdgesInSlice_iff.mp hedges e he)
    (himage e he)

/-- The callx sites split by any site list:
    listed plus unlisted sites is every callx
    site, so a kernel-decided visited list
    pins the unvisited count. -/
theorem callxSites_visited_add_unvisited
    (fp : FProg) (sites : List Nat) :
    ((callxSites fp).filter
        (fun e => e.1 ∈ sites)).length
      + ((callxSites fp).filter
          (fun e => !(e.1 ∈ sites))).length
      = (callxSites fp).length := by
  have aux : ∀ l : List (Nat × Nat),
      (l.filter (fun e => e.1 ∈ sites)).length
        + (l.filter (fun e => !(e.1 ∈ sites))).length
        = l.length := by
    intro l
    induction l with
    | nil => rfl
    | cons a rest ih =>
        by_cases h : a.1 ∈ sites <;>
          simp [List.filter, h] <;> omega
  exact aux (callxSites fp)


/- Guard-decode failing sites characterized
   exactly: first decode divergence.
   Iteration 49 characterized when the guard
   decode equality holds (opcode condition,
   `guardDecodeOk`, 204 failing Memo sites);
   iteration 50 bounded the callx register
   condition. Neither said what happens at a
   failing guard site when a trace actually
   reaches it. This section does. At a failing
   guard slot the slice decodes an lddw with
   the truncated immediate (empty successor,
   high half lost) and the whole program (and
   the fast layer) decodes the full immediate,
   exactly (`decodeSlot_lddw`,
   `decodeSlot_lddw_empty`,
   `fpSlice_guard_insnAt`,
   `fpSlice_guard_failing_decode`); the two
   successor states differ in exactly the
   destination register, both landing at
   guard pc + 2 (`step_fpSlice_guard_failing`).
   Under the in-text bound, a trace reaching a
   failing guard pc agrees with the slice at
   every earlier traced pc and first diverges
   at that pc: trajectory agreement holds up
   to the first hitting fuel and fails one
   step later, traces and logs agree up to and
   including the guard pc itself
   (`fpSlice_first_divergence_of_guard_failing`,
   via `traceFuel_first_mem`). Composed with
   iteration 47's statement this is a
   dichotomy (`serEntry_guard_dichotomy`):
   either the guard opcode condition holds
   whenever the guard pc is traced in the
   text and the composed outcome / trace /
   log correspondence holds, or the guard
   slot is a failing lddw reached by the
   trace and the first decode divergence is
   exactly that truncation. The right branch
   does not claim the final outcomes, traces
   or logs must differ: the truncated value
   may be overwritten or unused and the
   executions may reconverge; the claim is
   where and how the decodes first differ.
   What remains assumed is the in-text bound
   itself, as before; for a proper Memo slice
   it still rests on the decided traces, and
   no theorem here states which guard pcs a
   trace reaches on inputs not run. This is
   the model against itself; it does not
   prove the model matches the ELF, the
   interpreter or Agave on any input,
   unvisited does not mean unreachable, and
   whole-program equivalence is not proved.
   proof/sbpf_guard_divergence.py
   kernel-decides the census over one hundred
   twenty-eight executions and the concrete
   truncation list of the 204 failing sites. -/

/-- An lddw slot decodes with the full 64-bit
    immediate: the following slot's immediate
    contributes the high half, the slot's own
    immediate the low half. -/
theorem decodeSlot_lddw {slot next : List Nat}
    (hop : byteAt slot 0 = 0x18) :
    decodeSlot slot next
      = .lddw (byteAt slot 1 % 16)
          ((u64 (slotImm next) % 2 ^ 32) * 2 ^ 32
            + u64 (slotImm slot) % 2 ^ 32) := by
  simp [decodeSlot, decode, hop]

/-- An lddw slot at the end of a slice decodes
    with the truncated immediate: the empty
    successor has immediate 0, so the high
    half is lost and only the low half
    remains. -/
theorem decodeSlot_lddw_empty {slot : List Nat}
    (hop : byteAt slot 0 = 0x18) :
    decodeSlot slot []
      = .lddw (byteAt slot 1 % 16)
          (u64 (slotImm slot) % 2 ^ 32) := by
  rw [decodeSlot_lddw hop, slotImm_nil]
  simp [u64]

/-- The guard check fails exactly at failing
    lddw sites: opcode 0x18 with a nonzero
    following-immediate high half. -/
theorem guardDecodeOk_eq_false_iff {fp : FProg}
    {pc : Nat} :
    guardDecodeOk fp pc = false
      ↔ byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage pc) 0 = 0x18
          ∧ u64 (slotImm
              (pagedSlot fp.textPages
                fp.slotsPerPage (pc + 1)))
              % 2 ^ 32 ≠ 0 := by
  constructor
  · intro hfail
    have hnot : ¬ (byteAt
          (pagedSlot fp.textPages
            fp.slotsPerPage pc) 0 ≠ 0x18
        ∨ u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (pc + 1)))
            % 2 ^ 32 = 0) := by
      intro h
      rw [guardDecodeOk_iff.mpr h] at hfail
      simp at hfail
    constructor
    · by_cases h : byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage pc) 0 = 0x18
      · exact h
      · exact absurd (Or.inl h) hnot
    · exact fun h => hnot (Or.inr h)
  · rintro ⟨hop, hne⟩
    by_cases hok : guardDecodeOk fp pc = true
    · rcases guardDecodeOk_iff.mp hok with h | h
      · exact absurd hop h
      · exact absurd h hne
    · simp [hok]

/-- The guard pc decode in both layers: the
    whole program and the fast layer decode
    the guard slot with its real successor,
    the slice decodes it with an empty
    successor, and the syscall lookup is the
    same in both. No hypothesis on the slot
    bytes beyond the guard pc being in the
    text. -/
theorem fpSlice_guard_insnAt {fp : FProg}
    {base N : Nat}
    (htext : base + N < fp.slotCount) :
    (absProg fp).insnAt (base + N)
        = some (decodeSlot
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N))
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N + 1)))
      ∧ fInsnAt fp (base + N)
        = some (decodeSlot
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N))
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N + 1)))
      ∧ (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen).insnAt (base + N)
        = some (decodeSlot
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)) [])
      ∧ (absProg fp).syscallAt (base + N)
        = (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen).syscallAt (base + N) := by
  have hslot1 := fpSliceSlots_get
    (fp := fp) (base := base) (len := N + 1)
    (i := N) (by omega)
  have hnext :
      (fpSliceSlots fp base (N + 1))[N + 1]?
        = none :=
    List.getElem?_eq_none_iff.mpr (by
      rw [fpSliceSlots_length]; omega)
  refine ⟨by simp [absProg, fInsnAt, htext],
    by simp [fInsnAt, htext], ?_,
    by simp [absProg, progOfSlice,
      lookup_eq_fSyscallAt]⟩
  have hsub : base + N - base = N := by omega
  simp [progOfSlice, hslot1, hnext, hsub]

/-- At a failing guard slot the decodes differ
    by exactly the lost high half: the whole
    program and the fast layer present the
    lddw with the full immediate
    `low + high * 2 ^ 32`, the slice presents
    the same lddw truncated to `low`, with
    `low < 2 ^ 32`, `0 < high < 2 ^ 32`, so
    the immediates are unequal and the two
    programs do not agree at the guard pc.
    The syscall lookup still agrees: the
    divergence is the decode alone. -/
theorem fpSlice_guard_failing_decode
    {fp : FProg} {base N : Nat}
    (htext : base + N < fp.slotCount)
    (hop : byteAt
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N)) 0 = 0x18)
    (hhigh : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32 ≠ 0) :
    (absProg fp).insnAt (base + N)
        = some (.lddw
            (byteAt
              (pagedSlot fp.textPages
                fp.slotsPerPage (base + N)) 1 % 16)
            ((u64 (slotImm
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N + 1)))
                % 2 ^ 32) * 2 ^ 32
              + u64 (slotImm
                  (pagedSlot fp.textPages
                    fp.slotsPerPage (base + N)))
                  % 2 ^ 32))
      ∧ fInsnAt fp (base + N)
        = some (.lddw
            (byteAt
              (pagedSlot fp.textPages
                fp.slotsPerPage (base + N)) 1 % 16)
            ((u64 (slotImm
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N + 1)))
                % 2 ^ 32) * 2 ^ 32
              + u64 (slotImm
                  (pagedSlot fp.textPages
                    fp.slotsPerPage (base + N)))
                  % 2 ^ 32))
      ∧ (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen).insnAt (base + N)
        = some (.lddw
            (byteAt
              (pagedSlot fp.textPages
                fp.slotsPerPage (base + N)) 1 % 16)
            (u64 (slotImm
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N)))
                % 2 ^ 32))
      ∧ u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)))
            % 2 ^ 32
          ≠ (u64 (slotImm
              (pagedSlot fp.textPages
                fp.slotsPerPage (base + N + 1)))
              % 2 ^ 32) * 2 ^ 32
            + u64 (slotImm
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N)))
                % 2 ^ 32
      ∧ ¬ ProgAgreeAt (absProg fp)
          (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (base + N)
      ∧ (absProg fp).syscallAt (base + N)
        = (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen).syscallAt (base + N) := by
  obtain ⟨hwhole, hfast, hslice, hsys⟩ :=
    fpSlice_guard_insnAt htext
  rw [decodeSlot_lddw hop] at hwhole hfast
  rw [decodeSlot_lddw_empty hop] at hslice
  have hlow : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N))) % 2 ^ 32 < 2 ^ 32 :=
    Nat.mod_lt _ (by decide)
  have hhighlt : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32 < 2 ^ 32 :=
    Nat.mod_lt _ (by decide)
  have hne : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N))) % 2 ^ 32
      ≠ (u64 (slotImm
          (pagedSlot fp.textPages
            fp.slotsPerPage (base + N + 1)))
          % 2 ^ 32) * 2 ^ 32
        + u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)))
            % 2 ^ 32 := by
    intro heq
    apply hhigh
    omega
  refine ⟨hwhole, hfast, hslice, hne, ?_, hsys⟩
  intro hagree
  have hinsn := hagree.1
  rw [hwhole, hslice] at hinsn
  simp only [Option.some.injEq,
    Insn.lddw.injEq] at hinsn
  exact hne hinsn.2.symm

/-- The step at a failing guard slot, exact in
    both programs: both steps run to guard
    pc + 2, the whole program writing the full
    immediate into the destination register,
    the slice writing the truncated immediate,
    and no other register, stack, memory,
    region, log or return-data field differs.
    The successor states differ in exactly
    that one register; what later steps do
    with the two values is not claimed. -/
theorem step_fpSlice_guard_failing
    {fp : FProg} {base N : Nat} {s : State}
    (hsPc : s.pc = base + N)
    (htext : base + N < fp.slotCount)
    (hop : byteAt
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N)) 0 = 0x18)
    (hhigh : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32 ≠ 0) :
    ∃ sw ss : State,
      step (absProg fp) s = .running sw
      ∧ step (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) s = .running ss
      ∧ sw.pc = base + N + 2
      ∧ ss.pc = base + N + 2
      ∧ sw.regs (byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)) 1 % 16)
          = (u64 (slotImm
              (pagedSlot fp.textPages
                fp.slotsPerPage (base + N + 1)))
              % 2 ^ 32) * 2 ^ 32
            + u64 (slotImm
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N)))
                % 2 ^ 32
      ∧ ss.regs (byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)) 1 % 16)
          = u64 (slotImm
              (pagedSlot fp.textPages
                fp.slotsPerPage (base + N)))
              % 2 ^ 32
      ∧ sw.regs (byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)) 1 % 16)
          ≠ ss.regs (byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)) 1 % 16)
      ∧ (∀ i, i ≠ byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)) 1 % 16 →
          sw.regs i = ss.regs i)
      ∧ sw.stack = ss.stack
      ∧ sw.mem = ss.mem
      ∧ sw.regions = ss.regions
      ∧ sw.logs = ss.logs
      ∧ sw.returnData = ss.returnData := by
  obtain ⟨hwhole, -, hslice, hne, -, -⟩ :=
    fpSlice_guard_failing_decode htext hop hhigh
  have hlow : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N))) % 2 ^ 32 < 2 ^ 32 :=
    Nat.mod_lt _ (by decide)
  have hhighlt : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32 < 2 ^ 32 :=
    Nat.mod_lt _ (by decide)
  have hfullLt : (u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32) * 2 ^ 32
      + u64 (slotImm
          (pagedSlot fp.textPages
            fp.slotsPerPage (base + N)))
          % 2 ^ 32 < 2 ^ 64 := by omega
  have hlowLt : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N))) % 2 ^ 32 < 2 ^ 64 := by
    omega
  refine ⟨{ setReg s
        (byteAt (pagedSlot fp.textPages
          fp.slotsPerPage (base + N)) 1 % 16)
        ((u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N + 1)))
            % 2 ^ 32) * 2 ^ 32
          + u64 (slotImm
              (pagedSlot fp.textPages
                fp.slotsPerPage (base + N)))
              % 2 ^ 32)
      with pc := base + N + 2 },
    { setReg s
        (byteAt (pagedSlot fp.textPages
          fp.slotsPerPage (base + N)) 1 % 16)
        (u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)))
            % 2 ^ 32)
      with pc := base + N + 2 },
    ?_, ?_, rfl, rfl, ?_, ?_, ?_, ?_,
    rfl, rfl, rfl, rfl, rfl⟩
  · unfold step
    rw [hsPc, hwhole]
    simp [Nat.mod_eq_of_lt hfullLt]
  · unfold step
    rw [hsPc, hslice]
    simp [Nat.mod_eq_of_lt hlowLt]
  · simp [setReg]
  · simp [setReg]
  · simp [setReg]
    exact Nat.mul_ne_zero hhigh (by decide)
  · intro i hi
    simp [setReg, hi]

/-- First hitting time of a traced pc: some
    fuel below the trace fuel ends still
    running in a state at that pc, and the pc
    does not occur in the trace up to that
    fuel. -/
theorem traceFuel_first_mem {prog : Prog} :
    ∀ (n : Nat) (s : State) (g : Nat),
      g ∈ traceFuel prog n s →
      ∃ m t, m < n
        ∧ runFuel prog m s = .running t
        ∧ t.pc = g
        ∧ g ∉ traceFuel prog m s := by
  intro n
  induction n with
  | zero =>
      intro s g hmem
      simp [traceFuel] at hmem
  | succ n ih =>
      intro s g hmem
      by_cases hpc : s.pc = g
      · exact ⟨0, s, by omega, rfl, hpc, by
          simp [traceFuel]⟩
      · rw [traceFuel_succ] at hmem
        cases hstep : step prog s with
        | running s' =>
            rw [hstep] at hmem
            rcases List.mem_cons.mp hmem with
              heq | htail
            · exact absurd heq.symm hpc
            · obtain ⟨m, t, hm, hrun, htpc,
                hnotmem⟩ := ih s' g htail
              refine ⟨m + 1, t, by omega, ?_,
                htpc, ?_⟩
              · show (match step prog s with
                    | .running u =>
                        runFuel prog m u
                    | o => o) = .running t
                rw [hstep]; exact hrun
              · rw [traceFuel_succ, hstep]
                simp [show g ≠ s.pc from fun h => hpc h.symm,
                  hnotmem]
        | halted r s' =>
            rw [hstep] at hmem
            rcases List.mem_cons.mp hmem with
              heq | htail
            · exact absurd heq.symm hpc
            · cases htail
        | fault f s' =>
            rw [hstep] at hmem
            rcases List.mem_cons.mp hmem with
              heq | htail
            · exact absurd heq.symm hpc
            · cases htail

/-- First decode divergence at a failing guard
    slot, under the in-text bound: if the
    whole-program trace reaches the guard pc
    `base + N` inside the text and that slot
    is a failing lddw, then at the first
    hitting fuel `m` the slice and whole
    executions are in the identical state `t`
    at the guard pc, they agreed at every
    earlier traced pc, trajectory agreement
    holds up to `m` and fails at `m + 1`, the
    traces agree up to and including the guard
    pc, the logs agree up to `m`, and the
    decodes at the guard pc are exactly the
    full and truncated lddw immediates, with
    successor states differing in exactly the
    destination register. No claim is made
    about outcomes, traces or logs after that
    step: they may still coincide. -/
theorem fpSlice_first_divergence_of_guard_failing
    {fp : FProg} {base N n : Nat} {s : State}
    (hin : ∀ pc,
      pc ∈ traceFuel (absProg fp) n s →
      pc < fp.slotCount →
      base ≤ pc ∧ pc ≤ base + N)
    (hmem : base + N ∈ traceFuel (absProg fp) n s)
    (htext : base + N < fp.slotCount)
    (hop : byteAt
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N)) 0 = 0x18)
    (hhigh : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32 ≠ 0) :
    ∃ m t dst low high,
      m < n
      ∧ runFuel (absProg fp) m s = .running t
      ∧ t.pc = base + N
      ∧ base + N ∉ traceFuel (absProg fp) m s
      ∧ dst = byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)) 1 % 16
      ∧ low = u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)))
            % 2 ^ 32
      ∧ high = u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N + 1)))
            % 2 ^ 32
      ∧ low < 2 ^ 32 ∧ 0 < high ∧ high < 2 ^ 32
      ∧ (∀ pc ∈ traceFuel (absProg fp) m s,
          ProgAgreeAt (absProg fp)
            (progOfSlice base
              (fpSliceSlots fp base (N + 1))
              fp.syscalls fp.textOffset fp.imageLen
              fp.textLen) pc)
      ∧ AgreeUpTo (absProg fp)
          (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) m s
      ∧ ¬ AgreeUpTo (absProg fp)
          (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (m + 1) s
      ∧ runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) m s = .running t
      ∧ traceFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) m s
          = traceFuel (absProg fp) m s
      ∧ traceFuel (absProg fp) (m + 1) s
          = traceFuel (absProg fp) m s
            ++ [base + N]
      ∧ traceFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (m + 1) s
          = traceFuel (absProg fp) m s
            ++ [base + N]
      ∧ outcomeLogs (runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) m s)
          = outcomeLogs
              (runFuel (absProg fp) m s)
      ∧ ¬ ProgAgreeAt (absProg fp)
          (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (base + N)
      ∧ (absProg fp).insnAt (base + N)
          = some (.lddw dst (high * 2 ^ 32 + low))
      ∧ fInsnAt fp (base + N)
          = some (.lddw dst (high * 2 ^ 32 + low))
      ∧ (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen).insnAt (base + N)
          = some (.lddw dst low)
      ∧ low ≠ high * 2 ^ 32 + low
      ∧ (∃ sw ss : State,
          step (absProg fp) t = .running sw
          ∧ step (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset
                fp.imageLen fp.textLen) t
              = .running ss
          ∧ sw.pc = base + N + 2
          ∧ ss.pc = base + N + 2
          ∧ sw.regs dst = high * 2 ^ 32 + low
          ∧ ss.regs dst = low
          ∧ sw.regs dst ≠ ss.regs dst
          ∧ (∀ i, i ≠ dst → sw.regs i = ss.regs i)
          ∧ sw.stack = ss.stack
          ∧ sw.mem = ss.mem
          ∧ sw.regions = ss.regions
          ∧ sw.logs = ss.logs
          ∧ sw.returnData = ss.returnData) := by
  obtain ⟨m, t, hm, hrun, htpc, hnotmem⟩ :=
    traceFuel_first_mem n s (base + N) hmem
  obtain ⟨hwhole, hfast, hslice, hne,
      hnotagree, -⟩ :=
    fpSlice_guard_failing_decode htext hop hhigh
  have hlow : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N))) % 2 ^ 32 < 2 ^ 32 :=
    Nat.mod_lt _ (by decide)
  have hhighlt : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32 < 2 ^ 32 :=
    Nat.mod_lt _ (by decide)
  have hagreePc : ∀ pc ∈ traceFuel (absProg fp)
        m s,
      ProgAgreeAt (absProg fp)
        (progOfSlice base
          (fpSliceSlots fp base (N + 1))
          fp.syscalls fp.textOffset fp.imageLen
          fp.textLen) pc := by
    intro pc hpc
    by_cases htextPc : pc < fp.slotCount
    · obtain ⟨suffix, hsuffix⟩ :=
        traceFuel_prefix_of_le (by omega : m ≤ n) s
      have hpcN : pc ∈ traceFuel (absProg fp) n s := by
        rw [hsuffix]
        exact List.mem_append_left suffix hpc
      obtain ⟨hbase, hle⟩ := hin pc hpcN htextPc
      have hpcNe : pc ≠ base + N :=
        fun heq => hnotmem (heq ▸ hpc)
      exact fpSlice_agreeAt hbase (by omega)
        htextPc
    · exfalso
      have hnone : (absProg fp).insnAt pc = none := by
        simp [absProg, fInsnAt, htextPc]
      obtain ⟨s', hfault, -⟩ :=
        mem_traceFuel_none_fault m s pc hpc hnone
      rw [hrun] at hfault
      simp at hfault
  have hagreeUpTo : AgreeUpTo (absProg fp)
      (progOfSlice base
        (fpSliceSlots fp base (N + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) m s :=
    agreeUpTo_of_trace_mem m s hagreePc
  have htraceWhole1 : traceFuel (absProg fp)
        (m + 1) s
      = traceFuel (absProg fp) m s
        ++ [base + N] := by
    have h := traceFuel_append_running
      (absProg fp) m 1 s t hrun
    rw [show m + 1 = m + 1 from rfl] at h
    rw [h]
    congr 1
    rw [traceFuel_succ]
    cases hstep : step (absProg fp) t <;>
      simp [traceFuel, htpc]
  have hrunSlice : runFuel (progOfSlice base
        (fpSliceSlots fp base (N + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) m s = .running t := by
    have h := runFuel_congr_of_agreeUpTo
      (p := absProg fp)
      (q := progOfSlice base
        (fpSliceSlots fp base (N + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) rfl rfl rfl m s hagreeUpTo
    rw [hrun] at h
    exact h.symm
  have htraceSlice : traceFuel (progOfSlice base
        (fpSliceSlots fp base (N + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) m s
      = traceFuel (absProg fp) m s :=
    (traceFuel_congr_of_agreeUpTo
      (p := absProg fp)
      (q := progOfSlice base
        (fpSliceSlots fp base (N + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) rfl rfl rfl m s
      hagreeUpTo).symm
  have htraceSlice1 : traceFuel (progOfSlice base
        (fpSliceSlots fp base (N + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) (m + 1) s
      = traceFuel (absProg fp) m s
        ++ [base + N] := by
    have h := traceFuel_append_running
      (progOfSlice base
        (fpSliceSlots fp base (N + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) m 1 s t hrunSlice
    rw [h, htraceSlice]
    congr 1
    rw [traceFuel_succ]
    cases hstep : step (progOfSlice base
        (fpSliceSlots fp base (N + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) t <;> simp [traceFuel, htpc]
  have hnotAgreeUpTo : ¬ AgreeUpTo (absProg fp)
      (progOfSlice base
        (fpSliceSlots fp base (N + 1))
        fp.syscalls fp.textOffset fp.imageLen
        fp.textLen) (m + 1) s := by
    intro h
    have hmem1 : base + N
        ∈ traceFuel (absProg fp) (m + 1) s := by
      rw [htraceWhole1]
      simp
    exact hnotagree
      ((agreeUpTo_iff_trace_mem (m + 1) s).mp h
        (base + N) hmem1)
  obtain ⟨sw, ss, hstepW, hstepS, hswPc, hssPc,
      hswReg, hssReg, hregNe, hregsEq, hstack,
      hmemEq, hregions, hlogs, hret⟩ :=
    step_fpSlice_guard_failing htpc htext hop
      hhigh
  refine ⟨m, t,
    byteAt (pagedSlot fp.textPages
      fp.slotsPerPage (base + N)) 1 % 16,
    u64 (slotImm (pagedSlot fp.textPages
      fp.slotsPerPage (base + N))) % 2 ^ 32,
    u64 (slotImm (pagedSlot fp.textPages
      fp.slotsPerPage (base + N + 1))) % 2 ^ 32,
    hm, hrun, htpc, hnotmem, rfl, rfl, rfl,
    hlow, by omega, hhighlt, hagreePc,
    hagreeUpTo, hnotAgreeUpTo, hrunSlice,
    htraceSlice, htraceWhole1, htraceSlice1,
    by rw [hrunSlice, hrun], hnotagree,
    hwhole, hfast, hslice, hne,
    ⟨sw, ss, hstepW, hstepS, hswPc, hssPc,
      hswReg, hssReg, hregNe, hregsEq, hstack,
      hmemEq, hregions, hlogs, hret⟩⟩

/-- The guard dichotomy composed with
    iteration 47's serialized-entry statement,
    under the in-text bound: either the guard
    opcode condition holds whenever the guard
    pc is traced and in the text, and the
    composed outcome / trace / log
    correspondence (`SerEntryComposed`) holds,
    or the guard slot is a failing lddw the
    trace reaches in the text, the buffer
    still deserializes to the serialized
    triple, and the first decode divergence is
    exactly the truncated-immediate lddw of
    `fpSlice_first_divergence_of_guard_failing`.
    The right branch does not claim the final
    outcomes, traces or logs differ; the
    truncated value may be overwritten or
    unused. What remains assumed is the
    in-text bound. -/
theorem serEntry_guard_dichotomy {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hin : ∀ pc,
      pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
      pc < fp.slotCount →
      base ≤ pc ∧ pc ≤ base + N) :
    ((base + N ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
        base + N < fp.slotCount →
        byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)) 0 ≠ 0x18
          ∨ u64 (slotImm
              (pagedSlot fp.textPages
                fp.slotsPerPage (base + N + 1)))
              % 2 ^ 32 = 0)
      ∧ SerEntryComposed fp imageLen entryPc
          base N n entries ix prog)
    ∨ (deserializeInput
          (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ base + N ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
      ∧ base + N < fp.slotCount
      ∧ byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)) 0 = 0x18
      ∧ u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N + 1)))
            % 2 ^ 32 ≠ 0
      ∧ ∃ m t dst low high,
          m < n
          ∧ runFuel (absProg fp) m
              (serAbsEntry imageLen entryPc entries
                ix prog) = .running t
          ∧ t.pc = base + N
          ∧ base + N ∉ traceFuel (absProg fp) m
              (serAbsEntry imageLen entryPc entries
                ix prog)
          ∧ dst = byteAt
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N))
                1 % 16
          ∧ low = u64 (slotImm
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N)))
                % 2 ^ 32
          ∧ high = u64 (slotImm
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N + 1)))
                % 2 ^ 32
          ∧ low < 2 ^ 32 ∧ 0 < high
          ∧ high < 2 ^ 32
          ∧ (∀ pc ∈ traceFuel (absProg fp) m
                (serAbsEntry imageLen entryPc
                  entries ix prog),
              ProgAgreeAt (absProg fp)
                (progOfSlice base
                  (fpSliceSlots fp base (N + 1))
                  fp.syscalls fp.textOffset
                  fp.imageLen fp.textLen) pc)
          ∧ AgreeUpTo (absProg fp)
              (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset
                fp.imageLen fp.textLen) m
              (serAbsEntry imageLen entryPc entries
                ix prog)
          ∧ ¬ AgreeUpTo (absProg fp)
              (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset
                fp.imageLen fp.textLen) (m + 1)
              (serAbsEntry imageLen entryPc entries
                ix prog)
          ∧ runFuel (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset
                fp.imageLen fp.textLen) m
              (serAbsEntry imageLen entryPc entries
                ix prog) = .running t
          ∧ traceFuel (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset
                fp.imageLen fp.textLen) m
              (serAbsEntry imageLen entryPc entries
                ix prog)
              = traceFuel (absProg fp) m
                  (serAbsEntry imageLen entryPc
                    entries ix prog)
          ∧ traceFuel (absProg fp) (m + 1)
              (serAbsEntry imageLen entryPc entries
                ix prog)
              = traceFuel (absProg fp) m
                  (serAbsEntry imageLen entryPc
                    entries ix prog)
                ++ [base + N]
          ∧ traceFuel (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset
                fp.imageLen fp.textLen) (m + 1)
              (serAbsEntry imageLen entryPc entries
                ix prog)
              = traceFuel (absProg fp) m
                  (serAbsEntry imageLen entryPc
                    entries ix prog)
                ++ [base + N]
          ∧ outcomeLogs (runFuel (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset
                fp.imageLen fp.textLen) m
              (serAbsEntry imageLen entryPc entries
                ix prog))
              = outcomeLogs (runFuel (absProg fp) m
                  (serAbsEntry imageLen entryPc
                    entries ix prog))
          ∧ ¬ ProgAgreeAt (absProg fp)
              (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset
                fp.imageLen fp.textLen) (base + N)
          ∧ (absProg fp).insnAt (base + N)
              = some (.lddw dst
                  (high * 2 ^ 32 + low))
          ∧ fInsnAt fp (base + N)
              = some (.lddw dst
                  (high * 2 ^ 32 + low))
          ∧ (progOfSlice base
                (fpSliceSlots fp base (N + 1))
                fp.syscalls fp.textOffset
                fp.imageLen fp.textLen).insnAt
                (base + N)
              = some (.lddw dst low)
          ∧ low ≠ high * 2 ^ 32 + low
          ∧ (∃ sw ss : State,
              step (absProg fp) t = .running sw
              ∧ step (progOfSlice base
                    (fpSliceSlots fp base (N + 1))
                    fp.syscalls fp.textOffset
                    fp.imageLen fp.textLen) t
                  = .running ss
              ∧ sw.pc = base + N + 2
              ∧ ss.pc = base + N + 2
              ∧ sw.regs dst = high * 2 ^ 32 + low
              ∧ ss.regs dst = low
              ∧ sw.regs dst ≠ ss.regs dst
              ∧ (∀ i, i ≠ dst →
                  sw.regs i = ss.regs i)
              ∧ sw.stack = ss.stack
              ∧ sw.mem = ss.mem
              ∧ sw.regions = ss.regions
              ∧ sw.logs = ss.logs
              ∧ sw.returnData = ss.returnData)) := by
  by_cases hfail :
      base + N ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
        ∧ base + N < fp.slotCount
        ∧ byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)) 0 = 0x18
        ∧ u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N + 1)))
            % 2 ^ 32 ≠ 0
  · obtain ⟨hmem, htext, hop, hhigh⟩ := hfail
    obtain ⟨hdeser, -⟩ :=
      serEntry_execution_absSim
        (imageLen := imageLen)
        (entryPc := entryPc) hbound hWF hcount
        hix hprog
    exact Or.inr ⟨hdeser, hmem, htext, hop, hhigh,
      fpSlice_first_divergence_of_guard_failing
        hin hmem htext hop hhigh⟩
  · have hopcode : base + N
          ∈ traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries
              ix prog) →
        base + N < fp.slotCount →
        byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)) 0 ≠ 0x18
          ∨ u64 (slotImm
              (pagedSlot fp.textPages
                fp.slotsPerPage (base + N + 1)))
              % 2 ^ 32 = 0 := by
      intro hmem htext
      by_cases hop : byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)) 0 = 0x18
      · right
        by_cases hhigh : u64 (slotImm
              (pagedSlot fp.textPages
                fp.slotsPerPage (base + N + 1)))
              % 2 ^ 32 = 0
        · exact hhigh
        · exact absurd ⟨hmem, htext, hop, hhigh⟩
            hfail
      · exact Or.inl hop
    exact Or.inl ⟨hopcode,
      serEntry_composed_of_inText_bound_guard_opcode
        hbound hWF hcount hix hprog hin hopcode⟩

/-- The truncation data at one pc: destination
    register, low half and high half of the
    lddw immediate a slice ending there would
    truncate. -/
def guardTruncation (fp : FProg) (pc : Nat) :
    Nat × Nat × Nat :=
  (byteAt (pagedSlot fp.textPages
      fp.slotsPerPage pc) 1 % 16,
    u64 (slotImm (pagedSlot fp.textPages
      fp.slotsPerPage pc)) % 2 ^ 32,
    u64 (slotImm (pagedSlot fp.textPages
      fp.slotsPerPage (pc + 1))) % 2 ^ 32)

/-- Every failing guard site with its
    truncation data, in pc order: the concrete
    list proof/sbpf_guard_divergence.py
    kernel-decides for the pinned Memo text. -/
def guardFailTruncations (fp : FProg) :
    List (Nat × Nat × Nat × Nat) :=
  (guardDecodeFailSites fp).map
    (fun pc => (pc, guardTruncation fp pc))

/-- Membership in `guardFailTruncations` is
    exact: an entry is listed iff the pc is a
    failing lddw site in the text and the
    destination, low and high halves are the
    slot's own. -/
theorem mem_guardFailTruncations_iff
    {fp : FProg} {pc dst low high : Nat} :
    (pc, dst, low, high) ∈ guardFailTruncations fp
      ↔ pc < fp.slotCount
        ∧ byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage pc) 0 = 0x18
        ∧ high ≠ 0
        ∧ dst = byteAt
            (pagedSlot fp.textPages
              fp.slotsPerPage pc) 1 % 16
        ∧ low = u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage pc)) % 2 ^ 32
        ∧ high = u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (pc + 1)))
            % 2 ^ 32 := by
  simp only [guardFailTruncations, List.mem_map]
  constructor
  · rintro ⟨q, hq, heq⟩
    rw [mem_guardDecodeFailSites_iff] at hq
    obtain ⟨hpc, hop, hhigh⟩ := hq
    simp only [guardTruncation, Prod.mk.injEq]
      at heq
    obtain ⟨rfl, rfl, rfl, rfl⟩ := heq
    exact ⟨hpc, hop, hhigh, rfl, rfl, rfl⟩
  · rintro ⟨hpc, hop, hhigh, rfl, rfl, rfl⟩
    exact ⟨pc,
      mem_guardDecodeFailSites_iff.mpr
        ⟨hpc, hop, hhigh⟩, rfl⟩



/- The bridge results composed into one exact
   statement of the distance to equivalence.
   Iterations 43-45 characterized fault, guard
   fault and halted exactly; 47 composed the
   serialized-entry statement (outcome class, pc
   trace and sol_log_ sequence identical across
   fast, whole-program and direct entry, slice
   dichotomy); 48 characterized callx exactly
   and shrank its hypothesis to a register
   condition; 49 characterized the guard decode
   (opcode condition, 204 failing lddw sites on
   the pinned Memo text); 50 bounded the callx
   register condition to listed sites; 51 made
   a failing guard site a first decode
   divergence and composed it as a dichotomy,
   so the opcode condition is a branch, not an
   assumption. This section states all of that
   in one place (`BridgeDistance`,
   `serEntry_bridge_distance`) and shrinks the
   remaining hypothesis honestly: the in-text
   bound (`SerEntryInTextBound`) is no longer
   a hypothesis of the composed theorem. For a
   proper slice exactly one of three named
   things is asserted, and the branches are not
   claimed disjoint: the composed
   correspondence holds for the slice; or the
   guard slot is a failing lddw the trace
   reaches in the text and the first decode
   divergence is exactly its truncation; or
   the in-text bound fails, witnessed by a
   traced in-text pc outside [base, base + N]
   with its first hitting fuel
   (`not_serEntryInTextBound_iff` is that
   failure stated exactly). The whole-text
   slice instance is unconditional, guard
   fault included as the exact divergence
   step. The static route is stated inside the
   same proposition as an implication whose
   antecedents are named exactly: entry in
   [base, base + N), static closure
   `PcClosed` of the slice predicate, the
   decidable callx register check at reached
   steps from listed sites, and no reached
   callx step outside the list. Nothing here
   discharges those antecedents for a proper
   slice of the pinned Memo ELF: static closure
   fails for every proper interval slice
   containing the entry pc (iteration 46,
   recomputed in the receipt), the callx
   register check is discharged only over the
   decided executions' observed edges (10 of 37
   callx sites visited, 27 unvisited, and
   unvisited is not unreachable), opcode 0xaf
   at 2985 / 2992 and 65 of 67 abort sites stay
   unvisited, and no theorem here states which
   pcs a trace reaches on inputs not run. The
   only hypotheses of
   `serEntry_bridge_distance` are the
   destination bound and the serialized-entry
   well-formedness of iteration 47. This is
   the model against itself; it does not prove
   the model matches the ELF, the interpreter
   or Agave on any input, and whole-program
   equivalence is not proved.
   proof/sbpf_bridge_distance.py kernel-decides
   the census over one hundred thirty-one
   executions and the concrete remainder counts
   (37 callx sites split 10 visited / 27
   unvisited, 204 failing guard sites). -/

/-- The in-text bound, named: every in-text pc
    of the serialized-entry trace at fuel `n`
    lies in [base, base + N], guard pc
    included. This is the one trace hypothesis
    the proper-slice statement rested on; in
    `BridgeDistance` it appears only as the
    third branch's failure, not as an
    assumption. -/
def SerEntryInTextBound (fp : FProg)
    (imageLen entryPc base N n : Nat)
    (entries : List SerEntry) (ix prog : List Nat) :
    Prop :=
  ∀ pc,
    pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
    pc < fp.slotCount →
    base ≤ pc ∧ pc ≤ base + N

/-- Failure of the in-text bound, exactly: some
    traced in-text pc lies outside
    [base, base + N]. No weaker or stronger
    remainder is hidden in the negation. -/
theorem not_serEntryInTextBound_iff {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat} :
    ¬ SerEntryInTextBound fp imageLen entryPc
        base N n entries ix prog
      ↔ ∃ pc,
          pc ∈ traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries
                ix prog)
            ∧ pc < fp.slotCount
            ∧ ¬ (base ≤ pc ∧ pc ≤ base + N) := by
  constructor
  · intro h
    by_cases hex : ∃ pc,
        pc ∈ traceFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries
              ix prog)
          ∧ pc < fp.slotCount
          ∧ ¬ (base ≤ pc ∧ pc ≤ base + N)
    · exact hex
    · exfalso
      apply h
      intro pc hpc htext
      by_cases hout : base ≤ pc ∧ pc ≤ base + N
      · exact hout
      · exact absurd ⟨pc, hpc, htext, hout⟩ hex
  · rintro ⟨pc, hpc, htext, hout⟩ hbound
    exact hout (hbound pc hpc htext)

/-- The full current distance to equivalence in
    one proposition, for one serialized entry,
    one fuel and one slice [base, base + N]:
    (1) the whole-text slice composed statement
    outright, which carries the deserialize
    round trip, the running / halted / fault
    trichotomy, outcome class, pc trace and
    sol_log_ sequence identical across fast,
    whole-program and direct entry, the slice
    dichotomy, and the running, halted, fault
    and guard characterizations exact;
    (2) for the given slice, one of three named
    branches: the composed correspondence
    holds for the slice, or the guard slot is
    a failing lddw reached in the text and the
    first decode divergence is exactly its
    truncation (agreement at every earlier
    traced pc, trajectory agreement up to the
    first hitting fuel and not one step later,
    full against truncated immediate, successor
    states differing in exactly the destination
    register; final outcomes are not claimed to
    differ), or the in-text bound fails at a
    named traced in-text pc outside the slice
    interval with its first hitting fuel;
    (3) the guard fault as exact divergence:
    agreement on the whole running prefix, the
    whole-text slice stepping its decoded guard
    slot instead of faulting, outcomes unequal;
    (4) the static route as an implication with
    its antecedents named exactly: entry,
    static closure, the callx register check at
    listed sites, no reached callx step outside
    the list. No hypothesis is inside the
    definition beyond those antecedents. -/
def BridgeDistance (fp : FProg)
    (imageLen entryPc base N n : Nat)
    (entries : List SerEntry) (ix prog : List Nat) :
    Prop :=
  SerEntryComposed fp imageLen entryPc 0
      fp.slotCount n entries ix prog
    ∧ (SerEntryComposed fp imageLen entryPc
          base N n entries ix prog
        ∨ (base + N ∈ traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries
                ix prog)
            ∧ base + N < fp.slotCount
            ∧ byteAt
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N)) 0
                = 0x18
            ∧ u64 (slotImm
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N + 1)))
                % 2 ^ 32 ≠ 0
            ∧ ∃ m t dst low high,
                m < n
                ∧ runFuel (absProg fp) m
                    (serAbsEntry imageLen entryPc
                      entries ix prog)
                    = .running t
                ∧ t.pc = base + N
                ∧ base + N ∉ traceFuel (absProg fp) m
                    (serAbsEntry imageLen entryPc
                      entries ix prog)
                ∧ low < 2 ^ 32 ∧ 0 < high
                ∧ high < 2 ^ 32
                ∧ (∀ pc ∈ traceFuel (absProg fp) m
                      (serAbsEntry imageLen entryPc
                        entries ix prog),
                    ProgAgreeAt (absProg fp)
                      (progOfSlice base
                        (fpSliceSlots fp base (N + 1))
                        fp.syscalls fp.textOffset
                        fp.imageLen fp.textLen) pc)
                ∧ AgreeUpTo (absProg fp)
                    (progOfSlice base
                      (fpSliceSlots fp base (N + 1))
                      fp.syscalls fp.textOffset
                      fp.imageLen fp.textLen) m
                    (serAbsEntry imageLen entryPc
                      entries ix prog)
                ∧ ¬ AgreeUpTo (absProg fp)
                    (progOfSlice base
                      (fpSliceSlots fp base (N + 1))
                      fp.syscalls fp.textOffset
                      fp.imageLen fp.textLen) (m + 1)
                    (serAbsEntry imageLen entryPc
                      entries ix prog)
                ∧ runFuel
                    (progOfSlice base
                      (fpSliceSlots fp base (N + 1))
                      fp.syscalls fp.textOffset
                      fp.imageLen fp.textLen) m
                    (serAbsEntry imageLen entryPc
                      entries ix prog)
                    = .running t
                ∧ traceFuel
                    (progOfSlice base
                      (fpSliceSlots fp base (N + 1))
                      fp.syscalls fp.textOffset
                      fp.imageLen fp.textLen) m
                    (serAbsEntry imageLen entryPc
                      entries ix prog)
                    = traceFuel (absProg fp) m
                        (serAbsEntry imageLen entryPc
                          entries ix prog)
                ∧ ¬ ProgAgreeAt (absProg fp)
                    (progOfSlice base
                      (fpSliceSlots fp base (N + 1))
                      fp.syscalls fp.textOffset
                      fp.imageLen fp.textLen)
                    (base + N)
                ∧ (absProg fp).insnAt (base + N)
                    = some (.lddw dst
                        (high * 2 ^ 32 + low))
                ∧ fInsnAt fp (base + N)
                    = some (.lddw dst
                        (high * 2 ^ 32 + low))
                ∧ (progOfSlice base
                      (fpSliceSlots fp base (N + 1))
                      fp.syscalls fp.textOffset
                      fp.imageLen fp.textLen).insnAt
                      (base + N)
                    = some (.lddw dst low)
                ∧ low ≠ high * 2 ^ 32 + low
                ∧ (∃ sw ss : State,
                    step (absProg fp) t
                        = .running sw
                    ∧ step
                        (progOfSlice base
                          (fpSliceSlots fp base
                            (N + 1))
                          fp.syscalls fp.textOffset
                          fp.imageLen fp.textLen) t
                        = .running ss
                    ∧ sw.pc = base + N + 2
                    ∧ ss.pc = base + N + 2
                    ∧ sw.regs dst
                        = high * 2 ^ 32 + low
                    ∧ ss.regs dst = low
                    ∧ sw.regs dst ≠ ss.regs dst
                    ∧ (∀ i, i ≠ dst →
                        sw.regs i = ss.regs i)
                    ∧ sw.stack = ss.stack
                    ∧ sw.mem = ss.mem
                    ∧ sw.regions = ss.regions
                    ∧ sw.logs = ss.logs
                    ∧ sw.returnData
                        = ss.returnData))
        ∨ (∃ pc,
            pc ∈ traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc
                  entries ix prog)
              ∧ pc < fp.slotCount
              ∧ ¬ (base ≤ pc ∧ pc ≤ base + N)
              ∧ ∃ m t, m < n
                  ∧ runFuel (absProg fp) m
                      (serAbsEntry imageLen entryPc
                        entries ix prog)
                      = .running t
                  ∧ t.pc = pc
                  ∧ pc ∉ traceFuel (absProg fp) m
                      (serAbsEntry imageLen entryPc
                        entries ix prog)))
    ∧ (∀ s', runFuel (absProg fp) n
            (serAbsEntry imageLen entryPc entries
              ix prog)
            = .fault (.pcOutOfText fp.slotCount) s' →
        ∃ m t, m < n
          ∧ runFuel (absProg fp) m
              (serAbsEntry imageLen entryPc entries
                ix prog) = .running t
          ∧ t.pc = fp.slotCount
          ∧ s' = t
          ∧ fp.slotCount ∉ traceFuel (absProg fp) m
              (serAbsEntry imageLen entryPc entries
                ix prog)
          ∧ traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries
                ix prog)
              = traceFuel (absProg fp) m
                  (serAbsEntry imageLen entryPc
                    entries ix prog)
                ++ [fp.slotCount]
          ∧ runFuel
              (progOfSlice 0
                (fpSliceSlots fp 0
                  (fp.slotCount + 1))
                fp.syscalls fp.textOffset
                fp.imageLen fp.textLen) m
              (serAbsEntry imageLen entryPc entries
                ix prog) = .running t
          ∧ traceFuel
              (progOfSlice 0
                (fpSliceSlots fp 0
                  (fp.slotCount + 1))
                fp.syscalls fp.textOffset
                fp.imageLen fp.textLen) m
              (serAbsEntry imageLen entryPc entries
                ix prog)
              = traceFuel (absProg fp) m
                  (serAbsEntry imageLen entryPc
                    entries ix prog)
          ∧ runFuel
              (progOfSlice 0
                (fpSliceSlots fp 0
                  (fp.slotCount + 1))
                fp.syscalls fp.textOffset
                fp.imageLen fp.textLen) n
              (serAbsEntry imageLen entryPc entries
                ix prog)
              ≠ .fault (.pcOutOfText fp.slotCount) s'
          ∧ runFuel
              (progOfSlice 0
                (fpSliceSlots fp 0
                  (fp.slotCount + 1))
                fp.syscalls fp.textOffset
                fp.imageLen fp.textLen) n
              (serAbsEntry imageLen entryPc entries
                ix prog)
              ≠ runFuel (absProg fp) n
                  (serAbsEntry imageLen entryPc
                    entries ix prog))
    ∧ (∀ sites : List Nat,
        base ≤ entryPc ∧ entryPc < base + N →
        PcClosed (absProg fp)
            (InTextSlice fp base N)
            (InTextSlice fp base N) →
        (∀ (m : Nat), m < n → ∀ (t : State),
          runFuel (absProg fp) m
              (serAbsEntry imageLen entryPc entries
                ix prog) = .running t →
          ∀ (reg : Nat) (t' : State),
            (absProg fp).insnAt t.pc
                = some (.callx reg) →
            step (absProg fp) t = .running t' →
            t.pc ∈ sites →
            callxRegInSlice fp base N (t.regs reg)
              = true) →
        (∀ (m : Nat), m < n → ∀ (t : State),
          runFuel (absProg fp) m
              (serAbsEntry imageLen entryPc entries
                ix prog) = .running t →
          ∀ (reg : Nat) (t' : State),
            (absProg fp).insnAt t.pc
                = some (.callx reg) →
            step (absProg fp) t = .running t' →
            t.pc ∉ sites → False) →
        SerEntryComposed fp imageLen entryPc
          base N n entries ix prog)

/-- The composed bridge statement. The only
    hypotheses are the destination bound and
    the serialized-entry well-formedness: the
    in-text bound, the guard opcode condition,
    static closure and the callx register check
    are not assumed. The in-text bound's
    failure is the third branch, the guard
    opcode condition's failure is the second
    branch characterized as a first decode
    divergence, and closure plus the register
    check appear only as named antecedents of
    the static-route implication. Whether any
    antecedent holds for a proper slice of a
    given program, and whether the model
    matches the ELF or Agave, is not claimed. -/
theorem serEntry_bridge_distance {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    BridgeDistance fp imageLen entryPc base N n
      entries ix prog := by
  refine ⟨serEntry_composed_wholeSlice hbound
      hWF hcount hix hprog, ?_, ?_, ?_⟩
  · by_cases hin : SerEntryInTextBound fp
        imageLen entryPc base N n entries ix prog
    · rcases serEntry_guard_dichotomy hbound hWF
          hcount hix hprog hin with
        ⟨-, hcomposed⟩ |
        ⟨-, hmem, htext, hop, hhigh, hex⟩
      · exact Or.inl hcomposed
      · obtain ⟨m, t, dst, low, high, hm, hrun,
          htpc, hnotmem, -, -, -, hlowlt,
          hhighpos, hhighlt, hagreePc, hagreeUpTo,
          hnotAgree, hrunSlice, htraceSlice, -,
          -, -, hnotagreePc, hwholeInsn,
          hfastInsn, hsliceInsn, hlowne, hsucc⟩ :=
          hex
        exact Or.inr (Or.inl ⟨hmem, htext, hop,
          hhigh, m, t, dst, low, high, hm, hrun,
          htpc, hnotmem, hlowlt, hhighpos,
          hhighlt, hagreePc, hagreeUpTo, hnotAgree,
          hrunSlice, htraceSlice, hnotagreePc,
          hwholeInsn, hfastInsn, hsliceInsn,
          hlowne, hsucc⟩)
    · obtain ⟨pc, hpc, htext, hout⟩ :=
        not_serEntryInTextBound_iff.mp hin
      obtain ⟨m, t, hm, hrun, htpc, hnotmem⟩ :=
        traceFuel_first_mem n
          (serAbsEntry imageLen entryPc entries ix
            prog) pc hpc
      exact Or.inr (Or.inr ⟨pc, hpc, htext, hout,
        m, t, hm, hrun, htpc, hnotmem⟩)
  · intro s' hguard
    obtain ⟨m, t, hm, hrun, htpc, hs', hnotmem,
      htrace, hsliceRun, hsliceTrace, -, -, -,
      hsliceNe, hwholeNe⟩ :=
      wholeSlice_guard_divergence hguard
    exact ⟨m, t, hm, hrun, htpc, hs', hnotmem,
      htrace, hsliceRun, hsliceTrace, hsliceNe,
      hwholeNe⟩
  · intro sites hentry hclosed hcheck hnoOutside
    exact serEntry_composed_of_pcClosed_callxRegInSlice_sites
      hbound hWF hcount hix hprog hentry hclosed
      hcheck hnoOutside

/-- The whole-text component of the distance
    statement, projected: the composed
    correspondence for the whole-text slice
    needs no trace, closure, opcode or register
    hypothesis at all. -/
theorem bridgeDistance_wholeSlice {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (h : BridgeDistance fp imageLen entryPc base N
      n entries ix prog) :
    SerEntryComposed fp imageLen entryPc 0
      fp.slotCount n entries ix prog :=
  h.1


/- From decode divergence to the outcome boundary
   at a failing guard slot. Iteration 51 made a
   failing guard site a first decode divergence
   and explicitly did not claim the final
   outcomes differ: the truncated value might be
   overwritten or unused and the executions might
   reconverge. That caution was about a slice
   that continues past the guard slot. The slice
   in this file does not: its slot list ends at
   the guard slot (`fpSliceSlots fp base (N+1)`,
   guard pc `base + N` last), the truncated lddw
   steps to `base + N + 2`, and there is no slice
   instruction there or at `base + N + 1`, so the
   very next slice step faults
   `pcOutOfText (base + N + 2)` in exactly the
   truncated successor state, at every larger
   fuel, with trace ending
   `[base + N, base + N + 2]` and the log
   sequence unchanged. The whole program steps
   to the same pc with the full immediate in the
   destination register. Its outcome is unequal
   to the slice outcome at every fuel from the
   guard step on: at one step the successor
   states differ in exactly that register; at
   two or more the slice outcome is the fault
   above, and the whole outcome cannot be that
   fault in that state, because either the whole
   program has an instruction at `base + N + 2`
   (then it never faults `pcOutOfText` there, by
   `runFuel_pcOutOfText_spec`) or it has none
   (then it faults there immediately, in the
   full-immediate successor state, which differs
   in the destination register). Reconvergence
   is therefore impossible for this slice shape,
   not merely unclaimed. The fast layer steps
   the guard slot with the full immediate
   (`fStep_guard_failing`), and under the
   destination bound its abstracted outcome is
   the whole-program outcome, hence also unequal
   to the slice outcome at every such fuel
   (`runFast_guard_failing_boundary`).
   Composed with the serialized entry, the
   proper-slice statement is now a trichotomy
   whose only remaining assumption, when the
   composed correspondence is wanted outright,
   is the one named condition
   `SerEntrySliceGuardCondition`: the in-text
   bound, and the guard decode check passing
   whenever the guard pc is traced in the text.
   If it holds, the composed correspondence
   holds; if it fails, either the bound failure
   is witnessed by a traced in-text pc outside
   the interval, or the guard slot is a failing
   lddw the trace reaches and the outcome
   boundary above is exact, including outcome
   inequality at the stated fuel `n` itself.
   Nothing here discharges that condition for a
   proper slice of the pinned Memo ELF: static
   closure still fails for every proper interval
   slice containing the entry pc, the callx
   register check is discharged only over the
   decided executions (10 of 37 sites visited,
   27 unvisited, unvisited is not unreachable),
   opcode 0xaf at 2985 / 2992 and 65 of 67 abort
   sites stay unvisited, and no theorem here
   states which pcs a trace reaches on inputs
   not run. This is the model against itself;
   it does not prove the model matches the ELF,
   the interpreter or Agave on any input, and
   whole-program equivalence is not proved.
   proof/sbpf_guard_outcome.py kernel-decides
   the census over one hundred thirty-four
   executions, the concrete remainder counts,
   and one concrete failing site (pc 323,
   destination r3, low half 0, high half 3)
   where the slice outcome at two steps is
   exactly that fault and the whole outcome is
   not, stated as a decided fact about that
   site and that entry state only. -/

/-- The slice has no instruction at the guard
    successor pcs: the guard slot is the last
    slice slot, so both `base + N + 1` (the
    lddw's own second slot, skipped by the step)
    and `base + N + 2` (where the step lands)
    are outside the slice slot list. -/
theorem fpSlice_insnAt_guard_succ_none
    {fp : FProg} {base N : Nat} :
    (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen).insnAt (base + N + 1) = none
      ∧ (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen).insnAt (base + N + 2) = none := by
  constructor <;>
    · apply progOfSlice_insnAt_none
      right
      rw [fpSliceSlots_length]
      omega

/-- The step after a failing guard slot, exact
    in both programs: the slice successor state
    faults `pcOutOfText (base + N + 2)` on its
    next step, in exactly that state, because
    the truncated lddw lands past the end of the
    slice slot list; the whole successor state
    is at the same pc with the full immediate,
    and its next step is that same fault value
    in its own state if the whole program has
    no instruction at `base + N + 2`, and is
    never the slice fault outcome. Every other
    field of the two successor states is the
    guard state's own. -/
theorem step_fpSlice_guard_failing_continuation
    {fp : FProg} {base N : Nat} {s : State}
    (hsPc : s.pc = base + N)
    (htext : base + N < fp.slotCount)
    (hop : byteAt
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N)) 0 = 0x18)
    (hhigh : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32 ≠ 0) :
    ∃ (dst low high : Nat) (sw ss : State),
      dst = byteAt
          (pagedSlot fp.textPages fp.slotsPerPage
            (base + N)) 1 % 16
      ∧ low = u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)))
            % 2 ^ 32
      ∧ high = u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N + 1)))
            % 2 ^ 32
      ∧ low < 2 ^ 32 ∧ 0 < high ∧ high < 2 ^ 32
      ∧ step (absProg fp) s = .running sw
      ∧ step (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) s = .running ss
      ∧ sw.pc = base + N + 2
      ∧ ss.pc = base + N + 2
      ∧ sw.regs dst = high * 2 ^ 32 + low
      ∧ ss.regs dst = low
      ∧ sw.regs dst ≠ ss.regs dst
      ∧ (∀ i, i ≠ dst → sw.regs i = ss.regs i)
      ∧ sw.stack = s.stack ∧ ss.stack = s.stack
      ∧ sw.mem = s.mem ∧ ss.mem = s.mem
      ∧ sw.regions = s.regions
      ∧ ss.regions = s.regions
      ∧ sw.logs = s.logs ∧ ss.logs = s.logs
      ∧ sw.returnData = s.returnData
      ∧ ss.returnData = s.returnData
      ∧ step (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) ss
          = .fault (.pcOutOfText (base + N + 2)) ss
      ∧ ((absProg fp).insnAt (base + N + 2) = none
          → step (absProg fp) sw
              = .fault (.pcOutOfText (base + N + 2))
                  sw)
      ∧ step (absProg fp) sw
          ≠ .fault (.pcOutOfText (base + N + 2)) ss := by
  obtain ⟨hwhole, -, hslice, -, -, -⟩ :=
    fpSlice_guard_failing_decode htext hop hhigh
  obtain ⟨-, hsuccNone⟩ :=
    fpSlice_insnAt_guard_succ_none (fp := fp)
      (base := base) (N := N)
  have hlow : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N))) % 2 ^ 32 < 2 ^ 32 :=
    Nat.mod_lt _ (by decide)
  have hhighlt : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32 < 2 ^ 32 :=
    Nat.mod_lt _ (by decide)
  have hhighpos : 0 < u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32 :=
    Nat.pos_of_ne_zero hhigh
  have hfullLt : (u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32) * 2 ^ 32
      + u64 (slotImm
          (pagedSlot fp.textPages fp.slotsPerPage
            (base + N))) % 2 ^ 32 < 2 ^ 64 := by
    omega
  have hlowLt : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N))) % 2 ^ 32 < 2 ^ 64 := by omega
  refine ⟨byteAt
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N)) 1 % 16,
    u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N))) % 2 ^ 32,
    u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32,
    { setReg s
        (byteAt (pagedSlot fp.textPages
          fp.slotsPerPage (base + N)) 1 % 16)
        ((u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N + 1)))
            % 2 ^ 32) * 2 ^ 32
          + u64 (slotImm
              (pagedSlot fp.textPages
                fp.slotsPerPage (base + N)))
              % 2 ^ 32)
      with pc := base + N + 2 },
    { setReg s
        (byteAt (pagedSlot fp.textPages
          fp.slotsPerPage (base + N)) 1 % 16)
        (u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)))
            % 2 ^ 32)
      with pc := base + N + 2 },
    rfl, rfl, rfl, hlow, hhighpos, hhighlt,
    ?_, ?_, rfl, rfl, ?_, ?_, ?_, ?_,
    rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl,
    rfl, rfl, ?_, ?_, ?_⟩
  · unfold step
    rw [hsPc, hwhole]
    simp [Nat.mod_eq_of_lt hfullLt]
  · unfold step
    rw [hsPc, hslice]
    simp [Nat.mod_eq_of_lt hlowLt]
  · simp [setReg]
  · simp [setReg]
  · simp [setReg]
    exact Nat.mul_ne_zero hhigh (by decide)
  · intro i hi
    simp [setReg, hi]
  · unfold step
    rw [hsuccNone]
  · intro hnone
    unfold step
    rw [hnone]
  · intro heq
    cases hinsn : (absProg fp).insnAt
        (base + N + 2) with
    | none =>
        have hstep : step (absProg fp)
              { setReg s
                  (byteAt (pagedSlot fp.textPages
                    fp.slotsPerPage (base + N))
                    1 % 16)
                  ((u64 (slotImm
                      (pagedSlot fp.textPages
                        fp.slotsPerPage
                          (base + N + 1)))
                      % 2 ^ 32) * 2 ^ 32
                    + u64 (slotImm
                        (pagedSlot fp.textPages
                          fp.slotsPerPage
                            (base + N)))
                        % 2 ^ 32)
                with pc := base + N + 2 }
            = .fault (.pcOutOfText (base + N + 2))
                { setReg s
                    (byteAt (pagedSlot fp.textPages
                      fp.slotsPerPage (base + N))
                      1 % 16)
                    ((u64 (slotImm
                        (pagedSlot fp.textPages
                          fp.slotsPerPage
                            (base + N + 1)))
                        % 2 ^ 32) * 2 ^ 32
                      + u64 (slotImm
                          (pagedSlot fp.textPages
                            fp.slotsPerPage
                              (base + N)))
                          % 2 ^ 32)
                  with pc := base + N + 2 } := by
          unfold step
          rw [hinsn]
        rw [hstep] at heq
        injection heq with _hf hstate
        have hreg := congrFun
          (congrArg State.regs hstate)
          (byteAt (pagedSlot fp.textPages
            fp.slotsPerPage (base + N)) 1 % 16)
        simp [setReg] at hreg
        omega
    | some insn =>
        have hspec := step_pcOutOfText heq
        rw [hinsn] at hspec
        exact absurd hspec.2.2 (by simp)

/-- The outcome boundary at a failing guard
    slot, at every fuel from the guard step on:
    the slice outcome at fuel `k + 2` is exactly
    the `pcOutOfText (base + N + 2)` fault in the
    truncated successor state, its trace is
    exactly `[base + N, base + N + 2]`, its log
    sequence is the guard state's, and the
    whole-program outcome at every fuel `j + 1`
    is unequal to the slice outcome at the same
    fuel. No reconvergence is possible for this
    slice shape, at any later fuel. -/
theorem runFuel_fpSlice_guard_failing_boundary
    {fp : FProg} {base N : Nat} {s : State}
    (hsPc : s.pc = base + N)
    (htext : base + N < fp.slotCount)
    (hop : byteAt
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N)) 0 = 0x18)
    (hhigh : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32 ≠ 0) :
    ∃ (dst low high : Nat) (sw ss : State),
      dst = byteAt
          (pagedSlot fp.textPages fp.slotsPerPage
            (base + N)) 1 % 16
      ∧ low = u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)))
            % 2 ^ 32
      ∧ high = u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N + 1)))
            % 2 ^ 32
      ∧ low < 2 ^ 32 ∧ 0 < high ∧ high < 2 ^ 32
      ∧ step (absProg fp) s = .running sw
      ∧ step (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) s = .running ss
      ∧ sw.pc = base + N + 2
      ∧ ss.pc = base + N + 2
      ∧ sw.regs dst = high * 2 ^ 32 + low
      ∧ ss.regs dst = low
      ∧ sw.regs dst ≠ ss.regs dst
      ∧ (∀ i, i ≠ dst → sw.regs i = ss.regs i)
      ∧ ss.logs = s.logs
      ∧ (∀ k : Nat,
          runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (k + 2) s
            = .fault (.pcOutOfText (base + N + 2)) ss
          ∧ traceFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (k + 2) s
              = [base + N, base + N + 2]
          ∧ outcomeLogs
                (runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (k + 2) s)
              = s.logs)
      ∧ (∀ j : Nat,
          runFuel (absProg fp) (j + 1) s
            ≠ runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (j + 1) s) := by
  obtain ⟨dst, low, high, sw, ss, hdst, hlowEq,
      hhighEq, hlow, hhighpos, hhighlt, hstepW,
      hstepS, hswPc, hssPc, hswReg, hssReg,
      hregNe, hregOther, -, -, -, -, -, -,
      -, hssLogs, -, -, hstepS2, -, -⟩ :=
    step_fpSlice_guard_failing_continuation
      hsPc htext hop hhigh
  have hslice1 : runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) 1 s
      = .running ss := by
    show (match step (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) s with
          | .running u => runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) 0 u
          | o => o) = .running ss
    rw [hstepS]
    rfl
  have hwhole1 : runFuel (absProg fp) 1 s
      = .running sw := by
    show (match step (absProg fp) s with
          | .running u => runFuel (absProg fp) 0 u
          | o => o) = .running sw
    rw [hstepW]
    rfl
  have hslice2 : runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) 2 s
      = .fault (.pcOutOfText (base + N + 2)) ss := by
    have h : runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (1 + 1) s
        = .fault (.pcOutOfText (base + N + 2)) ss := by
      rw [runFuel_append, hslice1]
      show (match step (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) ss with
            | .running u => runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) 0 u
            | o => o) = _
      rw [hstepS2]
    exact h
  have htrace2 : traceFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) 2 s
      = [base + N, base + N + 2] := by
    have h : traceFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (1 + 1) s
        = [base + N, base + N + 2] := by
      rw [traceFuel_succ _ 1 s, hstepS, hsPc]
      show (base + N) :: traceFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) 1 ss = _
      rw [traceFuel_succ _ 0 ss, hstepS2, hssPc]
    exact h
  refine ⟨dst, low, high, sw, ss, hdst, hlowEq,
    hhighEq, hlow, hhighpos, hhighlt, hstepW,
    hstepS, hswPc, hssPc, hswReg, hssReg, hregNe,
    hregOther, ?_, ?_, ?_⟩
  · exact hssLogs
  · intro k
    have hstable := runFuel_fault_stable
      (prog := (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen)) hslice2 k
    have hrun : runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (k + 2) s
        = .fault (.pcOutOfText (base + N + 2)) ss := by
      have h := hstable.1
      rwa [Nat.add_comm 2 k] at h
    refine ⟨hrun, ?_, ?_⟩
    · have h := hstable.2.1
      rw [Nat.add_comm 2 k, htrace2] at h
      exact h
    · rw [hrun]
      exact hssLogs
  · intro j heq
    cases j with
    | zero =>
        rw [hwhole1, hslice1] at heq
        injection heq with hstate
        apply hregNe
        rw [hstate]
    | succ j =>
        have hsliceRun : runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen)
              (j + 1 + 1) s
            = .fault (.pcOutOfText (base + N + 2))
                ss := by
          have h := (runFuel_fault_stable
            (prog := (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen)) hslice2 j).1
          rwa [show 2 + j = j + 1 + 1 from by omega]
            at h
        rw [hsliceRun] at heq
        cases hinsn : (absProg fp).insnAt
            (base + N + 2) with
        | none =>
            have hwhole2 : runFuel (absProg fp) 2 s
                = .fault
                    (.pcOutOfText (base + N + 2)) sw := by
              have h : runFuel (absProg fp) (1 + 1) s
                  = .fault
                      (.pcOutOfText (base + N + 2))
                      sw := by
                rw [runFuel_append, hwhole1]
                show (match step (absProg fp) sw with
                      | .running u =>
                          runFuel (absProg fp) 0 u
                      | o => o) = _
                have hstepSw : step (absProg fp) sw
                    = .fault
                        (.pcOutOfText (base + N + 2))
                        sw := by
                  unfold step
                  rw [hswPc, hinsn]
                rw [hstepSw]
              exact h
            have hwholeRun : runFuel (absProg fp)
                  (j + 1 + 1) s
                = .fault (.pcOutOfText (base + N + 2))
                    sw := by
              have h := (runFuel_fault_stable
                (prog := absProg fp) hwhole2 j).1
              rwa [show 2 + j = j + 1 + 1 from by
                omega] at h
            rw [hwholeRun] at heq
            injection heq with _hf hstate
            apply hregNe
            rw [hstate]
        | some insn =>
            have hspec := runFuel_pcOutOfText_spec
              (j + 1 + 1) s ss (base + N + 2) heq
            rw [hinsn] at hspec
            exact absurd hspec.2.1 (by simp)

/-- The fast layer at a failing guard slot: the
    fast step writes the full immediate into the
    destination register and lands at
    `base + N + 2`, every other register and the
    stack, writes, regions, logs and return data
    unchanged, provided the destination index is
    inside the fast register list (the
    destination bound's per-site content). Its
    abstraction is the whole-program successor
    reading. -/
theorem fStep_guard_failing
    {fp : FProg} {base N : Nat} {fs : FState}
    (hfsPc : fs.pc = base + N)
    (htext : base + N < fp.slotCount)
    (hop : byteAt
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N)) 0 = 0x18)
    (hhigh : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32 ≠ 0)
    (hdst : byteAt
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N)) 1 % 16 < fs.regs.length) :
    ∃ (dst low high : Nat) (fsw : FState),
      dst = byteAt
          (pagedSlot fp.textPages fp.slotsPerPage
            (base + N)) 1 % 16
      ∧ low = u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)))
            % 2 ^ 32
      ∧ high = u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N + 1)))
            % 2 ^ 32
      ∧ low < 2 ^ 32 ∧ 0 < high ∧ high < 2 ^ 32
      ∧ fStep fp fs = .running fsw
      ∧ fsw.pc = base + N + 2
      ∧ fReg fsw dst = high * 2 ^ 32 + low
      ∧ (∀ i, i ≠ dst → fReg fsw i = fReg fs i)
      ∧ fsw.stack = fs.stack
      ∧ fsw.writes = fs.writes
      ∧ fsw.regions = fs.regions
      ∧ fsw.logs = fs.logs
      ∧ fsw.returnData = fs.returnData
      ∧ absOutcome (fStep fp fs)
          = .running (absState fsw)
      ∧ (absState fsw).regs dst
          = high * 2 ^ 32 + low
      ∧ (absState fsw).pc = base + N + 2 := by
  obtain ⟨-, hfast, -, -, -, -⟩ :=
    fpSlice_guard_failing_decode htext hop hhigh
  have hlow : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N))) % 2 ^ 32 < 2 ^ 32 :=
    Nat.mod_lt _ (by decide)
  have hhighlt : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32 < 2 ^ 32 :=
    Nat.mod_lt _ (by decide)
  have hhighpos : 0 < u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32 :=
    Nat.pos_of_ne_zero hhigh
  have hfullLt : (u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32) * 2 ^ 32
      + u64 (slotImm
          (pagedSlot fp.textPages fp.slotsPerPage
            (base + N))) % 2 ^ 32 < 2 ^ 64 := by
    omega
  have hstep : fStep fp fs = .running
      { fSetReg fs
          (byteAt (pagedSlot fp.textPages
            fp.slotsPerPage (base + N)) 1 % 16)
          ((u64 (slotImm
              (pagedSlot fp.textPages
                fp.slotsPerPage (base + N + 1)))
              % 2 ^ 32) * 2 ^ 32
            + u64 (slotImm
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N)))
                % 2 ^ 32)
        with pc := base + N + 2 } := by
    unfold fStep
    rw [hfsPc, hfast]
    simp [Nat.mod_eq_of_lt hfullLt]
  refine ⟨byteAt
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N)) 1 % 16,
    u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N))) % 2 ^ 32,
    u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32,
    { fSetReg fs
        (byteAt (pagedSlot fp.textPages
          fp.slotsPerPage (base + N)) 1 % 16)
        ((u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N + 1)))
            % 2 ^ 32) * 2 ^ 32
          + u64 (slotImm
              (pagedSlot fp.textPages
                fp.slotsPerPage (base + N)))
              % 2 ^ 32)
      with pc := base + N + 2 },
    rfl, rfl, rfl, hlow, hhighpos, hhighlt,
    hstep, rfl, ?_, ?_, rfl, rfl, rfl, rfl, rfl,
    by rw [hstep]; rfl, ?_, rfl⟩
  · show (fs.regs.set _ _).getD _ 0 = _
    rw [getD_set _ _ _ _ hdst]
    simp
  · intro i hi
    show (fs.regs.set _ _).getD i 0 = fs.regs.getD i 0
    rw [getD_set _ _ _ _ hdst]
    simp [hi]
  · show (fs.regs.set _ _).getD _ 0 = _
    rw [getD_set _ _ _ _ hdst]
    simp

/-- The outcome boundary in the fast layer:
    under the destination bound, from
    simulation-related guard states, the
    abstracted fast outcome at every fuel
    `j + 1` is the whole-program outcome and is
    unequal to the slice outcome at the same
    fuel, the fast trace is the whole trace, and
    the slice outcome at fuel `k + 2` is exactly
    the truncated fault. Both layers therefore
    sit on the same side of the boundary; the
    slice is the only execution that faults
    there in the truncated state. -/
theorem runFast_guard_failing_boundary
    {fp : FProg} {base N : Nat}
    {fs : FState} {s : State}
    (hbound : fDstBoundOk fp = true)
    (hsim : AbsSim fs s)
    (hsPc : s.pc = base + N)
    (htext : base + N < fp.slotCount)
    (hop : byteAt
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N)) 0 = 0x18)
    (hhigh : u64 (slotImm
        (pagedSlot fp.textPages fp.slotsPerPage
          (base + N + 1))) % 2 ^ 32 ≠ 0) :
    ∃ (dst low high : Nat) (sw ss : State),
      dst = byteAt
          (pagedSlot fp.textPages fp.slotsPerPage
            (base + N)) 1 % 16
      ∧ low = u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N)))
            % 2 ^ 32
      ∧ high = u64 (slotImm
            (pagedSlot fp.textPages
              fp.slotsPerPage (base + N + 1)))
            % 2 ^ 32
      ∧ sw.regs dst = high * 2 ^ 32 + low
      ∧ ss.regs dst = low
      ∧ (∀ k : Nat,
          runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (k + 2) s
            = .fault (.pcOutOfText (base + N + 2)) ss
          ∧ traceFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (k + 2) s
              = [base + N, base + N + 2])
      ∧ (∀ j : Nat,
          absOutcome (runFastTraceFuel fp (j + 1)
              fs).1
            = runFuel (absProg fp) (j + 1) s
          ∧ absOutcome (runFastTraceFuel fp (j + 1)
                fs).1
              ≠ runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (j + 1) s
          ∧ (runFastTraceFuel fp (j + 1) fs).2
              = traceFuel (absProg fp) (j + 1) s) := by
  obtain ⟨dst, low, high, sw, ss, hdst, hlowEq,
      hhighEq, -, -, -, -, -, -, -, hswReg,
      hssReg, -, -, -, hboundary, hne⟩ :=
    runFuel_fpSlice_guard_failing_boundary
      hsPc htext hop hhigh
  refine ⟨dst, low, high, sw, ss, hdst, hlowEq,
    hhighEq, hswReg, hssReg,
    fun k => ⟨(hboundary k).1, (hboundary k).2.1⟩,
    fun j => ?_⟩
  obtain ⟨hsimOut, htrace⟩ :=
    runFastTraceFuel_absSim_of_dstBoundOk hbound
      (j + 1) fs s hsim
  obtain ⟨hrun, -⟩ := absOutcomeSim_iff.mp hsimOut
  exact ⟨hrun.symm, by rw [hrun.symm]; exact hne j,
    htrace⟩

/-- The one named condition the proper-slice
    composed correspondence rests on: the
    in-text bound (every in-text traced pc lies
    in [base, base + N]) and the guard decode
    check passing whenever the guard pc is
    traced in the text. Nothing else is assumed
    for the slice; the destination bound and
    serialized-entry well-formedness are the
    standing hypotheses of the composed
    statement itself. -/
def SerEntrySliceGuardCondition (fp : FProg)
    (imageLen entryPc base N n : Nat)
    (entries : List SerEntry) (ix prog : List Nat) :
    Prop :=
  SerEntryInTextBound fp imageLen entryPc base N n
      entries ix prog
    ∧ (base + N ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
        → base + N < fp.slotCount
        → guardDecodeOk fp (base + N) = true)

/-- The named condition is sufficient: under it
    (and the standing destination bound and
    well-formedness) the composed correspondence
    holds for the slice. -/
theorem serEntry_composed_of_sliceGuardCondition
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix prog) :
    SerEntryComposed fp imageLen entryPc base N n
      entries ix prog :=
  serEntry_composed_of_inText_bound_guard_opcode
    hbound hWF hcount hix hprog hcond.1
    (fun hmem htext =>
      guardDecodeOk_iff.mp (hcond.2 hmem htext))

/-- Failure of the named condition, exactly:
    either the in-text bound fails at a traced
    in-text pc outside the interval, or the
    guard pc is traced in the text and its
    decode check fails, which is exactly a
    failing lddw guard slot. No weaker or
    stronger remainder is hidden in the
    negation. -/
theorem not_serEntrySliceGuardCondition_iff
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat} :
    ¬ SerEntrySliceGuardCondition fp imageLen
        entryPc base N n entries ix prog
      ↔ (∃ pc,
            pc ∈ traceFuel (absProg fp) n
                (serAbsEntry imageLen entryPc entries ix
            prog)
            ∧ pc < fp.slotCount
            ∧ ¬ (base ≤ pc ∧ pc ≤ base + N))
        ∨ (base + N ∈ traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
            prog)
            ∧ base + N < fp.slotCount
            ∧ byteAt
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N)) 0
                = 0x18
            ∧ u64 (slotImm
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N + 1)))
                % 2 ^ 32 ≠ 0) := by
  constructor
  · intro h
    by_cases hin : SerEntryInTextBound fp
        imageLen entryPc base N n entries ix prog
    · right
      by_cases hfail :
          base + N ∈ traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
            prog)
            ∧ base + N < fp.slotCount
            ∧ guardDecodeOk fp (base + N) = false
      · obtain ⟨hmem, htext, hdecode⟩ := hfail
        obtain ⟨hop, hhigh⟩ :=
          guardDecodeOk_eq_false_iff.mp hdecode
        exact ⟨hmem, htext, hop, hhigh⟩
      · exfalso
        apply h
        refine ⟨hin, fun hmem htext => ?_⟩
        by_cases hok : guardDecodeOk fp (base + N)
            = true
        · exact hok
        · have hfalse : guardDecodeOk fp (base + N)
              = false := by
            cases hval : guardDecodeOk fp (base + N)
            · rfl
            · exact absurd hval hok
          exact absurd ⟨hmem, htext, hfalse⟩ hfail
    · left
      exact not_serEntryInTextBound_iff.mp hin
  · rintro (hboundFail | ⟨hmem, htext, hop, hhigh⟩)
    · intro hcond
      obtain ⟨pc, hpc, htext, hout⟩ := hboundFail
      exact hout (hcond.1 pc hpc htext)
    · intro hcond
      have hok := hcond.2 hmem htext
      rw [guardDecodeOk_iff] at hok
      rcases hok with h | h
      · exact h hop
      · exact hhigh h

/-- The proper-slice trichotomy with the
    outcome boundary composed in. Under only
    the destination bound and serialized-entry
    well-formedness, exactly one of the
    following named shapes is asserted (the
    branches are not claimed disjoint beyond
    the first against the third's outcome
    inequality): the one named condition
    `SerEntrySliceGuardCondition` holds and the
    composed correspondence holds for the slice;
    or the in-text bound fails, witnessed by a
    traced in-text pc outside the interval with
    its first hitting fuel; or the guard slot is
    a failing lddw the trace reaches in the
    text, first diverging there exactly as in
    iteration 51 and then hitting the outcome
    boundary: the slice outcome at every fuel
    `m + (k + 2)` is exactly the
    `pcOutOfText (base + N + 2)` fault in the
    truncated successor state, its trace is the
    whole trace to the guard pc followed by
    `[base + N, base + N + 2]`, its log sequence
    is the guard state's, the whole and
    abstracted fast outcomes at every fuel
    `m + (j + 1)` are unequal to the slice
    outcome at the same fuel, and in particular
    the outcomes at the stated fuel `n` itself
    are unequal. The named condition is the
    only remaining assumption for the composed
    correspondence; whether it holds for a
    proper slice of a given program, and
    whether the model matches the ELF or Agave,
    is not claimed. -/
theorem serEntry_guard_outcome_dichotomy
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    (SerEntrySliceGuardCondition fp imageLen
        entryPc base N n entries ix prog
      ∧ SerEntryComposed fp imageLen entryPc
          base N n entries ix prog)
    ∨ (∃ pc,
          pc ∈ traceFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
            prog)
          ∧ pc < fp.slotCount
          ∧ ¬ (base ≤ pc ∧ pc ≤ base + N)
          ∧ ∃ m t, m < n
              ∧ runFuel (absProg fp) m
                  (serAbsEntry imageLen entryPc entries ix
            prog) = .running t
              ∧ t.pc = pc
              ∧ pc ∉ traceFuel (absProg fp) m
                  (serAbsEntry imageLen entryPc entries ix
            prog))
    ∨ (deserializeInput
          (serializeInput entries ix prog)
        = some (entries, ix, prog)
      ∧ base + N ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog)
      ∧ base + N < fp.slotCount
      ∧ byteAt
          (pagedSlot fp.textPages fp.slotsPerPage
            (base + N)) 0 = 0x18
      ∧ u64 (slotImm
          (pagedSlot fp.textPages fp.slotsPerPage
            (base + N + 1))) % 2 ^ 32 ≠ 0
      ∧ ∃ (m : Nat) (t : State) (dst low high : Nat)
          (sw ss : State),
          m < n
          ∧ runFuel (absProg fp) m
              (serAbsEntry imageLen entryPc entries ix
            prog) = .running t
          ∧ t.pc = base + N
          ∧ base + N ∉ traceFuel (absProg fp) m
              (serAbsEntry imageLen entryPc entries ix
            prog)
          ∧ runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) m
              (serAbsEntry imageLen entryPc entries ix
            prog) = .running t
          ∧ traceFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) m
              (serAbsEntry imageLen entryPc entries ix
            prog)
              = traceFuel (absProg fp) m
                  (serAbsEntry imageLen entryPc entries ix
            prog)
          ∧ dst = byteAt
              (pagedSlot fp.textPages
                fp.slotsPerPage (base + N)) 1 % 16
          ∧ low = u64 (slotImm
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N)))
                % 2 ^ 32
          ∧ high = u64 (slotImm
                (pagedSlot fp.textPages
                  fp.slotsPerPage (base + N + 1)))
                % 2 ^ 32
          ∧ low < 2 ^ 32 ∧ 0 < high ∧ high < 2 ^ 32
          ∧ sw.pc = base + N + 2
          ∧ ss.pc = base + N + 2
          ∧ sw.regs dst = high * 2 ^ 32 + low
          ∧ ss.regs dst = low
          ∧ sw.regs dst ≠ ss.regs dst
          ∧ (∀ k : Nat,
              runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (m + (k + 2))
                  (serAbsEntry imageLen entryPc entries ix
            prog)
                = .fault
                    (.pcOutOfText (base + N + 2)) ss
              ∧ traceFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (m + (k + 2))
                    (serAbsEntry imageLen entryPc entries ix
            prog)
                  = traceFuel (absProg fp) m
                      (serAbsEntry imageLen entryPc entries ix
            prog)
                    ++ [base + N, base + N + 2]
              ∧ outcomeLogs
                    (runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (m + (k + 2))
                      (serAbsEntry imageLen entryPc entries ix
            prog))
                  = t.logs)
          ∧ (∀ j : Nat,
              runFuel (absProg fp) (m + (j + 1))
                  (serAbsEntry imageLen entryPc entries ix
            prog)
                ≠ runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (m + (j + 1))
                    (serAbsEntry imageLen entryPc entries ix
            prog)
              ∧ absOutcome
                    (runFastTraceFuel fp (m + (j + 1))
                      (serFastEntry imageLen entryPc entries ix
              prog)).1
                  ≠ runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (m + (j + 1))
                      (serAbsEntry imageLen entryPc entries ix
            prog))
          ∧ runFuel (absProg fp) n
              (serAbsEntry imageLen entryPc entries ix
            prog)
              ≠ runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) n
                  (serAbsEntry imageLen entryPc entries ix
            prog)) := by
  by_cases hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix prog
  · exact Or.inl ⟨hcond,
      serEntry_composed_of_sliceGuardCondition
        hbound hWF hcount hix hprog hcond⟩
  · rcases not_serEntrySliceGuardCondition_iff.mp
        hcond with hboundFail | hguardFail
    · obtain ⟨pc, hpc, htext, hout⟩ := hboundFail
      obtain ⟨m, t, hm, hrun, htpc, hnotmem⟩ :=
        traceFuel_first_mem n
          (serAbsEntry imageLen entryPc entries ix
            prog) pc hpc
      exact Or.inr (Or.inl ⟨pc, hpc, htext, hout,
        m, t, hm, hrun, htpc, hnotmem⟩)
    · obtain ⟨hmem, htext, hop, hhigh⟩ := hguardFail
      -- The in-text bound may fail elsewhere in
      -- this branch; the first-divergence
      -- theorem needs it. Split on it: with the
      -- bound, the boundary composes as stated;
      -- without it, the bound-failure branch
      -- applies instead.
      by_cases hin : SerEntryInTextBound fp
          imageLen entryPc base N n entries ix prog
      · obtain ⟨m, t, -, -, -, hm, hrun,
            htpc, hnotmem, -, -, -,
            -, -, -, -, -,
            -, hrunSlice, htraceSlice, -, -,
            -, -, -, -, -, -, -⟩ :=
          fpSlice_first_divergence_of_guard_failing
            hin hmem htext hop hhigh
        obtain ⟨dst, low, high, sw, ss, hdst,
            hlowEq, hhighEq, hlow, hhighpos,
            hhighlt, -, -, hswPc, hssPc,
            hswReg, hssReg, hregNe, -, hssLogs,
            hboundary, hne⟩ :=
          runFuel_fpSlice_guard_failing_boundary
            htpc htext hop hhigh
        obtain ⟨hdeser, hfastCorr⟩ :=
          serEntry_execution_absSim hbound hWF
            hcount hix hprog
        refine Or.inr (Or.inr ⟨hdeser, hmem,
          htext, hop, hhigh, m, t, dst, low, high,
          sw, ss, hm, hrun, htpc, hnotmem,
          hrunSlice, htraceSlice, hdst, hlowEq,
          hhighEq, hlow, hhighpos, hhighlt, hswPc,
          hssPc, hswReg, hssReg, hregNe, ?_, ?_,
          ?_⟩)
        · intro k
          have hrunSliceK : runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen)
                (m + (k + 2)) (serAbsEntry imageLen entryPc entries ix
            prog)
              = .fault (.pcOutOfText (base + N + 2))
                  ss := by
            rw [runFuel_append, hrunSlice]
            exact (hboundary k).1
          refine ⟨hrunSliceK, ?_, ?_⟩
          · rw [traceFuel_append_running _ m (k + 2)
                _ t hrunSlice, htraceSlice,
              (hboundary k).2.1]
          · rw [hrunSliceK]
            show ss.logs = t.logs
            exact hssLogs
        · intro j
          have hwholeNe : runFuel (absProg fp)
                (m + (j + 1)) (serAbsEntry imageLen entryPc entries ix
            prog)
              ≠ runFuel (progOfSlice base
            (fpSliceSlots fp base (N + 1))
            fp.syscalls fp.textOffset fp.imageLen
            fp.textLen) (m + (j + 1))
                  (serAbsEntry imageLen entryPc entries ix
            prog) := by
            intro heq
            rw [runFuel_append, hrun] at heq
            rw [runFuel_append, hrunSlice] at heq
            exact hne j heq
          refine ⟨hwholeNe, ?_⟩
          obtain ⟨hsimOut, -⟩ := hfastCorr (m + (j + 1))
          obtain ⟨hrunFast, -⟩ :=
            absOutcomeSim_iff.mp hsimOut
          rw [← hrunFast]
          exact hwholeNe
        · obtain ⟨k, hk⟩ : ∃ k, n = m + (k + 1) :=
            ⟨n - m - 1, by omega⟩
          rw [hk]
          intro heq
          rw [runFuel_append, hrun] at heq
          rw [runFuel_append, hrunSlice] at heq
          exact hne k heq
      · obtain ⟨pc, hpc, htextPc, hout⟩ :=
          not_serEntryInTextBound_iff.mp hin
        obtain ⟨m, t, hm, hrun, htpc, hnotmem⟩ :=
          traceFuel_first_mem n
            (serAbsEntry imageLen entryPc entries ix
            prog) pc hpc
        exact Or.inr (Or.inl ⟨pc, hpc, htextPc,
          hout, m, t, hm, hrun, htpc, hnotmem⟩)


/- The static-route antecedents cannot hold
   for a proper interval slice, once two
   concrete static paths are decided.
   Iteration 46 computed in Python that static
   closure fails for every proper interval
   slice containing the Memo entry pc, and
   iterations 52/53 composed the static route
   as an implication whose antecedents (entry
   in [base, base + N), static closure
   `PcClosed` of the slice predicate, the
   callx register check at listed sites, no
   reached callx step outside the list) were
   still stated, not discharged or refuted, for
   a proper slice. This section shrinks that
   remainder from the other side. The
   successors `PcClosed` itself requires are
   packaged as the decidable list
   `staticSuccs` (fallthrough, lddw + 2, jump
   and non-syscall call targets, callx return
   pc + 1; the callx target stays dynamic and
   is not a static successor, and exit has
   none), and a concrete list of pcs is a
   static path when each step is such a
   successor (`staticPathOk`, decidable).
   Closure then forces every pc on a static
   path from a member pc to be a member
   (`pcClosed_staticPathOk_mem`), so a static
   path from the entry pc to pc 0 and one to
   the last text pc force any interval slice
   satisfying entry plus closure to span the
   whole text: base = 0 and the slot count is
   at most base + N. In particular the whole
   composed antecedent set
   `StaticRouteAntecedents` -- entry, closure,
   the listed-site callx register check and
   no reached callx step outside the list, for
   any site list, fuel and serialized entry --
   cannot hold for a proper interval slice
   (0 < base or base + N < slotCount) once
   those two paths are supplied
   (`not_staticRouteAntecedents_of_proper`).
   Adding the callx antecedents cannot save a
   proper slice, because closure alone already
   spans the text along the paths; that is the
   iteration-46 closure result extended to the
   composed antecedent set, with the concrete
   Memo paths kernel-decided in
   proof/sbpf_static_antecedent.py (entry pc
   282 to pc 0 in 81 static steps and to pc
   7232, the last of 7,233 slots, in 58)
   instead of resting on the Python closure
   computation alone. What remains assumed
   for the composed correspondence on a
   proper slice is therefore not the static
   route at all: it is the one named condition
   of iteration 53, `SerEntrySliceGuardCondition`
   (the in-text bound plus the guard decode
   check when the guard pc is traced in the
   text), which no theorem here discharges or
   refutes for a proper Memo slice. The
   whole-text slice instance stays
   unconditional, the callx register check is
   still discharged only over the decided
   executions (10 of 37 sites visited, 27
   unvisited, and unvisited is not
   unreachable), opcode 0xaf at 2985 / 2992
   and 65 of 67 abort sites stay unvisited,
   and no theorem here states which pcs a
   trace reaches on inputs not run. This is
   the model against itself; it does not prove
   the model matches the ELF, the interpreter
   or Agave on any input, and whole-program
   equivalence is not proved. -/

/-- The static successors of a pc: exactly the
    pcs `PcClosed` requires to be members when
    this pc is. Fallthrough pc + 1, lddw
    pc + 2, jump and non-syscall call targets,
    and the callx return pc + 1. The callx
    target itself is register-computed and is
    not a static successor; an exit and a pc
    with no instruction have none. Decidable,
    so a concrete path of such steps is a
    kernel decide. -/
def staticSuccs (prog : Prog) (pc : Nat) :
    List Nat :=
  match prog.insnAt pc with
  | none => []
  | some insn =>
      match insn with
      | .jump _ _ _ _ off _ =>
          (pc + 1) :: (relPc pc off).toList
      | .callImm imm =>
          (pc + 1) ::
            (if prog.syscallAt pc = none then
              (relPc pc imm).toList else [])
      | .lddw _ _ => [pc + 2]
      | .callx _ => [pc + 1]
      | .exit => []
      | _ => [pc + 1]

/-- Closure covers every static successor: if
    a pc is a member of a statically closed
    set, so is each pc in `staticSuccs`. This
    is `PcClosed` read clause by clause; the
    callx clause's dynamic target part is not
    used. -/
theorem mem_staticSuccs_of_pcClosed
    {prog : Prog} {P T : Nat → Prop}
    (hclosed : PcClosed prog P T)
    {pc q : Nat} (hpc : P pc)
    (hq : q ∈ staticSuccs prog pc) : P q := by
  unfold staticSuccs at hq
  cases hinsn : prog.insnAt pc with
  | none => simp [hinsn] at hq
  | some insn =>
      have hclause := hclosed pc hpc insn hinsn
      rw [hinsn] at hq
      cases insn with
      | jump code dst src imm off useReg =>
          simp only [] at hq
          cases hrel : relPc pc off with
          | none =>
              simp [hrel] at hq
              rw [hq]
              exact hclause.1
          | some target =>
              simp [hrel] at hq
              rcases hq with rfl | rfl
              · exact hclause.1
              · exact hclause.2 _ hrel
      | callImm imm =>
          by_cases hsys : prog.syscallAt pc = none
          · cases hrel : relPc pc imm with
            | none =>
                simp [hsys, hrel] at hq
                rw [hq]
                exact hclause.1
            | some target =>
                simp [hsys, hrel] at hq
                rcases hq with rfl | rfl
                · exact hclause.1
                · exact hclause.2 hsys _ hrel
          · simp [hsys] at hq
            rw [hq]
            exact hclause.1
      | lddw dst imm64 =>
          simp at hq
          rw [hq]
          exact hclause
      | callx reg =>
          simp at hq
          rw [hq]
          exact hclause.1
      | exit => simp at hq
      | alu wide code dst src imm useReg =>
          simp at hq
          rw [hq]
          exact hclause
      | load size dst src off =>
          simp at hq
          rw [hq]
          exact hclause
      | storeImm size dst off imm =>
          simp at hq
          rw [hq]
          exact hclause
      | storeReg size dst src off =>
          simp at hq
          rw [hq]
          exact hclause
      | unsupported op =>
          simp at hq
          rw [hq]
          exact hclause

/-- A static path: each consecutive pc is a
    static successor of the previous one.
    Decidable, so a concrete path over a
    concrete program is a kernel decide. -/
def staticPathOk (prog : Prog) : List Nat → Bool
  | [] => true
  | [_] => true
  | a :: b :: rest =>
      decide (b ∈ staticSuccs prog a)
        && staticPathOk prog (b :: rest)

/-- Closure forces every pc on a static path
    from a member pc to be a member, by
    induction along the path. No hypothesis on
    registers, memory, input or outcome: the
    path is a property of the program alone. -/
theorem pcClosed_staticPathOk_mem
    {prog : Prog} {P T : Nat → Prop}
    (hclosed : PcClosed prog P T) :
    ∀ (a : Nat) (rest : List Nat), P a →
      staticPathOk prog (a :: rest) = true →
      ∀ q ∈ a :: rest, P q := by
  intro a rest
  induction rest generalizing a with
  | nil =>
      intro ha _ q hq
      simp at hq
      rw [hq]
      exact ha
  | cons b rest ih =>
      intro ha hpath q hq
      have hstep : b ∈ staticSuccs prog a := by
        have h := hpath
        unfold staticPathOk at h
        simp only [Bool.and_eq_true,
          decide_eq_true_eq] at h
        exact h.1
      have hrest : staticPathOk prog (b :: rest)
          = true := by
        have h := hpath
        unfold staticPathOk at h
        simp only [Bool.and_eq_true,
          decide_eq_true_eq] at h
        exact h.2
      have hb : P b :=
        mem_staticSuccs_of_pcClosed hclosed ha hstep
      cases hq with
      | head => exact ha
      | tail _ hq => exact ih b hb hrest q hq

/-- The composed static-route antecedents of
    iterations 52/53, named as one condition:
    entry in [base, base + N), static closure
    `PcClosed` of the slice predicate, the
    callx register check at reached steps from
    listed sites, and no reached callx step
    outside the list. Exactly the antecedents
    of the static-route implication in
    `BridgeDistance`, no more and no less. -/
def StaticRouteAntecedents (fp : FProg)
    (imageLen entryPc base N n : Nat)
    (entries : List SerEntry) (ix prog : List Nat)
    (sites : List Nat) : Prop :=
  (base ≤ entryPc ∧ entryPc < base + N)
    ∧ PcClosed (absProg fp)
        (InTextSlice fp base N)
        (InTextSlice fp base N)
    ∧ (∀ (m : Nat), m < n → ∀ (t : State),
        runFuel (absProg fp) m
            (serAbsEntry imageLen entryPc entries ix
              prog) = .running t →
        ∀ (reg : Nat) (t' : State),
          (absProg fp).insnAt t.pc
              = some (.callx reg) →
          step (absProg fp) t = .running t' →
          t.pc ∈ sites →
          callxRegInSlice fp base N (t.regs reg)
            = true)
    ∧ (∀ (m : Nat), m < n → ∀ (t : State),
        runFuel (absProg fp) m
            (serAbsEntry imageLen entryPc entries ix
              prog) = .running t →
        ∀ (reg : Nat) (t' : State),
          (absProg fp).insnAt t.pc
              = some (.callx reg) →
          step (absProg fp) t = .running t' →
          t.pc ∉ sites → False)

/-- The named antecedents are sufficient: under
    them (and the standing destination bound
    and serialized-entry well-formedness) the
    composed correspondence holds for the
    slice. This is the static route of
    iteration 52 with its antecedents named. -/
theorem serEntry_composed_of_staticRouteAntecedents
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    {sites : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hant : StaticRouteAntecedents fp imageLen
      entryPc base N n entries ix prog sites) :
    SerEntryComposed fp imageLen entryPc base N n
      entries ix prog :=
  serEntry_composed_of_pcClosed_callxRegInSlice_sites
    hbound hWF hcount hix hprog hant.1 hant.2.1
    hant.2.2.1 hant.2.2.2

/-- Entry plus closure span every in-text pc a
    static path from the entry reaches: if a
    static path from the entry pc lists `lo`
    and one lists `hi`, both in the text, then
    base ≤ lo and hi < base + N. The callx
    antecedents are not needed for the span;
    closure alone forces it along the paths. -/
theorem entry_pcClosed_span_of_staticPaths
    {fp : FProg} {entryPc base N lo hi : Nat}
    {restLo restHi : List Nat}
    (hentry : base ≤ entryPc ∧ entryPc < base + N)
    (hclosed : PcClosed (absProg fp)
      (InTextSlice fp base N)
      (InTextSlice fp base N))
    (hpathLo : staticPathOk (absProg fp)
      (entryPc :: restLo) = true)
    (hloMem : lo ∈ entryPc :: restLo)
    (hloText : lo < fp.slotCount)
    (hpathHi : staticPathOk (absProg fp)
      (entryPc :: restHi) = true)
    (hhiMem : hi ∈ entryPc :: restHi)
    (hhiText : hi < fp.slotCount) :
    base ≤ lo ∧ hi < base + N := by
  have hentryP : InTextSlice fp base N entryPc :=
    fun _ => hentry
  have hlo := pcClosed_staticPathOk_mem hclosed
    entryPc restLo hentryP hpathLo lo hloMem
  have hhi := pcClosed_staticPathOk_mem hclosed
    entryPc restHi hentryP hpathHi hi hhiMem
  exact ⟨(hlo hloText).1, (hhi hhiText).2⟩

/-- Entry plus closure cannot hold for a proper
    interval slice once static paths from the
    entry to pc 0 and to the last text pc are
    supplied: the span forces base = 0 and
    slotCount ≤ base + N, so a slice with
    0 < base or base + N < slotCount is not
    closed. This is the iteration-46 closure
    failure with its concrete content reduced
    to the two paths. -/
theorem not_entry_pcClosed_of_proper_of_staticPaths
    {fp : FProg} {entryPc base N : Nat}
    {restLo restHi : List Nat}
    (hslot : 0 < fp.slotCount)
    (hpathLo : staticPathOk (absProg fp)
      (entryPc :: restLo) = true)
    (hloMem : 0 ∈ entryPc :: restLo)
    (hpathHi : staticPathOk (absProg fp)
      (entryPc :: restHi) = true)
    (hhiMem : fp.slotCount - 1 ∈ entryPc :: restHi)
    (hproper : 0 < base ∨ base + N < fp.slotCount) :
    ¬ ((base ≤ entryPc ∧ entryPc < base + N)
      ∧ PcClosed (absProg fp)
          (InTextSlice fp base N)
          (InTextSlice fp base N)) := by
  rintro ⟨hentry, hclosed⟩
  obtain ⟨hbase, htop⟩ :=
    entry_pcClosed_span_of_staticPaths hentry
      hclosed hpathLo hloMem hslot hpathHi hhiMem
      (by omega)
  rcases hproper with h | h <;> omega

/-- The whole composed antecedent set cannot
    hold for a proper interval slice, for any
    site list, fuel and serialized entry, once
    static paths from the entry to pc 0 and to
    the last text pc are supplied: adding the
    listed-site callx register check and the
    no-outside-list condition to entry plus
    closure cannot save a proper slice, because
    closure alone already spans the text along
    the paths. What remains for a proper slice
    is the named condition of iteration 53,
    not the static route. -/
theorem not_staticRouteAntecedents_of_proper
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    {sites : List Nat} {restLo restHi : List Nat}
    (hslot : 0 < fp.slotCount)
    (hpathLo : staticPathOk (absProg fp)
      (entryPc :: restLo) = true)
    (hloMem : 0 ∈ entryPc :: restLo)
    (hpathHi : staticPathOk (absProg fp)
      (entryPc :: restHi) = true)
    (hhiMem : fp.slotCount - 1 ∈ entryPc :: restHi)
    (hproper : 0 < base ∨ base + N < fp.slotCount) :
    ¬ StaticRouteAntecedents fp imageLen entryPc
        base N n entries ix prog sites :=
  fun hant =>
    not_entry_pcClosed_of_proper_of_staticPaths
      hslot hpathLo hloMem hpathHi hhiMem hproper
      ⟨hant.1, hant.2.1⟩

/- The named guard condition, bounded and
   discharged at the whole-text boundary.
   Iteration 54 refuted the static route for
   every proper interval slice; what remained
   was `SerEntrySliceGuardCondition` itself,
   neither discharged nor refuted for a proper
   Memo slice. This section bounds it from the
   trace side. If the condition holds and the
   trace reaches two in-text pcs `lo` and `hi`,
   the interval must span them
   (`serEntrySliceGuardCondition_span`). In
   particular a trace reaching both pc 0 and
   the last text pc forces base = 0 and
   slotCount ≤ base + N + 1: the slice slot
   list `fpSliceSlots fp base (N + 1)` spans
   the whole text, so no slice that is proper
   in the slot-list sense (0 < base, or
   base + N + 1 < slotCount) can satisfy the
   condition for such a trace
   (`not_serEntrySliceGuardCondition_of_
   slice_proper_of_traced_extremes`). The one
   boundary survivor of the weaker properness
   inequality of iteration 54 (base = 0,
   base + N = slotCount - 1, so base + N <
   slotCount) is exactly the whole-text slot
   list, and there the condition is discharged
   outright once the guard decode check at
   the last pc passes
   (`serEntrySliceGuardCondition_of_whole_span`,
   composed in `serEntry_composed_of_whole_
   span_guard`). For the pinned Memo text the
   last slot pc 7232 is an exit (opcode 0x95,
   not an lddw), so that check passes; and
   over the decided executions every trace
   reaches pc 7232 and most reach pc 0, which
   proof/sbpf_slice_guard_bound.py records
   per case (Python-derived from the decided
   traces) and kernel-decides for the visited
   union through the decidable checker below.
   The checker `sliceGuardConditionOnPcs` is
   the condition stated over a concrete pc
   list, and it is exact: when the list is
   the serialized-entry trace, the checker
   passes iff the named condition holds
   (`serEntrySliceGuardCondition_iff_onPcs`).
   Nothing here states which pcs a trace
   reaches on an input not run: a trace that
   reaches neither extreme could satisfy the
   condition for a genuinely proper slice,
   and no theorem here rules that out for
   Memo inputs outside the decided set. The
   callx register check is still discharged
   only over the decided executions (10 of 37
   sites visited, 27 unvisited, unvisited is
   not unreachable), opcode 0xaf at 2985 /
   2992 and 65 of 67 abort sites stay
   unvisited, and whole-program equivalence
   is not proved. This is the model against
   itself; it does not prove the model
   matches the ELF, the interpreter or Agave
   on any input. -/

/-- The named condition bounds the interval by
    every pair of in-text pcs the trace
    reaches: base at most the low pc, the high
    pc at most base + N. No hypothesis on the
    guard decode check is needed for the span;
    it is the in-text bound read at two pcs. -/
theorem serEntrySliceGuardCondition_span
    {fp : FProg}
    {imageLen entryPc base N n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix prog)
    (hlo : lo ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hloText : lo < fp.slotCount)
    (hhi : hi ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hhiText : hi < fp.slotCount) :
    base ≤ lo ∧ hi ≤ base + N :=
  ⟨(hcond.1 lo hlo hloText).1,
   (hcond.1 hi hhi hhiText).2⟩

/-- A trace reaching both pc 0 and the last
    text pc leaves the named condition no
    proper slice to hold for: base = 0 and
    slotCount ≤ base + N + 1, so the slice
    slot list of length N + 1 starting at base
    spans the whole text. -/
theorem serEntrySliceGuardCondition_of_traced_extremes
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hslot : 0 < fp.slotCount)
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix prog)
    (hzero : 0 ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hlast : fp.slotCount - 1
      ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog)) :
    base = 0 ∧ fp.slotCount ≤ base + N + 1 := by
  obtain ⟨hbase, htop⟩ :=
    serEntrySliceGuardCondition_span hcond
      hzero hslot hlast (by omega)
  omega

/-- No slice that is proper in the slot-list
    sense (it starts after pc 0, or its N + 1
    slots end before the last text slot)
    satisfies the named condition for a trace
    reaching both text extremes. The weaker
    inequality base + N < slotCount of
    iteration 54 has exactly one survivor
    shape, base = 0 with base + N =
    slotCount - 1, whose slot list is the
    whole text; that boundary is discharged
    below, not refuted. -/
theorem not_serEntrySliceGuardCondition_of_slice_proper_of_traced_extremes
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hslot : 0 < fp.slotCount)
    (hzero : 0 ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hlast : fp.slotCount - 1
      ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog))
    (hproper : 0 < base
      ∨ base + N + 1 < fp.slotCount) :
    ¬ SerEntrySliceGuardCondition fp imageLen
        entryPc base N n entries ix prog := by
  intro hcond
  obtain ⟨hbase, hspan⟩ :=
    serEntrySliceGuardCondition_of_traced_extremes
      hslot hcond hzero hlast
  rcases hproper with h | h <;> omega

/-- The condition discharged at the whole-text
    boundary: a slice starting at pc 0 whose
    N + 1 slots span the text satisfies the
    in-text bound for every trace, and the
    guard clause needs only the decode check
    at the guard pc when that pc is still in
    the text (for Memo, pc 7232, an exit). No
    hypothesis on the trace at all. -/
theorem serEntrySliceGuardCondition_of_whole_span
    {fp : FProg}
    {imageLen entryPc N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : fp.slotCount ≤ N + 1)
    (hguard : N < fp.slotCount
      → guardDecodeOk fp N = true) :
    SerEntrySliceGuardCondition fp imageLen
      entryPc 0 N n entries ix prog := by
  refine ⟨fun pc _ htext => ⟨Nat.zero_le pc, by
    simp only [Nat.zero_add]; omega⟩, ?_⟩
  intro _ htext
  simp only [Nat.zero_add] at htext ⊢
  exact hguard htext

/-- The composed correspondence at the
    whole-text boundary, with the named
    condition discharged by the span and the
    guard decode check rather than assumed:
    under only the standing destination bound
    and serialized-entry well-formedness. -/
theorem serEntry_composed_of_whole_span_guard
    {fp : FProg}
    {imageLen entryPc N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hspan : fp.slotCount ≤ N + 1)
    (hguard : N < fp.slotCount
      → guardDecodeOk fp N = true) :
    SerEntryComposed fp imageLen entryPc 0 N n
      entries ix prog :=
  serEntry_composed_of_sliceGuardCondition
    hbound hWF hcount hix hprog
    (serEntrySliceGuardCondition_of_whole_span
      hspan hguard)

/-- The named condition as a decidable check
    over a concrete pc list: every in-text pc
    in the list lies in [base, base + N], and
    if the guard pc is listed in the text its
    decode check passes. Kernel-decidable over
    a concrete program and list, which is how
    the visited union of the decided
    executions is checked in
    proof/sbpf_slice_guard_bound.py. -/
def sliceGuardConditionOnPcs (fp : FProg)
    (base N : Nat) (pcs : List Nat) : Bool :=
  (pcs.all fun pc => decide
      (pc < fp.slotCount
        → base ≤ pc ∧ pc ≤ base + N))
    && decide (base + N ∈ pcs
        → base + N < fp.slotCount
        → guardDecodeOk fp (base + N) = true)

/-- The checker is exact: when the concrete
    list is the serialized-entry trace, it
    passes iff the named condition holds. No
    weaker or stronger remainder is hidden in
    the boolean form. -/
theorem serEntrySliceGuardCondition_iff_onPcs
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog pcs : List Nat}
    (htrace : traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) = pcs) :
    SerEntrySliceGuardCondition fp imageLen
        entryPc base N n entries ix prog
      ↔ sliceGuardConditionOnPcs fp base N pcs
          = true := by
  unfold SerEntrySliceGuardCondition
    SerEntryInTextBound sliceGuardConditionOnPcs
  rw [htrace]
  simp only [Bool.and_eq_true, List.all_eq_true,
    decide_eq_true_eq]


/- The exact remaining slice shapes for the
   named guard condition, composed into
   `BridgeDistance`. Iteration 55 bounded the
   condition by the trace span and discharged
   it at the whole-text boundary, but for a
   trace reaching the last text pc without
   reaching pc 0 it stated only the necessary
   span (base at most the trace minimum,
   base + N at least the last pc). This section
   makes that an exact characterization. For
   such a trace, with `lo` a traced in-text pc
   at or below every traced in-text pc, the
   condition holds iff the slice shape
   `SliceGuardShape fp lo base N` holds:
   base ≤ lo, the last pc is at most base + N,
   and if base + N is exactly the last pc the
   guard decode check there passes
   (`serEntrySliceGuardCondition_iff_shape_of_
   traced_min_last`). No other shape works and
   every such shape works: a shape starting
   after `lo`, ending before the last pc, or
   ending exactly at a failing guard pc is
   refuted, and a genuinely proper shape with
   0 < base ≤ lo and base + N at least the
   last pc satisfies the condition for that
   trace (`serEntry_composed_of_sliceGuardShape_
   of_traced_min_last`). The shape is also a
   decidable boolean (`sliceGuardShapeOk`,
   exact by `sliceGuardShapeOk_iff`), so the
   concrete Memo shapes are kernel decides in
   proof/sbpf_slice_guard_shape.py: at lo 0
   only base 0 with N at least 7232 passes
   (the guard check at pc 7232 passing), while
   at lo 282 the proper shape base 282,
   N 6950 passes and base 283 or an end at
   7231 fails. Composed with the standing
   hypotheses, `BridgeDistance` for the slice
   comes with this shape as the exactly stated
   remainder: the condition is the shape, and
   the shape gives the composed correspondence
   (`serEntry_bridge_distance_guard_shape`).
   What is not claimed: which `lo` a trace on
   an input not run has, or that it reaches
   the last pc at all; the per-case minima of
   the decided executions are Python-derived
   from their traces. The callx register check
   is still discharged only over the decided
   executions, opcode 0xaf at 2985 / 2992 and
   65 of 67 abort sites stay unvisited, and
   whole-program equivalence is not proved.
   This is the model against itself; it does
   not prove the model matches the ELF, the
   interpreter or Agave on any input. -/

/-- The exact slice shape the named guard
    condition reduces to for a trace reaching
    the last text pc with in-text minimum
    `lo`: the slice starts at or before `lo`,
    ends at or after the last pc, and if it
    ends exactly at the last pc the guard
    decode check there passes. -/
def SliceGuardShape (fp : FProg)
    (lo base N : Nat) : Prop :=
  base ≤ lo
    ∧ fp.slotCount - 1 ≤ base + N
    ∧ (base + N = fp.slotCount - 1
        → guardDecodeOk fp (base + N) = true)

/-- The shape as a decidable boolean, for
    kernel decides over a concrete program. -/
def sliceGuardShapeOk (fp : FProg)
    (lo base N : Nat) : Bool :=
  decide (base ≤ lo)
    && decide (fp.slotCount - 1 ≤ base + N)
    && decide (base + N = fp.slotCount - 1
        → guardDecodeOk fp (base + N) = true)

/-- The boolean is exact for the shape: no
    weaker or stronger remainder is hidden in
    the boolean form. -/
theorem sliceGuardShapeOk_iff {fp : FProg}
    {lo base N : Nat} :
    sliceGuardShapeOk fp lo base N = true
      ↔ SliceGuardShape fp lo base N := by
  unfold sliceGuardShapeOk SliceGuardShape
  simp only [Bool.and_eq_true, decide_eq_true_eq,
    and_assoc]

/-- Exact characterization: for a serialized
    entry whose trace reaches the last text pc
    and has in-text minimum `lo` (a traced
    in-text pc at or below every traced
    in-text pc), the named guard condition
    holds iff the slice shape holds. In
    particular the remaining shapes are
    exactly base ≤ lo with base + N at least
    the last pc, plus the guard decode check
    when the slice ends exactly there; at
    lo = 0 that is the whole-text boundary of
    iteration 55, and at lo > 0 genuinely
    proper shapes remain, no more and no
    less. -/
theorem serEntrySliceGuardCondition_iff_shape_of_traced_min_last
    {fp : FProg}
    {imageLen entryPc base N n lo : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hslot : 0 < fp.slotCount)
    (hloMem : lo ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hloText : lo < fp.slotCount)
    (hloMin : ∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      pc < fp.slotCount → lo ≤ pc)
    (hlastMem : fp.slotCount - 1
      ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog)) :
    SerEntrySliceGuardCondition fp imageLen
        entryPc base N n entries ix prog
      ↔ SliceGuardShape fp lo base N := by
  constructor
  · intro hcond
    obtain ⟨hbase, -⟩ :=
      serEntrySliceGuardCondition_span hcond
        hloMem hloText hlastMem (by omega)
    obtain ⟨-, htop⟩ :=
      serEntrySliceGuardCondition_span hcond
        hloMem hloText hlastMem (by omega)
    refine ⟨hbase, htop, fun hend => ?_⟩
    exact hcond.2 (by rw [hend]; exact hlastMem)
      (by omega)
  · rintro ⟨hbase, htop, hguard⟩
    refine ⟨fun pc hpc htext =>
      ⟨Nat.le_trans hbase (hloMin pc hpc htext),
        by omega⟩, ?_⟩
    intro _ htext
    have hend : base + N = fp.slotCount - 1 := by
      omega
    exact hguard hend

/-- The refuted shapes, exactly: a slice
    starting after the trace minimum, ending
    before the last text pc, or ending
    exactly at a guard pc whose decode check
    fails, does not satisfy the named
    condition for such a trace. -/
theorem not_serEntrySliceGuardCondition_of_shape_outside
    {fp : FProg}
    {imageLen entryPc base N n lo : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hslot : 0 < fp.slotCount)
    (hloMem : lo ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hloText : lo < fp.slotCount)
    (hloMin : ∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      pc < fp.slotCount → lo ≤ pc)
    (hlastMem : fp.slotCount - 1
      ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog))
    (hout : lo < base
      ∨ base + N < fp.slotCount - 1
      ∨ (base + N = fp.slotCount - 1
          ∧ guardDecodeOk fp (base + N)
            = false)) :
    ¬ SerEntrySliceGuardCondition fp imageLen
        entryPc base N n entries ix prog := by
  intro hcond
  obtain ⟨hbase, htop, hguard⟩ :=
    (serEntrySliceGuardCondition_iff_shape_of_traced_min_last
      hslot hloMem hloText hloMin hlastMem).mp hcond
  rcases hout with h | h | ⟨hend, hfail⟩
  · omega
  · omega
  · rw [hguard hend] at hfail
    exact Bool.noConfusion hfail

/-- A shape inside the characterization gives
    the composed correspondence for the slice,
    including genuinely proper shapes with
    0 < base ≤ lo: under only the standing
    destination bound and serialized-entry
    well-formedness. -/
theorem serEntry_composed_of_sliceGuardShape_of_traced_min_last
    {fp : FProg}
    {imageLen entryPc base N n lo : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hslot : 0 < fp.slotCount)
    (hloMem : lo ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hloText : lo < fp.slotCount)
    (hloMin : ∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      pc < fp.slotCount → lo ≤ pc)
    (hlastMem : fp.slotCount - 1
      ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog))
    (hshape : SliceGuardShape fp lo base N) :
    SerEntryComposed fp imageLen entryPc base N n
      entries ix prog :=
  serEntry_composed_of_sliceGuardCondition
    hbound hWF hcount hix hprog
    ((serEntrySliceGuardCondition_iff_shape_of_traced_min_last
      hslot hloMem hloText hloMin hlastMem).mpr
      hshape)

/-- `BridgeDistance` with the remainder stated
    exactly as the slice shape: under only the
    standing destination bound and
    serialized-entry well-formedness, for a
    trace reaching the last text pc with
    in-text minimum `lo`, the bridge distance
    statement holds for the slice, the named
    guard condition is exactly the shape, and
    the shape gives the composed
    correspondence. Nothing about which `lo`
    an unrun input has is claimed. -/
theorem serEntry_bridge_distance_guard_shape
    {fp : FProg}
    {imageLen entryPc base N n lo : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hslot : 0 < fp.slotCount)
    (hloMem : lo ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hloText : lo < fp.slotCount)
    (hloMin : ∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      pc < fp.slotCount → lo ≤ pc)
    (hlastMem : fp.slotCount - 1
      ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog)) :
    BridgeDistance fp imageLen entryPc base N n
        entries ix prog
      ∧ (SerEntrySliceGuardCondition fp imageLen
            entryPc base N n entries ix prog
          ↔ SliceGuardShape fp lo base N)
      ∧ (SliceGuardShape fp lo base N
          → SerEntryComposed fp imageLen entryPc
              base N n entries ix prog) :=
  ⟨serEntry_bridge_distance hbound hWF hcount
      hix hprog,
    serEntrySliceGuardCondition_iff_shape_of_traced_min_last
      hslot hloMem hloText hloMin hlastMem,
    fun hshape =>
      serEntry_composed_of_sliceGuardShape_of_traced_min_last
        hbound hWF hcount hix hprog hslot hloMem
        hloText hloMin hlastMem hshape⟩


/- The guard condition shrunk to the trace
   span, with no last-pc hypothesis.
   Iteration 56 characterized the condition
   exactly for a trace reaching the last text
   pc, in terms of its in-text minimum `lo`.
   That hypothesis is now dropped: for any
   trace with in-text minimum `lo` and in-text
   maximum `hi` (both traced in the text),
   the condition holds iff the span shape
   `SliceGuardSpanShape fp lo hi base N`
   holds: base ≤ lo, hi ≤ base + N, and if
   base + N is exactly `hi` the guard decode
   check at `hi` passes
   (`serEntrySliceGuardCondition_iff_spanShape_
   of_traced_min_max`). The guard clause needs
   no separate trace-membership hypothesis:
   under the span, base + N ≥ hi, so either
   base + N = hi, where the check is stated,
   or base + N > hi, where the guard pc
   cannot be traced in the text at all (it
   would exceed the maximum), so the clause
   is vacuous. Iteration 56 is the case
   hi = slotCount - 1 exactly
   (`sliceGuardSpanShape_last_iff_
   sliceGuardShape`), and a trace with no
   in-text pc at all satisfies the condition
   for every slice
   (`serEntrySliceGuardCondition_of_no_
   inText_traced`), so the span shape and
   the empty case together cover every trace:
   what remains for an input not run is only
   its span (lo, hi), or emptiness, neither
   of which is claimed here. The shape is a
   decidable boolean (`sliceGuardSpanShapeOk`,
   exact by `sliceGuardSpanShapeOk_iff`), so
   concrete Memo spans are kernel decides in
   proof/sbpf_slice_guard_span.py, including
   spans ending at a failing guard pc, where
   ending exactly at `hi` fails but ending
   one past it passes. Composed with the
   standing hypotheses, `BridgeDistance` for
   the slice comes with the span shape as the
   exactly stated remainder
   (`serEntry_bridge_distance_guard_span_
   shape`). The callx register check is still
   discharged only over the decided
   executions, opcode 0xaf at 2985 / 2992 and
   65 of 67 abort sites stay unvisited, and
   whole-program equivalence is not proved.
   This is the model against itself; it does
   not prove the model matches the ELF, the
   interpreter or Agave on any input. -/

/-- The exact span shape the named guard
    condition reduces to for a trace with
    in-text minimum `lo` and maximum `hi`:
    the slice starts at or before `lo`, ends
    at or after `hi`, and if it ends exactly
    at `hi` the guard decode check there
    passes. No hypothesis that the trace
    reaches the last text pc. -/
def SliceGuardSpanShape (fp : FProg)
    (lo hi base N : Nat) : Prop :=
  base ≤ lo
    ∧ hi ≤ base + N
    ∧ (base + N = hi
        → guardDecodeOk fp hi = true)

/-- The span shape as a decidable boolean,
    for kernel decides over a concrete
    program. -/
def sliceGuardSpanShapeOk (fp : FProg)
    (lo hi base N : Nat) : Bool :=
  decide (base ≤ lo)
    && decide (hi ≤ base + N)
    && decide (base + N = hi
        → guardDecodeOk fp hi = true)

/-- The boolean is exact for the span shape:
    no weaker or stronger remainder is hidden
    in the boolean form. -/
theorem sliceGuardSpanShapeOk_iff {fp : FProg}
    {lo hi base N : Nat} :
    sliceGuardSpanShapeOk fp lo hi base N = true
      ↔ SliceGuardSpanShape fp lo hi base N := by
  unfold sliceGuardSpanShapeOk
    SliceGuardSpanShape
  simp only [Bool.and_eq_true, decide_eq_true_eq,
    and_assoc]

/-- Exact characterization with no last-pc
    hypothesis: for a serialized entry whose
    trace has in-text minimum `lo` and in-text
    maximum `hi` (each traced in the text, and
    bounding every traced in-text pc), the
    named guard condition holds iff the span
    shape holds. In particular a slice ending
    strictly past `hi` needs no guard decode
    check at all, and a slice ending exactly
    at `hi` needs exactly that check. -/
theorem serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
    {fp : FProg}
    {imageLen entryPc base N n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hloMem : lo ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hloText : lo < fp.slotCount)
    (hloMin : ∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      pc < fp.slotCount → lo ≤ pc)
    (hhiMem : hi ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hhiText : hi < fp.slotCount)
    (hhiMax : ∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      pc < fp.slotCount → pc ≤ hi) :
    SerEntrySliceGuardCondition fp imageLen
        entryPc base N n entries ix prog
      ↔ SliceGuardSpanShape fp lo hi base N := by
  constructor
  · intro hcond
    obtain ⟨hbase, htop⟩ :=
      serEntrySliceGuardCondition_span hcond
        hloMem hloText hhiMem hhiText
    refine ⟨hbase, htop, fun hend => ?_⟩
    have hok := hcond.2
      (by rw [hend]; exact hhiMem)
      (by rw [hend]; exact hhiText)
    rw [hend] at hok
    exact hok
  · rintro ⟨hbase, htop, hguard⟩
    refine ⟨fun pc hpc htext =>
      ⟨Nat.le_trans hbase (hloMin pc hpc htext),
        Nat.le_trans (hhiMax pc hpc htext)
          htop⟩, ?_⟩
    intro hmem htext
    by_cases hend : base + N = hi
    · rw [hend]
      exact hguard hend
    · have hle := hhiMax (base + N) hmem htext
      omega

/-- The refuted span shapes, exactly: a slice
    starting after the trace minimum, ending
    before the trace maximum, or ending
    exactly at a maximum whose guard decode
    check fails, does not satisfy the named
    condition for such a trace. -/
theorem not_serEntrySliceGuardCondition_of_spanShape_outside
    {fp : FProg}
    {imageLen entryPc base N n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hloMem : lo ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hloText : lo < fp.slotCount)
    (hloMin : ∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      pc < fp.slotCount → lo ≤ pc)
    (hhiMem : hi ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hhiText : hi < fp.slotCount)
    (hhiMax : ∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      pc < fp.slotCount → pc ≤ hi)
    (hout : lo < base
      ∨ base + N < hi
      ∨ (base + N = hi
          ∧ guardDecodeOk fp hi = false)) :
    ¬ SerEntrySliceGuardCondition fp imageLen
        entryPc base N n entries ix prog := by
  intro hcond
  obtain ⟨hbase, htop, hguard⟩ :=
    (serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
      hloMem hloText hloMin hhiMem hhiText
      hhiMax).mp hcond
  rcases hout with h | h | ⟨hend, hfail⟩
  · omega
  · omega
  · rw [hguard hend] at hfail
    exact Bool.noConfusion hfail

/-- A span shape inside the characterization
    gives the composed correspondence for the
    slice, including genuinely proper shapes
    with 0 < base ≤ lo and hi < base + N below
    the last text pc: under only the standing
    destination bound and serialized-entry
    well-formedness. -/
theorem serEntry_composed_of_sliceGuardSpanShape_of_traced_min_max
    {fp : FProg}
    {imageLen entryPc base N n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hloMem : lo ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hloText : lo < fp.slotCount)
    (hloMin : ∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      pc < fp.slotCount → lo ≤ pc)
    (hhiMem : hi ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hhiText : hi < fp.slotCount)
    (hhiMax : ∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      pc < fp.slotCount → pc ≤ hi)
    (hshape : SliceGuardSpanShape fp lo hi
      base N) :
    SerEntryComposed fp imageLen entryPc base N n
      entries ix prog :=
  serEntry_composed_of_sliceGuardCondition
    hbound hWF hcount hix hprog
    ((serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
      hloMem hloText hloMin hhiMem hhiText
      hhiMax).mpr hshape)

/-- `BridgeDistance` with the remainder stated
    exactly as the span shape: under only the
    standing destination bound and
    serialized-entry well-formedness, for a
    trace with in-text minimum `lo` and
    maximum `hi`, the bridge distance
    statement holds for the slice, the named
    guard condition is exactly the span shape,
    and the span shape gives the composed
    correspondence. Nothing about which span
    an unrun input has is claimed. -/
theorem serEntry_bridge_distance_guard_span_shape
    {fp : FProg}
    {imageLen entryPc base N n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hloMem : lo ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hloText : lo < fp.slotCount)
    (hloMin : ∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      pc < fp.slotCount → lo ≤ pc)
    (hhiMem : hi ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog))
    (hhiText : hi < fp.slotCount)
    (hhiMax : ∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      pc < fp.slotCount → pc ≤ hi) :
    BridgeDistance fp imageLen entryPc base N n
        entries ix prog
      ∧ (SerEntrySliceGuardCondition fp imageLen
            entryPc base N n entries ix prog
          ↔ SliceGuardSpanShape fp lo hi base N)
      ∧ (SliceGuardSpanShape fp lo hi base N
          → SerEntryComposed fp imageLen entryPc
              base N n entries ix prog) :=
  ⟨serEntry_bridge_distance hbound hWF hcount
      hix hprog,
    serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
      hloMem hloText hloMin hhiMem hhiText
      hhiMax,
    fun hshape =>
      serEntry_composed_of_sliceGuardSpanShape_of_traced_min_max
        hbound hWF hcount hix hprog hloMem
        hloText hloMin hhiMem hhiText hhiMax
        hshape⟩

/-- The empty-span case: a trace with no
    in-text pc at all satisfies the named
    condition for every slice, since the
    in-text bound is vacuous and a traced
    guard pc is then necessarily out of the
    text. With the span characterization this
    covers every trace; which case an unrun
    input falls in is not claimed. -/
theorem serEntrySliceGuardCondition_of_no_inText_traced
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hempty : ∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      ¬ pc < fp.slotCount) :
    SerEntrySliceGuardCondition fp imageLen
      entryPc base N n entries ix prog :=
  ⟨fun pc hpc htext =>
      absurd htext (hempty pc hpc),
    fun hmem htext =>
      absurd htext (hempty (base + N) hmem)⟩

/-- Iteration 56 recovered exactly: at
    hi = slotCount - 1 the span shape is the
    slice shape of
    `serEntrySliceGuardCondition_iff_shape_of_
    traced_min_last`, no more and no less, so
    dropping the last-pc hypothesis loses
    nothing at the boundary. -/
theorem sliceGuardSpanShape_last_iff_sliceGuardShape
    {fp : FProg} {lo base N : Nat} :
    SliceGuardSpanShape fp lo (fp.slotCount - 1)
        base N
      ↔ SliceGuardShape fp lo base N := by
  unfold SliceGuardSpanShape SliceGuardShape
  constructor
  · rintro ⟨hbase, htop, hguard⟩
    refine ⟨hbase, htop, fun hend => ?_⟩
    rw [hend]
    exact hguard hend
  · rintro ⟨hbase, htop, hguard⟩
    refine ⟨hbase, htop, fun hend => ?_⟩
    have hok := hguard hend
    rw [hend] at hok
    exact hok

/- The span condition with no span supplied.
   Iteration 57 characterized the named guard
   condition exactly once the trace's in-text
   minimum `lo` and maximum `hi` are supplied,
   and separately showed a trace with no in-text
   pc satisfies the condition for every slice.
   This section removes the supplied span: every
   trace either has no in-text pc or has a span
   (its in-text minimum and maximum exist,
   because the trace is a finite list, and they
   are unique), so the named condition is
   exactly the span condition stated below --
   empty, or a span exists and the slice shape
   of iteration 57 holds for it -- with no
   hypothesis on the trace at all
   (`serEntrySliceGuardCondition_iff_
   spanCondition`). Failure is exactly a span
   whose shape fails
   (`not_serEntrySliceGuardCondition_iff_
   span_outside`): there is no third way for the
   condition to fail, and in particular an
   empty-span trace never fails it. Composed
   with the standing hypotheses, `BridgeDistance`
   for the slice comes with that unconditional
   iff and with the span condition giving the
   composed correspondence
   (`serEntry_bridge_distance_guard_span_
   condition`). What remains for an input not
   run is only which span its trace has, or
   emptiness, neither of which is claimed here:
   no theorem here states which pcs a trace
   reaches on inputs not run. The callx register
   check is still discharged only over the
   decided executions, opcode 0xaf at 2985 / 2992
   and 65 of 67 abort sites stay unvisited, and
   whole-program equivalence is not proved.
   This is the model against itself; it does
   not prove the model matches the ELF, the
   interpreter or Agave on any input.
   proof/sbpf_slice_guard_span_condition.py
   kernel-decides the census over one hundred
   forty-nine executions and the concrete
   remainder counts. -/

/-- A finite list of pcs either has no element
    below `bound`, or has a minimum and a
    maximum among its elements below `bound`,
    each attained and bounding every such
    element. This is the existence step that
    lets the span characterization of iteration
    57 apply to every trace without a supplied
    span. -/
theorem list_span_below_or_none
    (bound : Nat) :
    ∀ pcs : List Nat,
      (∀ pc, pc ∈ pcs → ¬ pc < bound)
        ∨ ∃ lo hi,
            lo ∈ pcs ∧ lo < bound
              ∧ (∀ pc, pc ∈ pcs → pc < bound
                  → lo ≤ pc)
              ∧ hi ∈ pcs ∧ hi < bound
              ∧ (∀ pc, pc ∈ pcs → pc < bound
                  → pc ≤ hi) := by
  intro pcs
  induction pcs with
  | nil =>
      exact Or.inl (fun pc hpc => by simp at hpc)
  | cons a rest ih =>
      rcases ih with hempty
        | ⟨lo, hi, hloMem, hloText, hloMin,
            hhiMem, hhiText, hhiMax⟩
      · by_cases ha : a < bound
        · refine Or.inr ⟨a, a, List.mem_cons_self,
            ha, ?_, List.mem_cons_self, ha, ?_⟩
          · intro pc hpc htext
            cases hpc with
            | head => exact Nat.le_refl a
            | tail _ hpc =>
                exact absurd htext (hempty pc hpc)
          · intro pc hpc htext
            cases hpc with
            | head => exact Nat.le_refl a
            | tail _ hpc =>
                exact absurd htext (hempty pc hpc)
        · refine Or.inl (fun pc hpc => ?_)
          cases hpc with
          | head => exact ha
          | tail _ hpc => exact hempty pc hpc
      · by_cases ha : a < bound
        · refine Or.inr ⟨min a lo, max a hi,
            ?_, ?_, ?_, ?_, ?_, ?_⟩
          · rcases Nat.le_total a lo with h | h
            · rw [Nat.min_eq_left h]
              exact List.mem_cons_self
            · rw [Nat.min_eq_right h]
              exact List.mem_cons_of_mem a hloMem
          · rcases Nat.le_total a lo with h | h
            · rw [Nat.min_eq_left h]; exact ha
            · rw [Nat.min_eq_right h]; exact hloText
          · intro pc hpc htext
            cases hpc with
            | head => exact Nat.min_le_left a lo
            | tail _ hpc =>
                exact Nat.le_trans
                  (Nat.min_le_right a lo)
                  (hloMin pc hpc htext)
          · rcases Nat.le_total a hi with h | h
            · rw [Nat.max_eq_right h]
              exact List.mem_cons_of_mem a hhiMem
            · rw [Nat.max_eq_left h]
              exact List.mem_cons_self
          · rcases Nat.le_total a hi with h | h
            · rw [Nat.max_eq_right h]; exact hhiText
            · rw [Nat.max_eq_left h]; exact ha
          · intro pc hpc htext
            cases hpc with
            | head => exact Nat.le_max_left a hi
            | tail _ hpc =>
                exact Nat.le_trans
                  (hhiMax pc hpc htext)
                  (Nat.le_max_right a hi)
        · refine Or.inr ⟨lo, hi,
            List.mem_cons_of_mem a hloMem, hloText,
            ?_, List.mem_cons_of_mem a hhiMem,
            hhiText, ?_⟩
          · intro pc hpc htext
            cases hpc with
            | head => exact absurd htext ha
            | tail _ hpc => exact hloMin pc hpc htext
          · intro pc hpc htext
            cases hpc with
            | head => exact absurd htext ha
            | tail _ hpc => exact hhiMax pc hpc htext

/-- The trace span, named: `lo` and `hi` are
    traced in the text and bound every traced
    in-text pc from below and above. These are
    exactly the hypotheses iteration 57 asked
    to be supplied. -/
def SerEntryTraceSpan (fp : FProg)
    (imageLen entryPc n : Nat)
    (entries : List SerEntry) (ix prog : List Nat)
    (lo hi : Nat) : Prop :=
  lo ∈ traceFuel (absProg fp) n
      (serAbsEntry imageLen entryPc entries ix
        prog)
    ∧ lo < fp.slotCount
    ∧ (∀ pc, pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
        pc < fp.slotCount → lo ≤ pc)
    ∧ hi ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog)
    ∧ hi < fp.slotCount
    ∧ (∀ pc, pc ∈ traceFuel (absProg fp) n
          (serAbsEntry imageLen entryPc entries ix
            prog) →
        pc < fp.slotCount → pc ≤ hi)

/-- Every trace is covered: either it has no
    in-text pc, or it has a span. No hypothesis
    on the trace, the entry or the fuel. -/
theorem serEntryTraceSpan_exists_or_no_inText
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat} :
    (∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      ¬ pc < fp.slotCount)
      ∨ ∃ lo hi, SerEntryTraceSpan fp imageLen
          entryPc n entries ix prog lo hi :=
  match list_span_below_or_none fp.slotCount
      (traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog)) with
  | Or.inl hempty => Or.inl hempty
  | Or.inr ⟨lo, hi, hspan⟩ => Or.inr ⟨lo, hi, hspan⟩

/-- The span is unique when it exists: two spans
    of one trace agree in both endpoints, so
    "the span" of a nonempty trace is exact, not
    a choice. -/
theorem serEntryTraceSpan_unique
    {fp : FProg}
    {imageLen entryPc n lo hi lo' hi' : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (h : SerEntryTraceSpan fp imageLen entryPc n
      entries ix prog lo hi)
    (h' : SerEntryTraceSpan fp imageLen entryPc n
      entries ix prog lo' hi') :
    lo = lo' ∧ hi = hi' :=
  ⟨Nat.le_antisymm
      (h.2.2.1 lo' h'.1 h'.2.1)
      (h'.2.2.1 lo h.1 h.2.1),
    Nat.le_antisymm
      (h'.2.2.2.2.2 hi h.2.2.2.1 h.2.2.2.2.1)
      (h.2.2.2.2.2 hi' h'.2.2.2.1 h'.2.2.2.2.1)⟩

/-- The span condition, named: the trace has no
    in-text pc, or it has a span and the slice
    shape of iteration 57 holds for that span.
    By uniqueness the existential does not hide
    a choice of span. -/
def SerEntrySliceGuardSpanCondition (fp : FProg)
    (imageLen entryPc base N n : Nat)
    (entries : List SerEntry) (ix prog : List Nat) :
    Prop :=
  (∀ pc, pc ∈ traceFuel (absProg fp) n
        (serAbsEntry imageLen entryPc entries ix
          prog) →
      ¬ pc < fp.slotCount)
    ∨ ∃ lo hi,
        SerEntryTraceSpan fp imageLen entryPc n
            entries ix prog lo hi
          ∧ SliceGuardSpanShape fp lo hi base N

/-- The unconditional characterization: for
    every serialized entry, fuel and slice, with
    no span supplied and no hypothesis on the
    trace, the named guard condition holds iff
    the span condition holds. Iteration 57 is
    the second branch with its span supplied;
    the empty-span theorem is the first. -/
theorem serEntrySliceGuardCondition_iff_spanCondition
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat} :
    SerEntrySliceGuardCondition fp imageLen
        entryPc base N n entries ix prog
      ↔ SerEntrySliceGuardSpanCondition fp
          imageLen entryPc base N n entries ix
          prog := by
  constructor
  · intro hcond
    rcases serEntryTraceSpan_exists_or_no_inText
        (fp := fp) (imageLen := imageLen)
        (entryPc := entryPc) (n := n)
        (entries := entries) (ix := ix)
        (prog := prog) with hempty | ⟨lo, hi, hspan⟩
    · exact Or.inl hempty
    · obtain ⟨hloMem, hloText, hloMin, hhiMem,
          hhiText, hhiMax⟩ := hspan
      exact Or.inr ⟨lo, hi,
        ⟨hloMem, hloText, hloMin, hhiMem, hhiText,
          hhiMax⟩,
        (serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
          hloMem hloText hloMin hhiMem hhiText
          hhiMax).mp hcond⟩
  · rintro (hempty | ⟨lo, hi, hspan, hshape⟩)
    · exact serEntrySliceGuardCondition_of_no_inText_traced
        hempty
    · obtain ⟨hloMem, hloText, hloMin, hhiMem,
          hhiText, hhiMax⟩ := hspan
      exact (serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
        hloMem hloText hloMin hhiMem hhiText
        hhiMax).mpr hshape

/-- Failure, exactly, with no span supplied: the
    named condition fails iff the trace has a
    span and the slice shape fails for that span
    (starting after its minimum, ending before
    its maximum, or ending exactly at a maximum
    whose guard decode check fails). An
    empty-span trace is never a failure. -/
theorem not_serEntrySliceGuardCondition_iff_span_outside
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat} :
    ¬ SerEntrySliceGuardCondition fp imageLen
        entryPc base N n entries ix prog
      ↔ ∃ lo hi,
          SerEntryTraceSpan fp imageLen entryPc n
              entries ix prog lo hi
            ∧ (lo < base
              ∨ base + N < hi
              ∨ (base + N = hi
                  ∧ guardDecodeOk fp hi = false)) := by
  constructor
  · intro hfail
    rcases serEntryTraceSpan_exists_or_no_inText
        (fp := fp) (imageLen := imageLen)
        (entryPc := entryPc) (n := n)
        (entries := entries) (ix := ix)
        (prog := prog) with hempty | ⟨lo, hi, hspan⟩
    · exact absurd
        (serEntrySliceGuardCondition_of_no_inText_traced
          hempty) hfail
    · obtain ⟨hloMem, hloText, hloMin, hhiMem,
          hhiText, hhiMax⟩ := hspan
      have hshape : ¬ SliceGuardSpanShape fp lo hi
          base N := by
        intro hshape
        exact hfail
          ((serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
            hloMem hloText hloMin hhiMem hhiText
            hhiMax).mpr hshape)
      refine ⟨lo, hi,
        ⟨hloMem, hloText, hloMin, hhiMem, hhiText,
          hhiMax⟩, ?_⟩
      by_cases hbase : lo < base
      · exact Or.inl hbase
      · by_cases htop : base + N < hi
        · exact Or.inr (Or.inl htop)
        · by_cases hend : base + N = hi
          · refine Or.inr (Or.inr ⟨hend, ?_⟩)
            cases hok : guardDecodeOk fp hi with
            | false => rfl
            | true =>
                exact absurd ⟨by omega, by omega,
                  fun _ => hok⟩ hshape
          · exact absurd ⟨by omega, by omega,
              fun h => absurd h hend⟩ hshape
  · rintro ⟨lo, hi, hspan, hout⟩
    obtain ⟨hloMem, hloText, hloMin, hhiMem,
        hhiText, hhiMax⟩ := hspan
    exact not_serEntrySliceGuardCondition_of_spanShape_outside
      hloMem hloText hloMin hhiMem hhiText hhiMax
      hout

/-- The span condition gives the composed
    correspondence for the slice, under only the
    standing destination bound and
    serialized-entry well-formedness, with no
    span supplied by the caller. -/
theorem serEntry_composed_of_sliceGuardSpanCondition
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hspanCond : SerEntrySliceGuardSpanCondition
      fp imageLen entryPc base N n entries ix
      prog) :
    SerEntryComposed fp imageLen entryPc base N n
      entries ix prog :=
  serEntry_composed_of_sliceGuardCondition
    hbound hWF hcount hix hprog
    (serEntrySliceGuardCondition_iff_spanCondition.mpr
      hspanCond)

/-- `BridgeDistance` with the remainder stated
    exactly and unconditionally: under only the
    standing destination bound and
    well-formedness, for every slice and fuel,
    the bridge distance statement holds, the
    named guard condition is exactly the span
    condition (empty trace, or a span whose
    shape holds), the span condition gives the
    composed correspondence, and failure of the
    named condition is exactly a span whose
    shape fails. No span, minimum, maximum or
    last-pc hypothesis is supplied or assumed;
    which span an unrun input has is not
    claimed. -/
theorem serEntry_bridge_distance_guard_span_condition
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    BridgeDistance fp imageLen entryPc base N n
        entries ix prog
      ∧ (SerEntrySliceGuardCondition fp imageLen
            entryPc base N n entries ix prog
          ↔ SerEntrySliceGuardSpanCondition fp
              imageLen entryPc base N n entries ix
              prog)
      ∧ (SerEntrySliceGuardSpanCondition fp
            imageLen entryPc base N n entries ix
            prog
          → SerEntryComposed fp imageLen entryPc
              base N n entries ix prog)
      ∧ (¬ SerEntrySliceGuardCondition fp
            imageLen entryPc base N n entries ix
            prog
          ↔ ∃ lo hi,
              SerEntryTraceSpan fp imageLen entryPc
                  n entries ix prog lo hi
                ∧ (lo < base
                  ∨ base + N < hi
                  ∨ (base + N = hi
                      ∧ guardDecodeOk fp hi
                          = false))) :=
  ⟨serEntry_bridge_distance hbound hWF hcount
      hix hprog,
    serEntrySliceGuardCondition_iff_spanCondition,
    fun hspanCond =>
      serEntry_composed_of_sliceGuardSpanCondition
        hbound hWF hcount hix hprog hspanCond,
    not_serEntrySliceGuardCondition_iff_span_outside⟩

/- The remaining condition shrunk in fuel.
   Iteration 58 characterized the named guard
   condition exactly by the trace span, with no
   span supplied, but left which span an unrun
   input has. This section shrinks what has to
   be known about that span across fuel: the
   trace only grows with fuel
   (`mem_traceFuel_of_le_fuel`, from trace
   prefix monotonicity), so the named condition
   is antitone in fuel -- holding at a larger
   fuel gives it at every smaller fuel, and
   failing at any fuel gives failure at every
   larger fuel, so a failure is witnessed at a
   finite fuel and never heals
   (`serEntrySliceGuardCondition_antitone_fuel`,
   `not_serEntrySliceGuardCondition_of_le_fuel`).
   The span itself only widens with fuel: a
   later span starts at or before an earlier
   span's minimum and ends at or after its
   maximum (`serEntryTraceSpan_widen_of_le_fuel`).
   Once the execution has halted or faulted
   within `m` fuel, extra fuel changes neither
   the named condition nor the span condition
   (`serEntrySliceGuardCondition_terminal_stable`,
   `serEntrySliceGuardSpanCondition_terminal_stable`),
   so for a terminating input checking the
   terminal fuel decides every larger fuel, and
   discharging the condition at any larger fuel
   gives the composed correspondence at every
   smaller fuel
   (`serEntry_composed_of_sliceGuardCondition_at_larger_fuel`).
   Composed with the standing hypotheses,
   `BridgeDistance` for the slice comes with
   that fuel behaviour as the exactly stated
   remainder (`serEntry_bridge_distance_guard_fuel`).
   What remains for an input not run is only
   its span at the fuel in question (or at its
   terminal fuel, when it terminates), neither
   of which is claimed here: no theorem here
   states which pcs a trace reaches on inputs
   not run, or that an unrun input terminates.
   The callx register check is still discharged
   only over the decided executions, opcode
   0xaf at 2985 / 2992 and 65 of 67 abort sites
   stay unvisited, unvisited does not mean
   unreachable, and whole-program equivalence
   is not proved. This is the model against
   itself; it does not prove the model matches
   the ELF, the interpreter or Agave on any
   input. proof/sbpf_slice_guard_fuel.py
   kernel-decides the census over one hundred
   fifty-two executions and the concrete
   remainder counts. -/

/-- A pc traced within `m` fuel is traced
    within every larger fuel: the fuel-`m`
    trace is a prefix of the larger trace. -/
theorem mem_traceFuel_of_le_fuel {prog : Prog}
    {m n pc : Nat} {s : State} (hmn : m ≤ n)
    (hmem : pc ∈ traceFuel prog m s) :
    pc ∈ traceFuel prog n s := by
  obtain ⟨suffix, hsuffix⟩ :=
    traceFuel_prefix_of_le hmn s
  rw [hsuffix]
  exact List.mem_append_left suffix hmem

/-- The named guard condition is antitone in
    fuel: holding at fuel `n`, it holds at
    every smaller fuel, since every pc traced
    there is traced at `n` too. Discharging
    the condition once at a larger fuel
    discharges it at all smaller fuels. -/
theorem serEntrySliceGuardCondition_antitone_fuel
    {fp : FProg}
    {imageLen entryPc base N m n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hmn : m ≤ n)
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix prog) :
    SerEntrySliceGuardCondition fp imageLen
      entryPc base N m entries ix prog :=
  ⟨fun pc hpc htext =>
      hcond.1 pc (mem_traceFuel_of_le_fuel hmn hpc)
        htext,
    fun hmem htext =>
      hcond.2 (mem_traceFuel_of_le_fuel hmn hmem)
        htext⟩

/-- Failure of the named condition persists:
    failing at fuel `m`, it fails at every
    larger fuel. A failure is therefore
    witnessed at a finite fuel and no amount
    of extra fuel heals it; equivalently the
    condition at the largest fuel in question
    is the only one that has to be checked. -/
theorem not_serEntrySliceGuardCondition_of_le_fuel
    {fp : FProg}
    {imageLen entryPc base N m n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hmn : m ≤ n)
    (hfail : ¬ SerEntrySliceGuardCondition fp
      imageLen entryPc base N m entries ix prog) :
    ¬ SerEntrySliceGuardCondition fp imageLen
      entryPc base N n entries ix prog :=
  fun hcond =>
    hfail
      (serEntrySliceGuardCondition_antitone_fuel
        hmn hcond)

/-- The trace span only widens with fuel: a
    span at a larger fuel starts at or before
    an earlier span's minimum and ends at or
    after its maximum, since the earlier
    endpoints are still traced later. -/
theorem serEntryTraceSpan_widen_of_le_fuel
    {fp : FProg}
    {imageLen entryPc m n lo hi lo' hi' : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hmn : m ≤ n)
    (h : SerEntryTraceSpan fp imageLen entryPc m
      entries ix prog lo hi)
    (h' : SerEntryTraceSpan fp imageLen entryPc n
      entries ix prog lo' hi') :
    lo' ≤ lo ∧ hi ≤ hi' :=
  ⟨h'.2.2.1 lo (mem_traceFuel_of_le_fuel hmn h.1)
      h.2.1,
    h'.2.2.2.2.2 hi
      (mem_traceFuel_of_le_fuel hmn h.2.2.2.1)
      h.2.2.2.2.1⟩

/-- Terminal stability of the named condition:
    once the execution has halted or faulted
    within `m` fuel, the condition at `m + k`
    is exactly the condition at `m`, for every
    extra fuel `k`. Checking the terminal fuel
    decides every larger fuel. -/
theorem serEntrySliceGuardCondition_terminal_stable
    {fp : FProg}
    {imageLen entryPc base N m k : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hterm : outcomeClass
        (runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog)) ≠ .running) :
    SerEntrySliceGuardCondition fp imageLen
        entryPc base N (m + k) entries ix prog
      ↔ SerEntrySliceGuardCondition fp imageLen
          entryPc base N m entries ix prog := by
  unfold SerEntrySliceGuardCondition
    SerEntryInTextBound
  rw [traceFuel_append_terminal m k _ hterm]

/-- Terminal stability of the span condition
    of iteration 58, the same way: after a
    halt or fault within `m` fuel, extra fuel
    changes neither the trace nor its span
    condition. -/
theorem serEntrySliceGuardSpanCondition_terminal_stable
    {fp : FProg}
    {imageLen entryPc base N m k : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hterm : outcomeClass
        (runFuel (absProg fp) m
          (serAbsEntry imageLen entryPc entries ix
            prog)) ≠ .running) :
    SerEntrySliceGuardSpanCondition fp imageLen
        entryPc base N (m + k) entries ix prog
      ↔ SerEntrySliceGuardSpanCondition fp
          imageLen entryPc base N m entries ix
          prog := by
  unfold SerEntrySliceGuardSpanCondition
    SerEntryTraceSpan
  rw [traceFuel_append_terminal m k _ hterm]

/-- Discharging the named condition at a
    larger fuel gives the composed
    correspondence at every smaller fuel,
    under only the standing destination bound
    and serialized-entry well-formedness. -/
theorem serEntry_composed_of_sliceGuardCondition_at_larger_fuel
    {fp : FProg}
    {imageLen entryPc base N m n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hmn : m ≤ n)
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix prog) :
    SerEntryComposed fp imageLen entryPc base N m
      entries ix prog :=
  serEntry_composed_of_sliceGuardCondition
    hbound hWF hcount hix hprog
    (serEntrySliceGuardCondition_antitone_fuel
      hmn hcond)

/-- `BridgeDistance` with the remainder stated
    exactly in fuel: under only the standing
    destination bound and well-formedness, for
    every slice and fuel, the bridge distance
    statement holds, the named condition at
    that fuel gives the condition and the
    composed correspondence at every smaller
    fuel, failure at any smaller fuel gives
    failure at that fuel, spans only widen
    with fuel, and after a halt or fault the
    condition is stable under extra fuel.
    Which span an unrun input has, and whether
    it terminates, is not claimed. -/
theorem serEntry_bridge_distance_guard_fuel
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    BridgeDistance fp imageLen entryPc base N n
        entries ix prog
      ∧ (SerEntrySliceGuardCondition fp imageLen
            entryPc base N n entries ix prog
          → ∀ _m, _m ≤ n →
            SerEntrySliceGuardCondition fp
                imageLen entryPc base N _m entries
                ix prog
              ∧ SerEntryComposed fp imageLen
                  entryPc base N _m entries ix prog)
      ∧ (∀ _m, _m ≤ n →
          ¬ SerEntrySliceGuardCondition fp
              imageLen entryPc base N _m entries ix
              prog
            → ¬ SerEntrySliceGuardCondition fp
                imageLen entryPc base N n entries
                ix prog)
      ∧ (∀ _m _lo _hi _lo' _hi', _m ≤ n →
          SerEntryTraceSpan fp imageLen entryPc _m
              entries ix prog _lo _hi
            → SerEntryTraceSpan fp imageLen
                entryPc n entries ix prog _lo' _hi'
            → _lo' ≤ _lo ∧ _hi ≤ _hi')
      ∧ (∀ _m _k,
          outcomeClass
              (runFuel (absProg fp) _m
                (serAbsEntry imageLen entryPc
                  entries ix prog)) ≠ .running
            → (SerEntrySliceGuardCondition fp
                  imageLen entryPc base N (_m + _k)
                  entries ix prog
                ↔ SerEntrySliceGuardCondition fp
                    imageLen entryPc base N _m
                    entries ix prog)) :=
  ⟨serEntry_bridge_distance hbound hWF hcount
      hix hprog,
    fun hcond m hmn =>
      ⟨serEntrySliceGuardCondition_antitone_fuel
          hmn hcond,
        serEntry_composed_of_sliceGuardCondition_at_larger_fuel
          hbound hWF hcount hix hprog hmn hcond⟩,
    fun m hmn hfail =>
      not_serEntrySliceGuardCondition_of_le_fuel
        hmn hfail,
    fun m lo hi lo' hi' hmn h h' =>
      serEntryTraceSpan_widen_of_le_fuel hmn h h',
    fun m k hterm =>
      serEntrySliceGuardCondition_terminal_stable
        hterm⟩


/- The named guard condition under slice
   widening, composed into `BridgeDistance`.
   Iteration 59 shrank what must be known
   across fuel; this section shrinks it across
   slices. The condition is monotone under
   widening the slice interval: lowering the
   base or raising the end preserves it
   outright (`serEntrySliceGuardCondition_
   mono_widen`). The guard clause is the only
   apparent obstruction, and it is not one: a
   new guard pc that is traced in the text
   already lies at or below the old end by
   the old in-text bound and at or above it
   by widening, so it is the old guard pc,
   whose decode check the old condition
   already gives. Failure therefore persists
   under shrinking
   (`not_serEntrySliceGuardCondition_of_
   not_widen`): a slice that fails fails for
   every narrower slice, so checking the
   widest slice in question is the weakest
   check and checking a narrower one is
   stronger than needed. Extending the end
   alone and lowering the base at the same
   end are the two one-sided forms. The
   satisfying slices are also closed under
   interval hull and under nonempty interval
   intersection: the hull widens either
   slice, and at an intersection endpoint,
   which is one slice's endpoint, that
   slice's guard clause applies, while the
   bound holds in both intervals. The span
   condition of iteration 58 inherits the
   widening monotonicity through its exact
   iff, and widening composes with the fuel
   antitonicity of iteration 59: the
   condition at a larger fuel for a narrower
   slice gives it at every smaller fuel for
   every wider slice. Discharging the
   condition for any narrower slice therefore
   gives the composed correspondence for
   every wider slice
   (`serEntry_composed_of_sliceGuardCondition_
   widen`), and `BridgeDistance` for the slice
   comes with that behaviour as the exactly
   stated remainder
   (`serEntry_bridge_distance_guard_widen`).
   What remains for an input not run is
   still its trace span: widening says which
   slices work once one does, not which span
   an unrun input has, and the converse is
   false in general, a wider slice can hold
   where a narrower one fails (the proper
   span ending at the failing guard pc 323
   of the earlier legs). The callx register
   check is still discharged only over the
   decided executions, opcode 0xaf at 2985 /
   2992 and 65 of 67 abort sites stay
   unvisited, unvisited does not mean
   unreachable, and whole-program equivalence
   is not proved. This is the model against
   itself; it does not prove the model
   matches the ELF, the interpreter or Agave
   on any input.
   proof/sbpf_slice_guard_widen.py
   kernel-decides the census over
   one hundred fifty-five executions and the
   concrete remainder counts. -/

/-- The named guard condition is monotone
    under slice widening: lowering the base
    and raising the end preserves it. A traced
    in-text new guard pc equals the old guard
    pc, by the old in-text bound one way and
    widening the other, so the old guard
    clause already covers it; no extra guard
    hypothesis is needed. -/
theorem serEntrySliceGuardCondition_mono_widen
    {fp : FProg}
    {imageLen entryPc base N base' N' n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbase : base' ≤ base)
    (hend : base + N ≤ base' + N')
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix prog) :
    SerEntrySliceGuardCondition fp imageLen
      entryPc base' N' n entries ix prog :=
  ⟨fun pc hpc htext => by
      obtain ⟨hlo, hhi⟩ :=
        hcond.1 pc hpc htext
      exact ⟨by omega, by omega⟩,
    fun hmem htext => by
      obtain ⟨-, hle⟩ :=
        hcond.1 (base' + N') hmem htext
      have heq : base' + N' = base + N := by
        omega
      rw [heq] at hmem htext ⊢
      exact hcond.2 hmem htext⟩

/-- Failure persists under shrinking: if the
    condition fails for a wider slice it fails
    for every narrower slice inside it, by
    widening monotonicity contraposed. A
    failure at the widest slice in question
    therefore refutes every narrower one, and
    no narrower check can succeed where the
    wider one failed. -/
theorem not_serEntrySliceGuardCondition_of_not_widen
    {fp : FProg}
    {imageLen entryPc base N base' N' n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbase : base' ≤ base)
    (hend : base + N ≤ base' + N')
    (hfail : ¬ SerEntrySliceGuardCondition fp
      imageLen entryPc base' N' n entries ix
        prog) :
    ¬ SerEntrySliceGuardCondition fp imageLen
      entryPc base N n entries ix prog :=
  fun hcond =>
    hfail
      (serEntrySliceGuardCondition_mono_widen
        hbase hend hcond)

/-- Extending the end alone preserves the
    condition: same base, larger `N`. -/
theorem serEntrySliceGuardCondition_extend_end
    {fp : FProg}
    {imageLen entryPc base N N' n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hN : N ≤ N')
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix prog) :
    SerEntrySliceGuardCondition fp imageLen
      entryPc base N' n entries ix prog :=
  serEntrySliceGuardCondition_mono_widen
    (Nat.le_refl base) (by omega) hcond

/-- Lowering the base at the same end
    preserves the condition: the guard pc
    does not move, and the bound only loosens
    below. -/
theorem serEntrySliceGuardCondition_lower_base_same_end
    {fp : FProg}
    {imageLen entryPc base N base' N' n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbase : base' ≤ base)
    (hend : base' + N' = base + N)
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix prog) :
    SerEntrySliceGuardCondition fp imageLen
      entryPc base' N' n entries ix prog :=
  serEntrySliceGuardCondition_mono_widen
    hbase (by omega) hcond

/-- The satisfying slices are closed under
    interval hull: if the condition holds for
    two slices it holds for the smallest
    interval containing both, since the hull
    widens each of them. -/
theorem serEntrySliceGuardCondition_hull
    {fp : FProg}
    {imageLen entryPc base N base2 N2 n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix prog)
    (hcond2 : SerEntrySliceGuardCondition fp
      imageLen entryPc base2 N2 n entries ix
        prog) :
    SerEntrySliceGuardCondition fp imageLen
      entryPc (min base base2)
      (max (base + N) (base2 + N2)
        - min base base2)
      n entries ix prog :=
  serEntrySliceGuardCondition_mono_widen
    (Nat.min_le_left base base2) (by omega)
    hcond

/-- The satisfying slices are closed under
    nonempty interval intersection: if the
    condition holds for two slices whose
    intervals overlap, it holds for the
    overlap. The bound holds in both
    intervals, and the overlap endpoint is
    one slice's endpoint, whose guard clause
    applies there. -/
theorem serEntrySliceGuardCondition_inter
    {fp : FProg}
    {imageLen entryPc base N base2 N2 n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hoverlap : max base base2
      ≤ min (base + N) (base2 + N2))
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix prog)
    (hcond2 : SerEntrySliceGuardCondition fp
      imageLen entryPc base2 N2 n entries ix
        prog) :
    SerEntrySliceGuardCondition fp imageLen
      entryPc (max base base2)
      (min (base + N) (base2 + N2)
        - max base base2)
      n entries ix prog := by
  refine ⟨fun pc hpc htext => by
      obtain ⟨hlo, hhi⟩ :=
        hcond.1 pc hpc htext
      obtain ⟨hlo2, hhi2⟩ :=
        hcond2.1 pc hpc htext
      exact ⟨by omega, by omega⟩, ?_⟩
  intro hmem htext
  have hE : max base base2
      + (min (base + N) (base2 + N2)
        - max base base2)
      = min (base + N) (base2 + N2) := by omega
  rw [hE] at hmem htext ⊢
  rcases Nat.le_total (base + N) (base2 + N2)
    with h | h
  · rw [Nat.min_eq_left h] at hmem htext ⊢
    exact hcond.2 hmem htext
  · rw [Nat.min_eq_right h] at hmem htext ⊢
    exact hcond2.2 hmem htext

/-- The span condition of iteration 58 is
    monotone under slice widening too,
    through its exact iff with the named
    condition. -/
theorem serEntrySliceGuardSpanCondition_mono_widen
    {fp : FProg}
    {imageLen entryPc base N base' N' n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbase : base' ≤ base)
    (hend : base + N ≤ base' + N')
    (hcond : SerEntrySliceGuardSpanCondition fp
      imageLen entryPc base N n entries ix
        prog) :
    SerEntrySliceGuardSpanCondition fp
      imageLen entryPc base' N' n entries ix
        prog :=
  serEntrySliceGuardCondition_iff_spanCondition.mp
    (serEntrySliceGuardCondition_mono_widen
      hbase hend
      (serEntrySliceGuardCondition_iff_spanCondition.mpr
        hcond))

/-- Widening composes with fuel antitonicity:
    the condition at a larger fuel for a
    narrower slice gives it at every smaller
    fuel for every wider slice. -/
theorem serEntrySliceGuardCondition_of_le_fuel_widen
    {fp : FProg}
    {imageLen entryPc base N base' N' m n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hmn : m ≤ n)
    (hbase : base' ≤ base)
    (hend : base + N ≤ base' + N')
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix prog) :
    SerEntrySliceGuardCondition fp imageLen
      entryPc base' N' m entries ix prog :=
  serEntrySliceGuardCondition_mono_widen
    hbase hend
    (serEntrySliceGuardCondition_antitone_fuel
      hmn hcond)

/-- Discharging the named condition for a
    narrower slice gives the composed
    correspondence for every wider slice,
    under only the standing destination bound
    and serialized-entry well-formedness. -/
theorem serEntry_composed_of_sliceGuardCondition_widen
    {fp : FProg}
    {imageLen entryPc base N base' N' n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hbase : base' ≤ base)
    (hend : base + N ≤ base' + N')
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix prog) :
    SerEntryComposed fp imageLen entryPc base'
      N' n entries ix prog :=
  serEntry_composed_of_sliceGuardCondition
    hbound hWF hcount hix hprog
    (serEntrySliceGuardCondition_mono_widen
      hbase hend hcond)

/-- `BridgeDistance` with the remainder stated
    exactly under widening: under only the
    standing destination bound and
    well-formedness, for every slice, the
    bridge distance statement holds, the
    named condition for that slice gives the
    condition and the composed correspondence
    for every wider slice, failure for a
    wider slice gives failure for this one,
    and the satisfying slices are closed
    under hull and nonempty intersection.
    Which span an unrun input has is not
    claimed. -/
theorem serEntry_bridge_distance_guard_widen
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    BridgeDistance fp imageLen entryPc base N n
        entries ix prog
      ∧ (∀ _base' _N', _base' ≤ base
          → base + N ≤ _base' + _N'
          → SerEntrySliceGuardCondition fp
              imageLen entryPc base N n entries
                ix prog
            → SerEntrySliceGuardCondition fp
                imageLen entryPc _base' _N' n
                  entries ix prog
              ∧ SerEntryComposed fp imageLen
                  entryPc _base' _N' n entries ix
                    prog)
      ∧ (∀ _base' _N', _base' ≤ base
          → base + N ≤ _base' + _N'
          → ¬ SerEntrySliceGuardCondition fp
              imageLen entryPc _base' _N' n
                entries ix prog
            → ¬ SerEntrySliceGuardCondition fp
                imageLen entryPc base N n entries
                  ix prog)
      ∧ (∀ _base2 _N2,
          SerEntrySliceGuardCondition fp
            imageLen entryPc base N n entries ix
              prog
          → SerEntrySliceGuardCondition fp
              imageLen entryPc _base2 _N2 n
                entries ix prog
          → SerEntrySliceGuardCondition fp
              imageLen entryPc (min base _base2)
              (max (base + N) (_base2 + _N2)
                - min base _base2)
              n entries ix prog)
      ∧ (∀ _base2 _N2,
          max base _base2
            ≤ min (base + N) (_base2 + _N2)
          → SerEntrySliceGuardCondition fp
              imageLen entryPc base N n entries ix
                prog
          → SerEntrySliceGuardCondition fp
              imageLen entryPc _base2 _N2 n
                entries ix prog
          → SerEntrySliceGuardCondition fp
              imageLen entryPc (max base _base2)
              (min (base + N) (_base2 + _N2)
                - max base _base2)
              n entries ix prog) :=
  ⟨serEntry_bridge_distance hbound hWF hcount
      hix hprog,
    fun base' N' hbase hend hcond =>
      ⟨serEntrySliceGuardCondition_mono_widen
          hbase hend hcond,
        serEntry_composed_of_sliceGuardCondition_widen
          hbound hWF hcount hix hprog hbase hend
          hcond⟩,
    fun base' N' hbase hend hfail =>
      not_serEntrySliceGuardCondition_of_not_widen
        hbase hend hfail,
    fun base2 N2 hcond hcond2 =>
      serEntrySliceGuardCondition_hull hcond
        hcond2,
    fun base2 N2 hoverlap hcond hcond2 =>
      serEntrySliceGuardCondition_inter hoverlap
        hcond hcond2⟩


/- The extremal slices of the named guard
   condition, composed into `BridgeDistance`.
   Iteration 60 showed the satisfying slices
   are upward closed under widening and closed
   under hull and nonempty intersection. This
   section pins the two ends of that order. At
   the top, the canonical whole-text slice
   (base 0, end `fp.slotCount`) always
   satisfies the condition, with no hypothesis
   on the trace at all: every traced in-text pc
   lies in it, and its guard pc is the slot
   count itself, never in the text, so the
   guard clause is vacuous
   (`serEntrySliceGuardCondition_canonical`).
   The composed correspondence therefore holds
   at the canonical slice under only the
   standing destination bound and
   well-formedness. At the bottom, for a trace
   with span (lo, hi) the slice starting
   exactly at lo and ending one past hi always
   satisfies the condition, and ending exactly
   at hi satisfies it exactly when the guard
   decode check at hi passes; no slice
   starting after lo, ending before hi, or
   ending exactly at hi with a failing guard
   check satisfies it, whatever its other
   endpoint. So the minimal satisfying slices
   are exactly pinned by the span, and the
   canonical slice is the unconditional top.
   What remains for an input not run is still
   its span: these theorems say which slices
   are extremal once the span is known, and
   that one slice always works, not which span
   an unrun input has. The callx register
   check is still discharged only over the
   decided executions, opcode 0xaf at 2985 /
   2992 and 65 of 67 abort sites stay
   unvisited, unvisited does not mean
   unreachable, and whole-program equivalence
   is not proved. This is the model against
   itself; it does not prove the model
   matches the ELF, the interpreter or Agave
   on any input.
   proof/sbpf_slice_guard_extremal.py
   kernel-decides the census over
   one hundred fifty-eight executions and the
   concrete remainder counts. -/

/-- The canonical whole-text slice always
    satisfies the named guard condition, for
    every program, entry and fuel: traced
    in-text pcs lie in [0, slotCount], and the
    guard pc slotCount is never in the text,
    so the guard clause is vacuous. -/
theorem serEntrySliceGuardCondition_canonical
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat} :
    SerEntrySliceGuardCondition fp imageLen
      entryPc 0 fp.slotCount n entries ix prog :=
  ⟨fun pc _hpc htext => ⟨Nat.zero_le pc, by omega⟩,
    fun _hmem htext => by
      simp at htext⟩

/-- The composed correspondence at the
    canonical slice, under only the standing
    destination bound and serialized-entry
    well-formedness: no span, no trace
    hypothesis, no guard check. -/
theorem serEntry_composed_canonical
    {fp : FProg}
    {imageLen entryPc n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    SerEntryComposed fp imageLen entryPc 0
      fp.slotCount n entries ix prog :=
  serEntry_composed_of_sliceGuardCondition
    hbound hWF hcount hix hprog
    serEntrySliceGuardCondition_canonical

/-- The minimal slice past the span maximum
    always satisfies the condition: starting
    exactly at the span minimum lo and ending
    one past the span maximum hi needs no
    guard check. -/
theorem serEntrySliceGuardCondition_of_span_minimal_succ
    {fp : FProg}
    {imageLen entryPc n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi) :
    SerEntrySliceGuardCondition fp imageLen
      entryPc lo (hi - lo + 1) n entries ix
        prog :=
  (serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
    hspan.1 hspan.2.1 hspan.2.2.1 hspan.2.2.2.1
    hspan.2.2.2.2.1 hspan.2.2.2.2.2).mpr
    ⟨Nat.le_refl lo, by
      have hle : lo ≤ hi :=
        hspan.2.2.1 hi hspan.2.2.2.1
          hspan.2.2.2.2.1
      omega, fun hend => by
      have hle : lo ≤ hi :=
        hspan.2.2.1 hi hspan.2.2.2.1
          hspan.2.2.2.2.1
      omega⟩

/-- Ending exactly at the span maximum
    satisfies the condition when the guard
    decode check there passes: the tight
    minimal slice. -/
theorem serEntrySliceGuardCondition_of_span_minimal_of_guardOk
    {fp : FProg}
    {imageLen entryPc n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi)
    (hok : guardDecodeOk fp hi = true) :
    SerEntrySliceGuardCondition fp imageLen
      entryPc lo (hi - lo) n entries ix prog :=
  (serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
    hspan.1 hspan.2.1 hspan.2.2.1 hspan.2.2.2.1
    hspan.2.2.2.2.1 hspan.2.2.2.2.2).mpr
    ⟨Nat.le_refl lo, by
      have hle : lo ≤ hi :=
        hspan.2.2.1 hi hspan.2.2.2.1
          hspan.2.2.2.2.1
      omega, fun _hend => hok⟩

/-- No slice starting after the span minimum
    satisfies the condition, whatever its
    end: lo itself is traced in the text and
    falls below the slice. -/
theorem not_serEntrySliceGuardCondition_base_gt_span_lo
    {fp : FProg}
    {imageLen entryPc base N n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi)
    (hbase : lo < base) :
    ¬ SerEntrySliceGuardCondition fp imageLen
      entryPc base N n entries ix prog :=
  fun hcond =>
    absurd
      ((serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
        hspan.1 hspan.2.1 hspan.2.2.1
        hspan.2.2.2.1 hspan.2.2.2.2.1
        hspan.2.2.2.2.2).mp hcond).1
      (by omega)

/-- No slice ending before the span maximum
    satisfies the condition, whatever its
    base: hi itself is traced in the text and
    falls past the slice end. -/
theorem not_serEntrySliceGuardCondition_end_lt_span_hi
    {fp : FProg}
    {imageLen entryPc base N n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi)
    (hend : base + N < hi) :
    ¬ SerEntrySliceGuardCondition fp imageLen
      entryPc base N n entries ix prog :=
  fun hcond =>
    absurd
      ((serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
        hspan.1 hspan.2.1 hspan.2.2.1
        hspan.2.2.2.1 hspan.2.2.2.2.1
        hspan.2.2.2.2.2).mp hcond).2.1
      (by omega)

/-- No slice ending exactly at the span
    maximum satisfies the condition when the
    guard decode check there fails, whatever
    its base. -/
theorem not_serEntrySliceGuardCondition_end_eq_span_hi_of_guard_fail
    {fp : FProg}
    {imageLen entryPc base N n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi)
    (hend : base + N = hi)
    (hfail : guardDecodeOk fp hi = false) :
    ¬ SerEntrySliceGuardCondition fp imageLen
      entryPc base N n entries ix prog :=
  fun hcond => by
    have hok :=
      ((serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
        hspan.1 hspan.2.1 hspan.2.2.1
        hspan.2.2.2.1 hspan.2.2.2.2.1
        hspan.2.2.2.2.2).mp hcond).2.2 hend
    rw [hfail] at hok
    exact Bool.false_ne_true hok

/-- The composed correspondence at the
    minimal slice past the span maximum,
    under only the standing destination bound
    and well-formedness. -/
theorem serEntry_composed_of_span_minimal_succ
    {fp : FProg}
    {imageLen entryPc n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi) :
    SerEntryComposed fp imageLen entryPc lo
      (hi - lo + 1) n entries ix prog :=
  serEntry_composed_of_sliceGuardCondition
    hbound hWF hcount hix hprog
    (serEntrySliceGuardCondition_of_span_minimal_succ
      hspan)

/-- `BridgeDistance` with the extremal slices
    stated exactly: under only the standing
    destination bound and well-formedness,
    for every slice, the bridge distance
    statement holds, the canonical whole-text
    slice always satisfies the named
    condition and gives the composed
    correspondence there, and for every trace
    span the minimal slice past the maximum
    satisfies the condition and gives the
    composed correspondence, while no slice
    starting after the span minimum, ending
    before the span maximum, or ending
    exactly at a failing-guard maximum
    satisfies it. Which span an unrun input
    has is not claimed. -/
theorem serEntry_bridge_distance_guard_extremal
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    BridgeDistance fp imageLen entryPc base N n
        entries ix prog
      ∧ SerEntrySliceGuardCondition fp imageLen
          entryPc 0 fp.slotCount n entries ix
            prog
      ∧ SerEntryComposed fp imageLen entryPc 0
          fp.slotCount n entries ix prog
      ∧ (∀ lo hi,
          SerEntryTraceSpan fp imageLen entryPc n
              entries ix prog lo hi
            → SerEntrySliceGuardCondition fp
                imageLen entryPc lo (hi - lo + 1)
                n entries ix prog
              ∧ SerEntryComposed fp imageLen
                  entryPc lo (hi - lo + 1) n
                  entries ix prog
              ∧ (∀ _base _N, lo < _base
                  → ¬ SerEntrySliceGuardCondition
                      fp imageLen entryPc _base _N
                      n entries ix prog)
              ∧ (∀ _base _N, _base + _N < hi
                  → ¬ SerEntrySliceGuardCondition
                      fp imageLen entryPc _base _N
                      n entries ix prog)
              ∧ (guardDecodeOk fp hi = false
                  → ∀ _base _N, _base + _N = hi
                    → ¬ SerEntrySliceGuardCondition
                        fp imageLen entryPc _base
                        _N n entries ix prog)) :=
  ⟨serEntry_bridge_distance hbound hWF hcount
      hix hprog,
    serEntrySliceGuardCondition_canonical,
    serEntry_composed_canonical hbound hWF
      hcount hix hprog,
    fun lo hi hspan =>
      ⟨serEntrySliceGuardCondition_of_span_minimal_succ
          hspan,
        serEntry_composed_of_span_minimal_succ
          hbound hWF hcount hix hprog hspan,
        fun base' N' hbase =>
          not_serEntrySliceGuardCondition_base_gt_span_lo
            hspan hbase,
        fun base' N' hend =>
          not_serEntrySliceGuardCondition_end_lt_span_hi
            hspan hend,
        fun hfail base' N' hend =>
          not_serEntrySliceGuardCondition_end_eq_span_hi_of_guard_fail
            hspan hend hfail⟩⟩



/- The minimal satisfying slice of the named
   guard condition, as a decidable check,
   composed into `BridgeDistance`. Iteration
   61 pinned the extremal slices separately:
   from the span minimum `lo` ending one past
   the span maximum `hi` always works, ending
   exactly at `hi` works exactly when the
   guard decode check at `hi` passes, and
   nothing starting after `lo`, ending before
   `hi`, or ending at a failing-guard `hi`
   works. This section joins those into one
   named least slice. Its end is
   `sliceGuardMinimalEnd fp hi`: `hi` itself
   when the guard check there passes, one
   past `hi` when it fails, so the span hull
   `[lo, sliceGuardMinimalEnd fp hi]` is the
   unique least satisfying slice in the
   widening order of iteration 60: it
   satisfies the condition
   (`serEntrySliceGuardCondition_minimal_of_
   span`), every satisfying slice widens it,
   starting at or below `lo` and ending at or
   past its end
   (`serEntrySliceGuardCondition_minimal_le_
   of_span`), and no other slice is least
   (`serEntrySliceGuardCondition_minimal_
   unique_of_span`). Minimality is the
   decidable boolean `sliceGuardIsMinimalOk`,
   exact both as shape-plus-endpoints
   (`sliceGuardIsMinimalOk_iff`) and as
   satisfying-plus-least
   (`sliceGuardIsMinimalOk_iff_condition_
   least_of_span`), and given a span the
   guard condition itself is decidable
   through the span boolean
   (`serEntrySliceGuardCondition_decidable_
   of_span`). The composed correspondence
   holds at the minimal slice under only the
   standing destination bound and
   well-formedness, and `BridgeDistance` for
   the slice comes with the least slice, its
   uniqueness and the decidable check as the
   exactly stated remainder
   (`serEntry_bridge_distance_guard_
   minimal`). What remains for an input not
   run is still its span: these theorems say
   which slice is least once the span is
   known, not which span an unrun input has,
   and the empty-trace case of iteration 57
   has no span and no least slice stated
   here. The callx register check is still
   discharged only over the decided
   executions, opcode 0xaf at 2985 / 2992 and
   65 of 67 abort sites stay unvisited,
   unvisited does not mean unreachable, and
   whole-program equivalence is not proved.
   This is the model against itself; it does
   not prove the model matches the ELF, the
   interpreter or Agave on any input.
   proof/sbpf_slice_guard_minimal.py
   kernel-decides the census over one hundred
   sixty-one executions and the concrete
   remainder counts. -/

/-- The end of the minimal satisfying slice
    for a trace span with maximum `hi`: `hi`
    itself when the guard decode check there
    passes, one past `hi` when it fails. -/
def sliceGuardMinimalEnd (fp : FProg)
    (hi : Nat) : Nat :=
  if guardDecodeOk fp hi = true then hi
  else hi + 1

/-- The width of the minimal satisfying slice
    for a trace span `(lo, hi)`, so the slice
    is base `lo`, width this, end
    `sliceGuardMinimalEnd fp hi` whenever
    `lo ≤ hi`. -/
def sliceGuardMinimalWidth (fp : FProg)
    (lo hi : Nat) : Nat :=
  sliceGuardMinimalEnd fp hi - lo

/-- Minimality as a decidable boolean: the
    span shape holds, the slice starts
    exactly at the span minimum, and it ends
    exactly at the minimal end. -/
def sliceGuardIsMinimalOk (fp : FProg)
    (lo hi base N : Nat) : Bool :=
  sliceGuardSpanShapeOk fp lo hi base N
    && decide (base = lo)
    && decide (base + N
        = sliceGuardMinimalEnd fp hi)

/-- When the guard decode check at `hi`
    passes, the minimal end is `hi` itself:
    the tight slice of iteration 61. -/
theorem sliceGuardMinimalEnd_eq_hi_of_guardOk
    {fp : FProg} {hi : Nat}
    (hok : guardDecodeOk fp hi = true) :
    sliceGuardMinimalEnd fp hi = hi := by
  simp [sliceGuardMinimalEnd, hok]

/-- When the guard decode check at `hi`
    fails, the minimal end is one past `hi`:
    ending exactly at `hi` is refuted, ending
    one past it needs no guard check. -/
theorem sliceGuardMinimalEnd_eq_succ_of_guardFail
    {fp : FProg} {hi : Nat}
    (hfail : guardDecodeOk fp hi = false) :
    sliceGuardMinimalEnd fp hi = hi + 1 := by
  simp [sliceGuardMinimalEnd, hfail]

/-- The minimal end is always `hi` or one
    past `hi`, decided by the guard check
    there and by nothing else. -/
theorem sliceGuardMinimalEnd_cases
    {fp : FProg} {hi : Nat} :
    sliceGuardMinimalEnd fp hi = hi
      ∨ sliceGuardMinimalEnd fp hi = hi + 1 := by
  by_cases hok : guardDecodeOk fp hi = true
  · exact Or.inl
      (sliceGuardMinimalEnd_eq_hi_of_guardOk hok)
  · refine Or.inr ?_
    simp [sliceGuardMinimalEnd, hok]

/-- The minimal end is never before the span
    maximum. -/
theorem hi_le_sliceGuardMinimalEnd
    {fp : FProg} {hi : Nat} :
    hi ≤ sliceGuardMinimalEnd fp hi := by
  rcases sliceGuardMinimalEnd_cases with h | h
  · rw [h]
    exact Nat.le_refl hi
  · rw [h]
    exact Nat.le_succ hi

/-- The minimal slice satisfies the span
    shape: base exactly `lo`, end exactly the
    minimal end, the guard clause discharged
    by the definition of that end. -/
theorem sliceGuardSpanShape_minimal
    {fp : FProg} {lo hi : Nat}
    (hle : lo ≤ hi) :
    SliceGuardSpanShape fp lo hi lo
      (sliceGuardMinimalWidth fp lo hi) := by
  have hend : lo + sliceGuardMinimalWidth fp lo hi
      = sliceGuardMinimalEnd fp hi := by
    have h := hi_le_sliceGuardMinimalEnd
      (fp := fp) (hi := hi)
    show lo + (sliceGuardMinimalEnd fp hi - lo)
        = sliceGuardMinimalEnd fp hi
    omega
  refine ⟨Nat.le_refl lo, by
    rw [hend]
    exact hi_le_sliceGuardMinimalEnd, fun h => ?_⟩
  rw [hend] at h
  by_cases hok : guardDecodeOk fp hi = true
  · exact hok
  · rw [show sliceGuardMinimalEnd fp hi
        = hi + 1 by
      simp [sliceGuardMinimalEnd, hok]] at h
    omega

/-- Every slice satisfying the span shape
    widens the minimal slice: it starts at or
    below `lo` and ends at or past the
    minimal end. Ending exactly at a
    failing-guard `hi` is the only way to end
    before the minimal end, and the shape
    refutes it. -/
theorem sliceGuardSpanShape_minimal_le
    {fp : FProg} {lo hi base N : Nat}
    (hshape : SliceGuardSpanShape fp lo hi
      base N) :
    base ≤ lo
      ∧ sliceGuardMinimalEnd fp hi ≤ base + N := by
  refine ⟨hshape.1, ?_⟩
  by_cases hok : guardDecodeOk fp hi = true
  · rw [sliceGuardMinimalEnd_eq_hi_of_guardOk hok]
    exact hshape.2.1
  · have hne : base + N ≠ hi :=
      fun he => hok (hshape.2.2 he)
    have htop := hshape.2.1
    rw [show sliceGuardMinimalEnd fp hi
        = hi + 1 by
      simp [sliceGuardMinimalEnd, hok]]
    omega

/-- The minimality boolean is exact: it
    passes iff the span shape holds and the
    slice is exactly the span hull, base `lo`
    and end the minimal end. -/
theorem sliceGuardIsMinimalOk_iff
    {fp : FProg} {lo hi base N : Nat} :
    sliceGuardIsMinimalOk fp lo hi base N = true
      ↔ SliceGuardSpanShape fp lo hi base N
        ∧ base = lo
        ∧ base + N
            = sliceGuardMinimalEnd fp hi := by
  simp [sliceGuardIsMinimalOk,
    sliceGuardSpanShapeOk_iff, and_assoc]

/-- The minimal slice satisfies the named
    guard condition for a trace with span
    `(lo, hi)`: the span hull always works,
    with no guard hypothesis supplied. -/
theorem serEntrySliceGuardCondition_minimal_of_span
    {fp : FProg}
    {imageLen entryPc n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi) :
    SerEntrySliceGuardCondition fp imageLen
      entryPc lo (sliceGuardMinimalWidth fp lo hi)
      n entries ix prog := by
  have hle : lo ≤ hi :=
    hspan.2.2.1 hi hspan.2.2.2.1 hspan.2.2.2.2.1
  exact
    (serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
      hspan.1 hspan.2.1 hspan.2.2.1
      hspan.2.2.2.1 hspan.2.2.2.2.1
      hspan.2.2.2.2.2).mpr
      (sliceGuardSpanShape_minimal hle)

/-- Every satisfying slice widens the minimal
    slice: for a trace with span `(lo, hi)`,
    any slice satisfying the named condition
    starts at or below `lo` and ends at or
    past the minimal end. The minimal slice
    is the least satisfying slice in the
    widening order. -/
theorem serEntrySliceGuardCondition_minimal_le_of_span
    {fp : FProg}
    {imageLen entryPc base N n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi)
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix
        prog) :
    base ≤ lo
      ∧ sliceGuardMinimalEnd fp hi ≤ base + N :=
  sliceGuardSpanShape_minimal_le
    ((serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
      hspan.1 hspan.2.1 hspan.2.2.1
      hspan.2.2.2.1 hspan.2.2.2.2.1
      hspan.2.2.2.2.2).mp hcond)

/-- The least satisfying slice is unique: a
    satisfying slice starting at or after
    `lo` and ending at or before the minimal
    end is exactly the span hull. -/
theorem serEntrySliceGuardCondition_minimal_unique_of_span
    {fp : FProg}
    {imageLen entryPc base N n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi)
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix
        prog)
    (hbase : lo ≤ base)
    (hend : base + N
      ≤ sliceGuardMinimalEnd fp hi) :
    base = lo
      ∧ base + N = sliceGuardMinimalEnd fp hi := by
  obtain ⟨h1, h2⟩ :=
    serEntrySliceGuardCondition_minimal_le_of_span
      hspan hcond
  exact ⟨Nat.le_antisymm h1 hbase,
    Nat.le_antisymm hend h2⟩

/-- The decidable minimality check is exact
    as satisfying-plus-least: for a trace with
    span `(lo, hi)`, the boolean passes for a
    slice iff that slice satisfies the named
    condition and every satisfying slice
    widens it. -/
theorem sliceGuardIsMinimalOk_iff_condition_least_of_span
    {fp : FProg}
    {imageLen entryPc base N n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi) :
    sliceGuardIsMinimalOk fp lo hi base N = true
      ↔ SerEntrySliceGuardCondition fp imageLen
            entryPc base N n entries ix prog
          ∧ ∀ base' N',
              SerEntrySliceGuardCondition fp
                  imageLen entryPc base' N' n
                  entries ix prog
                → base' ≤ base
                  ∧ base + N ≤ base' + N' := by
  have hiff :=
    serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
      (fp := fp) (imageLen := imageLen)
      (entryPc := entryPc) (base := base)
      (N := N) (n := n) (lo := lo) (hi := hi)
      (entries := entries) (ix := ix)
      (prog := prog)
      hspan.1 hspan.2.1 hspan.2.2.1
      hspan.2.2.2.1 hspan.2.2.2.2.1
      hspan.2.2.2.2.2
  constructor
  · intro hok
    obtain ⟨hshape, hbase, hend⟩ :=
      sliceGuardIsMinimalOk_iff.mp hok
    refine ⟨hiff.mpr hshape, fun base' N' hcond => ?_⟩
    obtain ⟨h1, h2⟩ :=
      serEntrySliceGuardCondition_minimal_le_of_span
        hspan hcond
    exact ⟨by omega, by omega⟩
  · rintro ⟨hcond, hleast⟩
    obtain ⟨hbase, hend⟩ :=
      serEntrySliceGuardCondition_minimal_unique_of_span
        hspan hcond
        (hleast lo (sliceGuardMinimalWidth fp lo hi)
          (serEntrySliceGuardCondition_minimal_of_span
            hspan)).1
        (by
          have h := (hleast lo
            (sliceGuardMinimalWidth fp lo hi)
            (serEntrySliceGuardCondition_minimal_of_span
              hspan)).2
          have hle : lo ≤ hi :=
            hspan.2.2.1 hi hspan.2.2.2.1
              hspan.2.2.2.2.1
          have hmin := hi_le_sliceGuardMinimalEnd
            (fp := fp) (hi := hi)
          unfold sliceGuardMinimalWidth at h
          omega)
    exact sliceGuardIsMinimalOk_iff.mpr
      ⟨hiff.mp hcond, hbase, hend⟩

/-- Given a span, the named guard condition
    is decidable: the span boolean of
    iteration 57 decides it exactly, so
    checking a slice against a known span is
    a kernel computation, not a search over
    the trace. -/
def serEntrySliceGuardCondition_decidable_of_span
    {fp : FProg}
    {imageLen entryPc base N n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi) :
    Decidable (SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix
        prog) :=
  decidable_of_iff
    (sliceGuardSpanShapeOk fp lo hi base N
      = true)
    (sliceGuardSpanShapeOk_iff.trans
      (serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
        hspan.1 hspan.2.1 hspan.2.2.1
        hspan.2.2.2.1 hspan.2.2.2.2.1
        hspan.2.2.2.2.2).symm)

/-- The composed correspondence at the minimal
    slice, under only the standing destination
    bound and well-formedness. -/
theorem serEntry_composed_of_span_minimal
    {fp : FProg}
    {imageLen entryPc n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi) :
    SerEntryComposed fp imageLen entryPc lo
      (sliceGuardMinimalWidth fp lo hi) n
      entries ix prog :=
  serEntry_composed_of_sliceGuardCondition
    hbound hWF hcount hix hprog
    (serEntrySliceGuardCondition_minimal_of_span
      hspan)

/-- `BridgeDistance` with the minimal slice
    stated exactly: under only the standing
    destination bound and well-formedness,
    for every slice the bridge distance
    statement holds, and for every trace span
    the span hull satisfies the named
    condition and gives the composed
    correspondence there, every satisfying
    slice widens it, the decidable
    minimality boolean is exact as
    satisfying-plus-least for every slice,
    and the condition is decidable for every
    slice given the span. Which span an unrun
    input has is not claimed. -/
theorem serEntry_bridge_distance_guard_minimal
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    BridgeDistance fp imageLen entryPc base N n
        entries ix prog
      ∧ ∀ lo hi,
          SerEntryTraceSpan fp imageLen entryPc n
              entries ix prog lo hi
            → SerEntrySliceGuardCondition fp
                  imageLen entryPc lo
                  (sliceGuardMinimalWidth fp lo hi)
                  n entries ix prog
                ∧ SerEntryComposed fp imageLen
                    entryPc lo
                    (sliceGuardMinimalWidth fp lo hi)
                    n entries ix prog
                ∧ (∀ base' N',
                    SerEntrySliceGuardCondition fp
                        imageLen entryPc base' N' n
                        entries ix prog
                      → base' ≤ lo
                        ∧ sliceGuardMinimalEnd fp hi
                            ≤ base' + N')
                ∧ (∀ base' N',
                    sliceGuardIsMinimalOk fp lo hi
                        base' N' = true
                      ↔ SerEntrySliceGuardCondition
                            fp imageLen entryPc base'
                            N' n entries ix prog
                          ∧ ∀ base'' N'',
                              SerEntrySliceGuardCondition
                                  fp imageLen entryPc
                                  base'' N'' n entries
                                  ix prog
                                → base'' ≤ base'
                                  ∧ base' + N'
                                      ≤ base'' + N'')
                ∧ ∀ base' N',
                    Nonempty (Decidable
                      (SerEntrySliceGuardCondition fp
                        imageLen entryPc base' N' n
                        entries ix prog)) :=
  ⟨serEntry_bridge_distance hbound hWF hcount
      hix hprog,
    fun lo hi hspan =>
      ⟨serEntrySliceGuardCondition_minimal_of_span
          hspan,
        serEntry_composed_of_span_minimal hbound
          hWF hcount hix hprog hspan,
        fun base' N' hcond =>
          serEntrySliceGuardCondition_minimal_le_of_span
            hspan hcond,
        fun base' N' =>
          sliceGuardIsMinimalOk_iff_condition_least_of_span
            hspan,
        fun base' N' =>
          ⟨serEntrySliceGuardCondition_decidable_of_span
            hspan⟩⟩⟩


/- The hull of satisfying slices, and the
   uniqueness of the minimal satisfying
   slice, composed into `BridgeDistance`.
   Iteration 62 named the least satisfying
   slice for a trace span `(lo, hi)`: the
   span hull `[lo, sliceGuardMinimalEnd fp
   hi]`, satisfying the condition, widened
   by every satisfying slice, with
   minimality decidable given the span.
   This section takes the hull of two
   slices, the interval intersection
   `[max base1 base2, min (base1 + N1)
   (base2 + N2)]` (`sliceGuardHullBase`,
   `sliceGuardHullEnd`, `sliceGuardHullWidth`),
   the meet in the widening order of
   iteration 60. The hull of two slices
   satisfying the span shape satisfies it
   again (`sliceGuardSpanShape_hull`), so
   the hull of two slices satisfying the
   named guard condition satisfies it too
   (`serEntrySliceGuardCondition_hull_of_
   span`) and gives the composed
   correspondence there
   (`serEntry_composed_of_span_hull`). Each
   of the two slices widens their hull and
   the hull is the greatest slice widened
   by both (`sliceGuardHull_widened_by_both`,
   `sliceGuardHull_greatest_of_widened_by_
   both`); the hull is commutative and
   idempotent (`sliceGuardHull_comm`,
   `sliceGuardHull_self`). The hull of two
   satisfying slices is the minimal slice
   exactly when one of them is tight on
   the left and one, possibly the other,
   is tight on the right
   (`sliceGuardHull_eq_minimal_iff_of_
   spanShape`). In particular the hull of
   the minimal slice with any satisfying
   slice, in either order, is the minimal
   slice itself
   (`serEntrySliceGuardCondition_hull_
   minimal_of_span`), and the minimal slice
   is in hull form: it is the hull of the
   two canonical one-sided widenings, the
   slice from `lo` ending one past the
   minimal end and the slice from `0`
   ending at the minimal end, both
   satisfying and neither minimal in
   general (`serEntrySliceGuardCondition_
   minimal_eq_hull_of_span`). Uniqueness is
   stated without assuming the bounds of
   iteration 62 first: any satisfying slice
   that every satisfying slice widens is
   exactly the span hull
   (`serEntrySliceGuardCondition_least_
   unique_of_span`), so any two such least
   satisfying slices have the same base and
   the same width
   (`serEntrySliceGuardCondition_least_eq_
   least_of_span`). `BridgeDistance` for
   the slice comes with the hull facts,
   the uniqueness and the hull form of the
   minimal slice as the exactly stated
   remainder (`serEntry_bridge_distance_
   guard_hull`). What remains for an input
   not run is still its span: these
   theorems say what the hull and the least
   slice are once the span is known, not
   which span an unrun input has, and the
   empty-trace case of iteration 57 has no
   span and no least slice stated here. The
   callx register check is still discharged
   only over the decided executions, opcode
   0xaf at 2985 / 2992 and 65 of 67 abort
   sites stay unvisited, unvisited does not
   mean unreachable, and whole-program
   equivalence is not proved. This is the
   model against itself; it does not prove
   the model matches the ELF, the
   interpreter or Agave on any input.
   proof/sbpf_slice_guard_hull.py
   kernel-decides the census over one
   hundred sixty-four executions and the
   concrete remainder counts. -/

/-- The base of the hull of two slices: the
    later of the two bases, so the hull is
    the interval intersection, the meet in
    the widening order. -/
def sliceGuardHullBase (base1 base2 : Nat) :
    Nat :=
  max base1 base2

/-- The end of the hull of two slices: the
    earlier of the two ends. -/
def sliceGuardHullEnd (base1 N1 base2 N2 :
    Nat) : Nat :=
  min (base1 + N1) (base2 + N2)

/-- The width of the hull of two slices, so
    the hull slice is base
    `sliceGuardHullBase base1 base2`, width
    this, end `sliceGuardHullEnd base1 N1
    base2 N2` whenever both slices satisfy
    a common span shape. -/
def sliceGuardHullWidth (base1 N1 base2 N2 :
    Nat) : Nat :=
  sliceGuardHullEnd base1 N1 base2 N2
    - sliceGuardHullBase base1 base2

/-- The hull endpoints join up: for two
    slices satisfying a common span shape
    with `lo ≤ hi`, the hull base plus the
    hull width is the hull end. -/
theorem sliceGuardHullBase_add_width_of_spanShape
    {fp : FProg} {lo hi base1 N1 base2 N2 : Nat}
    (hle : lo ≤ hi)
    (h1 : SliceGuardSpanShape fp lo hi base1 N1)
    (h2 : SliceGuardSpanShape fp lo hi base2
      N2) :
    sliceGuardHullBase base1 base2
        + sliceGuardHullWidth base1 N1 base2 N2
      = sliceGuardHullEnd base1 N1 base2 N2 := by
  have hb1 := h1.1
  have hb2 := h2.1
  have he1 := h1.2.1
  have he2 := h2.2.1
  have hb : sliceGuardHullBase base1 base2
      ≤ lo := by
    unfold sliceGuardHullBase
    omega
  have he : hi
      ≤ sliceGuardHullEnd base1 N1 base2 N2 := by
    unfold sliceGuardHullEnd
    omega
  unfold sliceGuardHullWidth
  omega

/-- The hull of two slices satisfying the
    span shape satisfies the span shape:
    its base is at most `lo`, its end is at
    least `hi`, and ending exactly at `hi`
    forces the minimal end to be `hi`
    itself, so the guard decode check there
    passes. -/
theorem sliceGuardSpanShape_hull
    {fp : FProg} {lo hi base1 N1 base2 N2 : Nat}
    (hle : lo ≤ hi)
    (h1 : SliceGuardSpanShape fp lo hi base1 N1)
    (h2 : SliceGuardSpanShape fp lo hi base2
      N2) :
    SliceGuardSpanShape fp lo hi
      (sliceGuardHullBase base1 base2)
      (sliceGuardHullWidth base1 N1 base2 N2) := by
  have hjoin :=
    sliceGuardHullBase_add_width_of_spanShape
      hle h1 h2
  have hb1 := h1.1
  have hb2 := h2.1
  have he1 := h1.2.1
  have he2 := h2.2.1
  have hb : sliceGuardHullBase base1 base2
      ≤ lo := by
    unfold sliceGuardHullBase
    omega
  have he : hi
      ≤ sliceGuardHullEnd base1 N1 base2 N2 := by
    unfold sliceGuardHullEnd
    omega
  refine ⟨hb, by rw [hjoin]; exact he,
    fun hend => ?_⟩
  rw [hjoin] at hend
  by_cases hok : guardDecodeOk fp hi = true
  · exact hok
  · exfalso
    have hmin1 :=
      (sliceGuardSpanShape_minimal_le h1).2
    have hmin2 :=
      (sliceGuardSpanShape_minimal_le h2).2
    rw [show sliceGuardMinimalEnd fp hi
        = hi + 1 by
      simp [sliceGuardMinimalEnd, hok]] at hmin1
    rw [show sliceGuardMinimalEnd fp hi
        = hi + 1 by
      simp [sliceGuardMinimalEnd, hok]] at hmin2
    unfold sliceGuardHullEnd at hend
    omega

/-- Each of two slices widens their hull: it
    starts at or before the hull base and
    ends at or past the hull end. -/
theorem sliceGuardHull_widened_by_both
    {base1 N1 base2 N2 : Nat} :
    base1 ≤ sliceGuardHullBase base1 base2
      ∧ sliceGuardHullEnd base1 N1 base2 N2
          ≤ base1 + N1
      ∧ base2 ≤ sliceGuardHullBase base1 base2
      ∧ sliceGuardHullEnd base1 N1 base2 N2
          ≤ base2 + N2 := by
  unfold sliceGuardHullBase sliceGuardHullEnd
  omega

/-- The hull is the greatest slice widened
    by both: any slice both of the two
    widen is widened by their hull, starting
    at or after the hull base and ending at
    or before the hull end. -/
theorem sliceGuardHull_greatest_of_widened_by_both
    {base1 N1 base2 N2 base N : Nat}
    (hbase1 : base1 ≤ base)
    (hend1 : base + N ≤ base1 + N1)
    (hbase2 : base2 ≤ base)
    (hend2 : base + N ≤ base2 + N2) :
    sliceGuardHullBase base1 base2 ≤ base
      ∧ base + N
          ≤ sliceGuardHullEnd base1 N1 base2
              N2 := by
  unfold sliceGuardHullBase sliceGuardHullEnd
  omega

/-- The hull is commutative: swapping the
    two slices changes neither the hull base
    nor the hull end. -/
theorem sliceGuardHull_comm
    {base1 N1 base2 N2 : Nat} :
    sliceGuardHullBase base1 base2
        = sliceGuardHullBase base2 base1
      ∧ sliceGuardHullEnd base1 N1 base2 N2
          = sliceGuardHullEnd base2 N2 base1
              N1 := by
  unfold sliceGuardHullBase sliceGuardHullEnd
  omega

/-- The hull is idempotent: the hull of a
    slice with itself is that slice, base
    and end. -/
theorem sliceGuardHull_self
    {base N : Nat} :
    sliceGuardHullBase base base = base
      ∧ sliceGuardHullEnd base N base N
          = base + N := by
  unfold sliceGuardHullBase sliceGuardHullEnd
  omega

/-- The hull of two satisfying slices is
    the minimal slice exactly when one of
    them is tight on the left, starting
    exactly at `lo`, and one of them,
    possibly the other, is tight on the
    right, ending exactly at the minimal
    end. -/
theorem sliceGuardHull_eq_minimal_iff_of_spanShape
    {fp : FProg} {lo hi base1 N1 base2 N2 : Nat}
    (h1 : SliceGuardSpanShape fp lo hi base1 N1)
    (h2 : SliceGuardSpanShape fp lo hi base2
      N2) :
    (sliceGuardHullBase base1 base2 = lo
        ∧ sliceGuardHullEnd base1 N1 base2 N2
            = sliceGuardMinimalEnd fp hi)
      ↔ (base1 = lo ∨ base2 = lo)
          ∧ (base1 + N1
                = sliceGuardMinimalEnd fp hi
              ∨ base2 + N2
                  = sliceGuardMinimalEnd fp
                      hi) := by
  have hb1 := h1.1
  have hb2 := h2.1
  have hmin1 :=
    (sliceGuardSpanShape_minimal_le h1).2
  have hmin2 :=
    (sliceGuardSpanShape_minimal_le h2).2
  unfold sliceGuardHullBase sliceGuardHullEnd
  omega

/-- The hull of two slices satisfying the
    named guard condition for a trace with
    span `(lo, hi)` satisfies the named
    condition too. -/
theorem serEntrySliceGuardCondition_hull_of_span
    {fp : FProg}
    {imageLen entryPc base1 N1 base2 N2 n lo hi :
      Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi)
    (hcond1 : SerEntrySliceGuardCondition fp
      imageLen entryPc base1 N1 n entries ix
        prog)
    (hcond2 : SerEntrySliceGuardCondition fp
      imageLen entryPc base2 N2 n entries ix
        prog) :
    SerEntrySliceGuardCondition fp imageLen
      entryPc (sliceGuardHullBase base1 base2)
      (sliceGuardHullWidth base1 N1 base2 N2)
      n entries ix prog := by
  have hle : lo ≤ hi :=
    hspan.2.2.1 hi hspan.2.2.2.1 hspan.2.2.2.2.1
  have hiff := fun base N =>
    serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
      (fp := fp) (imageLen := imageLen)
      (entryPc := entryPc) (base := base)
      (N := N) (n := n) (lo := lo) (hi := hi)
      (entries := entries) (ix := ix)
      (prog := prog)
      hspan.1 hspan.2.1 hspan.2.2.1
      hspan.2.2.2.1 hspan.2.2.2.2.1
      hspan.2.2.2.2.2
  exact (hiff _ _).mpr
    (sliceGuardSpanShape_hull hle
      ((hiff base1 N1).mp hcond1)
      ((hiff base2 N2).mp hcond2))

/-- The minimal satisfying slice is unique
    with no bounds assumed first: a
    satisfying slice that every satisfying
    slice widens is exactly the span hull,
    base `lo` and end the minimal end. -/
theorem serEntrySliceGuardCondition_least_unique_of_span
    {fp : FProg}
    {imageLen entryPc base N n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi)
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix
        prog)
    (hleast : ∀ base' N',
      SerEntrySliceGuardCondition fp imageLen
          entryPc base' N' n entries ix prog
        → base' ≤ base
          ∧ base + N ≤ base' + N') :
    base = lo
      ∧ base + N = sliceGuardMinimalEnd fp hi := by
  have hle : lo ≤ hi :=
    hspan.2.2.1 hi hspan.2.2.2.1 hspan.2.2.2.2.1
  have hmin := hi_le_sliceGuardMinimalEnd
    (fp := fp) (hi := hi)
  have h := hleast lo
    (sliceGuardMinimalWidth fp lo hi)
    (serEntrySliceGuardCondition_minimal_of_span
      hspan)
  unfold sliceGuardMinimalWidth at h
  exact
    serEntrySliceGuardCondition_minimal_unique_of_span
      hspan hcond h.1 (by omega)

/-- Any two least satisfying slices are the
    same slice: same base and same width,
    each being the span hull. -/
theorem serEntrySliceGuardCondition_least_eq_least_of_span
    {fp : FProg}
    {imageLen entryPc base1 N1 base2 N2 n lo hi :
      Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi)
    (hcond1 : SerEntrySliceGuardCondition fp
      imageLen entryPc base1 N1 n entries ix
        prog)
    (hleast1 : ∀ base' N',
      SerEntrySliceGuardCondition fp imageLen
          entryPc base' N' n entries ix prog
        → base' ≤ base1
          ∧ base1 + N1 ≤ base' + N')
    (hcond2 : SerEntrySliceGuardCondition fp
      imageLen entryPc base2 N2 n entries ix
        prog)
    (hleast2 : ∀ base' N',
      SerEntrySliceGuardCondition fp imageLen
          entryPc base' N' n entries ix prog
        → base' ≤ base2
          ∧ base2 + N2 ≤ base' + N') :
    base1 = base2 ∧ N1 = N2 := by
  obtain ⟨hb1, he1⟩ :=
    serEntrySliceGuardCondition_least_unique_of_span
      hspan hcond1 hleast1
  obtain ⟨hb2, he2⟩ :=
    serEntrySliceGuardCondition_least_unique_of_span
      hspan hcond2 hleast2
  omega

/-- The hull of the minimal slice with any
    satisfying slice, in either order, is
    the minimal slice itself: base `lo` and
    end the minimal end. -/
theorem serEntrySliceGuardCondition_hull_minimal_of_span
    {fp : FProg}
    {imageLen entryPc base N n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi)
    (hcond : SerEntrySliceGuardCondition fp
      imageLen entryPc base N n entries ix
        prog) :
    sliceGuardHullBase lo base = lo
      ∧ sliceGuardHullEnd lo
            (sliceGuardMinimalWidth fp lo hi)
            base N
          = sliceGuardMinimalEnd fp hi
      ∧ sliceGuardHullBase base lo = lo
      ∧ sliceGuardHullEnd base N lo
            (sliceGuardMinimalWidth fp lo hi)
          = sliceGuardMinimalEnd fp hi := by
  have hle : lo ≤ hi :=
    hspan.2.2.1 hi hspan.2.2.2.1 hspan.2.2.2.2.1
  have hmin := hi_le_sliceGuardMinimalEnd
    (fp := fp) (hi := hi)
  obtain ⟨hbase, hend⟩ :=
    serEntrySliceGuardCondition_minimal_le_of_span
      hspan hcond
  unfold sliceGuardHullBase sliceGuardHullEnd
    sliceGuardMinimalWidth
  omega

/-- The minimal slice in hull form: it is
    the hull of the two canonical one-sided
    widenings, the slice from `lo` ending
    one past the minimal end and the slice
    from `0` ending at the minimal end.
    Both satisfy the named condition, and
    their hull has base `lo`, end the
    minimal end and the minimal width. -/
theorem serEntrySliceGuardCondition_minimal_eq_hull_of_span
    {fp : FProg}
    {imageLen entryPc n lo hi : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi) :
    SerEntrySliceGuardCondition fp imageLen
        entryPc lo
        (sliceGuardMinimalWidth fp lo hi + 1)
        n entries ix prog
      ∧ SerEntrySliceGuardCondition fp
          imageLen entryPc 0
          (sliceGuardMinimalEnd fp hi)
          n entries ix prog
      ∧ sliceGuardHullBase lo 0 = lo
      ∧ sliceGuardHullEnd lo
            (sliceGuardMinimalWidth fp lo hi + 1)
            0 (sliceGuardMinimalEnd fp hi)
          = sliceGuardMinimalEnd fp hi
      ∧ sliceGuardHullWidth lo
            (sliceGuardMinimalWidth fp lo hi + 1)
            0 (sliceGuardMinimalEnd fp hi)
          = sliceGuardMinimalWidth fp lo hi := by
  have hle : lo ≤ hi :=
    hspan.2.2.1 hi hspan.2.2.2.1 hspan.2.2.2.2.1
  have hmin := hi_le_sliceGuardMinimalEnd
    (fp := fp) (hi := hi)
  have hiff := fun base N =>
    serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
      (fp := fp) (imageLen := imageLen)
      (entryPc := entryPc) (base := base)
      (N := N) (n := n) (lo := lo) (hi := hi)
      (entries := entries) (ix := ix)
      (prog := prog)
      hspan.1 hspan.2.1 hspan.2.2.1
      hspan.2.2.2.1 hspan.2.2.2.2.1
      hspan.2.2.2.2.2
  have hshapeA : SliceGuardSpanShape fp lo hi
      lo (sliceGuardMinimalWidth fp lo hi + 1) := by
    refine ⟨Nat.le_refl lo, ?_, fun hend => ?_⟩
    · unfold sliceGuardMinimalWidth
      omega
    · exfalso
      unfold sliceGuardMinimalWidth at hend
      omega
  have hshapeB : SliceGuardSpanShape fp lo hi
      0 (sliceGuardMinimalEnd fp hi) := by
    refine ⟨Nat.zero_le lo, ?_, fun hend => ?_⟩
    · omega
    · by_cases hok : guardDecodeOk fp hi = true
      · exact hok
      · exfalso
        rw [show sliceGuardMinimalEnd fp hi
            = hi + 1 by
          simp [sliceGuardMinimalEnd, hok]] at hend
        omega
  refine ⟨(hiff _ _).mpr hshapeA,
    (hiff _ _).mpr hshapeB, ?_, ?_, ?_⟩ <;>
    simp only [sliceGuardHullBase,
      sliceGuardHullEnd, sliceGuardHullWidth,
      sliceGuardMinimalWidth] <;>
    omega

/-- The composed correspondence at the hull
    of two satisfying slices, under only the
    standing destination bound and
    well-formedness. -/
theorem serEntry_composed_of_span_hull
    {fp : FProg}
    {imageLen entryPc base1 N1 base2 N2 n lo hi :
      Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32)
    (hspan : SerEntryTraceSpan fp imageLen
      entryPc n entries ix prog lo hi)
    (hcond1 : SerEntrySliceGuardCondition fp
      imageLen entryPc base1 N1 n entries ix
        prog)
    (hcond2 : SerEntrySliceGuardCondition fp
      imageLen entryPc base2 N2 n entries ix
        prog) :
    SerEntryComposed fp imageLen entryPc
      (sliceGuardHullBase base1 base2)
      (sliceGuardHullWidth base1 N1 base2 N2)
      n entries ix prog :=
  serEntry_composed_of_sliceGuardCondition
    hbound hWF hcount hix hprog
    (serEntrySliceGuardCondition_hull_of_span
      hspan hcond1 hcond2)

/-- `BridgeDistance` with the hull of
    satisfying slices and the uniqueness of
    the minimal slice stated exactly: under
    only the standing destination bound and
    well-formedness, for every slice the
    bridge distance statement holds, and for
    every trace span the hull of any two
    satisfying slices satisfies the named
    condition and gives the composed
    correspondence there, each of the two
    widens their hull, the hull is the
    greatest slice widened by both, and the
    hull is the minimal slice exactly when
    one of the two is tight on the left and
    one is tight on the right; any least
    satisfying slice is exactly the span
    hull and any two least satisfying slices
    are the same slice; the hull of the
    minimal slice with any satisfying slice,
    in either order, is the minimal slice;
    and the minimal slice is the hull of
    the two canonical one-sided widenings,
    both satisfying. Which span an unrun
    input has is not claimed. -/
theorem serEntry_bridge_distance_guard_hull
    {fp : FProg}
    {imageLen entryPc base N n : Nat}
    {entries : List SerEntry} {ix prog : List Nat}
    (hbound : fDstBoundOk fp = true)
    (hWF : SerEntriesWF 0 entries)
    (hcount : entries.length < 2 ^ 64)
    (hix : ix.length < 2 ^ 64)
    (hprog : prog.length = 32) :
    BridgeDistance fp imageLen entryPc base N n
        entries ix prog
      ∧ ∀ lo hi,
          SerEntryTraceSpan fp imageLen entryPc n
              entries ix prog lo hi
            → (∀ base1 N1 base2 N2,
                SerEntrySliceGuardCondition fp
                    imageLen entryPc base1 N1 n
                    entries ix prog
                  → SerEntrySliceGuardCondition fp
                      imageLen entryPc base2 N2 n
                      entries ix prog
                  → SerEntrySliceGuardCondition fp
                        imageLen entryPc
                        (sliceGuardHullBase base1
                          base2)
                        (sliceGuardHullWidth base1
                          N1 base2 N2)
                        n entries ix prog
                      ∧ SerEntryComposed fp
                          imageLen entryPc
                          (sliceGuardHullBase base1
                            base2)
                          (sliceGuardHullWidth base1
                            N1 base2 N2)
                          n entries ix prog
                      ∧ (base1
                            ≤ sliceGuardHullBase
                                base1 base2
                          ∧ sliceGuardHullEnd base1
                                N1 base2 N2
                              ≤ base1 + N1
                          ∧ base2
                              ≤ sliceGuardHullBase
                                  base1 base2
                          ∧ sliceGuardHullEnd base1
                                N1 base2 N2
                              ≤ base2 + N2)
                      ∧ (∀ base' N',
                          base1 ≤ base'
                            → base' + N'
                                ≤ base1 + N1
                            → base2 ≤ base'
                            → base' + N'
                                ≤ base2 + N2
                            → sliceGuardHullBase
                                  base1 base2
                                ≤ base'
                                ∧ base' + N'
                                    ≤ sliceGuardHullEnd
                                        base1 N1
                                        base2 N2)
                      ∧ ((sliceGuardHullBase base1
                              base2 = lo
                            ∧ sliceGuardHullEnd
                                  base1 N1 base2 N2
                                = sliceGuardMinimalEnd
                                    fp hi)
                          ↔ (base1 = lo ∨ base2 = lo)
                              ∧ (base1 + N1
                                    = sliceGuardMinimalEnd
                                        fp hi
                                  ∨ base2 + N2
                                      = sliceGuardMinimalEnd
                                          fp hi)))
                ∧ (∀ base' N',
                    SerEntrySliceGuardCondition fp
                        imageLen entryPc base' N' n
                        entries ix prog
                      → (∀ base'' N'',
                          SerEntrySliceGuardCondition
                              fp imageLen entryPc
                              base'' N'' n entries
                              ix prog
                            → base'' ≤ base'
                              ∧ base' + N'
                                  ≤ base'' + N'')
                      → base' = lo
                          ∧ base' + N'
                              = sliceGuardMinimalEnd
                                  fp hi)
                ∧ (∀ base1 N1 base2 N2,
                    SerEntrySliceGuardCondition fp
                        imageLen entryPc base1 N1 n
                        entries ix prog
                      → (∀ base' N',
                          SerEntrySliceGuardCondition
                              fp imageLen entryPc
                              base' N' n entries ix
                              prog
                            → base' ≤ base1
                              ∧ base1 + N1
                                  ≤ base' + N')
                      → SerEntrySliceGuardCondition
                          fp imageLen entryPc base2
                          N2 n entries ix prog
                      → (∀ base' N',
                          SerEntrySliceGuardCondition
                              fp imageLen entryPc
                              base' N' n entries ix
                              prog
                            → base' ≤ base2
                              ∧ base2 + N2
                                  ≤ base' + N')
                      → base1 = base2 ∧ N1 = N2)
                ∧ (∀ base' N',
                    SerEntrySliceGuardCondition fp
                        imageLen entryPc base' N' n
                        entries ix prog
                      → sliceGuardHullBase lo base'
                            = lo
                          ∧ sliceGuardHullEnd lo
                                (sliceGuardMinimalWidth
                                  fp lo hi)
                                base' N'
                              = sliceGuardMinimalEnd
                                  fp hi
                          ∧ sliceGuardHullBase base'
                                lo = lo
                          ∧ sliceGuardHullEnd base'
                                N' lo
                                (sliceGuardMinimalWidth
                                  fp lo hi)
                              = sliceGuardMinimalEnd
                                  fp hi)
                ∧ (SerEntrySliceGuardCondition fp
                      imageLen entryPc lo
                      (sliceGuardMinimalWidth fp lo
                          hi + 1)
                      n entries ix prog
                    ∧ SerEntrySliceGuardCondition
                        fp imageLen entryPc 0
                        (sliceGuardMinimalEnd fp hi)
                        n entries ix prog
                    ∧ sliceGuardHullBase lo 0 = lo
                    ∧ sliceGuardHullEnd lo
                          (sliceGuardMinimalWidth fp
                              lo hi + 1)
                          0 (sliceGuardMinimalEnd fp
                              hi)
                        = sliceGuardMinimalEnd fp hi
                    ∧ sliceGuardHullWidth lo
                          (sliceGuardMinimalWidth fp
                              lo hi + 1)
                          0 (sliceGuardMinimalEnd fp
                              hi)
                        = sliceGuardMinimalWidth fp
                            lo hi) :=
  ⟨serEntry_bridge_distance hbound hWF hcount
      hix hprog,
    fun lo hi hspan =>
      ⟨fun base1 N1 base2 N2 hcond1 hcond2 =>
        ⟨serEntrySliceGuardCondition_hull_of_span
            hspan hcond1 hcond2,
          serEntry_composed_of_span_hull hbound
            hWF hcount hix hprog hspan hcond1
            hcond2,
          sliceGuardHull_widened_by_both,
          fun base' N' hbase1 hend1 hbase2
              hend2 =>
            sliceGuardHull_greatest_of_widened_by_both
              hbase1 hend1 hbase2 hend2,
          sliceGuardHull_eq_minimal_iff_of_spanShape
            ((serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
              hspan.1 hspan.2.1 hspan.2.2.1
              hspan.2.2.2.1 hspan.2.2.2.2.1
              hspan.2.2.2.2.2).mp hcond1)
            ((serEntrySliceGuardCondition_iff_spanShape_of_traced_min_max
              hspan.1 hspan.2.1 hspan.2.2.1
              hspan.2.2.2.1 hspan.2.2.2.2.1
              hspan.2.2.2.2.2).mp hcond2)⟩,
        fun base' N' hcond hleast =>
          serEntrySliceGuardCondition_least_unique_of_span
            hspan hcond hleast,
        fun base1 N1 base2 N2 hcond1 hleast1
            hcond2 hleast2 =>
          serEntrySliceGuardCondition_least_eq_least_of_span
            hspan hcond1 hleast1 hcond2 hleast2,
        fun base' N' hcond =>
          serEntrySliceGuardCondition_hull_minimal_of_span
            hspan hcond,
        serEntrySliceGuardCondition_minimal_eq_hull_of_span
          hspan⟩⟩



-- Kernel-checked step examples over the executed subset. Each
-- projects the outcome to a register or pc so the kernel can
-- decide it; they pin the semantics to the interpreter's
-- encoding on the shapes Memo executes.

private def demoProg (insns : List Insn) : Prog where
  insnAt := fun pc => insns[pc]?
  syscallAt := fun _ => none
  textOffset := 0
  imageLen := 4096
  textLen := 4096

private def demoState : State :=
  initState 4096 64 (fun _ => 0)

private def outcomeReg (o : Outcome) (i : Nat) : Nat :=
  match o with
  | .running s => s.regs i
  | .halted _ s => s.regs i
  | .fault _ _ => 888888

private def outcomePc (o : Outcome) : Nat :=
  match o with
  | .running s => s.pc
  | _ => 777777

-- mov64 r0, 41; add64 r0, 1; exit  -- halts with 42
example :
    outcomeReg (runFuel (demoProg
      [.alu true 11 0 0 41 false,
       .alu true 0 0 0 1 false,
       .exit]) 3 demoState) 0 = 42 := by decide

-- jeq r0, 0, +1 skips the mov; exit halts with 0
example :
    outcomeReg (runFuel (demoProg
      [.jump 1 0 0 0 1 false,
       .alu true 11 0 0 9 false,
       .exit]) 3 demoState) 0 = 0 := by decide

-- lddw r0, 0x100000000 lands in one step, pc advances by 2
example :
    outcomePc (step (demoProg
      [.lddw 0 0x100000000, .exit]) demoState) = 2 := by decide

-- stxdw [r10-8], r1; ldxdw r0, [r10-8]; exit: input base
-- round-trips through stack memory
example :
    outcomeReg (runFuel (demoProg
      [.storeReg 8 10 1 (-8),
       .load 8 0 10 (-8),
       .exit]) 3 demoState) 0 = inputBase := by decide

-- internal call + exit returns to the next pc with r6 restored
example :
    outcomeReg (runFuel (demoProg
      [.alu true 11 6 0 7 false,
       .callImm 2,
       .exit,
       .alu true 11 6 0 9 false,
       .exit]) 5 demoState) 6 = 7 := by decide

-- decode pins: add64 imm, jeq imm, ldxdw, stxdw, call, exit
example : decode 0x07 1 0 0 5 0
    = .alu true 0 1 0 5 false := by decide
example : decode 0x15 1 0 3 0 0
    = .jump 1 1 0 0 3 false := by decide
example : decode 0x79 1 2 (-8) 0 0
    = .load 8 1 2 (-8) := by decide
example : decode 0x7B 10 1 (-8) 0 0
    = .storeReg 8 10 1 (-8) := by decide
example : decode 0x85 0 0 0 (-12) 0
    = .callImm (-12) := by decide
example : decode 0x95 0 0 0 0 0 = .exit := by decide
example : decode 0xD4 1 0 0 32 0
    = .unsupported 0xD4 := by decide

end MeridianSbpf
