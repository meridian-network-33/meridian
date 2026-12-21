    /* ---------- Wallet-gated demo channel (Day 6) ----------
       Real wallet UX, still free: detects an injected Solana wallet
       (Phantom / Solflare / Backpack), connects with account access
       only — connect() reveals the public key and asks for NO
       signature, NO transaction. The channel id is derived from the
       public key, the tab is tallied from the live demo's own answers
       (same usage chain as router/voucher.py), and the record lives
       in this browser's localStorage. The demo backend does not
       enforce the channel — the demo stays free and open — and the
       settlement program does not exist yet, so the tab is a record,
       not a bill. Standalone block; the demo panel at the top of the
       page calls window.MeridianChannel.recordAnswer on each verified
       answer. */
    (function(){
      "use strict";

      /* ----- SHA-256, sync and byte-exact (verified against Python's
         hashlib in node before shipping: "abc", the usage genesis
         "meridian-usage/1", and the first ledger entry's usage head
         1a62497e… for chan-qwen-001|qwen2.5-0.5b|41|1|1). ----- */
      var K256 = [
        0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
        0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
        0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
        0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
        0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
        0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
        0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
        0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
      ];
      var H256 = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];
      function rotr(x, n){ return (x >>> n) | (x << (32 - n)); }
      function sha256Bytes(data){
        var l = data.length;
        var paddedLen = (((l + 9 + 63) >> 6) << 6);
        var m = new Uint8Array(paddedLen);
        m.set(data);
        m[l] = 0x80;
        var dv = new DataView(m.buffer);
        dv.setUint32(paddedLen - 4, (l * 8) >>> 0); /* inputs here are tiny; high word is 0 */
        var H = H256.slice();
        var w = new Array(64);
        for (var off = 0; off < paddedLen; off += 64){
          for (var t = 0; t < 16; t++) w[t] = dv.getUint32(off + t * 4);
          for (t = 16; t < 64; t++){
            var s0 = rotr(w[t-15], 7) ^ rotr(w[t-15], 18) ^ (w[t-15] >>> 3);
            var s1 = rotr(w[t-2], 17) ^ rotr(w[t-2], 19) ^ (w[t-2] >>> 10);
            w[t] = (w[t-16] + s0 + w[t-7] + s1) | 0;
          }
          var a=H[0], b=H[1], c=H[2], d=H[3], e=H[4], f=H[5], g=H[6], h=H[7];
          for (t = 0; t < 64; t++){
            var S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
            var ch = (e & f) ^ (~e & g);
            var t1 = (h + S1 + ch + K256[t] + w[t]) | 0;
            var S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
            var maj = (a & b) ^ (a & c) ^ (b & c);
            var t2 = (S0 + maj) | 0;
            h=g; g=f; f=e; e=(d + t1) | 0; d=c; c=b; b=a; a=(t1 + t2) | 0;
          }
          H[0]=(H[0]+a)|0; H[1]=(H[1]+b)|0; H[2]=(H[2]+c)|0; H[3]=(H[3]+d)|0;
          H[4]=(H[4]+e)|0; H[5]=(H[5]+f)|0; H[6]=(H[6]+g)|0; H[7]=(H[7]+h)|0;
        }
        var out = new Uint8Array(32);
        var odv = new DataView(out.buffer);
        for (var i = 0; i < 8; i++) odv.setUint32(i * 4, H[i]);
        return out;
      }
      function utf8(s){
        if (typeof TextEncoder !== "undefined") return new TextEncoder().encode(s);
        var out = [], i, c;
        for (i = 0; i < s.length; i++){
          c = s.charCodeAt(i);
          if (c < 128) out.push(c);
          else if (c < 2048){ out.push(192 | (c >> 6), 128 | (c & 63)); }
          else { out.push(224 | (c >> 12), 128 | ((c >> 6) & 63), 128 | (c & 63)); }
        }
        return new Uint8Array(out);
      }
      function hex(bytes){
        var s = "", i;
        for (i = 0; i < bytes.length; i++){
          var v = bytes[i];
          s += (v < 16 ? "0" : "") + v.toString(16);
        }
        return s;
      }
      function unhex(h){
        var out = new Uint8Array(h.length / 2), i;
        for (i = 0; i < out.length; i++) out[i] = parseInt(h.substr(i * 2, 2), 16);
        return out;
      }
      function concatBytes(a, b){
        var out = new Uint8Array(a.length + b.length);
        out.set(a, 0); out.set(b, a.length);
        return out;
      }
      /* The usage-chain genesis, exactly as in router/voucher.py:
         sha256("meridian-usage/1"). */
      var USAGE_GENESIS_HEX = hex(sha256Bytes(utf8("meridian-usage/1")));

      /* ----- Channel state ----- */
      var STORE_KEY = "meridian-channel-v1";
      var SOL_USD = 70.27; /* Finnhub (Binance SOL/USDT), Nov 21, 2026, 15:34 UTC; refreshed live below */
      var SOL_STAMP = "Nov 21, 2026";
      var solLive = false;
      var channel = null;      /* live, connected channel record, or null */
      var provider = null;     /* the connected wallet provider, or null */
      var providerName = "";

      var elIdle = document.getElementById("walletIdle");
      var elChannel = document.getElementById("walletChannel");
      var elDetect = document.getElementById("walletDetect");
      var elNoWallet = document.getElementById("walletNoWallet");
      var elConnect = document.getElementById("walletConnect");
      var elTitle = document.getElementById("walletChannelTitle");
      var elBody = document.getElementById("walletChannelBody");
      var elPubkey = document.getElementById("walletPubkey");
      var elChannelId = document.getElementById("walletChannelId");
      var elAnswers = document.getElementById("walletAnswers");
      var elTab = document.getElementById("walletTab");
      var elUsage = document.getElementById("walletUsage");
      var elVoucher = document.getElementById("walletVoucher");
      var elSavedNote = document.getElementById("walletSavedNote");
      var elDemoLine = document.getElementById("demoChannelLine");
      if (!elIdle || !elChannel) return;

      function storeGet(){
        try {
          var raw = window.localStorage && window.localStorage.getItem(STORE_KEY);
          return raw ? JSON.parse(raw) : null;
        } catch (e){ return null; }
      }
      function storePut(rec){
        try { if (window.localStorage) window.localStorage.setItem(STORE_KEY, JSON.stringify(rec)); } catch (e){}
      }
      function storeClear(){
        try { if (window.localStorage) window.localStorage.removeItem(STORE_KEY); } catch (e){}
      }
      function channelIdFor(pubkey){
        return "chan-" + hex(sha256Bytes(utf8(pubkey))).slice(0, 12);
      }
      function fmtUSDC(micro){
        var usd = micro / 1000000;
        if (usd >= 1) return usd.toFixed(2) + " USDC";
        if (usd >= 0.001) return usd.toFixed(4) + " USDC";
        return usd.toFixed(6).replace(/0+$/, "").replace(/\.$/, "") + " USDC";
      }
      function fmtLamports(micro){
        var l = (micro / 1000000) / SOL_USD * 1000000000;
        if (l >= 1000) return Math.round(l).toLocaleString("en-US") + " lamports";
        if (l >= 1) return (Math.round(l * 10) / 10).toString() + " lamports";
        return l.toExponential(1) + " lamports";
      }
      function voucherText(rec){
        return "meridian-voucher/1\nchannel=" + rec.channel +
          "\ntotal_micro_usd=" + rec.total_micro_usd +
          "\nusage=" + rec.usage_head +
          "\nissued=" + rec.issued;
      }
      function shortKey(pk){
        return pk.length > 13 ? pk.slice(0, 4) + "…" + pk.slice(-4) : pk;
      }
      function render(){
        if (!channel){
          var saved = storeGet();
          if (saved){
            /* Saved tab, wallet not connected: show the numbers, offer resume. */
            elIdle.hidden = true;
            elChannel.hidden = false;
            elTitle.textContent = "Channel saved — wallet disconnected";
            elBody.textContent = "Your tab is saved in this browser. Reconnect the same wallet to resume it; the demo does not keep a copy.";
            elPubkey.textContent = shortKey(saved.wallet) + "  (" + saved.wallet + ")";
            elChannelId.textContent = saved.channel;
            elAnswers.textContent = String(saved.answers);
            elTab.textContent = saved.total_micro_usd + " µ$ · " + fmtUSDC(saved.total_micro_usd) + " · ≈ " + fmtLamports(saved.total_micro_usd);
            elUsage.textContent = saved.usage_head.slice(0, 16) + "…";
            elVoucher.textContent = voucherText(saved);
            elSavedNote.hidden = false;
            document.getElementById("walletDisconnect").textContent = "Forget this channel";
            if (elDemoLine) elDemoLine.hidden = true;
          } else {
            elIdle.hidden = false;
            elChannel.hidden = true;
            if (elDemoLine) elDemoLine.hidden = true;
          }
          return;
        }
        elIdle.hidden = true;
        elChannel.hidden = false;
        elTitle.textContent = "Channel open — " + providerName;
        elBody.textContent = "Your answers from the live demo are tallied here, on your tab. Nothing is owed — the tab is a record, not a bill.";
        elPubkey.textContent = shortKey(channel.wallet) + "  (" + channel.wallet + ")";
        elChannelId.textContent = channel.channel;
        elAnswers.textContent = String(channel.answers);
        elTab.textContent = channel.total_micro_usd + " µ$ · " + fmtUSDC(channel.total_micro_usd) + " · ≈ " + fmtLamports(channel.total_micro_usd);
        elUsage.textContent = channel.usage_head.slice(0, 16) + "…";
        elVoucher.textContent = voucherText(channel);
        elSavedNote.hidden = true;
        document.getElementById("walletDisconnect").textContent = "Disconnect";
        if (elDemoLine){
          elDemoLine.hidden = false;
          elDemoLine.textContent = "Charged to your channel " + channel.channel + " — " + channel.answers + " answer" + (channel.answers === 1 ? "" : "s") + " · " + channel.total_micro_usd + " µ$ so far. Full tab below ↓";
        }
      }
      function openChannel(name, pubkey){
        var id = channelIdFor(pubkey);
        var saved = storeGet();
        if (saved && saved.channel === id && saved.wallet === pubkey){
          channel = saved; /* resume the same tab */
        } else {
          channel = {
            wallet: pubkey, channel: id, answers: 0,
            total_micro_usd: 0, usage_head: USAGE_GENESIS_HEX,
            issued: Math.floor(Date.now() / 1000), opened: new Date().toISOString()
          };
          storePut(channel);
        }
        providerName = name;
        render();
      }
      /* Called by the demo panel (main script) after each verified answer. */
      function recordAnswer(b){
        if (!channel || !b) return;
        var cost = (typeof b.cost_micro_usd === "number") ? b.cost_micro_usd : 1;
        var record = channel.channel + "|" + (b.model || "?") + "|" +
          (b.prompt_tokens || 0) + "|" + (b.completion_tokens || 0) + "|" + cost;
        channel.usage_head = hex(sha256Bytes(concatBytes(unhex(channel.usage_head), utf8(record))));
        channel.total_micro_usd += cost;
        channel.answers += 1;
        channel.issued = Math.floor(Date.now() / 1000);
        storePut(channel);
        render();
      }
      function detectProviders(){
        var found = [];
        try {
          if (window.solana && window.solana.isPhantom) found.push({name: "Phantom", provider: window.solana});
          if (window.solflare && window.solflare.isSolflare) found.push({name: "Solflare", provider: window.solflare});
          else if (window.solana && window.solana.isSolflare) found.push({name: "Solflare", provider: window.solana});
          if (window.backpack) found.push({name: "Backpack", provider: window.backpack});
          if (!found.length && window.solana) found.push({name: "Solana wallet", provider: window.solana});
        } catch (e){}
        return found;
      }
      function note(text){ if (elDetect) elDetect.textContent = text; }
      function connect(opts){
        var found = detectProviders();
        if (!found.length){
          elNoWallet.hidden = false;
          note("No Solana wallet detected in this browser.");
          return;
        }
        var entry = found[0];
        var p = entry.provider;
        var promise;
        try {
          promise = p.connect ? p.connect(opts || undefined) : Promise.reject(new Error("this wallet has no connect()"));
        } catch (e){
          note("That wallet refused the connection — nothing was connected, nothing was signed.");
          return;
        }
        Promise.resolve(promise).then(function(r){
          var pk = (r && r.publicKey) ? r.publicKey : p.publicKey;
          if (!pk || !pk.toString){
            note("Connected, but the wallet did not share a public key — try disconnecting in the wallet and connecting again.");
            return;
          }
          provider = p;
          providerName = entry.name;
          if (p.on){
            try { p.on("disconnect", function(){ provider = null; channel = null; render(); }); } catch (e){}
            try { p.on("accountChanged", function(next){
              if (!next){ provider = null; channel = null; render(); return; }
              openChannel(entry.name, next.toString ? next.toString() : String(next));
            }); } catch (e){}
          }
          openChannel(entry.name, pk.toString());
          note("Connected to " + entry.name + " — public key only, nothing signed.");
        }).catch(function(){
          note("Connection declined — nothing was connected, nothing was signed.");
        });
      }
      elConnect.addEventListener("click", function(){ connect(); });
      document.getElementById("walletDisconnect").addEventListener("click", function(){
        var p = provider;
        provider = null; channel = null;
        if (p && p.disconnect){ try { p.disconnect(); } catch (e){} }
        if (!storeGet()){ render(); return; }
        /* A saved tab exists: "Disconnect" just drops the live session
           and shows the saved tab; the Forget button clears it. If the
           button already reads "Forget this channel", clear the store. */
        if (this.textContent === "Forget this channel"){ storeClear(); }
        render();
      });
      document.getElementById("walletForget").addEventListener("click", function(){
        var p = provider;
        provider = null; channel = null;
        if (p && p.disconnect){ try { p.disconnect(); } catch (e){} }
        storeClear();
        render();
      });
      function copyText(text, btn, label){
        function done(){ var old = btn.textContent; btn.textContent = "Copied ✓"; setTimeout(function(){ btn.textContent = old; }, 1600); }
        function fallback(){
          var ta = document.createElement("textarea");
          ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
          document.body.appendChild(ta); ta.select();
          try { document.execCommand("copy"); done(); }
          catch (e){ btn.textContent = "Copy failed"; }
          document.body.removeChild(ta);
        }
        if (navigator.clipboard && navigator.clipboard.writeText){
          navigator.clipboard.writeText(text).then(done, fallback);
        } else { fallback(); }
      }
      document.getElementById("walletCopyVoucher").addEventListener("click", function(){
        var rec = channel || storeGet();
        if (rec) copyText(voucherText(rec), this, "Copy");
      });
      document.getElementById("walletCopy").addEventListener("click", function(){
        var rec = channel || storeGet();
        if (rec) copyText(JSON.stringify(rec, null, 2), this, "Copy");
      });
      /* Live SOL price, same pattern as the scales of Themis: the
         stamped price stands when CoinGecko does not answer. */
      if (window.fetch){
        fetch("https://api.coingecko.com/api/v3/simple/price?ids=solana&vs_currencies=usd")
          .then(function(r){ return r.json(); })
          .then(function(j){
            if (j && j.solana && typeof j.solana.usd === "number" && j.solana.usd > 0){
              SOL_USD = j.solana.usd; solLive = true; render();
            }
          })
          .catch(function(){ /* keep the stamped price */ });
      }
      /* On load: a saved tab renders immediately; a previously trusted
         wallet reconnects silently when it allows it. Either way,
         nothing is signed and nothing is spent. */
      render();
      var found = detectProviders();
      if (found.length){
        note(found.map(function(f){ return f.name; }).join(" · ") + " detected — connect to open your channel. Account access only; no signature, no transaction.");
        if (storeGet()){
          try {
            var silent = found[0].provider.connect ? found[0].provider.connect({onlyIfTrusted: true}) : null;
            if (silent && silent.then) silent.then(function(r){
              var pk = (r && r.publicKey) ? r.publicKey : found[0].provider.publicKey;
              if (pk && pk.toString){
                provider = found[0].provider;
                providerName = found[0].name;
                openChannel(found[0].name, pk.toString());
                note("Reconnected to " + found[0].name + " — your saved channel is open again.");
              }
            }).catch(function(){ /* stay on the saved tab; user can reconnect manually */ });
          } catch (e){}
        }
      } else {
        note("No Solana wallet detected in this browser.");
        elNoWallet.hidden = false;
      }
      /* The demo panel's hook. */
      window.MeridianChannel = {
        get channel(){ return channel ? channel.channel : null; },
        recordAnswer: recordAnswer
      };
    })();
    
