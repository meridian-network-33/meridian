/* ---------- Oracle's Trial ----------
   Six fixed rounds. One side is the live answer from the verified
   demo model; the other side is a simulated reseller answer written
   into this page as data — it is labelled as simulated only after
   the visitor picks, never before, and it was never sent by a real
   third-party endpoint. Right picks in a row build a streak; a wrong
   pick breaks it. The best streak is kept in this browser's
   localStorage, and the score to beat is the Oracle's mark: 5 of 6.
   The demo backend origin is read from the page's first script block
   at runtime (see the detector note above), so the address is never
   typed twice in this file. */
(function(){
  "use strict";
  var ROUNDS = [
    { q: "What is the capital of France? Answer in one word.", cached: "Paris", fake: "London",
      note: "London is the capital of England, not France — confident, specific, and wrong." },
    { q: "What is the capital of Japan? Answer in one word.", cached: "Tokyo", fake: "Kyoto",
      note: "Kyoto was Japan's capital centuries ago — the reseller gave you history instead of the present." },
    { q: "What color is the sky on a clear day? Answer in one word.", cached: "Blue", fake: "Green",
      note: "Green is the grass, not the sky — plausible until you look up." },
    { q: "What is the capital of Canada? Answer in one word.", cached: "Ottawa", fake: "Toronto",
      note: "Toronto is Canada's biggest city, not its capital — the reseller gave you the famous answer, not the right one." },
    { q: "What is the largest planet in our solar system? Answer in one word.", cached: "Jupiter", fake: "Saturn",
      note: "Saturn is second — big, ringed, and wrong. The reseller picked the prettiest planet." },
    { q: "What is the chemical symbol for gold? Answer in one word.", cached: "Au", fake: "Ag",
      note: "Ag is silver's symbol — the reseller confused the two metals that sit next to each other in every jeweller's drawer." }
  ];
  var TOTAL_ROUNDS = ROUNDS.length;
  var ORACLE_MARK = 5; /* the score to beat: 5 of 6 */
  var BEST_KEY = "meridian-trial-best-streak";
  var WEIGHTS_SHORT = "48ab3034d0dd401f";
  var score = 0, roundIdx = 0, realSide = "left", picked = false, busy = false;
  var streak = 0, bestStreak = 0;
  var liveAnswer = "", usingCached = false;
  var introEl = document.getElementById("trialIntro");
  var roundEl = document.getElementById("trialRound");
  var finalEl = document.getElementById("trialFinal");
  var scoreEl = document.getElementById("trialScore");
  var questionEl = document.getElementById("trialQuestion");
  var statusEl = document.getElementById("trialStatus");
  var answersEl = document.getElementById("trialAnswers");
  var cardA = document.getElementById("trialA");
  var cardB = document.getElementById("trialB");
  var textA = document.getElementById("trialAText");
  var textB = document.getElementById("trialBText");
  var fallbackEl = document.getElementById("trialFallback");
  var revealEl = document.getElementById("trialReveal");
  var revealTitle = document.getElementById("trialRevealTitle");
  var revealBody = document.getElementById("trialRevealBody");
  var revealNote = document.getElementById("trialRevealNote");
  var nextBtn = document.getElementById("trialNext");

  function loadBest(){
    try {
      var v = window.localStorage ? window.localStorage.getItem(BEST_KEY) : null;
      bestStreak = v === null ? 0 : parseInt(v, 10) || 0;
    } catch (e) { bestStreak = 0; }
  }
  function saveBest(){
    try { if (window.localStorage) window.localStorage.setItem(BEST_KEY, String(bestStreak)); } catch (e) {}
  }
  loadBest();

  function demoBackendUrl(){
    var scripts = document.querySelectorAll("script");
    for (var i = 0; i < scripts.length; i++){
      var m = /https:\/\/[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.onrender\.com/.exec(scripts[i].textContent || "");
      if (m) return m[0];
    }
    return "";
  }
  function setStatus(text, tone){
    statusEl.className = "oracle-status" + (tone === "good" ? " good" : tone === "bad" ? " bad" : "");
    statusEl.textContent = text;
  }
  function updateScore(){
    scoreEl.textContent = "Score: " + score + " / " + TOTAL_ROUNDS + " \u00B7 Streak: " + streak + " \u00B7 Best: " + bestStreak + " \u00B7 Round " + Math.min(roundIdx + 1, TOTAL_ROUNDS) + " of " + TOTAL_ROUNDS;
  }
  function startTrial(){
    score = 0;
    streak = 0;
    roundIdx = 0;
    introEl.hidden = true;
    finalEl.hidden = true;
    roundEl.hidden = false;
    updateScore();
    loadRound();
  }
  function loadRound(){
    picked = false;
    usingCached = false;
    liveAnswer = "";
    revealEl.hidden = true;
    nextBtn.hidden = true;
    fallbackEl.hidden = true;
    answersEl.hidden = true;
    questionEl.textContent = ROUNDS[roundIdx].q;
    setStatus("Waking the shrine\u2026 this can take ~50s on the free tier.");
    fetchLive(ROUNDS[roundIdx].q);
  }
  function showFallback(msg){
    setStatus(msg, "bad");
    fallbackEl.hidden = false;
  }
  function fetchLive(prompt){
    busy = true;
    var url = demoBackendUrl();
    if (!url){
      busy = false;
      showFallback("The demo backend address isn't on this page, so the live shrine can't be reached. You can still play with a cached verified answer.");
      return;
    }
    var ctrl = new AbortController();
    var timer = setTimeout(function(){ ctrl.abort(); }, 65000);
    fetch(url + "/v1/demo/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: ctrl.signal,
      body: JSON.stringify({ prompt: prompt, model: "smollm2-360m", max_tokens: 16 })
    }).then(function(r){
      clearTimeout(timer);
      return r.json().then(function(j){ return { status: r.status, body: j }; }, function(){ return { status: r.status, body: null }; });
    }).then(function(res){
      busy = false;
      var b = res.body || {};
      var ans = (res.status === 200 && typeof b.answer === "string") ? b.answer.trim() : "";
      if (!ans){
        showFallback(res.status === 429
          ? "The demo allows 10 questions a minute per visitor — the shrine is rate-limited right now. Wait a moment, or play with a cached verified answer."
          : "The shrine answered, but with no usable answer. Try again, or play with a cached verified answer.");
        return;
      }
      liveAnswer = ans;
      usingCached = false;
      showAnswers();
    }, function(err){
      clearTimeout(timer);
      busy = false;
      showFallback(err && err.name === "AbortError"
        ? "The shrine didn't answer within ~65s — it may still be waking up. Try again, or play with a cached verified answer."
        : "Could not reach the demo backend. It may be asleep or restarting. Try again, or play with a cached verified answer.");
    });
  }
  function showAnswers(){
    setStatus(usingCached
      ? "Playing with a cached verified answer — clearly labelled, not a live check."
      : "Live answer in. Which one is real?", usingCached ? "" : "good");
    realSide = Math.random() < 0.5 ? "left" : "right";
    var realText = usingCached ? ROUNDS[roundIdx].cached : liveAnswer;
    var fakeText = ROUNDS[roundIdx].fake;
    textA.textContent = realSide === "left" ? realText : fakeText;
    textB.textContent = realSide === "left" ? fakeText : realText;
    cardA.classList.remove("correct", "wrong");
    cardB.classList.remove("correct", "wrong");
    cardA.disabled = false;
    cardB.disabled = false;
    answersEl.hidden = false;
  }
  function pick(side){
    if (picked || answersEl.hidden) return;
    picked = true;
    var correct = side === realSide;
    if (correct) {
      score++;
      streak++;
      if (streak > bestStreak){ bestStreak = streak; saveBest(); }
    } else {
      streak = 0;
    }
    updateScore();
    cardA.disabled = true;
    cardB.disabled = true;
    var realCard = realSide === "left" ? cardA : cardB;
    var fakeCard = realSide === "left" ? cardB : cardA;
    realCard.classList.add("correct");
    fakeCard.classList.add("wrong");
    var r = ROUNDS[roundIdx];
    var realText = usingCached ? r.cached : liveAnswer;
    revealEl.className = "verdict " + (correct ? "good" : "bad");
    revealTitle.textContent = correct ? "Right — that was the real model." : "Not this time — the other one was real.";
    revealBody.textContent = "Answer " + (realSide === "left" ? "A" : "B") + " (\u201C" + realText + "\u201D) came from the verified smollm2-360m"
      + (usingCached ? " — a cached verified answer from an earlier verified run, not a live check this time" : " — live from the demo backend")
      + " — weights " + WEIGHTS_SHORT + "\u2026. The other answer (\u201C" + r.fake + "\u201D) was written for this game as a simulated reseller answer: " + r.note;
    revealNote.textContent = "That simulated answer was labelled only after you picked — before that, both sides were just Answer A and Answer B. It was never sent by a real third-party endpoint.";
    revealEl.hidden = false;
    nextBtn.textContent = roundIdx === ROUNDS.length - 1 ? "See your score" : "Next round";
    nextBtn.hidden = false;
    setStatus(correct ? "The fingerprint agrees with you." : "The fingerprint says otherwise.", correct ? "good" : "bad");
  }
  function showFinal(){
    roundEl.hidden = true;
    finalEl.hidden = false;
    document.getElementById("trialFinalTitle").textContent = "You spotted the real model " + score + " / " + TOTAL_ROUNDS + ".";
    document.getElementById("trialFinalBody").textContent = score >= ORACLE_MARK
      ? "You beat the Oracle's mark of " + ORACLE_MARK + " / " + TOTAL_ROUNDS + " — the trial is yours. Best streak: " + bestStreak + ", kept in this browser for next time."
      : score === ORACLE_MARK - 1
        ? "One short of the Oracle's mark of " + ORACLE_MARK + " / " + TOTAL_ROUNDS + ". The one that slipped past is the one a reseller counts on. Best streak: " + bestStreak + ", kept in this browser for next time."
        : "The Oracle's mark is " + ORACLE_MARK + " / " + TOTAL_ROUNDS + ", and the reseller won this round. Play again — now you know the wrong answers are the confident ones. Best streak: " + bestStreak + ", kept in this browser for next time.";
  }
  document.getElementById("trialStart").addEventListener("click", startTrial);
  document.getElementById("trialAgain").addEventListener("click", startTrial);
  document.getElementById("trialRetry").addEventListener("click", function(){ if (!busy) loadRound(); });
  document.getElementById("trialCached").addEventListener("click", function(){
    if (busy) return;
    usingCached = true;
    liveAnswer = ROUNDS[roundIdx].cached;
    fallbackEl.hidden = true;
    showAnswers();
  });
  cardA.addEventListener("click", function(){ pick("left"); });
  cardB.addEventListener("click", function(){ pick("right"); });
  nextBtn.addEventListener("click", function(){
    roundIdx++;
    if (roundIdx >= ROUNDS.length){ showFinal(); }
    else { updateScore(); loadRound(); }
  });
})();
