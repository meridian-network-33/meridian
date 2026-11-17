# Meridian — Daily Devotion log

Meridian is built every day now, in public. Newest first. Each entry is one
shipped, verified change — no roadmaps, no promises.

## 2026-11-17 — Day 1 of the daily build
- **The Arena opens** (`website/index.html` #arena): Meridian vs Orrery, Kuzco,
  Nosana and OpenRouter — status, who runs the model, proof, reseller risk,
  token, fee, biggest mind, price per million tokens — with sources and an
  honest paragraph on where Meridian loses.
- **The scales of Themis now price elsewhere too**: the cost calculator shows
  the same request at OpenRouter's live list prices (Gemma 3 4B, Llama 3.3 70B,
  fetched Nov 17, 2026) beside the Meridian pick, with the multiple.
- **The Daily Devotion** section on the site (`#devlog`): the public dated log.
- Footer corrected: twenty-two tests, not twenty.

## Queue — one item per day, in order (reorder freely, skip nothing silently)
1. Live Arena prices: fetch OpenRouter list at build time, stamp the date on
   the table, so the prices never go stale without saying so.
2. "Prove any provider": one-click copy of the curl + sha256sum check that
   verifies a provider's weights and canary from your own terminal.
3. Provider leaderboard: uptime and answers served, read live from the demo
   backend's health endpoint (honest numbers, even when they are small).
4. Third model in the registry: a ~1B GGUF model, downloaded, hashed,
   canary-tested and listed (bigger day — model fetch + tests).
5. Oracle's Trial, harder: more questions, streak tracking, a score to beat.
6. The Ledger: a public page of the voucher ledger's real entries (redacted
   channel ids), proving micropayments happen.
7. Mobile polish: the Arena table and calculator on a phone screen.
8. Arena grows: Akash and io.net join the table with the same honest columns.
9. Reseller detector v2: flag OpenRouter-style model ids and test the
   detector against a known reseller endpoint.
10. Deploy-to-Render now verifies: after a one-click deploy, the button
    checks the new backend's health and reports the fingerprint.
11. "Run your own shrine" wizard: copy-paste setup commands, generated from
    the repo's real scripts, in one place.
12. Split the inline scripts (CSP `unsafe-inline` fix) — the Observatory
    miss. Bigger rework; the single file becomes a small bundle.
13. Scorecard fixes PR (prepped in `~/workspace/meridian-scorecard-fixes.md`) —
    needs Jeronimo's go-ahead first; never push without it.
14. A second live provider: the Qwen shrine on a second Render free service,
    so the demo backend is not the only public proof.

## Standing rules for the daily build
- Every change is verified before it ships: tests 22/22, `node --check` on
  every script block, and an anonymous live read of the deployed site.
- Honest negatives stay on the page. A comparison that only flatters is a
  brochure. Low scores stay off the site until they are worth showing.
- Nothing is pushed to GitHub without Jeronimo's word where he has asked for
  it (Scorecard PR, domain purchase). The site deploys are covered by his
  standing "keep devving it" instruction.
- If a day's item cannot ship (blocked, broken, needs his input), say so in
  the log and move to the next shippable item — never silently skip a day.
