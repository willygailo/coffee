#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${1:-${PORT:-5000}}"
SERVER_LOG="${SERVER_LOG:-$SCRIPT_DIR/server.log}"
PYTHON_BIN="${PYTHON_BIN:-$SCRIPT_DIR/venv/bin/python}"
TUNNEL_PROVIDER="${TUNNEL_PROVIDER:-auto}"
PUBLIC_URL_TIMEOUT="${PUBLIC_URL_TIMEOUT:-60}"
CLOUDFLARED_BIN="${CLOUDFLARED_BIN:-$(command -v cloudflared || true)}"
CLOUDFLARED_LOG="${CLOUDFLARED_LOG:-$SCRIPT_DIR/cloudflared.log}"
CLOUDFLARED_ARGS="${CLOUDFLARED_ARGS:-}"
LOCALHOST_RUN_BIN="${LOCALHOST_RUN_BIN:-$(command -v ssh || true)}"
LOCALHOST_RUN_LOG="${LOCALHOST_RUN_LOG:-$SCRIPT_DIR/localhost-run.log}"
LOCALHOST_RUN_HOST="${LOCALHOST_RUN_HOST:-nokey@localhost.run}"
LOCALHOST_RUN_ARGS="${LOCALHOST_RUN_ARGS:-}"
NGROK_BIN="${NGROK_BIN:-$(command -v ngrok || true)}"
NGROK_LOG="${NGROK_LOG:-$SCRIPT_DIR/ngrok.log}"
NGROK_AUTHTOKEN="${NGROK_AUTHTOKEN:-}"
NGROK_ARGS="${NGROK_ARGS:-}"
NGROK_CONFIG_PATH="${NGROK_CONFIG_PATH:-$HOME/.config/ngrok/ngrok.yml}"
TUNNEL_ATTEMPTS="${TUNNEL_ATTEMPTS:-3}"
TUNNEL_RETRY_DELAY="${TUNNEL_RETRY_DELAY:-3}"

SERVER_PID=""
TUNNEL_PID=""
STARTED_SERVER=0
ACTIVE_PROVIDER=""
ACTIVE_TUNNEL_LOG=""
PUBLIC_URL=""
FAILED_PROVIDERS=()
FAILED_LOGS=()

cleanup() {
    if [[ -n "${TUNNEL_PID}" ]] && kill -0 "${TUNNEL_PID}" >/dev/null 2>&1; then
        kill "${TUNNEL_PID}" >/dev/null 2>&1 || true
        wait "${TUNNEL_PID}" 2>/dev/null || true
    fi

    if [[ "${STARTED_SERVER}" -eq 1 ]] && [[ -n "${SERVER_PID}" ]] && kill -0 "${SERVER_PID}" >/dev/null 2>&1; then
        kill "${SERVER_PID}" >/dev/null 2>&1 || true
        wait "${SERVER_PID}" 2>/dev/null || true
    fi
}

trap cleanup EXIT INT TERM

if [[ ! -x "${PYTHON_BIN}" ]]; then
    if command -v python3 >/dev/null 2>&1; then
        PYTHON_BIN="$(command -v python3)"
    else
        echo "Python 3 is required. Create the virtualenv first or install python3."
        exit 1
    fi
fi

is_port_open() {
    "${PYTHON_BIN}" - <<PY
import socket
import sys

s = socket.socket()
s.settimeout(0.5)
result = s.connect_ex(("127.0.0.1", int("${PORT}")))
s.close()
sys.exit(0 if result == 0 else 1)
PY
}

wait_for_port() {
    local attempts=0
    while (( attempts < 60 )); do
        if is_port_open; then
            return 0
        fi
        sleep 1
        attempts=$((attempts + 1))
    done
    return 1
}

normalize_provider() {
    case "${1}" in
        ""|auto)
            echo "auto"
            ;;
        cloudflare|cloudflared)
            echo "cloudflared"
            ;;
        localhost-run|localhost.run|localhostrun|ssh)
            echo "localhost-run"
            ;;
        ngrok)
            echo "ngrok"
            ;;
        *)
            return 1
            ;;
    esac
}

extract_cloudflared_url() {
    grep -aEo 'https://[-a-z0-9]+\.trycloudflare\.com' "${CLOUDFLARED_LOG}" \
        | grep -vE '^https://api\.trycloudflare\.com$' \
        | head -n 1 || true
}

cloudflared_failed() {
    if grep -aEqi 'failed to request quick Tunnel|context deadline exceeded| ERR |error=\"' "${CLOUDFLARED_LOG}"; then
        return 0
    fi

    return 1
}

build_cloudflared_command() {
    local -n cmd_ref=$1

    cmd_ref=(
        "${CLOUDFLARED_BIN}"
        tunnel
        --url "http://127.0.0.1:${PORT}"
        --no-autoupdate
    )

    if [[ -n "${CLOUDFLARED_ARGS}" ]]; then
        local -a extra_args
        # shellcheck disable=SC2206
        extra_args=(${CLOUDFLARED_ARGS})
        cmd_ref+=("${extra_args[@]}")
    fi
}

