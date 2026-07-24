#!/usr/bin/env python3
"""
api_keygen.py — generates a private API key for your WavesLLM server.

Run this ONCE on your server, before starting app.py:

    python api_keygen.py

It writes the key to a local `api.key` file, which app.py reads
automatically at startup. It also prints the key so you can copy it
into your frontend code.

IMPORTANT:
  - Never commit api.key to a public GitHub repo. It's listed in
    .gitignore already — keep it that way.
  - On hosting platforms (Render, Railway, Fly.io, etc), the safer
    place to put this key is an environment variable named
    WAVESLLM_API_KEY, set in your host's dashboard, rather than
    uploading the api.key file at all.
  - This key controls who can call your server, not who can see the
    replies. If your frontend is plain HTML/JS running in a visitor's
    browser (e.g. a Wix embed), the key is technically visible to
    anyone who opens their browser's network tab. That's fine for
    keeping casual/automated abuse off your server, but if you need
    the key to be truly secret, you need a small proxy server between
    your public HTML and this one — ask if you want that added.
"""
import os
import secrets

KEY_FILE = "api.key"


def main():
    if os.path.exists(KEY_FILE):
        choice = input(f"{KEY_FILE} already exists. Generate a new one and overwrite it? (y/N): ").strip().lower()
        if choice != "y":
            with open(KEY_FILE) as f:
                print(f"Kept existing key: {f.read().strip()}")
            return

    key = secrets.token_urlsafe(32)
    with open(KEY_FILE, "w") as f:
        f.write(key)

    print("\nGenerated a new WavesLLM API key.\n")
    print(f"  Saved to: {KEY_FILE}")
    print(f"  Key:      {key}\n")
    print("Use this as the X-API-Key header value when calling /chat.")
    print("Remember: keep this out of public repos and public HTML.")


if __name__ == "__main__":
    main()
