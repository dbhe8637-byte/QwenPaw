# QwenPaw on Railway: add cgroup memory telemetry without terminating the app.
FROM agentscope/qwenpaw:latest
COPY deploy/memory_watchdog.py /usr/local/bin/qwenpaw-memory-watchdog.py
COPY deploy/memory-watchdog.conf /opt/qwenpaw/memory-watchdog.conf
# Modify the config that actually defines the running 'app' supervisor program.
# Fail the build rather than falsely claiming that the watcher is enabled.
RUN python3 - <<'PY'
from pathlib import Path
roots = [Path('/etc'), Path('/app')]
matches = []
for root in roots:
    if not root.exists():
        continue
    for pattern in ('**/supervisord.conf', '**/supervisor.conf', '**/supervisord.ini'):
        for p in root.glob(pattern):
            if not p.is_file():
                continue
            try:
                content = p.read_text()
            except (OSError, UnicodeError):
                continue
            if '[program:app]' in content:
                matches.append(p)
if len(matches) != 1:
    raise RuntimeError(f'Expected exactly one active supervisor config defining app, found {matches}')
target = matches[0]
if '[program:memory-watchdog]' not in target.read_text():
    target.write_text(target.read_text() + '\n' + Path('/opt/qwenpaw/memory-watchdog.conf').read_text())
print(f'Memory watchdog installed in {target}')
PY
EXPOSE 8088
