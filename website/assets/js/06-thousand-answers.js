    /* Thousand-answer test — standalone block; kept separate from the page's main scripts so merges stay clean. */
    (function(){
      "use strict";
      var slider = document.getElementById("ansCount");
      var out = document.getElementById("ansCountOut");
      var res = document.getElementById("x402Results");
      if(!slider || !out || !res) return;
      function fmt(n, maxDp){
        return n.toLocaleString("en-US", {minimumFractionDigits: 0, maximumFractionDigits: maxDp});
      }
      function render(){
        var n = parseInt(slider.value, 10) || 0;
        out.textContent = n.toLocaleString("en-US");
        var mer = n * 0.000001; /* USDC at the 1 micro-USD floor */
        var x = n * 0.005;      /* Brave Search's live x402 price per request */
        var mult = x / mer;     /* 5,000x at any workload */
        res.innerHTML =
          '<div class="calc-row winner"><div class="who"><b>Meridian voucher</b><span>' + fmt(n, 0) + ' answers at the 1 µ$ floor</span></div>' +
          '<div class="cost"><b>' + fmt(mer, 6) + ' USDC</b><span>1 on-chain settlement</span></div>' +
          '<span class="tag">1 settle</span></div>' +
          '<div class="calc-row"><div class="who"><b>x402 at Brave&rsquo;s price</b><span>' + fmt(n, 0) + ' requests at $0.005 each</span></div>' +
          '<div class="cost"><b>$' + fmt(x, 2) + '</b><span>' + fmt(n, 0) + ' on-chain settlements</span></div></div>' +
          '<div class="calc-row"><div class="who"><b>The gap</b><span>what settling per request costs here</span></div>' +
          '<div class="cost"><b>' + fmt(mult, 0) + '&times; more</b><span>' + fmt(n - 1, 0) + ' extra settlements</span></div></div>';
      }
      slider.addEventListener("input", render);
      render();
    })();
    
