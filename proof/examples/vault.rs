pub fn withdraw(ctx: Context<Withdraw>, amount: u64) -> Result<()> {
    let key: [u8; 32] = ctx.accounts.authority.key().to_bytes();
    let sig: [u8; 64] = [0; 64]; // ed25519 signature placeholder
    require!(amount <= ctx.accounts.vault.total_pooled, Err::TooMuch);
    Ok(())
}
