/* Proof seat intake, plain-words page: draft candidate checks
   from pasted Solana program source. Drafts only. */
(function(){
  var SIGNALS=[
    [/checked_add|checked_sub|checked_mul/,"Money math is checked — candidate: no overflow changes a balance."],
    [/has_one\s*=\s*authority|Signer</,"An authority key is required — candidate: only that key can move funds."],
    [/seeds\s*=/,"Account address is derived from seeds — candidate: no substitute account is accepted."],
    [/invoke|CpiContext|token::transfer/,"It calls another program — candidate: the target is fixed, not chosen by the caller."],
    [/reserve|liquidity|swap/,"Pool/swap code — candidate: the pool never loses value across a swap after fees."],
    [/margin|liquidat/,"Margin code — candidate: liquidation only below the safety line, never above it."],
    [/ed25519|Ed25519/,"Classical key in charge — candidate: list every key that can move funds or upgrade, and whether a post-quantum backup exists."],
    [/winternitz|falcon|ml_dsa|mldsa|slh_dsa|xmss/i,"Post-quantum code — candidate: one-time keys never reused, no classical fallback."]
  ];
  var btn=document.getElementById("proofBtn");
  if(!btn) return;
  btn.addEventListener("click",function(){
    var src=document.getElementById("proofIn").value||"";
    var out=document.getElementById("proofOut");
    var drafts=[];
    SIGNALS.forEach(function(s){ if(s[0].test(src)) drafts.push(s[1]); });
    out.textContent=drafts.length
      ? drafts.map(function(d){return "Draft, needs a human to approve: "+d;}).join("\n")
      : "Nothing drafted from that text. Paste Solana program source code.";
  });
})();
