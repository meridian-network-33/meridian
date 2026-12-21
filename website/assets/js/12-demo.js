(function(){
  "use strict";

  /* ---------- Live demo backend ----------
     Fill this in with the deployed demo backend URL (demo/server.py),
     e.g. "https://<user>-meridian-demo.hf.space". No trailing slash.
     Leave it empty and the "Try it live" panel shows a not-connected
     state and its Run button stays disabled. Everything else on the
     page works either way. */
  const DEMO_API_URL = "https://meridian-demo-3z7h.onrender.com";
  window.MERIDIAN_DEMO_API_URL = DEMO_API_URL;

  /* ---------- Copy buttons ---------- */
  var texts = {
    voucher: "meridian-voucher/1\nchannel=<channel id>\ntotal_micro_usd=<cumulative integer>\nusage=<sha256 hex of the usage chain head>\nissued=<unix seconds>",
    start: "./start.sh\n\ncurl -s http://127.0.0.1:7171/v1/chat/completions \\\n  -H 'Content-Type: application/json' \\\n  -d '{\"model\": \"qwen2.5-0.5b\", \"messages\": [{\"role\": \"user\", \"content\": \"What is the capital of France? Answer in one word.\"}], \"max_tokens\": 32, \"temperature\": 0}'\n\n./stop.sh",
    verify: "grep -ri \"openrouter\" provider/ router/ tests/\nsha256sum models/*.gguf\ncurl -s http://127.0.0.1:8101/v1/manifest | python3 -m json.tool\ncurl -s -X POST http://127.0.0.1:8101/v1/fingerprint | python3 -m json.tool",
    realvoucher: "meridian-voucher/1\nchannel=chan-qwen-001\ntotal_micro_usd=1\nusage=1a62497ee4e9c94fb71a50d2d3c9afc6302c1d7a07b95451a01e6f19819101f0\nissued=1794043877\n\nsignature (hex, 64 bytes)\n8947259b2fc0e34a232e2314e787dd62b16fd0748fc90f039cbd5bd702c9bcffe36b1da20e148e179defb9eeffc4c3ed6a88b74be05df393868f3e61e1074d0a\n\nsession public key (hex, 32 bytes)\n265df3ab8423d6985a60c6ce1317b0cd3d59fa6ca89ef26a08f2b6f65cabf158",
    verifyvoucher: ".venv/bin/python3 - <<'EOF'\nimport json, sys\nsys.path.insert(0, \"router\")\nfrom voucher import SessionKey, canonical_message\ne = json.loads(open(\"router/ledger.jsonl\").readline())\nmsg = canonical_message(e[\"channel\"], e[\"cumulative_micro_usd\"], e[\"usage_head\"], e[\"issued\"])\nassert msg.decode() == e[\"voucher_message\"]\nprint(SessionKey.verify(e[\"session_public_key_hex\"], msg, bytes.fromhex(e[\"voucher_signature_hex\"])))\nEOF\n# → True",
    verifyledger: ".venv/bin/python3 - <<'EOF'\nimport json, sys\nsys.path.insert(0, \"router\")\nfrom voucher import SessionKey, canonical_message, usage_genesis, usage_next\nok = True\nchains = {}\nfor line in open(\"router/ledger.jsonl\"):\n    e = json.loads(line)\n    msg = canonical_message(e[\"channel\"], e[\"cumulative_micro_usd\"], e[\"usage_head\"], e[\"issued\"])\n    ok &= msg.decode() == e[\"voucher_message\"]\n    ok &= SessionKey.verify(e[\"session_public_key_hex\"], msg, bytes.fromhex(e[\"voucher_signature_hex\"]))\n    key = (e[\"channel\"], e[\"session_public_key_hex\"])\n    rec = f'{e[\"channel\"]}|{e[\"model\"]}|{e[\"prompt_tokens\"]}|{e[\"completion_tokens\"]}|{e[\"cost_micro_usd\"]}'\n    prev = chains.get(key)\n    head = usage_next(usage_genesis(), rec) if prev is None else usage_next(prev, rec)\n    ok &= head.hex() == e[\"usage_head\"]\n    chains[key] = head\nprint(\"all 7 vouchers verify:\", ok)\nEOF\n# → all 7 vouchers verify: True",
    notoken: "grep -riE \"spl.token|token-2022|mint authority|pump.fun\" provider/ router/ tests/ demo/\n# → no matches\n\ngrep -rni --exclude-dir=__pycache__ \"solana\" provider/ router/ tests/ demo/\n# → router/voucher.py:27 — \"replace the local ledger with a Solana program…\"\n\ngrep -n \"no token\" router/voucher.py\n# → 24: * There is no token, no protocol fee, no admin key.",
    tests: "python -m unittest discover -s tests -v"
  };
  function flash(btn, label){
    var old = btn.textContent;
    btn.textContent = label;
    setTimeout(function(){ btn.textContent = old; }, 1600);
  }
  document.querySelectorAll(".copy-btn").forEach(function(btn){
    btn.addEventListener("click", function(){
      var key = btn.getAttribute("data-copy");
      var text = texts[key] || "";
      function done(){ flash(btn, "Copied ✓"); }
      function fallback(){
        var ta = document.createElement("textarea");
        ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
        document.body.appendChild(ta); ta.select();
        try { document.execCommand("copy"); done(); }
        catch(e){ flash(btn, "Copy failed"); }
        document.body.removeChild(ta);
      }
      if (navigator.clipboard && navigator.clipboard.writeText){
        navigator.clipboard.writeText(text).then(done, fallback);
      } else { fallback(); }
    });
  });

  /* ---------- Cost calculator (router's real arithmetic) ---------- */
  var providers = [
    { name: "qwen2.5-0.5b", shrine: "Qwen Shrine · :8101", pin: 200, pout: 500 },
    { name: "qwen2.5-1.5b", shrine: "Qwen 1.5B Shrine · :8104", pin: 400, pout: 1000 },
    { name: "smollm2-360m", shrine: "Smol Shrine, First · :8102", pin: 120, pout: 300 },
    { name: "smollm2-360m", shrine: "Smol Shrine, Second · :8103", pin: 100, pout: 250 }
  ];
  var route = "auto";
  var model = "smollm2-360m";
  var tokIn = document.getElementById("tokIn");
  var tokOut = document.getElementById("tokOut");
  var tokInOut = document.getElementById("tokInOut");
  var tokOutOut = document.getElementById("tokOutOut");
  var results = document.getElementById("calcResults");
  var btnAuto = document.getElementById("routeAuto");
  var btnCheap = document.getElementById("routeCheap");
  var btnQwen = document.getElementById("modelQwen");
  var btnQwen15 = document.getElementById("modelQwen15");
  var btnSmol = document.getElementById("modelSmol");

  function costMicro(tin, tout, p){
    var raw = tin * p.pin + tout * p.pout;
    var c = Math.ceil(raw / 1000000);
    return Math.max(c, 1);
  }
  function fmtUSD(micro){
    if (micro < 1000) return micro + " µ$";
    return "$" + (micro / 1000000).toFixed(6).replace(/0+$/,"").replace(/\.$/,".0");
  }
  /* ---------- Prices in SOL + USDC (Day 2) ----------
     SOL/USD baked in at build time from CoinGecko (Nov 17, 2026: $73.03),
     refreshed live in the browser when CoinGecko answers; the baked-in
     price is the fallback, so the scales never go blank. USDC is 1:1 USD.
     A request here costs lamports, not dollars — 1 SOL = 1e9 lamports. */
  var SOL_USD = 73.03;
  var SOL_STAMP = "Nov 17, 2026";
  var solLive = false;
  function fmtSOL(usd){
    var s = usd / SOL_USD;
    if (s >= 0.01) return s.toFixed(2) + " SOL";
    if (s >= 0.001) return s.toFixed(4) + " SOL";
    return s.toExponential(1) + " SOL";
  }
  function fmtLamports(usd){
    var l = usd / SOL_USD * 1000000000;
    if (l >= 1000) return Math.round(l).toLocaleString() + " lamports";
    if (l >= 1) return (Math.round(l * 10) / 10).toString() + " lamports";
    return l.toExponential(1) + " lamports";
  }
  function fmtUSDC(usd){
    if (usd >= 1) return usd.toFixed(2) + " USDC";
    if (usd >= 0.001) return usd.toFixed(4) + " USDC";
    return usd.toFixed(6).replace(/0+$/,"").replace(/\.$/,"") + " USDC";
  }
  /* ---------- Live Arena prices (Day 8) ----------
     OpenRouter's list, fetched at build time by
     scripts/fetch_arena_prices.py into assets/arena-prices.json.
     These stamped rows are the fallback; the fetch below replaces
     them with the file's numbers when it answers. */
  var elsewherePrices = [
    { name: "OpenRouter · Gemma 3 4B", note: "list, $0.04 / $0.05 per 1M — checked Nov 23, 2026", pin: 40000, pout: 50000 },
    { name: "OpenRouter · Llama 3.3 70B", note: "list, $0.71 / $0.71 per 1M — checked Nov 23, 2026", pin: 710000, pout: 710000 }
  ];
  function renderCalc(){
    var tin = parseInt(tokIn.value, 10), tout = parseInt(tokOut.value, 10);
    tokInOut.textContent = tin.toLocaleString() + " tok";
    tokOutOut.textContent = tout.toLocaleString() + " tok";
    var pool = providers.filter(function(p){ return p.name === model; });
    var rows = pool.map(function(p){
      return { p: p, globalIdx: providers.indexOf(p), cost: costMicro(tin, tout, p) };
    });
    var pick;
    if (route === "cheap"){
      /* the router's own rule: cheapest by published price sum (price_in + price_out),
         not by this request's rounded cost — so ties at 1 µ$ still pick the cheaper shrine */
      pick = rows.slice().sort(function(a,b){
        var sa = a.p.pin + a.p.pout, sb = b.p.pin + b.p.pout;
        return sa - sb || a.globalIdx - b.globalIdx;
      })[0];
    } else {
      pick = rows[0]; /* auto: first verified provider for this model, in registry order */
    }
    var pickIdx = pick.globalIdx;
    results.innerHTML = "";
    rows.forEach(function(r){
      var div = document.createElement("div");
      div.className = "calc-row" + (r.globalIdx === pickIdx ? " winner" : "");
      var who = document.createElement("div"); who.className = "who";
      var b = document.createElement("b"); b.textContent = r.p.name;
      var s = document.createElement("span"); s.textContent = r.p.shrine + " · " + r.p.pin + "/" + r.p.pout + " µ$ per 1M";
      who.appendChild(b); who.appendChild(s);
      div.appendChild(who);
      if (r.globalIdx === pickIdx){
        var tag = document.createElement("span"); tag.className = "tag";
        tag.textContent = route === "cheap" ? ":cheap pick" : "auto pick";
        div.appendChild(tag);
      }
      var cost = document.createElement("div"); cost.className = "cost";
      var cb = document.createElement("b"); cb.textContent = fmtUSD(r.cost);
      var cs = document.createElement("span"); cs.textContent = "per request · ≈ " + fmtLamports(r.cost / 1000000);
      cost.appendChild(cb); cost.appendChild(cs);
      div.appendChild(cost);
      results.appendChild(div);
    });
    /* Elsewhere: the same request priced at OpenRouter's list — fetched
       at build time (Nov 23, 2026) into assets/arena-prices.json by
       scripts/fetch_arena_prices.py, and refreshed live in your browser
       from that file when it answers; elsewherePrices below is the same
       list, stamped, so the rows never go blank.
       Meridian's minds are 0.36–1.5B on CPU; these are 4B and 70B on GPUs.
       Different minds, different prices — the point is the proof, not the size. */
    var elsewhere = elsewherePrices;
    var wrap = document.createElement("div");
    wrap.className = "calc-elsewhere";
    elsewhere.forEach(function(x){
      var c = costMicro(tin, tout, x);
      var div = document.createElement("div");
      div.className = "calc-row";
      var who = document.createElement("div"); who.className = "who";
      var b = document.createElement("b"); b.textContent = x.name;
      var s = document.createElement("span"); s.textContent = x.note;
      who.appendChild(b); who.appendChild(s);
      div.appendChild(who);
      var cost = document.createElement("div"); cost.className = "cost";
      var cb = document.createElement("b"); cb.textContent = fmtUSD(c);
      var cs = document.createElement("span");
      var mult = Math.max(1, Math.round(c / Math.max(pick.cost, 1)));
      cs.textContent = "per request · ≈ " + mult.toLocaleString() + "× the Meridian pick · ≈ " + fmtSOL(c / 1000000);
      cost.appendChild(cb); cost.appendChild(cs);
      div.appendChild(cost);
      wrap.appendChild(div);
    });
    results.appendChild(wrap);
    /* Priced in SOL + USDC: the pick's cost per request and per 1M tokens,
       in the currency crypto people actually think in. */
    var strip = document.createElement("div");
    strip.className = "calc-sol";
    var usdReq = pick.cost / 1000000;
    var perSol = Math.floor(SOL_USD / usdReq);
    var p1 = document.createElement("p");
    var b1 = document.createElement("b");
    b1.textContent = "This request: ≈ " + fmtLamports(usdReq) + " (" + fmtSOL(usdReq) + ") · " + fmtUSDC(usdReq) + ".";
    p1.appendChild(b1);
    var s1 = document.createElement("span");
    s1.textContent = " 1 SOL buys ≈ " + perSol.toLocaleString() + " requests like this one.";
    p1.appendChild(s1);
    strip.appendChild(p1);
    var p2 = document.createElement("p");
    p2.textContent = "Per 1M tokens on the pick: " + pick.p.pin + " µ$ in ≈ " + fmtLamports(pick.p.pin / 1000000) + " · " + pick.p.pout + " µ$ out ≈ " + fmtLamports(pick.p.pout / 1000000) + " (" + fmtUSDC(pick.p.pin / 1000000) + " / " + fmtUSDC(pick.p.pout / 1000000) + "). SOL $" + SOL_USD.toFixed(2) + (solLive ? " — live from CoinGecko." : " — CoinGecko, " + SOL_STAMP + "; refreshes live when CoinGecko answers.");
    strip.appendChild(p2);
    results.appendChild(strip);
  }
  function setRoute(r){
    route = r;
    btnAuto.setAttribute("aria-pressed", r === "auto" ? "true" : "false");
    btnCheap.setAttribute("aria-pressed", r === "cheap" ? "true" : "false");
    btnAuto.textContent = "auto — first verified";
    btnCheap.textContent = ":cheap — lowest price";
    renderCalc();
  }
  btnAuto.addEventListener("click", function(){ setRoute("auto"); });
  btnCheap.addEventListener("click", function(){ setRoute("cheap"); });
  function setModel(m){
    model = m;
    btnQwen.setAttribute("aria-pressed", m === "qwen2.5-0.5b" ? "true" : "false");
    btnQwen15.setAttribute("aria-pressed", m === "qwen2.5-1.5b" ? "true" : "false");
    btnSmol.setAttribute("aria-pressed", m === "smollm2-360m" ? "true" : "false");
    renderCalc();
  }
  btnQwen.addEventListener("click", function(){ setModel("qwen2.5-0.5b"); });
  btnQwen15.addEventListener("click", function(){ setModel("qwen2.5-1.5b"); });
  btnSmol.addEventListener("click", function(){ setModel("smollm2-360m"); });
  tokIn.addEventListener("input", renderCalc);
  tokOut.addEventListener("input", renderCalc);
  /* Live SOL price: CoinGecko's public endpoint, no key. On failure the
     stamped build-time price above stands — the scales never go blank. */
  if (window.fetch){
    fetch("https://api.coingecko.com/api/v3/simple/price?ids=solana&vs_currencies=usd")
      .then(function(r){ return r.json(); })
      .then(function(j){
        if (j && j.solana && typeof j.solana.usd === "number" && j.solana.usd > 0){
          SOL_USD = j.solana.usd; solLive = true; renderCalc();
        }
      })
      .catch(function(){ /* keep the stamped price */ });
    /* Live Arena prices: the build-time snapshot from
       assets/arena-prices.json. When it answers, the calculator's
       "elsewhere" rows and the Arena table's OpenRouter cell use those
       numbers, and the stamp on the table takes the file's date. On
       failure the stamped rows stay — same prices, same date. */
    fetch("assets/arena-prices.json")
      .then(function(r){
        if (!r.ok) throw new Error("arena-prices.json " + r.status);
        return r.json();
      })
      .then(function(j){
        if (j && Array.isArray(j.models) && j.models.length){
          elsewherePrices = j.models.map(function(m){
            return { name: "OpenRouter · " + m.name,
              note: "list, $" + m.prompt_usd_per_1m.toFixed(2) + " / $" + m.completion_usd_per_1m.toFixed(2) + " per 1M — checked " + (j.fetched_date || ""),
              pin: Math.round(m.prompt_usd_per_1m * 1000000),
              pout: Math.round(m.completion_usd_per_1m * 1000000) };
          });
          var cell = document.getElementById("arenaOpenRouterPrice");
          if (cell && j.arena_cell) cell.textContent = j.arena_cell;
          var stamp = document.getElementById("arenaPriceStamp");
          if (stamp && j.fetched_date){
            var b = stamp.getElementsByTagName("b")[0];
            if (b) b.textContent = j.fetched_date;
          }
          renderCalc();
        }
      })
      .catch(function(){ /* keep the stamped prices */ });
  }
  renderCalc();

  /* ---------- Oracle demo ---------- */
  var runBtn = document.getElementById("oracleRun");
  var status = document.getElementById("oracleStatus");
  var checks = Array.prototype.slice.call(document.querySelectorAll("#oracleChecks [data-check]"));
  var running = false;
  runBtn.addEventListener("click", function(){
    if (running) return;
    running = true;
    runBtn.disabled = true;
    runBtn.style.opacity = ".55";
    status.className = "oracle-status";
    status.textContent = "Hermes is on the road to the shrine…";
    checks.forEach(function(li){ li.classList.remove("on","pass"); });
    var i = 0;
    function next(){
      if (i > 0){
        checks[i-1].classList.add("pass");
      }
      if (i >= checks.length){
        status.className = "oracle-status good";
        status.textContent = "✓ Verified — this provider may carry traffic. Re-weighed every 120s.";
        runBtn.disabled = false;
        runBtn.style.opacity = "";
        runBtn.textContent = "Pose it again";
        running = false;
        return;
      }
      checks[i].classList.add("on");
      i++;
      setTimeout(next, 620);
    }
    setTimeout(next, 250);
  });

  /* ---------- Live demo ("Try it live") ----------
     Calls the demo backend (see DEMO_API_URL above). The four gates
     light up from what the backend itself reports — a gate only
     passes if the backend says it passed. */
  var demoRun = document.getElementById("demoRun");
  var demoPrompt = document.getElementById("demoPrompt");
  var demoModel = document.getElementById("demoModel");
  var demoStatus = document.getElementById("demoStatus");
  var demoAnswer = document.getElementById("demoAnswer");
  var demoAnswerText = document.getElementById("demoAnswerText");
  var demoMeta = document.getElementById("demoMeta");
  var demoCount = document.getElementById("demoCount");
  var demoChecks = Array.prototype.slice.call(document.querySelectorAll("#demoChecks [data-check]"));
  var demoBusy = false;

  function demoSetStatus(text, good){
    demoStatus.className = "oracle-status" + (good ? " good" : "");
    demoStatus.textContent = text;
  }
  function demoSetGate(i, state){ /* state: "on" | "pass" | "fail" | "" */
    var li = demoChecks[i];
    if (!li) return;
    li.classList.remove("on", "pass", "fail");
    if (state) li.classList.add(state);
  }
  function demoResetGates(){
    demoChecks.forEach(function(li){ li.classList.remove("on", "pass", "fail"); });
  }
  function demoSetEnabled(on){
    demoRun.disabled = !on;
    demoPrompt.disabled = !on;
    demoModel.disabled = !on;
    demoRun.style.opacity = on ? "" : ".55";
  }
  function demoUpdateCount(){
    demoCount.textContent = demoPrompt.value.length + " / 500";
  }
  demoPrompt.addEventListener("input", demoUpdateCount);
  demoUpdateCount();

  if (!DEMO_API_URL){
    demoSetEnabled(false);
    demoSetStatus("The live demo backend is not connected yet — this panel wakes up once DEMO_API_URL (top of this page's script) points at a deployed demo server. Everything else on this page already works.");
  } else {
    demoSetStatus("Waking the shrines…");
    fetch(DEMO_API_URL + "/v1/demo/health").then(function(r){ return r.json(); }).then(function(h){
      if (h && h.ok){
        demoSetEnabled(true);
        /* Offer only the models this backend actually serves, so a
           single-model deployment never offers a model it can't run. */
        if (h.models && h.models.length){
          demoModel.innerHTML = "";
          h.models.forEach(function(m){
            var o = document.createElement("option");
            o.value = m.model_id; o.textContent = m.model_id;
            demoModel.appendChild(o);
          });
        }
        demoSetStatus("✓ Connected to the live demo backend — " + h.models.map(function(m){ return m.model_id; }).join(" · ") + " verified on local CPU. 10 questions a minute per visitor.", true);
      } else {
        demoSetEnabled(false);
        demoSetStatus("The demo backend answered, but no model is verified right now. Try again shortly.");
      }
    }).catch(function(){
      demoSetEnabled(false);
      demoSetStatus("Could not reach the demo backend at " + DEMO_API_URL + ". It may be starting up (model load takes ~30–60s) — try again in a minute.");
    });
  }

  demoRun.addEventListener("click", function(){
    if (demoBusy || !DEMO_API_URL) return;
    var prompt = demoPrompt.value.trim();
    if (!prompt){ demoSetStatus("Ask something first — the box is empty."); return; }
    demoBusy = true;
    demoSetEnabled(false);
    demoAnswer.hidden = true;
    demoResetGates();
    demoSetStatus("Hermes is carrying your question to the shrine…");
    demoChecks.forEach(function(li, i){
      setTimeout(function(){
        /* only light "on" if the gate hasn't already been decided */
        if (!li.classList.contains("pass") && !li.classList.contains("fail")){
          demoSetGate(i, "on");
        }
      }, 200 + i * 180);
    });
    fetch(DEMO_API_URL + "/v1/demo/chat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({prompt: prompt, model: demoModel.value, max_tokens: 32})
    }).then(function(r){
      return r.json().then(function(j){ return {status: r.status, body: j}; });
    }).then(function(res){
      var b = res.body;
      if (res.status === 200 && b.verified){
        var gates = b.gates || {};
        var states = [gates.weights_sha256_match, gates.oath_ok, gates.fingerprint_match, gates.verified];
        states.forEach(function(ok, i){
          setTimeout(function(){ demoSetGate(i, ok ? "pass" : "fail"); }, 150 + i * 160);
        });
        var wEl = document.querySelector('#demoChecks [data-hash="weights"]');
        if (wEl) wEl.textContent = b.weights_sha256 + "…";
        var fEl = document.querySelector('#demoChecks [data-hash="fingerprint"]');
        if (fEl) fEl.textContent = b.fingerprint + "…";
        demoAnswerText.textContent = b.answer;
        demoMeta.textContent = b.model + " · " + b.prompt_tokens + " in / " + b.completion_tokens + " out · " + b.cost_micro_usd + " µ$ · " + b.latency_ms + " ms · greedy, temperature 0";
        /* Wallet-gated channel (Day 6): tally the answer on the open
           channel, if one is connected — the demo itself stays free. */
        if (window.MeridianChannel && window.MeridianChannel.channel){
          demoMeta.textContent += " · channel " + window.MeridianChannel.channel;
          window.MeridianChannel.recordAnswer(b);
        }
        demoAnswer.hidden = false;
        demoSetStatus("✓ Verified — answered by the real weights on the demo backend's CPU.", true);
      } else if (res.status === 503){
        demoSetStatus("The Oracle refused — the backend's model failed verification, so no answer was served. That is the system working, not failing.");
        demoStatus.className = "oracle-status bad";
      } else if (res.status === 429){
        demoSetStatus("Too many questions — the demo allows 10 per minute per visitor. Wait a moment and ask again.");
        demoStatus.className = "oracle-status bad";
      } else {
        demoSetStatus("The demo backend answered with an error" + (b.error && b.error.message ? ": " + b.error.message : ".") + " Try again.");
        demoStatus.className = "oracle-status bad";
      }
    }).catch(function(){
      demoSetStatus("Could not reach the demo backend. It may be restarting — try again in a minute.");
      demoStatus.className = "oracle-status bad";
    }).finally(function(){
      demoBusy = false;
      demoSetEnabled(true);
      demoRun.textContent = "Ask again";
    });
  });

  /* ---------- Scroll reveals + hero glow parallax ---------- */
  (function(){
    var reducedMotion = false;
    try{ reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches; }catch(e){}
    var hero = document.querySelector(".hero");
    var targets = Array.prototype.slice.call(document.querySelectorAll("main section, .god, .provider, .step, .mini-card, .limit, .vs-card, .run-steps li, .calc, footer"));
    targets.forEach(function(el){ el.classList.add("reveal"); });
    function showAll(){ targets.forEach(function(el){ el.classList.add("in"); }); }
    if (reducedMotion || !window.IntersectionObserver){ showAll(); }
    else{
      var io = new IntersectionObserver(function(entries){
        entries.forEach(function(en){ if(en.isIntersecting){ en.target.classList.add("in"); io.unobserve(en.target); } });
      }, {threshold:0.12, rootMargin:"0px 0px -6% 0px"});
      targets.forEach(function(el){ io.observe(el); });
    }
    if (hero && !reducedMotion){
      var ticking = false;
      window.addEventListener("scroll", function(){
        if (ticking) return; ticking = true;
        requestAnimationFrame(function(){
          var y = window.scrollY || 0;
          hero.style.setProperty("--parallax", Math.min(y*0.18, 90) + "px");
          ticking = false;
        });
      }, {passive:true});
    }
  })();
})();
