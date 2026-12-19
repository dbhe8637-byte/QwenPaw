"""Isolated webhook worker; deploy separately, never alongside another webhook consumer."""
import hmac
import json
import os
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
OWNER = int(os.environ["TELEGRAM_OWNER_ID"])
SECRET = os.environ["TELEGRAM_WEBHOOK_SECRET"]
MODEL_URL = os.environ.get("AI_API_URL", "").rstrip("/")
MODEL_KEY = os.environ.get("AI_API_KEY", "")
MODEL = os.environ.get("AI_MODEL", "qwen2.5:0.5b")
assert SECRET and len(SECRET) >= 16
assert MODEL_URL, "AI_API_URL required; do not assume Ollama runs on Railway"

def post_json(url, payload, headers=None, timeout=40):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.load(response)

def send(chat, text):
    return post_json(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                     {"chat_id": chat, "text": text[:3900]}, timeout=15)

def handle(update):
    msg = update.get("message") or {}
    sender = msg.get("from", {}).get("id")
    chat = msg.get("chat", {}).get("id")
    if sender != OWNER or chat != OWNER:
        return
    text = (msg.get("text") or "").strip()
    if msg.get("document"):
        doc = msg["document"]
        send(chat, "📎 Файл получен: " + str(doc.get("file_name", "без имени"))[:120] +
             ". Содержимое пока не анализируется.")
        return
    if not text or text.startswith("/"):
        return
    if not text.startswith("ИИ:"):
        return
    question = text[3:].strip()
    if not question:
        send(chat, "Напиши: ИИ: твой вопрос")
        return
    headers = {"Authorization": f"Bearer {MODEL_KEY}"} if MODEL_KEY else {}
    try:
        answer = post_json(MODEL_URL + "/api/chat", {
            "model": MODEL, "stream": False,
            "messages": [
                {"role": "system", "content": "Answer concisely in Russian. Do not claim to execute actions."},
                {"role": "user", "content": question[:4000]}],
            "options": {"num_predict": 350}}, headers, timeout=90)
        response = answer.get("message", {}).get("content", "").strip()
        send(chat, "🤖 " + (response or "Модель вернула пустой ответ."))
    except Exception:
        send(chat, "⚠️ ИИ сейчас недоступен. Попробуй позже.")

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.path == "/health" else 404)
        self.end_headers()
        if self.path == "/health":
            self.wfile.write(b"ok")
    def do_POST(self):
        if self.path != "/telegram":
            self.send_error(404)
            return
        provided = self.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not hmac.compare_digest(provided, SECRET):
            self.send_error(403)
            return
        length = int(self.headers.get("Content-Length", "0"))
        if length < 1 or length > 1024 * 1024:
            self.send_error(413)
            return
        try:
            update = json.loads(self.rfile.read(length))
            handle(update)
        except Exception:
            self.send_error(500)
            return
        self.send_response(200)
        self.end_headers()
    def log_message(self, fmt, *args):
        pass

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
