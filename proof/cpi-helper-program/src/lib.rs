//! Meridian CPI helper program.
//!
//! Original to this repo. A test fixture for the local
//! validator legs in `../../test_validator.py`: no pinned
//! program CPIs a token operation out of an arbitrary
//! account (the Associated Token program's RecoverNested
//! source and destination are ATAs with no room for a
//! CpiGuard extension), so outgoing CpiGuard blocking in
//! the pinned Token-2022 bytes could not be exercised
//! without a caller program. This helper is that caller,
//! and nothing more: each tag forwards exactly one named
//! Token-2022 instruction as a cross-program invocation.
//! There is no arbitrary-CPI path: the instruction data
//! and account order for every tag are constructed here,
//! the token program account is checked against the
//! canonical Token-2022 id, and signer and writable
//! flags are forwarded exactly as the calling
//! transaction granted them (the runtime refuses any
//! escalation), so the token program still validates
//! owner, delegate, close authority, and multisig
//! threshold exactly as for a direct instruction. The
//! one thing that changes is the call depth, which is
//! what the guard reads.
//!
//! Status, stated plainly: compiled to sBPF with
//! cargo-build-sbf, the ELF checked in under `deploy/`
//! with its sha256 pinned in `../../test_validator.py`,
//! deployed by those legs to a local validator under a
//! throwaway key, and never deployed anywhere else. It
//! holds no funds and no authority of its own.
//!
//! Discriminants and account orders are the SPL
//! Token-2022 interface's `TokenInstruction` enum
//! order (Transfer 3, Approve 4, Revoke 5,
//! SetAuthority 6, Burn 8, CloseAccount 9,
//! TransferChecked 12, ApproveChecked 13,
//! BurnChecked 15) and its transfer-fee extension
//! instruction (TransferCheckedWithFee is extension
//! discriminant 26, sub-discriminant 1), checked
//! against that source before encoding.
//!
//! Instructions (first byte is the tag):
//!   0 = TransferChecked CPI { amount: u64, decimals: u8 }
//!   1 = Transfer CPI        { amount: u64, decimals: u8 }
//!       (decimals carried for a uniform shape, ignored)
//!   2 = Approve CPI         { amount: u64, decimals: u8 }
//!       (decimals carried, ignored)
//!   3 = ApproveChecked CPI  { amount: u64, decimals: u8 }
//!   4 = Burn CPI            { amount: u64, decimals: u8 }
//!       (decimals carried, ignored)
//!   5 = BurnChecked CPI     { amount: u64, decimals: u8 }
//!   6 = CloseAccount CPI    { }
//!   7 = SetAuthority CPI    { authority_type: u8,
//!                             new_authority: COption }
//!       authority_type is restricted to 2 (account
//!       owner) or 3 (close account); the COption is a
//!       one-byte tag, 0 alone or 1 plus the 32-byte
//!       pubkey, exactly as Token-2022 encodes it.
//!   8 = Revoke CPI          { }
//!   9 = TransferCheckedWithFee CPI
//!       { amount: u64, decimals: u8, fee: u64 }
//!
//! Accounts, every tag: 0 is the Token-2022 program
//! (readonly; key checked against the canonical id).
//! The rest mirror the forwarded instruction's order:
//!   tags 0, 1: source, mint (forwarded only for
//!     tag 0), destination, authority, signers..
//!   tag 2: source, delegate, authority, signers..
//!   tag 3: source, mint, delegate, authority,
//!     signers..
//!   tags 4, 5: source, mint, authority, signers..
//!   tag 6: account, rent destination, authority,
//!     signers..
//!   tags 7, 8: account, authority, signers..
//!   tag 9: source, mint, destination, authority,
//!     signers..
//! Authority is the owner, delegate, close authority,
//! or multisig account, its signer flag forwarded as
//! passed; signers are the multisig member accounts.

use solana_program::{
    account_info::AccountInfo,
    entrypoint,
    entrypoint::ProgramResult,
    instruction::{AccountMeta, Instruction},
    msg,
    program::invoke,
    program_error::ProgramError,
    pubkey::Pubkey,
};

/// TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb
const TOKEN_2022_PROGRAM_ID: Pubkey = Pubkey::new_from_array([
    6, 221, 246, 225, 238, 117, 143, 222, 24, 66, 93, 188, 228,
    108, 205, 218, 182, 26, 252, 77, 131, 185, 13, 39, 254, 189,
    249, 40, 216, 161, 139, 252,
]);

