# Railway container entrypoint for the official QwenPaw distribution.
# Explicitly include the memory monitor in the active supervisord config.
FROM agentscope/qwenpaw:latest
COPY deploy/memory_watchdog.py /usr/local/bin/qwenpaw-memory-watchdog.py
COPY deploy/memory-watchdog.conf /etc/supervisor/conf.d/memory-watchdog.conf
RUN set -eu; \
    if [ -f /etc/supervisord.conf ]; then config=/etc/supervisord.conf; \
    elif [ -f /etc/supervisor/supervisord.conf ]; then config=/etc/supervisor/supervisord.conf; \
    else echo 'Cannot locate supervisor configuration' >&2; exit 1; fi; \
    printf '\n[include]\nfiles = /etc/supervisor/conf.d/memory-watchdog.conf\n' >> "$config"
EXPOSE 8088
