  /* Regex intake. Draft candidate invariants from pasted source.
     Pattern hits require review. Mirrors proof/proofseat.py SIGNALS. */
  var PROOF_SIGNALS=[
    [/checked_add|checked_sub|checked_mul/,"Arithmetic: checked operations found. Candidate invariant: overflow paths cannot change balances."],
    [/has_one\s*=\s*authority|Signer</,"Authority: signer constraint found. Candidate invariant: fund movement requires that authority."],
    [/seeds\s*=/,"PDA: seeds declaration found. Candidate invariant: substituted accounts are rejected."],
    [/invoke|CpiContext|token::transfer/,"CPI: call site found. Candidate invariant: target program ID is fixed in code."],
    [/reserve|liquidity|swap/,"Pool: swap/reserve code found. Candidate invariant: pool value does not decrease after fees."],
    [/margin|liquidat/,"Margin: liquidation code found. Candidate invariant: liquidation requires equity below maintenance margin."],
    [/ed25519|Ed25519/,"Quantum migration: Ed25519 reference found. Candidate check: inventory upgrade authority and authorities identified during review; record post-quantum backup status where a registry exists."],
    [/winternitz|falcon|ml_dsa|mldsa|slh_dsa|xmss/i,"Quantum migration: post-quantum scheme reference found. Candidate invariant: one-time keys are not reused and verification has no classical fallback."]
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
        ? drafts.map(function(d){return "Draft, review required: "+d;}).join("\n")
        : "No pattern hits. Paste Anchor/Rust source.";
      out.hidden=false;
    });
  })();
