#!/usr/bin/env bash
# A side door to the live server, for someone who may only look after the web app. Their SSH key
# opens this program and nothing else, so they never get a command line.
#
# `make server-let-in` puts a copy in /usr/local/bin that belongs to root. So a change here does
# nothing until the backend lead runs that command again. Keep every check in this file: what runs
# on somebody's laptop can be changed by them.
set -euo pipefail
PATH=/usr/local/bin:/usr/bin:/bin:/snap/bin
ROOT=/srv/blurt
CHECKS=https://api.github.com/repos/vtbossss/blurt/commits
# These must be green. The Android file is left out, because it takes long and is not on the server
JOBS="Backend,API client,Setup from scratch,App"
OWNER=$(stat -c %U "$ROOT")

stop() {
  echo "$*" >&2
  exit 1
}

# The name is in the server's own list of keys, so nobody can choose it
who=${1:-}
[[ $who =~ ^[a-z][a-z0-9-]{0,30}$ ]] || stop "This door needs a name."

# First we are the visitor, who may do nothing. Then the one who may, for these few words only
if [ "$(id -un)" != "$OWNER" ]; then
  exec sudo --non-interactive --user "$OWNER" /usr/local/bin/blurt-door "$who" "${SSH_ORIGINAL_COMMAND:-}"
fi

[[ ${2:-} =~ ^(status|logs|version|app-version|undo-app|dashboard|deploy-app\ ([0-9a-f]{40}))$ ]] ||
  stop "This login can only use: make deploy-app, undo-app, server-status, server-logs and dashboard on=live. For the rest, ask the backend lead."
word=${2%% *}
commit=${BASH_REMATCH[2]:-}
SERVER=$ROOT/services/api/deploy/server.sh

ended() { # exit code
  if [ "$1" = 0 ]; then note "$word ended: ok"; else note "$word ended: refused or failed"; fi
}

note() { printf '%s %s %s\n' "$(date -u '+%Y-%m-%d %H:%M')" "$who" "$*" >> "$ROOT/.git/blurt-door.log"; }

all_green() {
  local answer
  answer=$(curl --fail --silent --max-time 20 "$CHECKS/$commit/check-runs?per_page=100") ||
    stop "Could not read GitHub's checks, so nothing was changed. Try again in a minute."
  # Isolated, so it never loads code from this folder
  JOBS=$JOBS python3 -I -c '
import json, os, sys
runs = {run["name"]: run["conclusion"] for run in reversed(json.load(sys.stdin)["check_runs"])}
wrong = [job + ": " + (runs.get(job) or "not done yet") for job in os.environ["JOBS"].split(",") if runs.get(job) != "success"]
sys.exit("\n".join(["These GitHub checks are not green, so nothing was changed:"] + wrong) if wrong else 0)
' <<< "$answer"
}

deploy_app() {
  local approved changed
  cd "$ROOT"
  flock --nonblock .git/blurt-deploy.lock true ||
    stop "Someone else is deploying right now. Try again in a few minutes."
  git fetch --quiet origin main
  [ "$commit" = "$(git rev-parse origin/main)" ] ||
    stop "main has changed since you looked. Run it again, and read the new list."
  # The scripts that run on this server count only after the backend lead has deployed them once.
  # Otherwise a change on GitHub could open this door wider
  approved=$(git rev-parse --verify --quiet refs/blurt/approved) ||
    stop "The backend lead has to deploy once first."
  changed=$(git diff --name-only "$approved" "$commit" -- .env services/api/deploy ':!services/api/deploy/*.md')
  [ -z "$changed" ] || stop "main changes how the server works, so the backend lead has to deploy this one:
$changed"
  all_green
  git checkout --quiet --force --detach "$commit"
  "$SERVER" deploy-app
}

# Passes one connection on to our dashboard, which shows only numbers. This login cannot open a tunnel,
# because SSH would then open more than this one address
dashboard() {
  local address
  address=$("$SERVER" dashboard-address)
  exec python3 -I -c '
import os, socket, sys, threading

there = socket.create_connection((sys.argv[1], 3000), timeout=10)
there.settimeout(None)


def ask():
    while data := os.read(0, 65536):
        there.sendall(data)
    there.shutdown(socket.SHUT_WR)


threading.Thread(target=ask, daemon=True).start()
while data := there.recv(65536):
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()
' "$address"
}

case "$word" in
  dashboard) dashboard ;;
  deploy-app | undo-app)
    # Written down before it starts, and again at the end
    note "$word $commit started"
    trap 'ended $?' EXIT
    if [ "$word" = deploy-app ]; then deploy_app; else "$SERVER" undo-app; fi
    ;;
  # No journals, voices or keys are ever in these. Postgres is left out, just to be sure
  logs) "$SERVER" recent-logs ;;
  *) "$SERVER" "$word" ;;
esac
