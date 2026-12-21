(function(){
  var els=document.querySelectorAll(".sec-head,.lane,.card,.flow .box,.loop .node,.tool,.connect,.cost,.honest");
  if(!("IntersectionObserver" in window))return;
  var io=new IntersectionObserver(function(entries){
    entries.forEach(function(en){
      if(!en.isIntersecting)return;
      var elm=en.target;
      io.unobserve(elm);
      elm.style.animationDelay=elm.getAttribute("data-rd")||"";
      elm.classList.add("reveal-in");
      setTimeout(function(){elm.classList.remove("reveal-in");elm.style.animationDelay="";},1400);
    });
  },{threshold:.05,rootMargin:"0px 0px 12% 0px"});
  els.forEach(function(elm,i){
    if(elm.classList.contains("lane")||elm.classList.contains("card")||
       elm.classList.contains("node")||elm.classList.contains("box")||
       elm.classList.contains("tool"))
      elm.setAttribute("data-rd",((i%6)*60)+"ms");
    io.observe(elm);
  });
})();
