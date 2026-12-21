  /* Proof seat intake: draft candidate invariants from pasted
     Solana program source. Drafts only — a human approves which
     ones matter. Mirrors proof/proofseat.py SIGNALS. */
  var PROOF_SIGNALS=[
    [/checked_add|checked_sub|checked_mul/,"Arithmetic: amounts use checked math — candidate: no overflow path changes a balance."],
    [/has_one\s*=\s*authority|Signer</,"Authority: a signer constraint exists — candidate: only that authority can move funds."],
    [/seeds\s*=/,"Account derivation: PDA seeds declared — candidate: no substitute account is accepted."],
    [/invoke|CpiContext|token::transfer/,"Cross-program call: candidate: the call target is pinned, not caller-supplied."],
    [/reserve|liquidity|swap/,"Pool: candidate: the pool invariant never decreases across a swap after fees."],
    [/margin|liquidat/,"Margin: candidate: liquidation only below maintenance margin, never above it."],
    [/ed25519|Ed25519/,"Quantum readiness: classical authority present — candidate: list every key that can move funds or upgrade, and whether a post-quantum backup is registered."],
    [/winternitz|falcon|ml_dsa|mldsa|slh_dsa|xmss/i,"Quantum readiness: post-quantum code present — candidate: one-time keys never reused, no classical fallback path."]
  ];
  function proofDrafts(src){
    var out=[];
    for(var i=0;i<PROOF_SIGNALS.length;i++){
      if(PROOF_SIGNALS[i][0].test(src)) out.push(PROOF_SIGNALS[i][1]);
    }
    return out;
  }
  function proofPrice(solUsd){
    var usdc=0.25;
    return {usdc:usdc,sol:solUsd>0?usdc/solUsd:null};
  }
  (function(){
    var btn=document.getElementById("proofRun");
    if(!btn) return;
    btn.addEventListener("click",function(){
      var src=document.getElementById("proofSrc").value||"";
      var out=document.getElementById("proofOut");
      var drafts=proofDrafts(src);
      out.textContent=drafts.length
        ? drafts.map(function(d){return "Draft — needs human approval: "+d;}).join("\n")
        : "No candidate invariants drafted from that text. Paste Anchor/Rust program source.";
      out.hidden=false;
    });
  })();
