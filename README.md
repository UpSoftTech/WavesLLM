# WavesLLM — by WavesAI

Your own self-hosted language model server. No Anthropic, OpenAI, or any
third-party AI API is called by this code — it runs an open-source model
on infrastructure you control, and serves it through your own API,
protected by your own API key.

---

## What's in this folder

```
WavesLLM/
├── server/
│   ├── app.py             ← the core inference server (FastAPI)
│   ├── api_keygen.py      ← run this once to generate your private API key
│   ├── requirements.txt   ← Python dependencies
│   ├── Dockerfile          ← optional, for container-based hosting
│   └── .gitignore
├── client/
│   └── example.html       ← minimal example of HTML calling your server
└── README.md               ← this file
```

---

## Step 1 — Get the server running somewhere

This is a real Python backend — it can't run on Wix itself (Wix only
hosts static pages/embeds). You need to deploy `server/` to a host that
runs Python, for example:

- **Render** or **Railway** (easiest — free/cheap tiers, just point them at
  the `server/` folder or the Dockerfile)
- **Fly.io** or a plain **VPS** (DigitalOcean, Linode, etc) if you want more
  control
- **Hugging Face Spaces** (also easy, and the model download is fast since
  you're already on their network)

General steps, using Render as an example:

1. Push this `server/` folder to a GitHub repo (private is fine — just make
   sure `api.key` is not in it, `.gitignore` already excludes it).
2. In Render, create a new **Web Service**, connect the repo.
3. Build command: `pip install -r requirements.txt`
   Start command: `uvicorn app:app --host 0.0.0.0 --port 10000`
   (Render sets its own `PORT` — check their docs, you may need
   `--port $PORT`)
4. Run `python api_keygen.py` locally first (see Step 2), then add the
   printed key as an environment variable in Render's dashboard:
   `WAVESLLM_API_KEY = <the key it printed>`
5. Deploy. Once it's live, note your server's URL — you'll need it in
   Step 3. Check it's working by visiting `https://your-server-url/health`
   in a browser — you should see `{"status":"ok", ...}`.

**Hardware note:** the default model (`Qwen/Qwen2.5-0.5B-Instruct`, ~0.5B
params) runs fine on CPU — no GPU required — though replies take a few
seconds. A paid tier with more RAM/CPU will be noticeably faster than a
free tier.

---

## Step 2 — Generate your API key

Locally, before deploying (or on the server itself):

```bash
cd server
pip install -r requirements.txt
python api_keygen.py
```

This prints and saves your key. Copy it — you'll use it in two places:
your server's environment variables (`WAVESLLM_API_KEY`), and your
frontend code (Step 3).

---

## Step 3 — Point your HTML at the server

Open `client/example.html` — it's a bare-bones example (not styled) that
shows exactly how to call your server:

```js
const SERVER_URL = "https://your-server-url.example.com/chat";
const API_KEY = "the key api_keygen.py printed";
```

Fill those two lines in, then either:
- Open the file locally to test it, or
- Paste its contents into a Wix **Embed a Widget / Custom Embed / HTML
  iframe** element (Add Elements → Embed → Custom Embeds).

Build your real widget's look and feel around this same `fetch()` call —
this file is deliberately minimal so the important part (how the request
and API key are structured) isn't buried in styling.

---

## About the API key & security, plainly

- `api_keygen.py` makes a key your server checks on every request (the
  `X-API-Key` header). Anyone without it gets a 401.
- Because your frontend is HTML/JS running in visitors' browsers, that key
  is visible to anyone who opens the browser's network tab or view-source
  — this is true of *any* client-side API key, not specific to this setup.
  It's enough to stop casual scraping/abuse, not a secret in the
  cryptographic sense.
- To restrict *which websites* can call your server at all, set
  `WAVESLLM_ALLOWED_ORIGINS` (an environment variable) to your real
  domain(s), e.g. `https://www.yoursite.com`, instead of leaving it as
  `*`.
- If you need the key to be genuinely secret (e.g. to prevent anyone from
  copying it and hammering your server on your dime), the real fix is a
  small proxy — a tiny serverless function that holds the key server-side
  and forwards requests. Happy to build that piece if you want it.

---

## Customizing

All of these are environment variables you set on your hosting platform
(preferred) or defaults in `server/app.py`:

| Variable | Default | What it does |
|---|---|---|
| `WAVESLLM_MODEL_ID` | `Qwen/Qwen2.5-0.5B-Instruct` | Which open-source model to load. Swap for a bigger one (e.g. `Qwen/Qwen2.5-1.5B-Instruct`) for better answers, at the cost of speed/RAM. |
| `WAVESLLM_API_KEY` | (from `api.key` file) | Your private key — set this on your host instead of uploading the file. |
| `WAVESLLM_SYSTEM_PROMPT` | generic WavesLLM persona | This is your main lever for personality/behavior, since there's no fine-tuning happening. Be specific here. |
| `WAVESLLM_ALLOWED_ORIGINS` | `*` | Comma-separated list of domains allowed to call the server. |

---

## Honest scope of this project (please read once)

- This runs an **existing open-source model** (Qwen2.5, from Alibaba's Qwen
  team) — it is not trained from scratch. Nobody without a research-lab
  budget (huge datasets + large GPU clusters + months of engineering)
  builds an LLM from zero. This is the real, working version of "our own
  LLM": your own server, your own weights, your own API, no third party
  called at runtime.
- Small models (0.5–1.5B params) are noticeably less capable than
  ChatGPT/Claude-scale models. That's the honest tradeoff for something
  that's free to run and fully yours.
- It doesn't know anything about WavesAI specifically unless you tell it
  via `WAVESLLM_SYSTEM_PROMPT`, or unless you add a retrieval layer later
  (out of scope here — ask if you want that built).
