# Railway container entrypoint for the official QwenPaw distribution.
# A watchdog observes cgroup memory pressure without killing the application.
FROM agentscope/qwenpaw:latest
COPY deploy/memory_watchdog.py /usr/local/bin/qwenpaw-memory-watchdog.py
COPY deploy/memory-watchdog.conf /etc/supervisor/conf.d/memory-watchdog.conf
EXPOSE 8088
