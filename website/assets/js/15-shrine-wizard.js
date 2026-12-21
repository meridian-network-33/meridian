(function(){
  var SHRINE_MODELS={
    "smollm2-360m":{file:"smollm2-360m-instruct-q8_0.gguf",url:"https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/resolve/main/smollm2-360m-instruct-q8_0.gguf?download=true",weights:"48ab3034d0dd401fbc721eb1df3217902fee7dab9078992d66431f09b7750201",port:8103,priceIn:100,priceOut:250,size:"about 370 MB"},
    "qwen2.5-0.5b":{file:"qwen2.5-0.5b-instruct-q4_k_m.gguf",url:"https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf",weights:"74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db",port:8101,priceIn:200,priceOut:500,size:"about 470 MB"},
    "qwen2.5-1.5b":{file:"qwen2.5-1.5b-instruct-q4_k_m.gguf",url:"https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf",weights:"6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e",port:8104,priceIn:400,priceOut:1000,size:"about 1.1 GB"}
  };
  function shrineClamp(v,lo,hi,fallback){var n=parseInt(v,10);if(!isFinite(n))return fallback;return Math.min(hi,Math.max(lo,n));}
  function shrineCommands(modelId,port,priceIn,priceOut){
    var id=SHRINE_MODELS[modelId]?modelId:"smollm2-360m";
    var m=SHRINE_MODELS[id];
    var p=shrineClamp(port,1024,65535,m.port);
    var pin=shrineClamp(priceIn,1,100000,m.priceIn);
    var pout=shrineClamp(priceOut,1,100000,m.priceOut);
    return [
      "# 1. get Meridian (Python 3.12; the model is "+m.size+")",
      "git clone https://github.com/meridian-network-33/meridian.git",
      "cd meridian",
      "python3 -m venv .venv && .venv/bin/pip install llama-cpp-python cryptography",
      "",
      "# 2. download only this model, then prove the file is the registered one",
      "mkdir -p models",
      "curl -L \""+m.url+"\" -o models/"+m.file,
      "echo \""+m.weights+"  models/"+m.file+"\" | sha256sum -c -",
      "#    Mac instead: replace sha256sum -c - with shasum -a 256 -c -",
      "",
      "# 3. run your shrine (leave this terminal open; it binds 127.0.0.1 only)",
      ".venv/bin/python provider/server.py --model models/"+m.file+" \\",
      "    --model-id "+id+" --port "+p+" --price-in "+pin+" --price-out "+pout,
      "",
      "# 4. in a second terminal: prove it, then ask it",
      "curl -s http://127.0.0.1:"+p+"/v1/manifest | python3 -m json.tool",
      "curl -s -X POST http://127.0.0.1:"+p+"/v1/fingerprint | python3 -m json.tool",
      "curl -s http://127.0.0.1:"+p+"/v1/chat/completions -H 'Content-Type: application/json' -d '{\"model\":\""+id+"\",\"messages\":[{\"role\":\"user\",\"content\":\"What is the capital of France? Answer in one word.\"}],\"max_tokens\":16,\"temperature\":0}'"
    ].join("\n");
  }
  window.__shrineWizard={shrineCommands:shrineCommands,SHRINE_MODELS:SHRINE_MODELS};
  var sel=document.getElementById("shrineModel");
  if(!sel)return;
  var port=document.getElementById("shrinePort"),pin=document.getElementById("shrinePriceIn"),pout=document.getElementById("shrinePriceOut"),out=document.getElementById("shrineOut");
  function render(){out.textContent=shrineCommands(sel.value,port.value,pin.value,pout.value);}
  sel.addEventListener("change",function(){var m=SHRINE_MODELS[sel.value];port.value=m.port;pin.value=m.priceIn;pout.value=m.priceOut;render();});
  [port,pin,pout].forEach(function(el){el.addEventListener("input",render);});
  document.getElementById("shrineCopy").addEventListener("click",function(){
    var btn=this;
    function done(){var o=btn.textContent;btn.textContent="Copied";setTimeout(function(){btn.textContent=o;},1400);}
    if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(out.textContent).then(done,done);else done();
  });
  render();
})();
