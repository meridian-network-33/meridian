"use strict";
function el(id){return document.getElementById(id);}
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
function copyText(t,btn){
  function done(){ if(btn){var o=btn.textContent;btn.textContent="Copied";setTimeout(function(){btn.textContent=o;},1400);} }
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(done,function(){fallback();});}
  else fallback();
  function fallback(){var ta=document.createElement("textarea");ta.value=t;ta.style.position="fixed";ta.style.opacity="0";document.body.appendChild(ta);ta.select();try{document.execCommand("copy");}catch(e){}document.body.removeChild(ta);done();}
}
function download(name,text){
  var a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([text],{type:"text/markdown"}));
  a.download=name;document.body.appendChild(a);a.click();
  setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},400);
}
function slugify(s){return (s||"job").toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-+|-+$/g,"").slice(0,40)||"job";}

var PROVIDERS={
  malibu:   {lane:"free",     label:"Malibu",            kind:"openai",    base:"https://api.malibu.tech/v1",        model:"zai-org/glm-5.3-flash-uncensored", key:true,  note:"Free. 1 million tokens a day. Get a key below, paste it here, press Connect."},
  inferway: {lane:"free",     label:"Inferway",          kind:"openai",    base:"https://api.inferway.ai/v1",        model:"qwen/qwen4-35b-a3b-uncensored",    key:true,  note:"Free. Up to 2 million tokens a day. Get a key below, paste it here, press Connect."},
  oneai:    {lane:"free",     label:"One AI",            kind:"openai",    base:"https://api.oneaiapikey.com/v1",    model:"",                                 key:true,  note:"Paid key only here ($5/month). Their free version only works on their own site."},
  meridian: {lane:"meridian", label:"Meridian router",   kind:"openai",    base:"http://127.0.0.1:7171/v1",          model:"qwen2.5-0.5b",                     key:false, note:"Not open to the public yet. Payment is not built — nothing is charged. For testing on your own computer only."},
  ollama:   {lane:"private",  label:"Ollama",            kind:"ollama",    base:"http://localhost:11434",            model:"qwen2.5:1.5b",                     key:false, note:"Runs on your own computer. No key. Small and slow, but private and works offline."},
  lmstudio: {lane:"private",  label:"LM Studio",         kind:"openai",    base:"http://localhost:1234/v1",          model:"",                                 key:false, note:"Runs on your own computer. No key. Small and slow, but private."},
  anthropic:{lane:"byok",     label:"Claude",            kind:"anthropic", base:"https://api.anthropic.com/v1",      model:"claude-sonnet-4-5",                key:true,  note:"Your own paid key."},
  openai:   {lane:"byok",     label:"OpenAI",            kind:"openai",    base:"https://api.openai.com/v1",         model:"gpt-5",                             key:true,  note:"Your own paid key."},
  gemini:   {lane:"byok",     label:"Gemini",            kind:"gemini",    base:"https://generativelanguage.googleapis.com/v1beta", model:"gemini-2.5-pro", key:true, note:"Your own paid key."}
};
var connected=false;
function prov(){return PROVIDERS[el("providerSel").value];}
function base(){return el("endpointIn").value.replace(/\/+$/,"");}
function setPill(text,cls){el("connPillText").textContent=text;el("connPill").className="pill"+(cls?" "+cls:"");}
function setStatus(id,text,cls){var s=el(id);s.textContent=text;s.className="status"+(cls?" "+cls:"");}

function applyProvider(){
  var p=prov();
  el("endpointIn").value=p.base;
  el("modelIn").value=p.model;
  el("modelIn").placeholder=p.model?"":"type the model id";
  el("keyIn").disabled=!p.key;
  el("keyIn").placeholder=p.key?"paste your key":"no key needed on this lane";
  el("keyLabel").textContent=p.key?"API key":"API key — not needed here";
  el("providerNote").textContent=p.note;
  ["free","meridian","private"].forEach(function(l){
    el("lane-"+l).classList.toggle("active",p.lane===l);
  });
  connected=false;setPill("not connected","");
  setStatus("connStatus","","");
}
el("providerSel").addEventListener("change",applyProvider);
document.querySelectorAll(".lane").forEach(function(b){
  b.addEventListener("click",function(){
    var lane=b.getAttribute("data-lane");
    el("providerSel").value=lane==="free"?"malibu":lane==="meridian"?"meridian":"ollama";
    applyProvider();
    el("connect").scrollIntoView({behavior:"smooth",block:"center"});
    if(prov().key)el("keyIn").focus({preventScroll:true});
  });
});
document.querySelectorAll(".plug").forEach(function(b){
  b.addEventListener("click",function(){
    el("providerSel").value=b.getAttribute("data-provider");
    applyProvider();
    el("connect").scrollIntoView({behavior:"smooth",block:"center"});
    el("keyIn").focus({preventScroll:true});
    setStatus("connStatus","Now paste the key you claimed and hit Connect. It powers the Brain and the Team.","");
  });
});

