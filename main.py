import re
import secrets
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from pydantic import BaseModel

CUSTOM_CODE_RE = re.compile(r"^[A-Za-z0-9_-]{3,32}$")

app = FastAPI(title="URL Shortener")

# In-memory store: code -> {url, visits}
store: dict[str, dict] = {}


class ShortenRequest(BaseModel):
    url: str
    custom_code: str | None = None


class ShortenResponse(BaseModel):
    code: str
    short_url: str


class StatsResponse(BaseModel):
    code: str
    original_url: str
    visits: int


def is_valid_url(url: str) -> bool:
    try:
        result = urlparse(url)
        return result.scheme in ("http", "https") and bool(result.netloc)
    except Exception:
        return False


def generate_code() -> str:
    while True:
        code = secrets.token_urlsafe(6)
        if code not in store:
            return code


_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>URL Shortener</title>
  <style>
    body { font-family: sans-serif; max-width: 560px; margin: 60px auto; padding: 0 16px; }
    h1 { font-size: 1.5rem; margin-bottom: 24px; }
    input[type=url] { width: 100%; padding: 8px; font-size: 1rem; box-sizing: border-box; }
    button { margin-top: 10px; padding: 8px 20px; font-size: 1rem; cursor: pointer; }
    #result { margin-top: 24px; }
    a { word-break: break-all; }
    .error { color: #c00; }
    .stats { margin-top: 8px; font-size: 0.9rem; color: #555; }
  </style>
</head>
<body>
  <h1>URL Shortener</h1>
  <input type="url" id="url" placeholder="https://example.com/long/url" required>
  <input type="text" id="custom" placeholder="Custom code (optional)" pattern="[A-Za-z0-9_-]{3,32}"
    title="3–32 characters: letters, digits, hyphens, underscores"
    style="width:100%;padding:8px;font-size:1rem;box-sizing:border-box;margin-top:8px;">
  <br>
  <button onclick="shorten()">Shorten</button>
  <div id="result"></div>
  <script>
    async function shorten() {
      const url = document.getElementById('url').value.trim();
      const custom_code = document.getElementById('custom').value.trim() || undefined;
      const div = document.getElementById('result');
      div.innerHTML = '';
      if (!url) return;
      const res = await fetch('/shorten', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({url, custom_code})
      });
      const data = await res.json();
      if (!res.ok) {
        div.innerHTML = `<p class="error">${data.detail}</p>`;
        return;
      }
      const short = location.origin + data.short_url;
      div.innerHTML = `
        <p>Short URL: <a href="${data.short_url}" target="_blank">${short}</a></p>
        <p class="stats">Stats: <a href="/stats/${data.code}" target="_blank">/stats/${data.code}</a></p>`;
    }
    document.getElementById('url').addEventListener('keydown', e => {
      if (e.key === 'Enter') shorten();
    });
  </script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
def index():
    return _HTML


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)


@app.post("/shorten", response_model=ShortenResponse, status_code=201)
def shorten(body: ShortenRequest):
    if not is_valid_url(body.url):
        raise HTTPException(status_code=422, detail="Invalid URL. Must start with http:// or https://.")
    if body.custom_code is not None:
        if not CUSTOM_CODE_RE.match(body.custom_code):
            raise HTTPException(status_code=422, detail="Custom code must be 3–32 characters: letters, digits, hyphens, underscores.")
        if body.custom_code in store:
            raise HTTPException(status_code=409, detail=f"Code '{body.custom_code}' is already taken.")
        code = body.custom_code
    else:
        code = generate_code()
    store[code] = {"url": body.url, "visits": 0}
    return ShortenResponse(code=code, short_url=f"/{code}")


@app.get("/stats/{code}", response_model=StatsResponse)
def stats(code: str):
    entry = store.get(code)
    if not entry:
        raise HTTPException(status_code=404, detail="Short code not found.")
    return StatsResponse(code=code, original_url=entry["url"], visits=entry["visits"])


@app.get("/{code}")
def redirect(code: str):
    entry = store.get(code)
    if not entry:
        raise HTTPException(status_code=404, detail="Short code not found.")
    entry["visits"] += 1
    return RedirectResponse(url=entry["url"], status_code=307)
