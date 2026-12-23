//! Meridian voucher settlement program.
//!
//! Original to this repo. Implements the invariant spec in
//! `../../Settlement.lean`: a voucher is honoured only inside an
//! open channel and only up to the deposit cap; a closed channel
//! refuses everything; spent never goes backwards. The executable
//! mirror the tests exercise is `../../settlement.py`.
//!
//! Status, stated plainly: compiled to sBPF with cargo-build-sbf
//! and executed in LiteSVM by `../../compiled_program.py` (see
//! `../README.md` for the pinned ELF hash); not deployed, holds no
//! funds, escrow transfer not wired, and LiteSVM is not a
//! validator. Amounts are USDC base units, which map 1:1 to
//! micro-USD (USDC has 6 decimals).
//!
//! Channel account layout (little-endian):
//!   0..32   payer pubkey
//!   32..64  provider pubkey
//!   64..72  cap (u64, micro-USD / USDC base units)
//!   72..80  spent (u64)
//!   80..88  last nonce (u64)
//!   88      open flag (1 = open, 0 = closed)
//!
//! Instructions (first byte is the tag):
//!   0 = open_channel  { cap: u64 }            payer signs, funds escrow
//!   1 = settle        { cumulative: u64, nonce: u64 }
//!   2 = close_channel {}                      payer or provider signs

use solana_program::{
    account_info::{next_account_info, AccountInfo},
    entrypoint,
    entrypoint::ProgramResult,
    msg,
    program_error::ProgramError,
    pubkey::Pubkey,
};

pub const CHANNEL_LEN: usize = 89;

fn read_u64(data: &[u8], at: usize) -> Result<u64, ProgramError> {
    let bytes: [u8; 8] = data
        .get(at..at + 8)
        .ok_or(ProgramError::InvalidAccountData)?
        .try_into()
        .map_err(|_| ProgramError::InvalidAccountData)?;
    Ok(u64::from_le_bytes(bytes))
}

fn write_u64(data: &mut [u8], at: usize, value: u64) {
    data[at..at + 8].copy_from_slice(&value.to_le_bytes());
}

entrypoint!(process_instruction);

pub fn process_instruction(
    program_id: &Pubkey,
    accounts: &[AccountInfo],
    instruction_data: &[u8],
) -> ProgramResult {
    let (tag, rest) = instruction_data
        .split_first()
        .ok_or(ProgramError::InvalidInstructionData)?;
    match tag {
        0 => open_channel(program_id, accounts, rest),
        1 => settle(program_id, accounts, rest),
        2 => close_channel(program_id, accounts),
        _ => Err(ProgramError::InvalidInstructionData),
    }
}

fn open_channel(
    program_id: &Pubkey,
    accounts: &[AccountInfo],
    data: &[u8],
) -> ProgramResult {
    let iter = &mut accounts.iter();
    let payer = next_account_info(iter)?;
    let provider = next_account_info(iter)?;
    let channel = next_account_info(iter)?;
    if !payer.is_signer {
        return Err(ProgramError::MissingRequiredSignature);
    }
    if channel.owner != program_id || channel.data_len() < CHANNEL_LEN {
        return Err(ProgramError::InvalidAccountData);
    }
    let cap = read_u64(data, 0)?;
    if cap == 0 {
        return Err(ProgramError::InvalidInstructionData);
    }
    let mut state = channel.try_borrow_mut_data()?;
    if state[88] == 1 {
        return Err(ProgramError::AccountAlreadyInitialized);
    }
    state[0..32].copy_from_slice(payer.key.as_ref());
    state[32..64].copy_from_slice(provider.key.as_ref());
    write_u64(&mut state, 64, cap);
    write_u64(&mut state, 72, 0);
    write_u64(&mut state, 80, 0);
    state[88] = 1;
    msg!("channel opened: cap {}", cap);
    Ok(())
}

fn settle(
    program_id: &Pubkey,
    accounts: &[AccountInfo],
    data: &[u8],
) -> ProgramResult {
    let iter = &mut accounts.iter();
    let channel = next_account_info(iter)?;
    let _provider = next_account_info(iter)?;
    if channel.owner != program_id || channel.data_len() < CHANNEL_LEN {
        return Err(ProgramError::InvalidAccountData);
    }
    let cumulative = read_u64(data, 0)?;
    let nonce = read_u64(data, 8)?;
    let mut state = channel.try_borrow_mut_data()?;
    // Lean: settle_closed_refused — a closed channel refuses.
    if state[88] != 1 {
        return Err(ProgramError::InvalidAccountData);
    }
    let cap = read_u64(&state, 64)?;
    let spent = read_u64(&state, 72)?;
    let last_nonce = read_u64(&state, 80)?;
    if nonce <= last_nonce {
        return Ok(()); // replay: already paid through here
    }
    // Lean: settle_spent_monotone — totals never go backwards.
    if cumulative < spent {
        return Err(ProgramError::InvalidInstructionData);
    }
    // Lean: settle_never_over_cap.
    if cumulative > cap {
        return Err(ProgramError::InvalidInstructionData);
    }
    write_u64(&mut state, 72, cumulative);
    write_u64(&mut state, 80, nonce);
    msg!("settled to {} (payout {})", cumulative, cumulative - spent);
    Ok(())
}

fn close_channel(program_id: &Pubkey, accounts: &[AccountInfo]) -> ProgramResult {
    let iter = &mut accounts.iter();
    let signer = next_account_info(iter)?;
    let channel = next_account_info(iter)?;
    if !signer.is_signer {
        return Err(ProgramError::MissingRequiredSignature);
    }
    if channel.owner != program_id || channel.data_len() < CHANNEL_LEN {
        return Err(ProgramError::InvalidAccountData);
    }
    let mut state = channel.try_borrow_mut_data()?;
    if state[88] != 1 {
        return Ok(()); // already closed; refund already computed
    }
    let payer = Pubkey::new_from_array(state[0..32].try_into().unwrap());
    let provider = Pubkey::new_from_array(state[32..64].try_into().unwrap());
    if signer.key != &payer && signer.key != &provider {
        return Err(ProgramError::MissingRequiredSignature);
    }
    let cap = read_u64(&state, 64)?;
    let spent = read_u64(&state, 72)?;
    state[88] = 0;
    msg!("channel closed: refund {}", cap - spent);
    Ok(())
}
