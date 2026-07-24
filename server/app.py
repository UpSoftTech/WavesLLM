"""
WavesLLM server — by WavesAI
------------------------------------------------------------
This is the core inference server. Deploy it on your own host
(a VPS, Render, Railway, Fly.io, Hugging Face Spaces, etc). It
loads an open-source language model once at startup and serves
chat completions over HTTP. Your frontend (Wix embed, or
anything else) calls this server's /chat endpoint.

No third-party AI API (Anthropic, OpenAI, etc) is called by
this code, at any point. Every request is handled by the model
running on YOUR machine.

Before running this for the first time:
    1. pip install -r requirements.txt
    2. python api_keygen.py        <- creates your private API key
    3. uvicorn app:app --host 0.0.0.0 --port 8000
"""

import os
import secrets
import threading
from typing import List

import torch
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from transformers import AutoModelForCausalLM, AutoTokenizer, TextIteratorStreamer

# =================================================================
# CONFIG — override any of these with environment variables on
# your hosting platform instead of editing this file directly.
# =================================================================
MODEL_ID = os.environ.get("WAVESLLM_MODEL_ID", "Qwen/Qwen2.5-0.5B-Instruct")
API_KEY_FILE = os.environ.get("WAVESLLM_KEY_FILE", "api.key")
SYSTEM_PROMPT = os.environ.get(
    "WAVESLLM_SYSTEM_PROMPT",
    "You are WavesLLM, a helpful, friendly assistant created by WavesAI. "
    "Keep answers clear and concise.",
)
# Comma-separated list of domains allowed to call this server, e.g.
# "https://yoursite.wixsite.com,https://www.yourdomain.com"
# Leave as "*" while testing, then lock it down before going live.
ALLOWED_ORIGINS = os.environ.get("WAVESLLM_ALLOWED_ORIGINS", "*")

# =================================================================
# API KEY — loaded from env var first, then from api.key file.
# Run api_keygen.py to create one.
# =================================================================
def load_api_key() -> str:
    env_key = os.environ.get("WAVESLLM_API_KEY")
    if env_key:
        return env_key
    if os.path.exists(API_KEY_FILE):
        with open(API_KEY_FILE, "r") as f:
            key = f.read().strip()
            if key:
                return key
    raise RuntimeError(
        "No API key found. Run `python api_keygen.py` first, or set the "
        "WAVESLLM_API_KEY environment variable on your host."
    )

EXPECTED_API_KEY = load_api_key()

# =================================================================
# MODEL — loaded once at process startup, kept in memory.
# =================================================================
print(f"[WavesLLM] loading model '{MODEL_ID}' ... first run downloads it, this can take a few minutes.")
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForCausalLM.from_pretrained(MODEL_ID, torch_dtype=torch.float32)
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
model.to(DEVICE)
model.eval()
print(f"[WavesLLM] model loaded on {DEVICE}.")

# =================================================================
# APP
# =================================================================
app = FastAPI(title="WavesLLM Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in ALLOWED_ORIGINS.split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    max_new_tokens: int = 256
    temperature: float = 0.7


def check_key(x_api_key: str = Header(default=None)):
    if not x_api_key or not secrets.compare_digest(x_api_key, EXPECTED_API_KEY):
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_ID, "device": DEVICE}


@app.post("/chat")
def chat(req: ChatRequest, x_api_key: str = Header(default=None)):
    check_key(x_api_key)

    msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
    msgs += [{"role": m.role, "content": m.content} for m in req.messages]

    prompt = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt").to(DEVICE)

    streamer = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)
    gen_kwargs = dict(
        **inputs,
        max_new_tokens=req.max_new_tokens,
        temperature=req.temperature,
        do_sample=req.temperature > 0,
        streamer=streamer,
    )

    thread = threading.Thread(target=model.generate, kwargs=gen_kwargs)
    thread.start()

    def event_stream():
        for token in streamer:
            yield token
        thread.join()

    return StreamingResponse(event_stream(), media_type="text/plain")
