# UptimeRobot setup — Meridian

Free uptime monitoring for the live site + demo backend. No deploy, no code changes — just an account and two monitors. (Sign-up is done in the browser by the coordinator; this sheet is the inputs.)

## 1. Create a free account

1. Go to https://uptimerobot.com and sign up (email + password, or Google).
2. No card is required for the free plan.

**Free-plan facts:** 50 monitors · 5-minute check interval · 1 public status page · email alerts included. (Paid plans add 1-minute checks and SMS; not needed here.)

## 2. Add the two monitors

Dashboard → **Add New Monitor**. Use **HTTP(s)** type for both, interval **5 minutes**.

| Monitor | URL | What it checks |
|---|---|---|
| Meridian site | `https://meridian-alpha-jet.vercel.app/` | Site is up (HTTP 200 from Vercel) |
| Meridian demo backend | `https://meridian-demo-3z7h.onrender.com/v1/demo/health` | Health endpoint returns `ok:true` |

For the backend monitor, also set a **keyword check** (optional but recommended): keyword `"ok":true` — UptimeRobot flags the monitor down if the keyword is missing, so a backend that answers but has no verified model still counts as down.

## 3. Why the 5-minute ping matters

The demo backend runs on Render's free tier, which **sleeps after 15 minutes idle** — the first request after a sleep takes ~30–60s to wake. A check every 5 minutes keeps it warm, so the "Try it live" panel on the site answers promptly instead of timing out on a cold start.

## 4. Publish the public status page

1. Left sidebar → **Status Pages** → **Add Status Page**.
2. Name it **Meridian**, add both monitors, set it to **Public**.
3. Save and copy the public URL (looks like `https://stats.uptimerobot.com/…`).
4. Optional: link that URL from the site footer ("Status") so visitors can see uptime themselves.

## 5. Get the embeddable uptime badge (optional)

1. Open either monitor → **... / Edit** → scroll to the **Uptime badge / embed** section (or Status Page → **Share**).
2. Copy the badge HTML/Markdown snippet (a small "99.x% uptime" image).
3. Paste it into the site README or footer if you want uptime shown publicly.

## Healthy response reference

`GET https://meridian-demo-3z7h.onrender.com/v1/demo/health` should return HTTP 200 with:

```json
{
  "ok": true,
  "models": [
    { "model_id": "smollm2-360m", "verified": true, "weights_sha256": "…", "canary_expected_output_sha256": "…", "canary_prompt": "…", "price_in": 0, "price_out": 0 }
  ],
  "requests_served": 17,
  "uptime_seconds": 1234,
  "last_request_at": 1234567890
}
```

Healthy = `"ok": true` and every entry in `models` has `"verified": true`. If `ok` is `false` or a model shows `verified: false`, the backend is up but no model is verified — treat as down and check the Render logs.
