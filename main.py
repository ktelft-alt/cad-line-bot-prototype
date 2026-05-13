import hashlib
import hmac
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_PATH = BASE_DIR / "knowledge.json"

LINE_CHANNEL_SECRET = os.getenv("LINE_CHANNEL_SECRET", "")
LINE_CHANNEL_ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN", "")
LINE_REPLY_ENDPOINT = "https://api.line.me/v2/bot/message/reply"

app = FastAPI(title="CAD LINE Bot Prototype", version="0.1.0")


class SearchResult(BaseModel):
    title: str
    category: str
    url: str
    video_url: Optional[str] = None
    keywords: List[str]
    summary: str
    score: int


def load_knowledge() -> List[Dict[str, Any]]:
    with KNOWLEDGE_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def normalize_text(text: str) -> str:
    return text.lower().replace("　", " ").strip()


def score_item(query: str, item: Dict[str, Any]) -> int:
    normalized_query = normalize_text(query)
    score = 0

    title = normalize_text(item.get("title", ""))
    summary = normalize_text(item.get("summary", ""))
    category = normalize_text(item.get("category", ""))
    keywords = [normalize_text(k) for k in item.get("keywords", [])]

    if title and title in normalized_query:
        score += 10
    if category and category in normalized_query:
        score += 2

    for keyword in keywords:
        if not keyword:
            continue
        if keyword in normalized_query:
            score += 5
        elif normalized_query in keyword:
            score += 2

    for token in normalized_query.split():
        if token and (token in title or token in summary):
            score += 1

    return score


def search_knowledge(query: str, limit: int = 3) -> List[SearchResult]:
    items = load_knowledge()
    scored: List[SearchResult] = []

    for item in items:
        score = score_item(query, item)
        if score > 0:
            scored.append(SearchResult(**item, score=score))

    scored.sort(key=lambda x: x.score, reverse=True)
    return scored[:limit]


def build_reply_text(query: str, results: List[SearchResult]) -> str:
    if not results:
        return (
            "関連する教材が見つかりませんでした。\n"
            "別の言い方で質問してみてください。\n\n"
            "例: PDF印刷、レイヤ変更、尺度変更、文字化け"
        )

    lines = [f"「{query}」に関連しそうな教材です。"]
    for i, result in enumerate(results, start=1):
        lines.append("")
        lines.append(f"{i}. {result.title}")
        lines.append(f"概要: {result.summary}")
        lines.append(f"Notion: {result.url}")
        if result.video_url:
            lines.append(f"動画: {result.video_url}")
    lines.append("")
    lines.append("解決しない場合は、質問文にCAD名や画面名も入れてください。")
    return "\n".join(lines)


def verify_line_signature(body: bytes, signature: str) -> bool:
    if not LINE_CHANNEL_SECRET:
        return True
    digest = hmac.new(
        LINE_CHANNEL_SECRET.encode("utf-8"),
        body,
        hashlib.sha256,
    ).digest()
    expected = __import__("base64").b64encode(digest).decode("utf-8")
    return hmac.compare_digest(expected, signature)


def reply_to_line(reply_token: str, text: str) -> None:
    if not LINE_CHANNEL_ACCESS_TOKEN:
        print("LINE_CHANNEL_ACCESS_TOKEN is not set. Reply text below:")
        print(text)
        return

    headers = {
        "Authorization": f"Bearer {LINE_CHANNEL_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "replyToken": reply_token,
        "messages": [{"type": "text", "text": text[:5000]}],
    }
    response = requests.post(LINE_REPLY_ENDPOINT, headers=headers, json=payload, timeout=10)
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail=f"LINE reply failed: {response.text}")


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def root() -> PlainTextResponse:
    return PlainTextResponse("CAD LINE Bot Prototype is running. See /health and /search?q=PDF印刷")


@app.get("/search", response_model=List[SearchResult])
def search(q: str, limit: int = 3) -> List[SearchResult]:
    return search_knowledge(q, limit=limit)


@app.post("/simulate")
async def simulate(payload: Dict[str, str]) -> Dict[str, str]:
    query = payload.get("text", "")
    results = search_knowledge(query)
    return {"reply": build_reply_text(query, results)}


@app.post("/callback")
async def callback(request: Request, x_line_signature: str = Header(default="")) -> JSONResponse:
    body = await request.body()

    if not verify_line_signature(body, x_line_signature):
        raise HTTPException(status_code=403, detail="Invalid LINE signature")

    payload = json.loads(body.decode("utf-8"))
    events = payload.get("events", [])

    for event in events:
        if event.get("type") != "message":
            continue
        message = event.get("message", {})
        if message.get("type") != "text":
            continue

        query = message.get("text", "")
        reply_token = event.get("replyToken")
        results = search_knowledge(query)
        reply_text = build_reply_text(query, results)

        if reply_token:
            reply_to_line(reply_token, reply_text)

    return JSONResponse({"status": "ok"})
