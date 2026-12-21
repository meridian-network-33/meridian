"use strict";
(function(){
  var inp=document.getElementById("detModelIn"),out=document.getElementById("detOut");
  function check(){
    var m=inp.value.trim();
    if(!m){out.textContent="Paste a model name first \u2014 try google/gemma-3-4b-it, then try qwen2.5-1.5b.";return;}
    var slug=/^([a-z0-9][a-z0-9._-]*)\/([a-z0-9][a-z0-9._-]*?)(?::(free|nitro|floor|batch|tee|exacto))?$/i.exec(m);
    if(slug){
      out.textContent="\u26a0 Catalog name. \u201C"+m+"\u201D is a vendor/model shelf label"+(slug[3]?" with a :"+slug[3].toLowerCase()+" routing tag":"")+" \u2014 the naming resellers use. Whoever sold you this probably does not run the model; they pass your question to someone who does. Ask who actually runs it.";
    }else{
      out.textContent="No catalog naming here. \u201C"+m+"\u201D is a plain model name, like Meridian uses. That is a good sign, not proof \u2014 proof is the model file and test answer matching, which is what Meridian checks.";
    }
  }
  document.getElementById("detCheckBtn").addEventListener("click",check);
  inp.addEventListener("input",check);
})();
