    /* The token tax — standalone block; kept separate from the page's main scripts so merges stay clean. */
    (function(){
      "use strict";
      var slider = document.getElementById("taxAnswers");
      var out = document.getElementById("taxAnswersOut");
      var res = document.getElementById("taxResults");
      if(!slider || !out || !res) return;
      function fmt(n, maxDp){
        return n.toLocaleString("en-US", {minimumFractionDigits: 0, maximumFractionDigits: maxDp});
      }
      function render(){
        var n = parseInt(slider.value, 10) || 0;
        out.textContent = n.toLocaleString("en-US");
        var bill = n * 0.000001; /* USDC at the 1 micro-USD floor */
        var loss = 95.58;        /* $100 of NOS at the Mar 2024 top -> $4.42 today */
        var mult = loss / bill;
        res.innerHTML =
          '<div class="calc-row winner"><div class="who"><b>Meridian &mdash; your month&rsquo;s answers</b><span>' + fmt(n, 0) + ' answers at the 1 µ$ floor</span></div>' +
          '<div class="cost"><b>' + fmt(bill, 6) + ' USDC</b><span>tokens you must hold: 0</span></div>' +
          '<span class="tag">no token</span></div>' +
          '<div class="calc-row"><div class="who"><b>$100 of NOS, bought at the top</b><span>Mar 6, 2024: $7.83 &rarr; today: $0.345892</span></div>' +
          '<div class="cost"><b>$4.42 left</b><span>you lost $95.58 before your first answer</span></div></div>' +
          '<div class="calc-row"><div class="who"><b>The token tax</b><span>what the token cost, against your whole month&rsquo;s bill</span></div>' +
          '<div class="cost"><b>' + fmt(mult, 0) + '&times; your bill</b><span>$95.58 lost vs $' + fmt(bill, 6) + ' of answers</span></div></div>';
      }
      slider.addEventListener("input", render);
      render();
    })();
    
