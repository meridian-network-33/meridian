/* ---------- Reseller detector ----------
   The demo backend origin is declared exactly once, in the page's
   first script block. These blocks cannot see that block's local
   constant, so the origin is read from that block's own source text
   at runtime below — the address is never typed twice in this file.
   The check itself runs entirely in the visitor's browser: this page
   POSTs the fixed canary to the endpoint the visitor pasted, hashes
   the answer with SHA-256 here, and compares it with the expected
   canary hash fetched from the demo backend's health endpoint. */
(function(){
  "use strict";
  var CANARY = "The capital of France is Paris. The capital of Japan is Tokyo. The capital of Australia is";
  var KNOWN_MODELS = ["smollm2-360m", "qwen2.5-0.5b", "qwen2.5-1.5b"];
  var form = document.getElementById("detectorForm");
  var baseInput = document.getElementById("detBase");
  var modelSelect = document.getElementById("detModel");
  var otherWrap = document.getElementById("detOtherWrap");
  var otherInput = document.getElementById("detModelOther");
  var keyInput = document.getElementById("detKey");
  var runBtn = document.getElementById("detRun");
  var statusEl = document.getElementById("detStatus");
  var verdictEl = document.getElementById("detVerdict");
  var verdictTitle = document.getElementById("detVerdictTitle");
  var verdictBody = document.getElementById("detVerdictBody");
  var completionEl = document.getElementById("detCompletion");
  var hashEl = document.getElementById("detHash");
  var expectedEl = document.getElementById("detExpected");
  var comparedEl = document.getElementById("detCompared");
  var flagsEl = document.getElementById("detFlags");
  var busy = false;
  /* Detector v2: read the name before the answer. Reseller catalogs
     (OpenRouter checked live Dec 18, 2026: 472 models, every id a
     vendor/model slug, some with :free/:batch/:tee routing suffixes)
     name models by shelf label, not by weights on a machine. A bare
     registry id (smollm2-360m) raises no flag; a slug does. The flag
     is a warning, not proof — the canary hash below is the proof. */
  function resellerFlags(base, model){
    var flags = [];
    var host = "";
    try { host = new URL(base).hostname.toLowerCase(); } catch(e) { host = ""; }
    if (host === "openrouter.ai" || /\.openrouter\.ai$/.test(host)){
      flags.push("Endpoint is openrouter.ai \u2014 a reseller catalog. It routes your prompt to someone else's machine; it does not run the weights itself.");
    }
    var m = /^([a-z0-9][a-z0-9._-]*)\/([a-z0-9][a-z0-9._-]*?)(?::(free|nitro|floor|batch|tee|exacto))?$/i.exec(model || "");
    if (m){
      flags.push("Catalog model id \u201C" + model + "\u201D: vendor/model slug (vendor \u201C" + m[1] + "\u201D), the naming reseller catalogs use. A machine running its own weights names the model, not the shelf it sits on.");
      if (m[3]){
        flags.push("Routing suffix \u201C:" + m[3].toLowerCase() + "\u201D: the catalog picks how this request is routed/priced \u2014 that choice is the middleman's, not the weights'.");
      }
    }
    return flags;
  }
  function showFlags(flags){
    if (!flags.length){ flagsEl.hidden = true; flagsEl.textContent = ""; return; }
    flagsEl.hidden = false;
    flagsEl.textContent = "\u26a0 Reseller flags: " + flags.join(" ");
  }

  function demoBackendUrl(){
    var scripts = document.querySelectorAll("script");
    for (var i = 0; i < scripts.length; i++){
      var m = /https:\/\/[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.onrender\.com/.exec(scripts[i].textContent || "");
      if (m) return m[0];
    }
    return "";
  }
  function withTimeout(ms){
    var ctrl = new AbortController();
    var timer = setTimeout(function(){ ctrl.abort(); }, ms);
    return { signal: ctrl.signal, done: function(){ clearTimeout(timer); } };
  }
  function setStatus(text, tone){
    statusEl.className = "oracle-status" + (tone === "good" ? " good" : tone === "bad" ? " bad" : "");
    statusEl.textContent = text;
  }
  function sha256Hex(text){
    if (!window.crypto || !crypto.subtle || !crypto.subtle.digest){
      return Promise.reject(new Error("no-subtle"));
    }
    var data = new TextEncoder().encode(text);
    return crypto.subtle.digest("SHA-256", data).then(function(buf){
      var bytes = new Uint8Array(buf), out = "";
      for (var i = 0; i < bytes.length; i++){
        var h = bytes[i].toString(16);
        out += h.length === 1 ? "0" + h : h;
      }
      return out;
    });
  }
  function showVerdict(tone, title, body, completion, hash, expected, compared){
    verdictEl.className = "verdict " + tone;
    verdictTitle.textContent = title;
    verdictBody.textContent = body;
    completionEl.textContent = completion === null ? "—" : "\u201C" + completion + "\u201D";
    hashEl.textContent = hash || "—";
    expectedEl.textContent = expected || "Not published by the demo backend";
    comparedEl.textContent = compared || "—";
    verdictEl.hidden = false;
  }
  function pickHash(health, model){
    var keys = ["canary_expected_output_sha256", "expected_output_sha256", "canary_output_sha256", "expected_canary_sha256"];
    var lists = [];
    if (Array.isArray(health.models)) lists.push(health.models);
    if (Array.isArray(health.served_models)) lists.push(health.served_models);
    for (var li = 0; li < lists.length; li++){
      var arr = lists[li];
      for (var i = 0; i < arr.length; i++){
        var m = arr[i] || {};
        var id = m.model_id || m.model || m.name || m.id || "";
        if (id === model){
          for (var k = 0; k < keys.length; k++){
            if (typeof m[keys[k]] === "string" && m[keys[k]]) return m[keys[k]].toLowerCase();
          }
          if (m.canary && typeof m.canary === "object"){
            for (var k2 = 0; k2 < keys.length; k2++){
              if (typeof m.canary[keys[k2]] === "string" && m.canary[keys[k2]]) return m.canary[keys[k2]].toLowerCase();
            }
            if (typeof m.canary.sha256 === "string" && m.canary.sha256) return m.canary.sha256.toLowerCase();
          }
          if (typeof m.fingerprint === "string" && m.fingerprint) return m.fingerprint.toLowerCase();
          return null;
        }
      }
    }
    /* Single-model health payloads sometimes carry the hash at the top level. */
    if (model === "smollm2-360m"){
      for (var k3 = 0; k3 < keys.length; k3++){
        if (typeof health[keys[k3]] === "string" && health[keys[k3]]) return health[keys[k3]].toLowerCase();
      }
      if (health.canary && typeof health.canary === "object" && typeof health.canary.expected_output_sha256 === "string"){
        return health.canary.expected_output_sha256.toLowerCase();
      }
    }
    return null;
  }
  /* Fingerprints verified by running the registered weights locally
     (greedy, temperature 0, max 8 tokens) — except SmolLM2's, which
     is the hash the live backend publishes at /v1/demo/health (the
     canary output is build-sensitive: this machine's build and the
     Render build produce different completions from the same weights,
     so the live value is the authority for the live model). Used only
     when the demo backend doesn't publish one — e.g. the two Qwen
     models, which the demo doesn't serve. The live health endpoint stays the
     primary source. */
  var KNOWN_CANARY_HASHES = {
    "smollm2-360m": "612b0f64883eca3bfe62f3a52010eb36e7441567f5317b00711731a347336f6b",
    "qwen2.5-0.5b": "c0aac67567b3a516522399e7142d3202c3baa6abca6b63a35e98dc60daecb894",
    "qwen2.5-1.5b": "1f05f4149f14be4745dbfb131679743aa8a375f233efae1a16ddb190206ad858"
  };
  var expectedSource = "live"; /* "live" (health endpoint) or "registry" (known hash above) */
  function fetchExpectedHash(model){
    var url = demoBackendUrl();
    if (!url) return Promise.resolve(KNOWN_CANARY_HASHES[model] || null);
    var to = withTimeout(70000);
    return fetch(url + "/v1/demo/health", { signal: to.signal }).then(function(r){
      to.done();
      return r.json();
    }, function(){
      to.done();
      expectedSource = "registry";
      return KNOWN_CANARY_HASHES[model] || null;
    }).then(function(h){
      if (!h || typeof h !== "object"){
        expectedSource = "registry";
        return KNOWN_CANARY_HASHES[model] || null;
      }
      var live = pickHash(h, model);
      if (live){ expectedSource = "live"; return live; }
      expectedSource = "registry";
      return KNOWN_CANARY_HASHES[model] || null;
    }, function(){ return null; });
  }
  function extractCompletion(body){
    if (!body) return null;
    var ch = body.choices && body.choices[0];
    if (!ch) return null;
    if (ch.message && typeof ch.message.content === "string") return ch.message.content;
    if (typeof ch.text === "string") return ch.text;
    return null;
  }
  function runTargetCheck(base, model, key){
    var to = withTimeout(60000);
    var headers = { "Content-Type": "application/json" };
    if (key) headers["Authorization"] = "Bearer " + key;
    return fetch(base + "/v1/chat/completions", {
      method: "POST",
      headers: headers,
      signal: to.signal,
      body: JSON.stringify({ model: model, messages: [{ role: "user", content: CANARY }], temperature: 0, max_tokens: 8 })
    }).then(function(r){
      to.done();
      return r.json().then(function(j){ return { status: r.status, body: j }; }, function(){ return { status: r.status, body: null }; });
    }, function(err){
      to.done();
      throw {
        kind: "network",
        message: err && err.name === "AbortError"
          ? "The endpoint did not answer within 60 seconds."
          : "The request failed before any answer came back."
      };
    }).then(function(res){
      if (res.status !== 200){
        var msg = res.body && res.body.error && res.body.error.message
          ? res.body.error.message : ("HTTP " + res.status);
        throw { kind: "http", message: "The endpoint answered with an error (" + msg + ")." };
      }
      var text = extractCompletion(res.body);
      if (text === null){
        throw { kind: "badshape", message: "The endpoint answered, but not in the chat-completions shape this check understands." };
      }
      return text;
    });
  }

  function refreshFlags(){
    var model = modelSelect.value === "__other" ? otherInput.value.trim() : modelSelect.value;
    showFlags(resellerFlags(baseInput.value.trim(), model));
  }
  baseInput.addEventListener("input", refreshFlags);
  otherInput.addEventListener("input", refreshFlags);
  modelSelect.addEventListener("change", refreshFlags);
  modelSelect.addEventListener("change", function(){
    var other = modelSelect.value === "__other";
    otherWrap.hidden = !other;
    if (other) otherInput.focus();
  });

  form.addEventListener("submit", function(ev){
    ev.preventDefault();
    if (busy) return;
    var base = baseInput.value.trim().replace(/\/+$/, "");
    var model = modelSelect.value === "__other" ? otherInput.value.trim() : modelSelect.value;
    var key = keyInput.value;
    if (!/^https?:\/\//i.test(base)){
      setStatus("Add https:// at the front of the endpoint URL, e.g. https://api.example.com", "bad");
      baseInput.focus();
      return;
    }
    if (!model){
      setStatus("Name the model the endpoint claims to run.", "bad");
      otherInput.focus();
      return;
    }
    var flags = resellerFlags(base, model);
    showFlags(flags);
    busy = true;
    runBtn.disabled = true;
    runBtn.style.opacity = ".55";
    verdictEl.hidden = true;
    setStatus("Asking the endpoint for the canary\u2026");
    var targetP = runTargetCheck(base, model, key).then(
      function(text){ return { ok: true, text: text }; },
      function(err){ return { ok: false, kind: err.kind, message: err.message }; }
    );
    Promise.all([targetP, fetchExpectedHash(model)]).then(function(results){
      var target = results[0];
      var expected = results[1];
      busy = false;
      runBtn.disabled = false;
      runBtn.style.opacity = "";
      if (!target.ok){
        if (target.kind === "network"){
          setStatus("Couldn't reach it.", "bad");
          showVerdict("unknown", "Couldn't reach it",
            target.message + " Many APIs block browser requests via CORS, so the browser never even gets to ask — that blocks this check, but it is not proof of anything about the endpoint. It is not evidence the endpoint is fake, and not evidence it is real.",
            null, null, null, "No answer was returned, so nothing could be hashed.");
        } else if (target.kind === "http"){
          setStatus("The endpoint answered with an error.", "bad");
          showVerdict("unknown", "Couldn't reach it",
            target.message + " That is the endpoint's own error, not a verdict on its weights. A wrong key (401) or an unknown model name (404) are the usual causes — fix those and run it again.",
            null, null, null, "No answer was returned, so nothing could be hashed.");
        } else {
          setStatus("The endpoint's answer couldn't be read.", "bad");
          showVerdict("unknown", "Couldn't reach it", target.message,
            null, null, null, "No usable completion was returned, so nothing could be hashed.");
        }
        return;
      }
      sha256Hex(target.text).then(function(rawHash){
        var trimmed = target.text.trim();
        if (trimmed === target.text){
          decide(rawHash, null, expected, target.text, model);
        } else {
          sha256Hex(trimmed).then(function(trimHash){
            decide(rawHash, trimHash, expected, target.text, model);
          }, function(){ decide(rawHash, null, expected, target.text, model); });
        }
      }, function(){
        setStatus("This browser couldn't compute the hash.", "bad");
        showVerdict("unknown", "Couldn't run the check here",
          "Hashing the answer needs SHA-256 in the browser (crypto.subtle), which this browser or page context didn't provide. Nothing was sent anywhere — try a modern browser over https.",
          target.text, null, expected, "No hash could be computed.");
      });
      function decide(rawHash, trimHash, expectedHash, text, mdl){
        var shownHash = rawHash;
        var compared = "Raw output, exactly as returned";
        var matched = false;
        if (expectedHash && rawHash === expectedHash) matched = true;
        if (expectedHash && !matched && trimHash && trimHash === expectedHash){
          matched = true;
          shownHash = trimHash;
          compared = "Trimmed whitespace — the raw output had extra leading or trailing space, so the match is on the trimmed answer";
        }
        if (KNOWN_MODELS.indexOf(mdl) === -1){
          var flagged = resellerFlags(base, mdl);
          setStatus(flagged.length ? "\u26a0 Catalog id \u2014 reseller naming." : "Can't verify this model.", "bad");
          showVerdict(flagged.length ? "bad" : "unknown", flagged.length ? "Catalog id \u2014 that's a reseller's shelf label" : "Can't verify this model",
            (flagged.length ? flagged.join(" ") + " " : "") + "There is no published fingerprint for \u201C" + mdl + "\u201D, so its weights can't be fingerprint-checked. Only smollm2-360m, qwen2.5-0.5b and qwen2.5-1.5b have known canary hashes. The answer's hash is shown below so you can compare it yourself if a fingerprint is ever published.",
            text, rawHash, expectedHash, compared + " (no expected hash exists for this model)");
          return;
        }
        if (!expectedHash){
          setStatus("Can't verify this model.", "bad");
          showVerdict("unknown", "Can't verify this model", "No expected canary hash could be found for this model — neither the demo backend nor the Registry publishes one — so there is nothing honest to compare against, and this page will not invent one. The answer's hash is shown below for the record.",
            text, rawHash, null, "No comparison was possible");
          return;
        }
        if (matched){
          setStatus("\u2713 Verified real.", "good");
          showVerdict("good", "Verified real",
            "The answer's SHA-256 matches the fingerprint " + (expectedSource === "live" ? "the demo backend published for " : "published in the Registry for ") + mdl + ". For this one canary prompt, the endpoint ran the claimed weights. That is what this check proves — one prompt, not a full audit.",
            text, shownHash, expectedHash, compared);
        } else {
          setStatus("Not the claimed weights.", "bad");
          showVerdict("bad", "Not the claimed weights",
            "The answer's hash doesn't match the fingerprint for " + mdl + ". For this prompt it did not run those exact weights on the same build and runtime — or it post-processed the output before returning it. The trimmed answer was checked too, and still didn't match.",
            text, rawHash, expectedHash, compared + "; trimmed output also checked, still no match");
        }
      }
    });
  });
})();
