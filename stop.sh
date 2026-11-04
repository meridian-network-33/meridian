#!/usr/bin/env bash
# Stop all Meridian processes.
pkill -f "meridian.*server.py" 2>/dev/null || true
# pkill matches its own command line, so use exact PIDs as a fallback:
for pid in $(pgrep -f "provider/server.py|router/server.py" 2>/dev/null); do
  kill "$pid" 2>/dev/null || true
done
sleep 1
pgrep -af "provider/server.py|router/server.py" || echo "all Meridian processes stopped"
