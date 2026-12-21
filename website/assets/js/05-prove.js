  /* Prove any provider — standalone block; the two terminal checks,
     re-rendered from one data table per model so the hashes, file
     names, download URLs and ports can never drift apart. */
  (function(){
    "use strict";
    var DEMO_URL = "https://meridian-demo-3z7h.onrender.com";
    var PROVE = {
      "smollm2-360m": {
        file: "smollm2-360m-instruct-q8_0.gguf",
        hf: "https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/resolve/main/smollm2-360m-instruct-q8_0.gguf?download=true",
        weights: "48ab3034d0dd401fbc721eb1df3217902fee7dab9078992d66431f09b7750201",
        canary: "612b0f64883eca3bfe62f3a52010eb36e7441567f5317b00711731a347336f6b",
        port: 8102
      },
      "qwen2.5-0.5b": {
        file: "qwen2.5-0.5b-instruct-q4_k_m.gguf",
        hf: "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf",
        weights: "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db",
        canary: "c0aac67567b3a516522399e7142d3202c3baa6abca6b63a35e98dc60daecb894",
        port: 8101
      },
      "qwen2.5-1.5b": {
        file: "qwen2.5-1.5b-instruct-q4_k_m.gguf",
        hf: "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf",
        weights: "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e",
        canary: "1f05f4149f14be4745dbfb131679743aa8a375f233efae1a16ddb190206ad858",
        port: 8104
      }
    };
    var model = "smollm2-360m";
    var target = "demo";
    var btnSmol = document.getElementById("proveModelSmol");
    var btnQwen = document.getElementById("proveModelQwen");
    var btnQwen15 = document.getElementById("proveModelQwen15");
    var btnDemo = document.getElementById("proveTargetDemo");
    var btnOwn = document.getElementById("proveTargetOwn");
    var weightsCode = document.getElementById("proveWeightsCode");
    var canaryCode = document.getElementById("proveCanaryCode");
    var demoNote = document.getElementById("proveDemoNote");
    var btnWeightsCopy = document.getElementById("proveWeightsCopy");
    var btnCanaryCopy = document.getElementById("proveCanaryCopy");
    if(!btnSmol || !btnQwen || !btnQwen15 || !btnDemo || !btnOwn || !weightsCode ||
       !canaryCode || !demoNote || !btnWeightsCopy || !btnCanaryCopy) return;

    function weightsText(m){
      var p = PROVE[m];
      return "# the weights file — download it, hash it, compare it to the Registry\n" +
        "curl -sL -o " + p.file + " \"" + p.hf + "\"\n" +
        "echo \"" + p.weights + "  " + p.file + "\" | sha256sum -c -\n" +
        "# → " + p.file + ": OK";
    }
    function canaryDemoText(m){
      var p = PROVE[m];
      return "# the public demo — its health endpoint re-runs all four gates on every read\n" +
        "curl -s " + DEMO_URL + "/v1/demo/health | python3 -c \"import json,sys; d=json.load(sys.stdin); m=[x for x in d['models'] if x['model_id']=='" + m + "'][0]; print('verified:', m['verified']); print('canary matches Registry:', m['canary_expected_output_sha256']=='" + p.canary + "')\"\n" +
        "# → verified: True\n" +
        "# → canary matches Registry: True";
    }
    function canaryOwnText(m){
      var p = PROVE[m];
      return "# your own provider — it must hand you the canary output to hash, live\n" +
        "curl -s -X POST http://127.0.0.1:" + p.port + "/v1/fingerprint -H 'Content-Type: application/json' -d '{}' | python3 -c \"import json,sys; d=json.load(sys.stdin); print('live hash:                ', d['output_sha256']); print('matches its own manifest:', d['output_sha256']==d['expected_output_sha256']); print('matches the Registry:     ', d['output_sha256']=='" + p.canary + "')\"\n" +
        "# → live hash:                 " + p.canary + "\n" +
        "# → matches its own manifest: True\n" +
        "# → matches the Registry:      True";
    }
    function render(){
      btnSmol.setAttribute("aria-pressed", model === "smollm2-360m" ? "true" : "false");
      btnQwen.setAttribute("aria-pressed", model === "qwen2.5-0.5b" ? "true" : "false");
      btnQwen15.setAttribute("aria-pressed", model === "qwen2.5-1.5b" ? "true" : "false");
      btnDemo.setAttribute("aria-pressed", target === "demo" ? "true" : "false");
      btnOwn.setAttribute("aria-pressed", target === "own" ? "true" : "false");
      weightsCode.textContent = weightsText(model);
      var demoAvailable = !(model !== "smollm2-360m" && target === "demo");
      demoNote.hidden = demoAvailable;
      canaryCode.textContent = (target === "demo" && demoAvailable) ? canaryDemoText(model) : canaryOwnText(model);
    }
    function flash(btn){
      var old = btn.textContent;
      btn.textContent = "Copied ✓";
      setTimeout(function(){ btn.textContent = old; }, 1600);
    }
    function copyText(btn, el){
      var text = el.textContent;
      function done(){ flash(btn); }
      function fallback(){
        var ta = document.createElement("textarea");
        ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
        document.body.appendChild(ta); ta.select();
        try { document.execCommand("copy"); done(); }
        catch(e){ btn.textContent = "Copy failed"; }
        document.body.removeChild(ta);
      }
      if(navigator.clipboard && navigator.clipboard.writeText){
        navigator.clipboard.writeText(text).then(done, fallback);
      } else { fallback(); }
    }
    btnSmol.addEventListener("click", function(){ model = "smollm2-360m"; render(); });
    btnQwen.addEventListener("click", function(){ model = "qwen2.5-0.5b"; render(); });
    btnQwen15.addEventListener("click", function(){ model = "qwen2.5-1.5b"; render(); });
    btnDemo.addEventListener("click", function(){ target = "demo"; render(); });
    btnOwn.addEventListener("click", function(){ target = "own"; render(); });
    btnWeightsCopy.addEventListener("click", function(){ copyText(this, weightsCode); });
    btnCanaryCopy.addEventListener("click", function(){ copyText(this, canaryCode); });
    render();
  })();
  
