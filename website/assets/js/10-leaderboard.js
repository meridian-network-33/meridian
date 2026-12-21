  /* ---------- Provider leaderboard (Day 10) ----------
     Renders the ranked rows from website/assets/leaderboard.json —
     the snapshot scripts/build_leaderboard.py generates from the
     registered channels + the real voucher ledger — and fills the
     public demo row live from the demo backend's health endpoint:
     verified, uptime, requests since wake, last answer. Both fetches
     are best-effort: the static rows in the HTML are the same
     numbers, stamped, so the section is complete even if either
     fetch fails. The demo is a separate deployment, not a ledger
     channel, so its live counts never fold into the ranked totals. */
  (function(){
    "use strict";
    function pad(n){ return (n < 10 ? "0" : "") + n; }
    function fmtClock(d){ return pad(d.getHours()) + ":" + pad(d.getMinutes()); }
    function fmtClockSecs(d){ return fmtClock(d) + ":" + pad(d.getSeconds()); }
    function fmtUptime(secs){
      secs = Math.floor(secs);
      if(secs < 60) return "up " + secs + "s";
      var m = Math.floor(secs / 60);
      if(m < 60) return "up " + m + "m";
      var h = Math.floor(m / 60);
      return "up " + h + "h " + pad(m % 60) + "m";
    }
    function parseTime(v){
      if(v == null) return null;
      var d = null;
      if(typeof v === "number" && isFinite(v)){
        d = new Date(v > 1e12 ? v : v * 1000);
      }else if(typeof v === "string"){
        var t = Date.parse(v);
        if(!isNaN(t)) d = new Date(t);
      }
      return (d && !isNaN(d.getTime())) ? d : null;
    }
    fetch("assets/leaderboard.json").then(function(r){
      if (!r.ok) throw new Error("leaderboard.json " + r.status);
      return r.json();
    }).then(function(data){
      var body = document.getElementById("leaderboardBody");
      var stamp = document.getElementById("leaderboardStamp");
      if (!body || !data || !data.rows) return;
      var html = "";
      data.rows.forEach(function(row){
        html += "<tr><th scope=\"row\">" + row.rank + "</th>"
          + "<td>" + row.shrine + " <span class=\"mono\">" + row.channel + "</span></td>"
          + "<td><span class=\"mono\">" + row.model + "</span></td>"
          + "<td>Local only</td>"
          + "<td>Verified</td>"
          + "<td>&mdash;</td>"
          + "<td>" + row.answers + "</td></tr>";
      });
      body.innerHTML = html;
      if (stamp){
        stamp.textContent = "Ledger: " + data.ledger_entries + " vouchers · generated "
          + (data.generated_utc || "").slice(0, 10) + " (UTC)";
      }
    }).catch(function(){ /* static rows stay; they are the same numbers */ });
    var live = document.getElementById("leaderboardLive");
    var verifiedEl = document.getElementById("lbDemoVerified");
    var uptimeEl = document.getElementById("lbDemoUptime");
    var answersEl = document.getElementById("lbDemoAnswers");
    var api = window.MERIDIAN_DEMO_API_URL;
    if (!live) return;
    if (!api){
      live.textContent = "The demo backend is not connected on this page, so there is no live row — the ranked table above is unaffected.";
      return;
    }
    fetch(api + "/v1/demo/health").then(function(r){
      if (!r.ok) throw new Error("health " + r.status);
      return r.json();
    }).then(function(data){
      var now = new Date();
      var models = (data && Array.isArray(data.models)) ? data.models : [];
      var demo = null;
      for (var i = 0; i < models.length; i++){
        if (models[i] && models[i].model_id === "smollm2-360m"){ demo = models[i]; break; }
      }
      var verified = !!(data && data.ok && demo && demo.verified);
      if (verifiedEl) verifiedEl.textContent = verified ? "Verified" : "Not verified";
      var up = (data && typeof data.uptime_seconds === "number" && isFinite(data.uptime_seconds) && data.uptime_seconds >= 0)
        ? fmtUptime(data.uptime_seconds) : null;
      if (uptimeEl && up) uptimeEl.textContent = up;
      var n = (data && typeof data.requests_served === "number") ? data.requests_served : null;
      if (answersEl && n !== null) answersEl.textContent = n + " since wake";
      var last = parseTime(data ? data.last_request_at : null);
      live.textContent = "Live, checked " + fmtClockSecs(now) + ": the demo has been "
        + (up ? up : "up an unknown time")
        + " and served " + (n === null ? "an unknown number of" : n)
        + " request" + (n === 1 ? "" : "s") + " since it last woke. Last answer: "
        + (last ? fmtClock(last) : "never") + ".";
    }).catch(function(){
      live.textContent = "The demo backend could not be reached right now — the free tier sleeps after 15 min idle. The stamped demo row above is from Nov 25, 2026 at 08:35 CST; the ranked table is unaffected.";
    });
  })();
  
