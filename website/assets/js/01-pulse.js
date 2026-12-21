    /* ---------- Live pulse — shrine heartbeat ----------
       Polls the demo backend health endpoint (the main script at the
       end of this page exposes the backend address as
       window.MERIDIAN_DEMO_API_URL before DOMContentLoaded, and this
       block reads it lazily on every poll, so polling starts from
       there) every 20s and renders a one-line strip: awake/asleep,
       requests served, models verified, and — when the backend
       reports them — uptime and last answer time. Tolerates missing
       fields; never throws; pauses while the tab is hidden. Never
       shows prompt contents (the backend doesn't log them and
       neither does this page). */
    (function(){
      "use strict";
      var POLL_MS = 20000;
      var strip = document.getElementById("pulse");
      var stateEl = document.getElementById("pulseState");
      var servedEl = document.getElementById("pulseServed");
      var modelsEl = document.getElementById("pulseModels");
      var uptimeEl = document.getElementById("pulseUptime");
      var lastEl = document.getElementById("pulseLast");
      var noteEl = document.getElementById("pulseNote");
      var checkedEl = document.getElementById("pulseChecked");
      if(!strip || !stateEl) return;
      var timer = null;
      var inFlight = false;

      /* The backend address is exposed by the main script (end of
         page) as window.MERIDIAN_DEMO_API_URL. This block is parsed
         before that script runs, so the address must be read lazily
         here — never captured once at the top. */
      function apiUrl(){
        if(typeof window !== "undefined" && window.MERIDIAN_DEMO_API_URL) return window.MERIDIAN_DEMO_API_URL;
        return null;
      }

      function pad(n){ return (n < 10 ? "0" : "") + n; }
      function fmtClock(d){ return pad(d.getHours()) + ":" + pad(d.getMinutes()); }
      function fmtClockSecs(d){ return fmtClock(d) + ":" + pad(d.getSeconds()); }
      function fmtUptime(secs){
        secs = Math.floor(secs);
        if(secs < 60) return "up " + secs + "s";
        var m = Math.floor(secs / 60);
        if(m < 60) return "up " + m + "m";
        var h = Math.floor(m / 60);
        return "up " + h + "h " + pad(m % 60) + "m";
      }
      function parseTime(v){
        if(v == null) return null;
        var d = null;
        if(typeof v === "number" && isFinite(v)){
          d = new Date(v > 1e12 ? v : v * 1000);
        }else if(typeof v === "string"){
          var t = Date.parse(v);
          if(!isNaN(t)) d = new Date(t);
        }
        return (d && !isNaN(d.getTime())) ? d : null;
      }
      function setItem(el, text){
        if(!el) return;
        if(text){ el.textContent = text; el.hidden = false; }
        else { el.textContent = ""; el.hidden = true; }
      }
      function render(data, awake){
        var now = new Date();
        if(checkedEl) checkedEl.textContent = "checked " + fmtClockSecs(now);
        if(!awake){
          strip.classList.add("asleep");
          stateEl.textContent = "Asleep — waking on next question";
          setItem(servedEl, null);
          setItem(modelsEl, null);
          setItem(uptimeEl, null);
          setItem(lastEl, null);
          setItem(noteEl, "free tier sleeps after 15 min idle");
          return;
        }
        strip.classList.remove("asleep");
        stateEl.textContent = "Awake";
        setItem(noteEl, null);
        var served = (data && typeof data.requests_served === "number") ? data.requests_served : null;
        setItem(servedEl, served == null ? null :
          served.toLocaleString("en-US") + (served === 1 ? " answer served" : " answers served"));
        var models = (data && Array.isArray(data.models)) ? data.models : null;
        var verified = null;
        if(models){
          verified = 0;
          for(var i = 0; i < models.length; i++){
            if(models[i] && models[i].verified) verified++;
          }
        }
        setItem(modelsEl, verified == null ? null :
          verified + (verified === 1 ? " model verified" : " models verified"));
        var up = (data && typeof data.uptime_seconds === "number" && isFinite(data.uptime_seconds) && data.uptime_seconds >= 0)
          ? fmtUptime(data.uptime_seconds) : null;
        setItem(uptimeEl, up);
        var last = parseTime(data ? data.last_request_at : null);
        setItem(lastEl, last ? ("last answer " + fmtClock(last)) : null);
      }
      function poll(){
        if(inFlight) return;
        var url = apiUrl();
        if(!url) return;
        inFlight = true;
        fetch(url + "/v1/demo/health").then(function(r){
          if(!r.ok) throw new Error("health " + r.status);
          return r.json();
        }).then(function(h){
          render(h, !!(h && h.ok));
        }).catch(function(){
          render(null, false);
        }).finally(function(){
          inFlight = false;
        });
      }
      function start(){
        if(timer) return;
        poll();
        timer = setInterval(poll, POLL_MS);
      }
      function stop(){
        if(timer){ clearInterval(timer); timer = null; }
      }
      document.addEventListener("visibilitychange", function(){
        if(document.visibilityState === "hidden") stop();
        else start();
      });
      function boot(){
        if(!apiUrl()){
          stateEl.textContent = "Live pulse not connected";
          return;
        }
        start();
      }
      if(document.readyState === "loading"){
        document.addEventListener("DOMContentLoaded", boot);
      }else{
        boot();
      }
    })();
    
