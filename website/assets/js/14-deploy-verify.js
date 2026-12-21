(function(){
  var REGISTRY_CANARY={
    "smollm2-360m":"612b0f64883eca3bfe62f3a52010eb36e7441567f5317b00711731a347336f6b",
    "qwen2.5-0.5b":"c0aac67567b3a516522399e7142d3202c3baa6abca6b63a35e98dc60daecb894",
    "qwen2.5-1.5b":"1f05f4149f14be4745dbfb131679743aa8a375f233efae1a16ddb190206ad858"
  };
  function deployHealthUrl(raw){
    var u=String(raw||"").trim().replace(/\/+$/,"");
    if(!u)return "";
    if(!/^https?:\/\//i.test(u))u="https://"+u;
    u=u.replace(/\/v1\/demo\/health$/i,"");
    return u+"/v1/demo/health";
  }
  function deployVerdict(health){
    var lines=[],pass=true;
    if(!health||typeof health!=="object")return {ok:false,lines:["No health answer — that URL is not a Meridian demo backend (or it is still waking)."]};
    if(health.ok!==true){pass=false;lines.push("Backend reports ok: "+String(health.ok)+" — not healthy.");}
    var models=Array.isArray(health.models)?health.models:[];
    if(!models.length){pass=false;lines.push("No models reported — nothing to verify.");}
    models.forEach(function(m){
      var id=String(m.model_id||"?"),canary=String(m.canary_expected_output_sha256||"").toLowerCase();
      if(m.verified!==true){pass=false;lines.push(id+": NOT verified by its own gates — do not trust its answers.");return;}
      var want=REGISTRY_CANARY[id];
      if(!want){pass=false;lines.push(id+": verified, but not in the Registry — its fingerprint "+canary.slice(0,16)+"\u2026 cannot be checked here.");return;}
      if(canary!==want){pass=false;lines.push(id+": verified, but canary "+canary.slice(0,16)+"\u2026 does not match the Registry "+want.slice(0,16)+"\u2026 — different build or different weights; run the #prove check before trusting it.");return;}
      lines.push(id+": verified, fingerprint "+canary.slice(0,16)+"\u2026 matches the Registry.");
    });
    lines.unshift(pass?"PASS — this deploy is running the registered weights.":"NOT VERIFIED — see below.");
    return {ok:pass,lines:lines};
  }
  window.__deployVerify={deployHealthUrl:deployHealthUrl,deployVerdict:deployVerdict};
  var btn=document.getElementById("deployVerifyBtn");
  if(!btn)return;
  btn.addEventListener("click",function(){
    var out=document.getElementById("deployOut");
    var url=deployHealthUrl(document.getElementById("deployUrlIn").value);
    if(!url){out.textContent="Paste your Render URL first.";return;}
    out.textContent="Asking "+url+" — a sleeping free service can take ~50 seconds to wake\u2026";
    var c=new AbortController();var t=setTimeout(function(){c.abort();},90000);
    fetch(url,{signal:c.signal}).then(function(r){
      if(!r.ok)throw new Error("HTTP "+r.status);
      return r.json();
    }).then(function(h){
      clearTimeout(t);
      out.textContent=deployVerdict(h).lines.join("\n");
    }).catch(function(e){
      clearTimeout(t);
      out.textContent="Could not reach that backend ("+(e&&e.name==="AbortError"?"timed out after 90s — still waking, or down":e.message)+"). Slow is not down on a free tier; try once more before calling it broken.";
    });
  });
})();