extract_localhost_run_url() {
    grep -aE 'tunneled with tls termination, https://[^[:space:]]+' "${LOCALHOST_RUN_LOG}" \
        | grep -aEo 'https://[^[:space:]]+' \
        | head -n 1 || true
}

localhost_run_failed() {
    if grep -aEqi 'Permission denied|Connection (timed out|closed|reset)|remote port forwarding failed|administratively prohibited|Could not resolve hostname|No route to host|Operation timed out|network is unreachable' "${LOCALHOST_RUN_LOG}"; then
        return 0
    fi

    return 1
}

build_localhost_run_command() {
    local -n cmd_ref=$1

    cmd_ref=(
        "${LOCALHOST_RUN_BIN}"
        -o StrictHostKeyChecking=no
        -o UserKnownHostsFile=/dev/null
        -o ServerAliveInterval=30
        -o ServerAliveCountMax=3
        -o ExitOnForwardFailure=yes
        -o LogLevel=ERROR
        -T
        -R "80:127.0.0.1:${PORT}"
    )

    if [[ -n "${LOCALHOST_RUN_ARGS}" ]]; then
        local -a extra_args
        # shellcheck disable=SC2206
        extra_args=(${LOCALHOST_RUN_ARGS})
        cmd_ref+=("${extra_args[@]}")
    fi

    cmd_ref+=("${LOCALHOST_RUN_HOST}")
}

extract_ngrok_url() {
    grep -aEo 'url=https://[^[:space:]]+' "${NGROK_LOG}" \
        | cut -d= -f2 \
        | grep -a 'ngrok' \
        | head -n 1 || true
}

ngrok_failed() {
    if grep -aEqi 'authtoken|authentication failed|ERR_|level=error|failed to reconnect session|Usage error' "${NGROK_LOG}"; then
        return 0
    fi

    return 1
}

build_ngrok_command() {
    local -n cmd_ref=$1

    cmd_ref=(
        "${NGROK_BIN}"
        http
        "http://127.0.0.1:${PORT}"
        --log stdout
        --log-format logfmt
        --log-level info
    )

    if [[ -n "${NGROK_AUTHTOKEN}" ]]; then
        cmd_ref+=(--authtoken "${NGROK_AUTHTOKEN}")
    fi

    if [[ -n "${NGROK_ARGS}" ]]; then
        local -a extra_args
        # shellcheck disable=SC2206
        extra_args=(${NGROK_ARGS})
        cmd_ref+=("${extra_args[@]}")
    fi
}

start_tunnel() {
    local builder_fn=$1
    local log_file=$2
    local -a tunnel_cmd

    "${builder_fn}" tunnel_cmd

    : >"${log_file}"
    "${tunnel_cmd[@]}" >"${log_file}" 2>&1 &
    TUNNEL_PID=$!
    ACTIVE_TUNNEL_LOG="${log_file}"
}

stop_tunnel() {
    if [[ -n "${TUNNEL_PID}" ]] && kill -0 "${TUNNEL_PID}" >/dev/null 2>&1; then
        kill "${TUNNEL_PID}" >/dev/null 2>&1 || true
        wait "${TUNNEL_PID}" 2>/dev/null || true
    fi
    TUNNEL_PID=""
}

wait_for_tunnel_url() {
    local extractor_fn=$1
    local failed_fn=$2

    PUBLIC_URL=""

    for _ in $(seq 1 "${PUBLIC_URL_TIMEOUT}"); do
        PUBLIC_URL="$("${extractor_fn}")"
        if [[ -n "${PUBLIC_URL}" ]]; then
            return 0
        fi

        if "${failed_fn}"; then
            return 1
        fi

        if ! kill -0 "${TUNNEL_PID}" >/dev/null 2>&1; then
            return 1
        fi

        sleep 1
    done

    return 1
}

record_failure() {
    FAILED_PROVIDERS+=("$1")
    FAILED_LOGS+=("$2")
}

show_failures() {
    local idx
    for idx in "${!FAILED_PROVIDERS[@]}"; do
        local provider="${FAILED_PROVIDERS[$idx]}"
        local log_file="${FAILED_LOGS[$idx]}"

        echo
        echo "Last lines from ${provider} log (${log_file}):"
        tail -n 20 "${log_file}" || true
    done
}

ngrok_has_authtoken() {
    if [[ -n "${NGROK_AUTHTOKEN}" ]]; then
        return 0
    fi

    if [[ -f "${NGROK_CONFIG_PATH}" ]] \
        && grep -qE '^[[:space:]]*authtoken:[[:space:]]*[[:graph:]]+' "${NGROK_CONFIG_PATH}"; then
        return 0
    fi

    return 1
}

