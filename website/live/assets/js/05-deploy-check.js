"use strict";
(function(){
  var KNOWN={"smollm2-360m":"612b0f64883eca3bfe62f3a52010eb36e7441567f5317b00711731a347336f6b","qwen2.5-0.5b":"c0aac67567b3a516522399e7142d3202c3baa6abca6b63a35e98dc60daecb894","qwen2.5-1.5b":"1f05f4149f14be4745dbfb131679743aa8a375f233efae1a16ddb190206ad858"};
  var inp=document.getElementById("depUrlIn"),out=document.getElementById("depOut");
  document.getElementById("depCheckBtn").addEventListener("click",function(){
    var u=inp.value.trim().replace(/\/+$/,"").replace(/\/v1\/demo\/health$/i,"");
    if(!u){out.textContent="Paste the address Render gave you first.";return;}
    if(!/^https?:\/\//i.test(u))u="https://"+u;
    out.textContent="Asking "+u+" \u2014 if it was asleep this can take about 50 seconds\u2026";
    var c=new AbortController();var t=setTimeout(function(){c.abort();},90000);
    fetch(u+"/v1/demo/health",{signal:c.signal}).then(function(r){
      if(!r.ok)throw new Error("HTTP "+r.status);
      return r.json();
    }).then(function(h){
      clearTimeout(t);
      var lines=[],pass=h&&h.ok===true&&Array.isArray(h.models)&&h.models.length>0;
      (h.models||[]).forEach(function(m){
        var canary=String(m.canary_expected_output_sha256||"").toLowerCase();
        if(m.verified!==true){pass=false;lines.push(m.model_id+": NOT verified \u2014 do not trust its answers.");}
        else if(!KNOWN[m.model_id]){pass=false;lines.push(m.model_id+": verified, but it is not a model we can check here.");}
        else if(canary!==KNOWN[m.model_id]){pass=false;lines.push(m.model_id+": verified, but its fingerprint does not match the published one \u2014 different build or different model.");}
        else lines.push(m.model_id+": verified, fingerprint "+canary.slice(0,16)+"\u2026 matches.");
      });
      out.textContent=(pass?"\u2713 Pass \u2014 it is really running the model it claims.":"\u26a0 Not verified.")+"\n"+lines.join("\n");
    }).catch(function(e){
      clearTimeout(t);
      out.textContent="Could not reach it ("+(e&&e.name==="AbortError"?"timed out \u2014 still waking, or down":e.message)+"). Slow does not mean broken on a free plan; try once more.";
    });
  });
})();
