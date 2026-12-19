"""Owner-only Telegram polling bot for ephemeral GitHub Actions runs.

Secrets: TELEGRAM_BOT_TOKEN, TELEGRAM_OWNER_ID. Optional: OLLAMA_BASE_URL.
No shell execution, GitHub write permissions, or arbitrary connector access.
"""
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
OWNER_ID = int(os.environ["TELEGRAM_OWNER_ID"])
BASE = "https://api.telegram.org/bot" + TOKEN + "/"
OLLAMA = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:0.5b")
OFFSET_PATH = Path("telegram-offset.txt")

def telegram(method, payload):
    req = urllib.request.Request(BASE + method, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=35) as response:
        result = json.load(response)
    if not result.get("ok"):
        raise RuntimeError("Telegram API failed")
    return result["result"]

def answer(prompt):
    req = urllib.request.Request(OLLAMA + "/api/chat", data=json.dumps({
        "model": MODEL, "messages": [{"role": "user", "content": prompt[:3000]}],
        "stream": False, "options": {"num_predict": 192}
    }).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as response:
        result = json.load(response)
    return result.get("message", {}).get("content", "").strip() or "Модель не ответила."

def main():
    # A single run processes up to 10 messages. Offset must be persisted externally
    # for production; ephemeral GitHub runner does not preserve this file.
    offset = int(os.environ.get("TELEGRAM_UPDATE_OFFSET", "0"))
    updates = telegram("getUpdates", {"offset": offset, "limit": 10, "timeout": 0, "allowed_updates": ["message"]})
    for update in updates:
        offset = max(offset, update["update_id"] + 1)
        message = update.get("message", {})
        sender = message.get("from", {}).get("id")
        chat_id = message.get("chat", {}).get("id")
        if sender != OWNER_ID or chat_id != OWNER_ID:
            continue  # Do not reply to strangers or groups.
        text = (message.get("text") or message.get("caption") or "").strip()
        if text == "/start":
            reply = "Личный бот активен. /help — команды."
        elif text == "/help":
            reply = "Напиши вопрос или отправь документ. Пока доступен анализ текста и метаданных файлов; содержимое файлов не скачивается."
        elif message.get("document"):
            doc = message["document"]
            reply = "Файл получен: " + str(doc.get("file_name", "без имени"))[:100] + ". Анализ содержимого пока не подключён."
        elif text:
            reply = answer(text)
        else:
            reply = "Поддерживается текст и документы."
        telegram("sendMessage", {"chat_id": OWNER_ID, "text": reply[:3500]})
    # Persist only as a job artifact; a later workflow must restore it for reliable polling.
    OFFSET_PATH.write_text(str(offset), encoding="utf-8")
    print("Owner-only polling completed; last offset written.")

if __name__ == "__main__":
    main()