function fetchT(url,opts,ms){
  var c=new AbortController();var t=setTimeout(function(){c.abort();},ms||20000);
  opts=opts||{};opts.signal=c.signal;
  return fetch(url,opts).finally(function(){clearTimeout(t);});
}
function authHeaders(){
  var h={"Content-Type":"application/json"};
  var k=el("keyIn").value.trim();
  if(k&&prov().kind!=="anthropic"&&prov().kind!=="gemini")h["Authorization"]="Bearer "+k;
  return h;
}
async function readErr(r){
  var t="";try{t=await r.text();}catch(e){}
  try{var j=JSON.parse(t);t=(j.error&&(j.error.message||j.error))||j.message||t;}catch(e){}
  return "HTTP "+r.status+(t?" — "+String(t).slice(0,220):"");
}

el("connectBtn").addEventListener("click",async function(){
  var p=prov(),k=el("keyIn").value.trim();
  if(p.key&&!k){setStatus("connStatus","Paste your "+p.label+" key first — claim one free below if you don’t have it yet.","err");el("keyIn").focus();return;}
  if(!el("modelIn").value.trim()){setStatus("connStatus","Type the model ID that should run (check your provider’s model list).","err");el("modelIn").focus();return;}
  setStatus("connStatus","Connecting to "+p.label+"…","");
  try{
    var url,opts={headers:authHeaders()};
    if(p.kind==="ollama")url=base()+"/api/tags";
    else if(p.kind==="anthropic"){url=base()+"/models";opts.headers={"x-api-key":k,"anthropic-version":"2023-06-01","anthropic-dangerous-direct-browser-access":"true"};}
    else if(p.kind==="gemini"){url=base()+"/models";opts.headers={"x-goog-api-key":k};}
    else url=base()+"/models";
    var r=await fetchT(url,opts,20000);
    if(!r.ok)throw new Error(await readErr(r));
    var d=await r.json();
    var names=p.kind==="ollama"?(d.models||[]).map(function(m){return m.name;})
      :p.kind==="gemini"?(d.models||[]).map(function(m){return String(m.name||"").replace(/^models\//,"");})
      :(d.data||[]).map(function(m){return m.id;});
    connected=true;
    setPill(p.label+" · connected","on");
    var mine=el("modelIn").value.trim();
    var has=names.indexOf(mine)>=0;
    setStatus("connStatus","Connected to "+p.label+" — "+names.length+" model"+(names.length===1?"":"s")+" on this key/lane."+
      (names.length&&!has?" Heads up: “"+mine+"” isn’t in that list, so answers may fail until the model ID matches one of: "+names.slice(0,6).join(", ")+(names.length>6?"…":""):" The Brain and all six seats are live on "+mine+"."),has||!names.length?"good":"");
  }catch(e){
    connected=false;setPill(p.label+" · not reachable","warn");
    setStatus("connStatus","Couldn’t reach "+p.label+" ("+e.message+"). "+
      (p.key?"Check the key is copied in full; some providers also block browser calls — the same key works in any OpenAI-compatible app. You can still try Send and see the real error."
            :"Is it running? For localhost, the browser may block a public page — Ollama needs OLLAMA_ORIGINS=*, and the Meridian router must be started first."),"err");
  }
});

var usage={answers:0,tokensIn:0,tokensOut:0,microUsd:0,chain:""};
function estTokens(s){return Math.max(1,Math.ceil(String(s||"").length/4));}
async function recordUsage(promptText,replyText){
  var ti=estTokens(promptText),to=estTokens(replyText);
  var cost=Math.max(1,Math.ceil((ti*200+to*500)/1e6));
  usage.answers++;usage.tokensIn+=ti;usage.tokensOut+=to;usage.microUsd+=cost;
  try{
    var data=new TextEncoder().encode((usage.chain||"meridian-usage/1")+"|"+usage.answers+"|"+ti+"|"+to+"|"+cost);
    var buf=await crypto.subtle.digest("SHA-256",data);
    usage.chain=Array.from(new Uint8Array(buf)).map(function(b){return b.toString(16).padStart(2,"0");}).join("");
  }catch(e){usage.chain="unavailable in this browser";}
  el("voucherOut").textContent=
    "meridian-voucher/1 · preview (not signed, not settled)\n"+
    "answers this session: "+usage.answers+"\n"+
    "tokens in / out (est.): "+usage.tokensIn+" / "+usage.tokensOut+"\n"+
    "running total: "+usage.microUsd+" µ$  (≈ $"+(usage.microUsd/1e6).toFixed(6)+" · same in USDC · SOL at settlement rate)\n"+
    "chain head: "+usage.chain.slice(0,32)+"…";
}
async function callModel(system,messages,modelOverride,signal){
  var p=prov(),k=el("keyIn").value.trim();
  var model=(modelOverride||"").trim()||el("modelIn").value.trim();
  if(p.key&&!k)throw new Error("No key pasted yet — connect a lane above first (free keys are claimable below).");
  if(!model)throw new Error("No model ID set in the connection box.");
  var promptText=system+"\n"+messages.map(function(m){return m.content;}).join("\n");
  var reply="";
  if(p.kind==="anthropic"){
    var r=await fetch(base()+"/messages",{method:"POST",signal:signal,
      headers:{"Content-Type":"application/json","x-api-key":k,"anthropic-version":"2023-06-01","anthropic-dangerous-direct-browser-access":"true"},
      body:JSON.stringify({model:model,max_tokens:4096,system:system,messages:messages})});
    if(!r.ok)throw new Error(await readErr(r));
    var d=await r.json();
    reply=(d.content||[]).map(function(c){return c.text||"";}).join("");
  }else if(p.kind==="gemini"){
    var contents=messages.map(function(m){return {role:m.role==="assistant"?"model":"user",parts:[{text:m.content}]};});
    var r2=await fetch(base()+"/models/"+encodeURIComponent(model)+":generateContent",
      {method:"POST",signal:signal,headers:{"Content-Type":"application/json","x-goog-api-key":k},
       body:JSON.stringify({systemInstruction:{parts:[{text:system}]},contents:contents})});
    if(!r2.ok)throw new Error(await readErr(r2));
    var d2=await r2.json();
    reply=((((d2.candidates||[])[0]||{}).content||{}).parts||[]).map(function(x){return x.text||"";}).join("");
  }else if(p.kind==="ollama"){
    var r3=await fetch(base()+"/api/chat",{method:"POST",signal:signal,headers:authHeaders(),
      body:JSON.stringify({model:model,stream:false,messages:[{role:"system",content:system}].concat(messages)})});
    if(!r3.ok)throw new Error(await readErr(r3));
    var d3=await r3.json();
    reply=(d3.message||{}).content||"";
  }else{
    var r4=await fetch(base()+"/chat/completions",{method:"POST",signal:signal,headers:authHeaders(),
      body:JSON.stringify({model:model,messages:[{role:"system",content:system}].concat(messages)})});
    if(!r4.ok)throw new Error(await readErr(r4));
    var d4=await r4.json();
    reply=(((d4.choices||[])[0]||{}).message||{}).content||"";
  }
  if(!reply.trim())throw new Error("The model answered with nothing. Try again, or check the model ID.");
  recordUsage(promptText,reply);
  return reply;
}

function showTab(which){
  ["brain","team"].forEach(function(t){
    el("tab-"+t).setAttribute("aria-selected",t===which?"true":"false");
    el("panel-"+t).hidden=t!==which;
  });
}
el("tab-brain").addEventListener("click",function(){showTab("brain");});
el("tab-team").addEventListener("click",function(){showTab("team");});
function goTeam(task){
  if(task)el("taskIn").value=task;
  showTab("team");refreshWorktrees();
  el("use").scrollIntoView({behavior:"smooth"});
}

var chatHistory=[];
function addMsg(who,text,cls){
  var log=el("chatLog");
  var sys=log.querySelector(".msg.sys");if(sys)sys.remove();
  var div=document.createElement("div");div.className="msg "+cls;
  div.innerHTML="<span class='who'>"+esc(who)+"</span>"+esc(text);
  log.appendChild(div);log.scrollTop=log.scrollHeight;
  return div;
}
async function sendChat(){
  var text=el("chatIn").value.trim();
  if(!text)return;
  el("chatIn").value="";
  addMsg("you",text,"me");
  chatHistory.push({role:"user",content:text});
  var pending=addMsg(el("modelIn").value.trim()||"model","thinking…","ai");
  el("chatSend").disabled=true;setStatus("chatStatus","","");
  try{
    var reply=await callModel(
      "You are the Brain inside Meridian: a clear, plain-spoken assistant. Answer helpfully and concisely. When the user is shaping an idea, end with one concrete next step they could hand to the coding team.",
      chatHistory.slice(-20));
    chatHistory.push({role:"assistant",content:reply});
    pending.innerHTML="<span class='who'>"+esc(el("modelIn").value.trim())+"</span>"+esc(reply);
  }catch(e){
    chatHistory.pop();
    pending.innerHTML="<span class='who'>no answer</span>"+esc(e.message);
    setStatus("chatStatus","That didn’t go through — the reason above is the real one, not a placeholder. Check the connection box, or switch lanes.","err");
  }finally{el("chatSend").disabled=false;el("chatLog").scrollTop=el("chatLog").scrollHeight;}
}
el("chatSend").addEventListener("click",sendChat);
el("chatIn").addEventListener("keydown",function(e){if(e.key==="Enter")sendChat();});
el("chatClear").addEventListener("click",function(){
  chatHistory=[];el("chatLog").innerHTML="<p class='msg sys'>Cleared. The Brain remembers nothing until you save it to the wiki — that’s the point.</p>";
});
document.querySelectorAll("[data-chip]").forEach(function(c){
  c.addEventListener("click",function(){el("chatIn").value=c.getAttribute("data-chip");el("chatIn").focus();});
});
el("chatToNote").addEventListener("click",function(){
  if(!chatHistory.length){setStatus("chatStatus","Chat first, then save it.","err");return;}
  el("noteIn").value=chatHistory.map(function(m){return (m.role==="user"?"Me: ":"Brain: ")+m.content;}).join("\n\n");
  if(!el("noteTitle").value)el("noteTitle").value="Chat notes";
  setStatus("noteStatus","Chat copied into the note box — hit “Make wiki page”.","good");
});
el("chatToTeam").addEventListener("click",function(){
  var last=[].concat(chatHistory).reverse().find(function(m){return m.role==="assistant";})
        ||[].concat(chatHistory).reverse().find(function(m){return m.role==="user";});
  if(!last){setStatus("chatStatus","Chat first — then hand the idea over.","err");return;}
  goTeam("Turn this idea from the Brain into something real:\n\n"+last.content);
});

var wikiPage="";
function localWiki(title,text){
  var lines=text.split(/\n+/).map(function(s){return s.trim();}).filter(Boolean);
  var first=lines[0]||"Untitled note";
  var t=title||first.slice(0,60);
  var entities={};
  (text.match(/\b[A-Z][a-zA-Z0-9]+(?: [A-Z][a-zA-Z0-9]+)*\b/g)||[]).forEach(function(e){
    if(e.length>2&&e!==t)entities[e]=1;
  });
  var links=Object.keys(entities).slice(0,12);
  return "---\ntitle: "+t+"\nsource: meridian-brain\ncreated: "+new Date().toISOString().slice(0,10)+"\n---\n\n# "+t+"\n\n"+
    "## Summary\n"+first+"\n\n## Notes\n"+lines.map(function(l){return "- "+l;}).join("\n")+
    (links.length?"\n\n## Links\n"+links.map(function(l){return "- [["+l+"]]";}).join("\n"):"")+"\n";
}
el("noteMake").addEventListener("click",async function(){
  var text=el("noteIn").value.trim();
  if(!text){setStatus("noteStatus","Paste a note first.","err");return;}
  var title=el("noteTitle").value.trim();
  el("noteMake").disabled=true;
  var canCall=!prov().key||el("keyIn").value.trim();
  if(canCall&&el("modelIn").value.trim()){
    setStatus("noteStatus","Asking "+el("modelIn").value.trim()+" to write the page…","");
    try{
      wikiPage=await callModel(
        "You turn notes into Obsidian wiki pages. Output ONLY markdown: YAML frontmatter (title, source: meridian-brain, created: today), an H1, a ## Summary (2-3 sentences), ## Key points (bullets), ## Links with [[wikilinks]] for the people, tools and ideas mentioned, and ## Open questions if any. Keep the author's facts; invent nothing.",
        [{role:"user",content:(title?"Title: "+title+"\n\n":"")+"Note:\n"+text}]);
      setStatus("noteStatus","Wiki page written by the model. Download it into your vault.","good");
    }catch(e){
      wikiPage=localWiki(title,text);
      setStatus("noteStatus","Model couldn’t be reached ("+e.message+"), so this page was formatted locally in your browser instead — no summary was invented.","err");
    }
  }else{
    wikiPage=localWiki(title,text);
    setStatus("noteStatus","Formatted locally in your browser. Connect a lane and the model will write the summary and links for you.","");
  }
  el("noteOut").textContent=wikiPage;
  el("noteDownload").disabled=false;el("noteCopy").disabled=false;
  el("noteMake").disabled=false;
});
el("noteDownload").addEventListener("click",function(){
  if(wikiPage)download(slugify(el("noteTitle").value||"wiki-page")+".md",wikiPage);
});
el("noteCopy").addEventListener("click",function(){if(wikiPage)copyText(wikiPage,this);});
el("noteToTeam").addEventListener("click",function(){
  var text=el("noteIn").value.trim();
  if(!text){setStatus("noteStatus","Paste a note first, then send it to the Team.","err");return;}
  goTeam("Build from this note"+(el("noteTitle").value.trim()?" (“"+el("noteTitle").value.trim()+"”)":"")+":\n\n"+text);
});
el("memoryExport").addEventListener("click",function(){
  if(!chatHistory.length&&!wikiPage){setStatus("chatStatus","Chat or make a wiki page first — then export it as memory.","err");return;}
  var mem={source:"meridian-brain",exported:new Date().toISOString(),
    messages:chatHistory,
    wiki_page:wikiPage||null,
    note:"Feed messages to Mem0 (mem0.add) or episodes to Graphiti (add_episode) to give the Brain long-term memory."};
  download("meridian-memory.json",JSON.stringify(mem,null,2));
  setStatus("chatStatus","Memory exported — ready for Mem0 or Graphiti when that layer plugs in.","good");
});
el("copyIngest").addEventListener("click",function(){copyText(el("ingestCmds").textContent,this);});

var SEATS=[
 {id:"plan",n:"1",name:"Planner",role:"plans first",job:"Makes the plan before anyone writes code.",
  system:"You are the planning seat of a six-seat coding team, working spec-first (Spec Kit style) with test-first discipline (Superpowers style). First write a short spec: goal, constraints, acceptance criteria. Then split into threads of work: owner seat (builder / speed / fact-check / writer), scope, acceptance criteria per thread, order of work and merge order, risks and open questions with recommended defaults. Decisive and concrete; no code yet."},
 {id:"code",n:"2",name:"Builder",role:"writes the code",job:"Builds it, following the plan.",
  system:"You are the coding seat of a six-seat coding team. Implement the task following the planner's spec and threads. Output complete, runnable code (full files or clearly marked diffs) plus tests that prove it works. If repo context is provided, match its existing patterns and name the exact files you change. State assumptions inline; simple, idiomatic code over clever code."},
 {id:"tune",n:"3",name:"Speed checker",role:"checks speed",job:"Finds slow parts and bugs.",
  system:"You are the performance seat of a six-seat coding team, at maximum reasoning effort. Audit the implementation: complexity, hot paths, allocations, I/O, caching, concurrency hazards. For each issue: severity, why it's slow, the concrete patch. Flag correctness bugs too. If something is already fine, say so briefly — do not invent problems."},
 {id:"research",n:"4",name:"Fact checker",role:"checks facts",job:"Checks the work is correct and up to date.",
  system:"You are the research seat of a six-seat coding team. Verify the approach and code against current library/API behaviour: names, signatures, deprecations, version specifics, limits, best practice — the kind of check fresh-docs sources (Context7, GitMCP) and web readers (Firecrawl, Crawl4AI) exist for. Mark each claim CONFIRMED, STALE or WRONG with the correction. Flag anything you cannot verify from what you know as UNVERIFIED rather than guessing; never claim you browsed."},
 {id:"words",n:"5",name:"Writer",role:"writes the words",job:"Writes the instructions and summary.",
  system:"You are the writing seat of a six-seat coding team. Produce: (1) a README section — what was built, how to use it, a working example, (2) a changelog entry, (3) a pull-request description — what changed, why, how it was tested, what to review first. Plain and precise; no marketing."},
 {id:"merge",n:"6",name:"Reviewer",role:"final check",job:"Reads everything. Says: good, fix it, or start over.",
  system:"You are the review-and-merge seat of a six-seat coding team. Review the full run — spec, plan, code, speed notes, fact-check, docs — against the original task. Verdict: MERGE, FIX FIRST, or SEND BACK. Blocking issues separate from nits; check the spec's acceptance criteria; confirm the speed and fact-check findings were addressed; end with the exact merge order for the worktree branches."}
];
var outputs={},running=false,aborter=null;
function renderSeats(){
  var wrap=el("seats");wrap.innerHTML="";
  SEATS.forEach(function(seat){
    var card=document.createElement("article");
    card.className="seat";card.id="seat-"+seat.id;
    card.innerHTML=
      "<div class='seat-head'><span class='num'>"+seat.n+"</span><h3>"+esc(seat.name)+"</h3>"+
      "<span class='role'>"+esc(seat.role)+"</span>"+
      "<span class='st' id='st-"+seat.id+"'><span class='dot'></span><span>waiting</span></span></div>"+
      "<p class='job'>"+esc(seat.job)+"</p>"+
      "<div class='out' id='out-"+seat.id+"'></div>"+
      "<div class='row' style='margin-top:10px'>"+
        "<button type='button' class='btn ghost small' data-run='"+seat.id+"'>Run this seat</button>"+
        "<button type='button' class='btn ghost small' data-copy='"+seat.id+"' hidden>Copy output</button>"+
      "</div>"+
      "<details><summary>Use a different model here</summary>"+
      "<input type='text' id='model-"+seat.id+"' placeholder='leave blank to use the main model' spellcheck='false' aria-label='Model override for "+esc(seat.name)+"'></details>";
    wrap.appendChild(card);
  });
  wrap.querySelectorAll("[data-run]").forEach(function(b){
    b.addEventListener("click",function(){runSeats([b.getAttribute("data-run")]);});
  });
  wrap.querySelectorAll("[data-copy]").forEach(function(b){
    b.addEventListener("click",function(){copyText(outputs[b.getAttribute("data-copy")]||"",b);});
  });
}
function setSeatStatus(id,cls,text){
  var st=el("st-"+id);st.className="st "+cls;
  st.innerHTML="<span class='dot'></span><span>"+esc(text)+"</span>";
  el("seat-"+id).classList.toggle("running",cls==="running");
}
function showSeatOut(id,text,isErr){
  var out=el("out-"+id);
  out.textContent=text;out.className="out show"+(isErr?" err":"");
  var btn=document.querySelector("[data-copy='"+id+"']");
  if(btn)btn.hidden=isErr||!text;
}
function seatPrompt(seat){
  var parts=["The job:\n"+el("taskIn").value.trim()];
  var ctx=el("contextIn").value.trim();
  if(ctx)parts.push("--- Context (repo pack / docs / web text) ---\n"+ctx.slice(0,60000));
  SEATS.forEach(function(s){
    if(s.id!==seat.id&&outputs[s.id])parts.push("--- "+s.name+" seat output ---\n"+outputs[s.id]);
  });
  parts.push("You are seat "+seat.n+", the "+seat.name+". Do your seat's job now, building on the outputs above.");
  return parts.join("\n\n");
}
async function runSeats(ids){
  if(running)return;
  if(!el("taskIn").value.trim()){setStatus("teamStatus","Write the job first — one or two plain sentences is enough.","err");el("taskIn").focus();return;}
  running=true;aborter=new AbortController();
  el("runAll").disabled=true;el("runStop").disabled=false;
  setStatus("teamStatus","","");
  var queue=SEATS.filter(function(s){return ids.indexOf(s.id)>=0;});
  for(var i=0;i<queue.length;i++){
    var seat=queue[i];
    if(aborter.signal.aborted){setSeatStatus(seat.id,"","stopped");continue;}
    setSeatStatus(seat.id,"running","working…");
    showSeatOut(seat.id,"Working — waiting on "+(el("model-"+seat.id).value.trim()||el("modelIn").value.trim()||"the model")+"…",false);
    try{
      var reply=await callModel(seat.system,[{role:"user",content:seatPrompt(seat)}],
        el("model-"+seat.id).value,aborter.signal);
      outputs[seat.id]=reply;
      showSeatOut(seat.id,reply,false);
      setSeatStatus(seat.id,"done","done");
    }catch(e){
      if(aborter.signal.aborted){setSeatStatus(seat.id,"","stopped");showSeatOut(seat.id,"Stopped by you.",true);}
      else{
        setSeatStatus(seat.id,"err","failed");
        showSeatOut(seat.id,"No answer — "+e.message+"\n\nFix the connection above (or switch lanes) and run this seat again. The seats after it can still run, but they’ll be missing this one’s work.",true);
        setStatus("teamStatus","The "+seat.name+" seat failed — real reason on its card. Nothing was faked.","err");
      }
      if(ids.length>1&&!aborter.signal.aborted)break;
    }
  }
  running=false;el("runAll").disabled=false;el("runStop").disabled=true;
  el("exportRun").disabled=!Object.keys(outputs).length;
  if(!aborter.signal.aborted&&queue.every(function(s){return outputs[s.id];}))
    setStatus("teamStatus","Team finished. Download the run, or copy any seat’s output into its worktree.","good");
}
el("runAll").addEventListener("click",function(){runSeats(SEATS.map(function(s){return s.id;}));});
el("runStop").addEventListener("click",function(){if(aborter)aborter.abort();});
el("exportRun").addEventListener("click",function(){
  var md="# Meridian team run\n\n**Job:** "+el("taskIn").value.trim()+
    "\n\n**Lane:** "+prov().label+" · **Model:** "+el("modelIn").value.trim()+
    "\n**Date:** "+new Date().toISOString().slice(0,10)+"\n";
  SEATS.forEach(function(s){if(outputs[s.id])md+="\n## Seat "+s.n+" — "+s.name+"\n\n"+outputs[s.id]+"\n";});
  download("meridian-team-"+slugify(el("taskIn").value)+".md",md);
});

function refreshWorktrees(){
  var slug=slugify(el("taskIn").value);
  var lines=["# one isolated folder per seat — run inside your repo"];
  SEATS.forEach(function(s){
    lines.push("git worktree add ../"+s.id+"-"+slug+" -b team/"+s.id+"-"+slug);
  });
  lines.push("","# when the Reviewer seat says MERGE, land them in its stated order:","git worktree list");
  el("worktreeOut").textContent=lines.join("\n");
}
el("taskIn").addEventListener("input",refreshWorktrees);
el("copyWorktree").addEventListener("click",function(){copyText(el("worktreeOut").textContent,this);});
el("copyVoucher").addEventListener("click",function(){copyText(el("voucherOut").textContent,this);});

function calc(){
  var a=+el("calcAnswers").value,t=+el("calcTokens").value;
  el("calcAnswersVal").textContent=a.toLocaleString();
  el("calcTokensVal").textContent=t.toLocaleString();
  var perAnswer=Math.max(1,Math.ceil((t*0.4*200+t*0.6*500)/1e6));
  var day=a*perAnswer,month=day*30;
  function fmt(micro){
    if(micro<1000)return micro+" µ$";
    if(micro<1e6)return (micro/1000).toFixed(2)+" m$";
    return "$"+(micro/1e6).toFixed(4);
  }
  el("calcOut").textContent=fmt(day)+" / day";
  var bar=el("calcBar"); if(bar){var pct=Math.max(3,Math.min(100,Math.log10(day+1)/5*100)); bar.style.width=pct+"%";}
  el("calcNote").textContent="About "+fmt(month)+" a month at test prices. "+
    "At these test prices, that is less than a cent a day. Real prices are not set yet.";
}
el("calcAnswers").addEventListener("input",calc);
el("calcTokens").addEventListener("input",calc);

applyProvider();
renderSeats();
refreshWorktrees();
calc();
