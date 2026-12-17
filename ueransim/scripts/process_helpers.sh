#!/usr/bin/env bash
stop_process() {
    local pid="$1" deadline
    [[ -n "$pid" ]] || return 0
    kill -TERM "$pid" 2>/dev/null || true
    deadline=$((SECONDS + 5))
    while kill -0 "$pid" 2>/dev/null && (( SECONDS < deadline )); do
        sleep 0.1
    done
    if kill -0 "$pid" 2>/dev/null; then
        echo "Escalade SIGKILL : PID $pid" >&2
        kill -KILL "$pid" 2>/dev/null || true
    fi
    # Do not wait indefinitely for a process stuck in kernel I/O.
    deadline=$((SECONDS + 2))
    while kill -0 "$pid" 2>/dev/null && (( SECONDS < deadline )); do
        sleep 0.1
    done
    if kill -0 "$pid" 2>/dev/null; then
        echo "Processus toujours present : $pid" >&2
        return 1
    fi
    wait "$pid" 2>/dev/null || true
}
