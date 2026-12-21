  /* ---------- The Ledger (Day 13) ----------
     Renders every voucher from website/assets/ledger.json — the
     snapshot scripts/export_ledger.py generates from the real
     router/ledger.jsonl after verifying each entry's Ed25519
     signature and usage chain. Best-effort: the static rows in
     the HTML are the same entries, stamped, so the section is
     complete even if the fetch fails. */
  (function(){
    "use strict";
    fetch("assets/ledger.json").then(function(r){
      if (!r.ok) throw new Error("ledger.json " + r.status);
      return r.json();
    }).then(function(data){
      var body = document.getElementById("ledgerBody");
      var stamp = document.getElementById("ledgerStamp");
      if (!body || !data || !data.entries) return;
      var html = "";
      data.entries.forEach(function(e){
        var d = new Date(e.issued_utc);
        var months = ["Jan","Feb","Mar","Apr","May","Jun",
          "Jul","Aug","Sep","Oct","Nov","Dec"];
        var when = months[d.getUTCMonth()] + " " + d.getUTCDate()
          + ", " + ("0" + d.getUTCHours()).slice(-2)
          + ":" + ("0" + d.getUTCMinutes()).slice(-2) + " UTC";
        var checks = (e.signature_valid && e.usage_chain_valid)
          ? "&#10003; sig &middot; &#10003; chain" : "not verified";
        html += "<tr><th scope=\"row\">" + e.seq + "</th>"
          + "<td>" + when + "</td>"
          + "<td><span class=\"mono\">" + e.channel + "</span></td>"
          + "<td><span class=\"mono\">" + e.model + "</span></td>"
          + "<td>" + e.tokens + "</td>"
          + "<td>" + e.cost_micro_usd + " &micro;$</td>"
          + "<td>" + e.cumulative_micro_usd + " &micro;$</td>"
          + "<td><span class=\"mono\">" + e.usage_head + "</span></td>"
          + "<td><span class=\"mono\">" + e.signature + "</span></td>"
          + "<td>" + checks + "</td></tr>";
      });
      body.innerHTML = html;
      if (stamp && data.total){
        stamp.textContent = "Ledger: " + data.ledger_entries
          + " vouchers · " + data.total.tokens + " tokens · "
          + data.total.earned_micro_usd + " µ$ = "
          + data.total.earned_usdc + " USDC · all "
          + data.ledger_entries
          + " verified (signature + usage chain) · generated "
          + (data.generated_utc || "").slice(0, 10) + " (UTC)";
      }
    }).catch(function(){ /* static rows stay; they are the same entries */ });
  })();
  
