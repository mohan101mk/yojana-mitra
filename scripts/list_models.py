"""List the Gemini models your API key can call with generateContent.

    python scripts/list_models.py
"""

from __future__ import annotations

import os

import httpx
from dotenv import load_dotenv


def main() -> None:
    load_dotenv()
    key = os.getenv("GEMINI_API_KEY", "")
    if not key:
        raise SystemExit("GEMINI_API_KEY is empty. Put your key in .env.")

    url = "https://generativelanguage.googleapis.com/v1beta/models"
    params: dict[str, str] = {"pageSize": "1000"}
    while True:
        resp = httpx.get(url, headers={"x-goog-api-key": key}, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        for m in data.get("models", []):
            if "generateContent" in m.get("supportedGenerationMethods", []):
                print(f"{m['name'].removeprefix('models/'):45} {m.get('displayName', '')}")
        token = data.get("nextPageToken")
        if not token:
            break
        params["pageToken"] = token


if __name__ == "__main__":
    main()
