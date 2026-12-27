#!/usr/bin/env bash
# Looks after the live server from your laptop, through your own login to it.
#   server.sh setup | deploy | logs | status | db | reset-limits | backup | test-restore
set -euo pipefail
cd "$(dirname "$0")/../../.."

REPO=https://github.com/vtbossss/blurt.git
FOLDER=/srv/blurt
BACKUPS=/var/backups/blurt
THERE=$FOLDER/services/api/deploy/server.sh
DOMAIN=$(sed -n 's/^DOMAIN=//p' services/api/deploy/.env.example)

# Your login stays in your own .env, because this repo is public
SERVER=${SERVER:-$(sed -n 's/^SERVER=//p' .env 2> /dev/null | tail -n 1)}
if [ -z "$SERVER" ]; then
  echo "Tell Blurt how you log in to the server. Add a line like this to .env in the top folder:"
  echo "  SERVER=name-of-your-ssh-login"
  exit 1
fi

on_server() { ssh -o ConnectTimeout=15 "$SERVER" "$@"; }

is_healthy() { curl --fail --silent --max-time 10 "https://$DOMAIN/api/health" > /dev/null; }

setup() {
  on_server "set -e
    if [ ! -d $FOLDER/.git ]; then
      sudo install -d -o \"\$(id -un)\" -g \"\$(id -gn)\" $FOLDER
      git clone --quiet $REPO $FOLDER
      echo 'Put Blurt in $FOLDER'
    fi
    sudo install -d -m 700 -o \"\$(id -un)\" -g \"\$(id -gn)\" $BACKUPS"
  # Only a person's own terminal can type the key and the link
  if [ -t 0 ]; then
    ssh -t "$SERVER" "$THERE config"
  else
    on_server "$THERE config"
  fi
  echo "Now run: make deploy"
}

# Say how GitHub's checks went for one commit. Anyone can read them, so this needs no login
say_checks() { # commit
  local answer results
  answer=$(curl --fail --silent --max-time 10 \
    "https://api.github.com/repos/vtbossss/blurt/commits/$1/check-runs?per_page=100") || answer=""
  results=$(printf '%s\n' "$answer" | sed -n 's/.*"conclusion": *"\{0,1\}\([a-z_]*\).*/\1/p')
  case "
$results
" in
    *"
failure
"* | *"
timed_out
"* | *"
cancelled
"*) echo "  WARNING: GitHub's checks FAILED for this version" ;;
    *"
null
"*) echo "  WARNING: GitHub's checks are still running" ;;
    *"
success
"*) echo "  GitHub's checks passed" ;;
    *) echo "  WARNING: could not read GitHub's checks" ;;
  esac
}

# Show what is about to change, and stop unless a person agrees
ask_first() { # commit
  local live answer
  live=$(on_server "[ ! -x $THERE ] || $THERE version")
  live=${live%-dirty}
  echo
  if [ -z "$live" ]; then
    echo "Blurt is not online yet. This puts it online:"
    git log -1 --format='  %h %s' "$1"
  elif ! git merge-base --is-ancestor "$live" "$1" 2> /dev/null; then
    echo "WARNING: the live version, $live, is not part of main. This replaces it with:"
    git log -1 --format='  %h %s' "$1"
  elif [ -z "$(git rev-list "$live..$1")" ]; then
    echo "The live version is already the newest: $live. This starts it again."
  else
    echo "This goes online:"
    git log --format='  %h %s' "$live..$1"
    if [ -n "$(git diff --name-only "$live" "$1" -- services/api/migrations/versions)" ]; then
      echo "  It also CHANGES THE DATABASE. A backup is saved first"
    fi
  fi
  say_checks "$1"
  echo

  if [ "${CONFIRMED:-}" = yes ]; then
    return
  fi
  if [ ! -t 0 ]; then
    echo "Nobody is at the keyboard, so nothing was changed."
    echo "AI agents: show your person the lines above. Only after they say yes to this deploy, run:"
    echo "  make deploy confirmed=yes"
    exit 1
  fi
  printf 'Type yes to put this in front of real people: '
  read -r answer
  if [ "$answer" != yes ]; then
    echo "Nothing was changed."
    exit 1
  fi
}

deploy() {
  local commit
  git fetch --quiet origin main
  commit=$(git rev-parse origin/main)
  ask_first "$commit"
  on_server "set -e
    [ -d $FOLDER/.git ] || { echo 'Run this first: make server-setup' >&2; exit 1; }
    cd $FOLDER
    git fetch --quiet origin main
    git checkout --quiet --force --detach $commit
    exec $THERE deploy"
  echo "Checking https://$DOMAIN/api/health from here"
  # The first time, the proxy needs a moment to get its HTTPS certificate
  for _ in {1..30}; do
    if is_healthy; then
      echo "Blurt is online: https://$DOMAIN/api"
      exit 0
    fi
    sleep 2
  done
  echo "The server says it is running, but this laptop cannot reach it. See: make server-logs"
  exit 1
}

logs() { ssh -t "$SERVER" "$THERE logs"; }

db() {
  echo "This is the live database, with real people's journals. You can look, but not change it."
  echo "To leave, type \\q"
  ssh -t "$SERVER" "$THERE db"
}

reset_limits() {
  case "${READER:-}" in *[!a-f0-9-]*) echo "That is not a reader's ID"; exit 2 ;; esac
  # It asks before it changes anything, so it needs a person's own terminal
  if [ ! -t 0 ]; then
    echo "Nobody is at the keyboard, so nothing was changed. Run it in your own terminal."
    exit 1
  fi
  ssh -t "$SERVER" "$THERE reset-limits ${READER:-}"
}

status() {
  on_server "$THERE status"
  if is_healthy; then
    echo "From here: https://$DOMAIN/api answers"
  else
    echo "From here: https://$DOMAIN/api does NOT answer"
    exit 1
  fi
}

case "${1:-}" in
  setup | deploy | logs | status | db) "$1" ;;
  reset-limits) reset_limits ;;
  backup | test-restore) on_server "$THERE $1" ;;
  *)
    echo "Use: make server-setup, deploy, server-logs, server-status, server-db, server-reset-limits, server-backup or server-test-restore"
    exit 2
    ;;
esac
