  /* Registry badge copy — standalone block; kept separate from the page's main scripts so merges stay clean. */
  (function(){
    var btn = document.getElementById("badgeCopy");
    var code = document.getElementById("badge-snippet");
    if(!btn || !code) return;
    btn.addEventListener("click", function(){
      var text = code.textContent;
      function done(){
        var old = btn.textContent;
        btn.textContent = "Copied \u2713";
        setTimeout(function(){ btn.textContent = old; }, 1600);
      }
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
    });
  })();
  
