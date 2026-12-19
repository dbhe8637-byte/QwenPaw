"""One-shot private Ollama reply test. Does not advance or delete Telegram updates."""
import json
import os
import urllib.request

token = os.environ["TELEGRAM_BOT_TOKEN"]
owner = int(os.environ["TELEGRAM_OWNER_ID"])
base = "https://api.telegram.org/bot" + token + "/"

def api(method, payload):
    req = urllib.request.Request(base + method, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        obj = json.load(resp)
    if not obj.get("ok"):
        raise RuntimeError("Telegram API rejected " + method)
    return obj["result"]

# Reading with offset=0 does not acknowledge the updates.
updates = api("getUpdates", {"offset": 0, "limit": 100, "timeout": 0, "allowed_updates": ["message"]})
matching = []
for item in updates:
    message = item.get("message", {})
    if message.get("from", {}).get("id") != owner or message.get("chat", {}).get("id") != owner:
        continue
    text = (message.get("text") or "").strip()
    if text.startswith("ИИ:") and text[3:].strip():
        matching.append((item["update_id"], message["message_id"], text[3:].strip()))
if not matching:
    print("NO_TEST_MESSAGE: Send 'ИИ: Привет' in private chat and rerun.")
    raise SystemExit(0)

_, message_id, prompt = max(matching)
payload = {"model": "qwen2.5:0.5b", "messages": [
    {"role": "system", "content": "Answer briefly in Russian. Do not claim to execute external actions."},
    {"role": "user", "content": prompt[:2500]}
], "stream": False, "options": {"num_predict": 192}}
req = urllib.request.Request("http://127.0.0.1:11434/api/chat",
    data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=120) as resp:
    result = json.load(resp)
reply = (result.get("message", {}).get("content") or "").strip()
assert reply, "Ollama returned an empty answer"
api("sendMessage", {"chat_id": owner, "text": "🤖 Ollama: " + reply[:3400],
    "reply_parameters": {"message_id": message_id, "allow_sending_without_reply": True}})
print("PASS: owner-only Ollama reply delivered; Telegram updates were not acknowledged.")
print("Warning: rerunning may repeat the reply until persistent deduplication is added.")