entrypoint!(process_instruction);

fn meta(account: &AccountInfo) -> AccountMeta {
    AccountMeta {
        pubkey: *account.key,
        is_signer: account.is_signer,
        is_writable: account.is_writable,
    }
}

pub fn process_instruction(
    _program_id: &Pubkey,
    accounts: &[AccountInfo],
    instruction_data: &[u8],
) -> ProgramResult {
    let (tag, rest) = instruction_data
        .split_first()
        .ok_or(ProgramError::InvalidInstructionData)?;
    if accounts.len() < 2 {
        return Err(ProgramError::NotEnoughAccountKeys);
    }
    let token_program = &accounts[0];
    if token_program.key != &TOKEN_2022_PROGRAM_ID {
        return Err(ProgramError::IncorrectProgramId);
    }
    // Forwarded accounts, in the forwarded instruction's
    // order, flags exactly as passed. `fixed` is how
    // many of accounts[1..] precede the multisig signer
    // accounts; the signers follow in every tag.
    let (data, fixed): (Vec<u8>, usize) = match tag {
        0 | 1 | 2 | 3 | 4 | 5 => {
            if rest.len() != 9 {
                return Err(
                    ProgramError::InvalidInstructionData);
            }
            let amount = u64::from_le_bytes(
                rest[0..8].try_into().unwrap(),
            );
            let decimals = rest[8];
            let mut data = Vec::with_capacity(10);
            // Token-2022 discriminants, per tag above.
            data.push(match tag {
                0 => 12, // TransferChecked
                1 => 3,  // Transfer
                2 => 4,  // Approve
                3 => 13, // ApproveChecked
                4 => 8,  // Burn
                _ => 15, // BurnChecked
            });
            data.extend_from_slice(&amount.to_le_bytes());
            if matches!(tag, 0 | 3 | 5) {
                data.push(decimals);
            }
            // Fixed forwarded accounts: transfer and
            // approve-checked carry source, mint,
            // destination/delegate, authority (the mint
            // is dropped again below for plain
            // transfer); approve carries source,
            // delegate, authority; burn carries source,
            // mint, authority.
            (data, if matches!(tag, 2 | 4 | 5) { 3 } else { 4 })
        }
        9 => {
            // TransferCheckedWithFee: extension
            // discriminant 26, sub-discriminant 1, then
            // amount, decimals, and the stated fee,
            // exactly as Token-2022 encodes it.
            if rest.len() != 17 {
                return Err(
                    ProgramError::InvalidInstructionData);
            }
            let mut data = Vec::with_capacity(19);
            data.extend_from_slice(&[26, 1]);
            data.extend_from_slice(rest);
            (data, 4)
        }
        6 | 8 => {
            if !rest.is_empty() {
                return Err(
                    ProgramError::InvalidInstructionData);
            }
            if *tag == 6 {
                (vec![9], 3) // CloseAccount
            } else {
                (vec![5], 2) // Revoke
            }
        }
        7 => {
            // SetAuthority, account authorities only:
            // type 2 (owner) or 3 (close account), then
            // the COption new authority.
            if rest.len() < 2
                || !matches!(rest[0], 2 | 3)
                || !matches!(rest[1], 0 | 1)
                || rest.len() != if rest[1] == 1 { 34 } else { 2 }
            {
                return Err(
                    ProgramError::InvalidInstructionData);
            }
            let mut data = Vec::with_capacity(36);
            data.push(6); // SetAuthority
            data.extend_from_slice(rest);
            (data, 2)
        }
        _ => return Err(ProgramError::InvalidInstructionData),
    };
    if accounts.len() < 1 + fixed {
        return Err(ProgramError::NotEnoughAccountKeys);
    }
    let mut metas: Vec<AccountMeta> = accounts[1..]
        .iter()
        .map(meta)
        .collect();
    if *tag == 1 {
        // Plain Transfer has no mint account; the
        // caller still lists it (uniform shape with
        // tag 0) and it is not forwarded.
        metas.remove(1);
    }
    msg!(
        "cpi-helper: forwarding token instruction tag {}",
        tag
    );
    invoke(
        &Instruction {
            program_id: TOKEN_2022_PROGRAM_ID,
            accounts: metas,
            data,
        },
        &accounts[1..],
    )
}
