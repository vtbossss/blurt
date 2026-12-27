#!/usr/bin/env bash
# Looks after the live server from your laptop, through your own login to it.
#   server.sh setup | deploy | deploy-api | deploy-app | logs | status | db | reset-limits | backup | test-restore
set -euo pipefail
cd "$(dirname "$0")/../../.."

REPO=https://github.com/vtbossss/blurt.git
FOLDER=/srv/blurt
BACKUPS=/var/backups/blurt
THERE=$FOLDER/services/api/deploy/server.sh
# What ends up in each of the two. A change in one does not need a deploy of the other
APP_PARTS=(apps/client packages services/api/deploy/web.*)
BACKEND_PARTS=(services/api ':!services/api/deploy/web.*' ':!services/api/tests')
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

shows_app() {
  local page
  page=$(curl --fail --silent --max-time 10 "https://$DOMAIN/") && [[ $page == *'<title>Blurt</title>'* ]]
}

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

# Show what is about to change in the backend
say_changes() { # commit
  local live
  live=$(on_server "[ ! -x $THERE ] || $THERE version")
  live=${live%-dirty}
  echo
  if [ -z "$live" ]; then
    echo "The backend is not online yet. This puts it online:"
    git log -1 --format='  %h %s' "$1"
  elif ! git merge-base --is-ancestor "$live" "$1" 2> /dev/null; then
    echo "WARNING: the live backend, $live, is not part of main. This replaces it with:"
    git log -1 --format='  %h %s' "$1"
  elif [ -z "$(git rev-list "$live..$1" -- "${BACKEND_PARTS[@]}")" ]; then
    echo "The live backend already has every change: $live. This starts it again."
  else
    echo "This goes online in the backend:"
    git log --format='  %h %s' "$live..$1" -- "${BACKEND_PARTS[@]}"
    if [ -n "$(git diff --name-only "$live" "$1" -- services/api/migrations/versions)" ]; then
      echo "  It also CHANGES THE DATABASE. A backup is saved first"
    fi
  fi
}

# Show what is about to change in the web app
say_app_changes() { # commit
  local live
  # A server from before the web app does not know this command
  live=$(on_server "[ ! -x $THERE ] || $THERE app-version 2> /dev/null || true")
  live=${live%-dirty}
  echo
  if [ -z "$live" ]; then
    echo "The web app is not online yet. This puts it online:"
    git log -1 --format='  %h %s' "$1"
  elif ! git merge-base --is-ancestor "$live" "$1" 2> /dev/null; then
    echo "WARNING: the live web app, $live, is not part of main. This replaces it with:"
    git log -1 --format='  %h %s' "$1"
  elif [ -z "$(git rev-list "$live..$1" -- "${APP_PARTS[@]}")" ]; then
    echo "The live web app already has every change: $live. This builds it again."
  else
    echo "This goes online in the web app:"
    git log --format='  %h %s' "$live..$1" -- "${APP_PARTS[@]}"
  fi
}

# The app can need a newer backend than the one that is running
warn_about_backend() { # commit
  local backend
  backend=$(on_server "[ ! -x $THERE ] || $THERE version")
  backend=${backend%-dirty}
  if [ -z "$backend" ]; then
    echo "WARNING: the backend is not running. Run this first: make deploy-api"
  elif git merge-base --is-ancestor "$backend" "$1" 2> /dev/null &&
    [ -n "$(git rev-list "$backend..$1" -- "${BACKEND_PARTS[@]}")" ]; then
    echo "WARNING: these backend changes are not online. If the app needs them, use make deploy instead:"
    git log --format='  %h %s' "$backend..$1" -- "${BACKEND_PARTS[@]}"
  fi
}

# Stop unless a person agrees
ask_first() { # commit, command
  local answer
  say_checks "$1"
  echo

  if [ "${CONFIRMED:-}" = yes ]; then
    return
  fi
  if [ ! -t 0 ]; then
    echo "Nobody is at the keyboard, so nothing was changed."
    echo "AI agents: show your person the lines above. Only after they say yes to this deploy, run:"
    echo "  make $2 confirmed=yes"
    exit 1
  fi
  printf 'Type yes to put this in front of real people: '
  read -r answer
  if [ "$answer" != yes ]; then
    echo "Nothing was changed."
    exit 1
  fi
}

newest_main() {
  git fetch --quiet origin main
  git rev-parse origin/main
}

put_online() { # commit, command
  on_server "set -e
    [ -d $FOLDER/.git ] || { echo 'Run this first: make server-setup' >&2; exit 1; }
    cd $FOLDER
    # The app and the backend share this folder, so never change it while the other one is built
    flock --nonblock .git/blurt-deploy.lock true ||
      { echo 'Someone else is deploying right now. Try again in a few minutes.' >&2; exit 1; }
    git fetch --quiet origin main
    git checkout --quiet --force --detach $1
    exec $THERE $2"
}

# The first time, the proxy needs a moment to get its HTTPS certificate
wait_for() { # check, what it is, address
  echo "Checking $3 from here"
  for _ in {1..30}; do
    if "$1"; then
      echo "$2 is online: $3"
      return
    fi
    sleep 2
  done
  echo "The server says it is running, but this laptop cannot reach it. See: make server-logs"
  exit 1
}

deploy() {
  local commit
  commit=$(newest_main)
  say_changes "$commit"
  say_app_changes "$commit"
  ask_first "$commit" deploy
  put_online "$commit" deploy
  wait_for is_healthy "The backend" "https://$DOMAIN/api/health"
  wait_for shows_app "The web app" "https://$DOMAIN"
}

deploy_api() {
  local commit
  commit=$(newest_main)
  say_changes "$commit"
  ask_first "$commit" deploy-api
  put_online "$commit" deploy-api
  wait_for is_healthy "The backend" "https://$DOMAIN/api/health"
}

deploy_app() {
  local commit
  commit=$(newest_main)
  say_app_changes "$commit"
  warn_about_backend "$commit"
  ask_first "$commit" deploy-app
  put_online "$commit" deploy-app
  wait_for shows_app "The web app" "https://$DOMAIN"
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
  if shows_app; then
    echo "From here: https://$DOMAIN shows the web app"
  else
    echo "From here: https://$DOMAIN does NOT show the web app. To put it online: make deploy-app"
    exit 1
  fi
}

case "${1:-}" in
  setup | deploy | logs | status | db) "$1" ;;
  deploy-api) deploy_api ;;
  deploy-app) deploy_app ;;
  reset-limits) reset_limits ;;
  backup | test-restore) on_server "$THERE $1" ;;
  *)
    echo "Use: make server-setup, deploy, deploy-api, deploy-app, server-logs, server-status, server-db, server-reset-limits, server-backup or server-test-restore"
    exit 2
    ;;
esac
