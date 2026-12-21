  /* ---------- Provider earnings (Day 7) ----------
     Renders the leaderboard from website/assets/earnings.json — the
     snapshot scripts/aggregate_earnings.py generates from the real
     voucher ledger — and asks the demo backend's health endpoint how
     many requests it has served since it last woke. Both fetches are
     best-effort: the static rows in the HTML are the same numbers,
     stamped, so the section is complete even if either fetch fails.
     The demo answers are free, so they earn nothing — the live line
     says so, instead of folding them into the ledger totals. */
  (function(){
    "use strict";
    function fmtUSDC(v){ return v.toFixed(6); }
    function pct(share){ return Math.round(share * 100) + "%"; }
    fetch("assets/earnings.json").then(function(r){
      if (!r.ok) throw new Error("earnings.json " + r.status);
      return r.json();
    }).then(function(data){
      var body = document.getElementById("earningsBody");
      var stamp = document.getElementById("earningsStamp");
      if (!body || !data || !data.rows) return;
      var html = "";
      data.rows.forEach(function(row){
        html += "<tr><th scope=\"row\">" + row.shrine + " <span class=\"mono\">" + row.model + "</span></th>"
          + "<td>" + row.answers + "</td>"
          + "<td>" + row.tokens + "</td>"
          + "<td>" + row.earned_micro_usd + "</td>"
          + "<td>" + fmtUSDC(row.earned_usdc) + "</td>"
          + "<td>" + pct(row.share) + "</td></tr>";
      });
      html += "<tr><th scope=\"row\">Total — the whole network</th>"
        + "<td><b>" + data.total.answers + "</b></td>"
        + "<td><b>" + data.total.tokens + "</b></td>"
        + "<td><b>" + data.total.earned_micro_usd + "</b></td>"
        + "<td><b>" + fmtUSDC(data.total.earned_usdc) + "</b></td>"
        + "<td><b>100%</b></td></tr>";
      body.innerHTML = html;
      if (stamp){
        stamp.textContent = "Ledger: " + data.ledger_entries + " vouchers · generated "
          + (data.generated_utc || "").slice(0, 10) + " (UTC)";
      }
    }).catch(function(){ /* static rows stay; they are the same numbers */ });
    var live = document.getElementById("earningsLive");
    var api = window.MERIDIAN_DEMO_API_URL;
    if (!live) return;
    if (!api){
      live.textContent = "The demo backend is not connected on this page, so there is no live count — the ledger table above is unaffected.";
      return;
    }
    fetch(api + "/v1/demo/health").then(function(r){
      if (!r.ok) throw new Error("health " + r.status);
      return r.json();
    }).then(function(data){
      var n = (data && typeof data.requests_served === "number") ? data.requests_served : null;
      if (n === null){
        live.textContent = "The demo backend answered, but reported no request count — the ledger table above is unaffected.";
      } else {
        live.textContent = "Live: the demo backend has served " + n + " request" + (n === 1 ? "" : "s") + " since it last woke — and those answers are free, so they earned nothing. The table above is the only money that exists.";
      }
    }).catch(function(){
      live.textContent = "The demo backend could not be reached right now — the free tier sleeps after 15 min idle. The ledger table above is unaffected.";
    });
  })();
  