try_cloudflared() {
    local attempt

    if [[ -z "${CLOUDFLARED_BIN}" ]]; then
        echo "Skipping Cloudflare quick tunnel because cloudflared is not installed."
        return 1
    fi

    for attempt in $(seq 1 "${TUNNEL_ATTEMPTS}"); do
        echo "Opening Cloudflare quick tunnel (attempt ${attempt}/${TUNNEL_ATTEMPTS})..."
        start_tunnel build_cloudflared_command "${CLOUDFLARED_LOG}"

        if wait_for_tunnel_url extract_cloudflared_url cloudflared_failed; then
            ACTIVE_PROVIDER="cloudflared"
            return 0
        fi

        stop_tunnel

        if (( attempt < TUNNEL_ATTEMPTS )); then
            echo "cloudflared could not create a public tunnel yet. Retrying in ${TUNNEL_RETRY_DELAY}s..."
            sleep "${TUNNEL_RETRY_DELAY}"
        fi
    done

    record_failure "cloudflared" "${CLOUDFLARED_LOG}"
    echo "Cloudflare quick tunnel did not return a public URL."
    return 1
}

try_localhost_run() {
    if [[ -z "${LOCALHOST_RUN_BIN}" ]]; then
        echo "Skipping localhost.run because ssh is not installed."
        return 1
    fi

    echo "Opening localhost.run tunnel..."
    start_tunnel build_localhost_run_command "${LOCALHOST_RUN_LOG}"

    if wait_for_tunnel_url extract_localhost_run_url localhost_run_failed; then
        ACTIVE_PROVIDER="localhost-run"
        return 0
    fi

    stop_tunnel
    record_failure "localhost.run" "${LOCALHOST_RUN_LOG}"
    echo "localhost.run did not return a public URL."
    return 1
}

try_ngrok() {
    if [[ -z "${NGROK_BIN}" ]]; then
        echo "Skipping ngrok because it is not installed."
        return 1
    fi

    if ! ngrok_has_authtoken; then
        echo "Skipping ngrok because no authtoken is configured."
        return 1
    fi

    echo "Opening ngrok tunnel..."
    start_tunnel build_ngrok_command "${NGROK_LOG}"

    if wait_for_tunnel_url extract_ngrok_url ngrok_failed; then
        ACTIVE_PROVIDER="ngrok"
        return 0
    fi

    stop_tunnel
    record_failure "ngrok" "${NGROK_LOG}"
    echo "ngrok did not return a public URL."
    return 1
}

REQUESTED_PROVIDER="$(normalize_provider "${TUNNEL_PROVIDER}")" || {
    echo "Unsupported TUNNEL_PROVIDER: ${TUNNEL_PROVIDER}"
    echo "Use one of: auto, cloudflared, localhost-run, ngrok"
    exit 1
}

PROVIDERS=()
case "${REQUESTED_PROVIDER}" in
    auto)
        PROVIDERS+=("cloudflared" "localhost-run")
        if [[ -n "${NGROK_BIN}" ]] && ngrok_has_authtoken; then
            PROVIDERS+=("ngrok")
        fi
        ;;
    cloudflared|localhost-run|ngrok)
        PROVIDERS+=("${REQUESTED_PROVIDER}")
        ;;
esac

cd "${SCRIPT_DIR}"

echo "Preparing shareable server on port ${PORT}..."

if is_port_open; then
    echo "Using existing local server at http://127.0.0.1:${PORT}"
else
    echo "Starting Flask app..."
    HOST="0.0.0.0" PORT="${PORT}" FLASK_DEBUG="${FLASK_DEBUG:-0}" "${PYTHON_BIN}" run.py >"${SERVER_LOG}" 2>&1 &
    SERVER_PID=$!
    STARTED_SERVER=1

    if ! wait_for_port; then
        echo "The Flask server did not start correctly."
        echo
        echo "Last lines from ${SERVER_LOG}:"
        tail -n 30 "${SERVER_LOG}" || true
        exit 1
    fi
fi

for provider in "${PROVIDERS[@]}"; do
    case "${provider}" in
        cloudflared)
            try_cloudflared && break
            ;;
        localhost-run)
            try_localhost_run && break
            ;;
        ngrok)
            try_ngrok && break
            ;;
    esac
done

if [[ -z "${PUBLIC_URL}" ]]; then
    echo "No public URL was returned by any tunnel provider."
    show_failures
    echo
    echo "Tips:"
    echo "- Retry with verbose Cloudflare logs: CLOUDFLARED_ARGS='--loglevel debug --transport-loglevel debug' ./share.sh"
    echo "- Force localhost.run only: TUNNEL_PROVIDER=localhost-run ./share.sh"
    echo "- Use ngrok after setting a token: NGROK_AUTHTOKEN=YOUR_TOKEN TUNNEL_PROVIDER=ngrok ./share.sh"
    exit 1
fi

echo
echo "Local URL : http://127.0.0.1:${PORT}"
echo "Public URL: ${PUBLIC_URL}"
echo "Provider  : ${ACTIVE_PROVIDER}"
echo
echo "Share the Public URL with anyone."
echo "Keep this terminal open while the link is in use."
echo "Press Ctrl+C to stop the tunnel."
echo

wait "${TUNNEL_PID}"
