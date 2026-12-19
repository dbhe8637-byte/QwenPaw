"""Free, isolated AI task experiment. No repo edits, secrets, or shell execution."""
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

TASKS = {
    "summarize": "In 3 short bullet points explain what a safe autonomous coding assistant does. Do not execute code.",
    "suggest-tests": "Suggest 3 unit tests for an in-memory job queue with a stop switch. Do not execute code.",
}
task = os.environ.get("TASK", "")
if task not in TASKS:
    raise SystemExit("Unsupported task")
payload = {
    "model": "qwen2.5:0.5b",
    "messages": [{"role": "user", "content": TASKS[task]}],
    "stream": False,
    "options": {"num_predict": 192, "temperature": 0.1},
}
request = Request(
    "http://127.0.0.1:11434/api/chat",
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json"},
)
with urlopen(request, timeout=120) as response:
    result = json.load(response)
answer = result.get("message", {}).get("content", "").strip()
if not answer:
    raise SystemExit("Empty model response")
output = {"task": task, "model": payload["model"], "answer": answer, "verified_nonempty": True}
Path("out").mkdir(exist_ok=True)
Path("out/master_ai_result.json").write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
print("Task completed; output saved to artifact.")
