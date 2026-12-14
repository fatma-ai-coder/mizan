"""One door to the LLM. Everything in Mizan calls ask_llm(), so the model can be swapped in one place."""
import os
import time
from pathlib import Path

import requests

# Keys come from .env on your laptop, or from Streamlit Secrets when deployed. Never from the code.
_env = Path(__file__).parent.parent / ".env"
if _env.exists():
    for line in _env.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())
if "WATSONX_APIKEY" not in os.environ:  # only online (no .env): read Streamlit Cloud secrets
    try:
        import streamlit as st
        for k, v in st.secrets.items():
            os.environ.setdefault(k, str(v))
    except Exception:
        pass  # no secrets either: fine, the app falls back to offline rules

URL = os.environ.get("WATSONX_URL", "")
MODEL = os.environ.get("LLM_MODEL_ID", "")
_token = {"value": None, "expires": 0}


def _get_token():
    """IBM uses short-lived tokens: we trade the API key for a token (valid ~1 hour) and cache it."""
    if time.time() < _token["expires"] - 60:
        return _token["value"]
    r = requests.post(
        "https://iam.cloud.ibm.com/identity/token",
        data={"grant_type": "urn:ibm:params:oauth:grant-type:apikey",
              "apikey": os.environ["WATSONX_APIKEY"]},
        timeout=10,
    )
    r.raise_for_status()
    data = r.json()
    _token.update(value=data["access_token"], expires=data["expiration"])
    return _token["value"]


def ask_llm(prompt, system="أنت مساعد مالي سعودي، تجيب بإيجاز ووضوح.", max_tokens=300):
    r = requests.post(
        f"{URL}/ml/v1/text/chat?version=2024-10-08",
        headers={"Authorization": f"Bearer {_get_token()}"},
        json={
            "model_id": MODEL,
            "project_id": os.environ["WATSONX_PROJECT_ID"],
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": 0,  # 0 = same answer every time; good for a money app
        },
        timeout=20,
    )
    if not r.ok:
        raise RuntimeError(f"watsonx error {r.status_code}: {r.text[:300]}")
    return r.json()["choices"][0]["message"]["content"].strip()


if __name__ == "__main__":
    print(ask_llm("كيف أعرف إن رسالة البنك حقيقية مو احتيال؟"))