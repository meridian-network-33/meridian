/* ---------- Watch it work — looping 3D journey ----------
   Progressive enhancement: if Three.js (pinned CDN) loads, a WebGL
   scene animates one request around five stations on a 16s loop.
   If it fails to load, the section keeps its pure-CSS 2D animation
   (the .watch-fallback SVG, visible by default). Reduced motion
   renders one static frame instead of animating. */
(function(){
  "use strict";
  var stage = document.getElementById("watchStage");
  if(!stage) return;
  var steps = Array.prototype.slice.call(document.querySelectorAll("#watchSteps li"));
  var CYCLE = 16000;
  var reduced = false;
  try{ reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches; }catch(e){}
  var STEP_WIN = [[0,.14],[.14,.32],[.32,.48],[.48,.72],[.72,1]];
  function setSteps(t){
    for(var i=0;i<steps.length;i++){
      steps[i].classList.toggle("active", t>=STEP_WIN[i][0] && t<STEP_WIN[i][1]);
      steps[i].classList.toggle("done", t>=STEP_WIN[i][1]);
    }
  }
  function loadThree(cb){
    if(window.THREE){ cb(true); return; }
    var s = document.createElement("script");
    s.src = "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js";
    var done = false;
    function fin(ok){ if(done) return; done = true; cb(ok); }
    s.onload = function(){ fin(!!window.THREE); };
    s.onerror = function(){ fin(false); };
    document.head.appendChild(s);
    setTimeout(function(){ fin(!!window.THREE); }, 6000);
  }
  function ease(u){ return u<.5 ? 2*u*u : 1-Math.pow(-2*u+2, 2)/2; }
  function seg(t, a, b){ if(t<=a) return 0; if(t>=b) return 1; return ease((t-a)/(b-a)); }

  function init3D(){
    var THREE = window.THREE;
    var canvas = document.getElementById("watchCanvas");
    var renderer;
    try{
      renderer = new THREE.WebGLRenderer({canvas:canvas, antialias:true});
    }catch(e){ return false; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
    var scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0d0908);
    scene.fog = new THREE.FogExp2(0x0d0908, 0.014);
    var camera = new THREE.PerspectiveCamera(42, 1, 0.1, 100);
    camera.position.set(0, 0.8, 13.8);
    scene.add(new THREE.AmbientLight(0xffe9c4, 0.5));
    var dir = new THREE.DirectionalLight(0xffe9b0, 0.9);
    dir.position.set(4, 6, 8);
    scene.add(dir);

    var NODES = [
      {p:[-7.6,-0.9, 0.4], c:0xe3b959, r:0.55},
      {p:[-3.8, 1.2,-0.7], c:0xd4a437, r:0.62},
      {p:[ 0.0,-0.9, 0.9], c:0x8a1f2d, r:0.62},
      {p:[ 3.8, 1.2,-0.7], c:0xd98a63, r:0.62},
      {p:[ 7.6,-0.9, 0.4], c:0xa8a35a, r:0.62}
    ];
    var nodeObjs = [];
    NODES.forEach(function(n){
      var g = new THREE.Group();
      var ball = new THREE.Mesh(
        new THREE.IcosahedronGeometry(n.r, 1),
        new THREE.MeshStandardMaterial({color:n.c, roughness:0.35, metalness:0.25, flatShading:true})
      );
      g.add(ball);
      var ring = new THREE.Mesh(
        new THREE.TorusGeometry(n.r+0.35, 0.03, 8, 64),
        new THREE.MeshBasicMaterial({color:0xc9a24d, transparent:true, opacity:0.55})
      );
      ring.rotation.x = Math.PI/2.6;
      g.add(ring);
      g.position.set(n.p[0], n.p[1], n.p[2]);
      g.userData.ring = ring;
      scene.add(g);
      nodeObjs.push(g);
    });
    /* Oracle gates: two small orbs that light up as the checks pass. */
    var gates = [];
    [[-0.85,0.35],[0.85,0.35]].forEach(function(o){
      var m = new THREE.Mesh(
        new THREE.SphereGeometry(0.17, 16, 16),
        new THREE.MeshBasicMaterial({color:0x3a2a1a})
      );
      m.position.set(o[0], -0.9+o[1], 1.35);
      scene.add(m);
      gates.push(m);
    });
    function tube(points, color, opacity){
      var curve = new THREE.CatmullRomCurve3(points.map(function(p){
        return new THREE.Vector3(p[0], p[1], p[2]);
      }));
      scene.add(new THREE.Mesh(
        new THREE.TubeGeometry(curve, 80, 0.035, 8, false),
        new THREE.MeshBasicMaterial({color:color, transparent:true, opacity:opacity})
      ));
      return curve;
    }
    var fwd = tube(NODES.map(function(n){ return n.p; }), 0x8a6a2f, 0.9);
    var back = tube([[7.6,-0.9,0.4],[5.2,-2.7,0],[0,-3.0,0],[-5.2,-2.7,0],[-7.6,-0.9,0.4]], 0x6e1423, 0.55);
    /* Drifting gold dust. */
    var pCount = 260, pos = new Float32Array(pCount*3), i;
    for(i=0;i<pCount;i++){
      pos[i*3] = (Math.random()-0.5)*15;
      pos[i*3+1] = (Math.random()-0.5)*6;
      pos[i*3+2] = (Math.random()-0.5)*5;
    }
    var pGeo = new THREE.BufferGeometry();
    pGeo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    var particles = new THREE.Points(pGeo, new THREE.PointsMaterial({
      color:0xc9a24d, size:0.07, transparent:true, opacity:0.6
    }));
    scene.add(particles);
    /* The travelling packet, its glow, and two fading ghosts behind it. */
    var packet = new THREE.Mesh(
      new THREE.SphereGeometry(0.3, 20, 20),
      new THREE.MeshBasicMaterial({color:0xffd97a})
    );
    packet.add(new THREE.PointLight(0xe3b959, 55, 14, 1.6));
    scene.add(packet);
    var ghosts = [0.45, 0.28, 0.14].map(function(o){
      var m = new THREE.Mesh(
        new THREE.SphereGeometry(0.2, 12, 12),
        new THREE.MeshBasicMaterial({color:0xe3b959, transparent:true, opacity:o})
      );
      scene.add(m);
      return m;
    });
    /* HTML labels projected from the 3D node positions. */
    var labels = Array.prototype.slice.call(stage.querySelectorAll(".watch-label"));
    var v = new THREE.Vector3();
    function placeLabels(){
      var w = stage.clientWidth, h = stage.clientHeight;
      labels.forEach(function(el, idx){
        v.set(NODES[idx].p[0], NODES[idx].p[1]+0.95, NODES[idx].p[2]).project(camera);
        if(v.z>1){ el.style.opacity = "0"; return; }
        el.style.opacity = "1";
        el.style.left = ((v.x*0.5+0.5)*w)+"px";
        el.style.top = ((-v.y*0.5+0.5)*h)+"px";
      });
    }
    function resize(){
      var w = stage.clientWidth, h = stage.clientHeight;
      if(!w || !h) return;
      renderer.setSize(w, h, false);
      camera.aspect = w/h;
      camera.updateProjectionMatrix();
    }
    resize();
    if(window.ResizeObserver){ new ResizeObserver(resize).observe(stage); }
    else{ window.addEventListener("resize", resize); }

    /* Packet position for any point in the 16s loop (fraction 0..1). */
    function posAt(tt, out){
      var t = ((tt % 1)+1) % 1;
      if(t < 0.14){ fwd.getPointAt(seg(t,0,0.14)*0.25, out); }
      else if(t < 0.20){ fwd.getPointAt(0.25, out); }
      else if(t < 0.32){ fwd.getPointAt(0.25 + seg(t,0.20,0.32)*0.25, out); }
      else if(t < 0.48){ fwd.getPointAt(0.5, out); }
      else if(t < 0.58){ fwd.getPointAt(0.5 + seg(t,0.48,0.58)*0.25, out); }
      else if(t < 0.72){ fwd.getPointAt(0.75, out); }
      else if(t < 0.82){ fwd.getPointAt(0.75 + seg(t,0.72,0.82)*0.25, out); }
      else if(t < 0.90){ fwd.getPointAt(1, out); }
      else{ back.getPointAt(seg(t,0.90,1), out); }
      return out;
    }
    var tmp = new THREE.Vector3();
    function renderAt(now, t){
      /* Camera: slow drift, never a full spin. */
      camera.position.x = Math.sin(now*0.00006)*1.4;
      camera.position.y = 0.8 + Math.sin(now*0.00009)*0.35;
      camera.lookAt(0, -0.1, 0);
      particles.rotation.y = now*0.00002;
      /* Oracle gates light up as each check passes. */
      gates[0].material.color.setHex(t>=0.36 && t<0.48 ? 0xe3b959 : 0x3a2a1a);
      gates[1].material.color.setHex(t>=0.42 && t<0.48 ? 0xe3b959 : 0x3a2a1a);
      /* Hephaestus pulses while forging; the Verified ring flashes at the stamp. */
      var fs = (t>=0.58 && t<0.72) ? 1 + 0.12*Math.sin(now*0.02) : 1;
      nodeObjs[3].scale.set(fs, fs, fs);
      var vs = (t>=0.82 && t<0.90) ? 1 + 0.12*Math.sin(now*0.03) : 1;
      nodeObjs[4].userData.ring.scale.set(vs, vs, vs);
      posAt(t, packet.position);
      posAt(t-0.015, tmp); ghosts[0].position.copy(tmp);
      posAt(t-0.03, tmp); ghosts[1].position.copy(tmp);
      posAt(t-0.05, tmp); ghosts[2].position.copy(tmp);
      setSteps(t);
      placeLabels();
      renderer.render(scene, camera);
    }
    if(reduced){
      /* One static frame: the answer, stamped verified. */
      steps.forEach(function(li){ li.classList.add("done"); li.classList.remove("active"); });
      renderAt(0, 0.86);
      placeLabels();
      return true;
    }
    var visible = true;
    if(window.IntersectionObserver){
      new IntersectionObserver(function(en){ visible = en[0].isIntersecting; }, {threshold:0.05}).observe(stage);
    }
    function frame(now){
      requestAnimationFrame(frame);
      if(!visible || document.hidden) return;
      renderAt(now, (now % CYCLE)/CYCLE);
    }
    requestAnimationFrame(frame);
    return true;
  }

  loadThree(function(ok){
    if(ok && init3D()){
      stage.classList.add("is-3d");
    }
    /* Otherwise the CSS 2D fallback stays visible — nothing else to do. */
  });
})();
