#!/usr/bin/env bash
# Looks after the live server from your laptop, through your own login to it.
#   server.sh setup | deploy | deploy-api | deploy-app | undo-app | logs | status
#   server.sh db | reset-limits | reports | ideas | backup | test-restore | let-in | keep-out | dashboard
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

# Some people may only look after the web app. The server decides that, with door.sh. Here we only
# speak its language, and say it kindly
only_the_app() { [ "$(ssh -G "$SERVER" 2> /dev/null | sed -n 's/^user //p')" = blurt-app ]; }

# One question, such as "version". A server from before the web app does not know every word
ask_server() { # word
  if only_the_app; then
    on_server "$1"
  else
    on_server "[ ! -x $THERE ] || $THERE $1 2> /dev/null || true"
  fi
}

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
  live=$(ask_server version)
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
  live=$(ask_server app-version)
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
  backend=$(ask_server version)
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
  say_checks "$1"
  confirm "$2"
}

confirm() { # command
  local answer
  echo

  if [ "${CONFIRMED:-}" = yes ]; then
    return
  fi
  if [ ! -t 0 ]; then
    echo "Nobody is at the keyboard, so nothing was changed."
    echo "AI agents: show your person the lines above. Only after they say yes to exactly this, run:"
    echo "  make $1 confirmed=yes"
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
  if only_the_app; then
    on_server "$2 $1"
    return
  fi
  on_server "set -e
    [ -d $FOLDER/.git ] || { echo 'Run this first: make server-setup' >&2; exit 1; }
    cd $FOLDER
    # The app and the backend share this folder, so never change it while the other one is built
    flock --nonblock .git/blurt-deploy.lock true ||
      { echo 'Someone else is deploying right now. Try again in a few minutes.' >&2; exit 1; }
    git fetch --quiet origin main
    git checkout --quiet --force --detach $1
    # You have a full login and said yes, so these scripts are fine. See door.sh
    git update-ref refs/blurt/approved $1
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

undo_app() {
  echo "This puts the web app back to the version before the one that is online now."
  confirm undo-app
  if only_the_app; then on_server undo-app; else on_server "$THERE undo-app"; fi
  wait_for shows_app "The web app" "https://$DOMAIN"
}

logs() {
  if only_the_app; then
    on_server logs
    echo "These are the newest lines. Run it again for more."
  else
    ssh -t "$SERVER" "$THERE logs"
  fi
}

# Their public key is not a secret, but it does not belong in this repo
let_in() {
  local key=${KEY:-}
  case "${NAME:-}" in '' | *[!a-z0-9-]*) echo "Say who, in small letters: make server-let-in name=asha"; exit 2 ;; esac
  if [ -z "$key" ] && [ -t 0 ]; then
    printf "Paste %s's PUBLIC key. It starts with ssh-ed25519: " "$NAME"
    read -r key
  fi
  echo
  echo "$NAME will be able to deploy the web app, undo that, and see the status, logs and dashboard."
  echo "The key's fingerprint. Ask $NAME if it is the same on their side, with ssh-keygen -lf:"
  ssh-keygen -lf - <<< "$key" | sed 's/^/  /' || { echo "That is not a public key."; exit 1; }
  confirm "server-let-in name=$NAME"
  printf '%s\n' "$key" | on_server "$THERE let-in $NAME"
}

# Through your own login. The dashboard has no address on the internet
dashboard() {
  local address port tunnel page
  only_the_app || address=$(on_server "$THERE dashboard-address")
  for port in {3003..3012}; do (exec 3<> "/dev/tcp/127.0.0.1/$port") 2> /dev/null || break; done
  if only_the_app; then
    python3 -I services/api/scripts/dashboard_pipe.py "$port" "$SERVER" &
  else
    ssh -N -o ConnectTimeout=15 -o ExitOnForwardFailure=yes -L "127.0.0.1:$port:$address:3000" "$SERVER" &
  fi
  tunnel=$!
  # shellcheck disable=SC2064
  trap "kill $tunnel 2> /dev/null || true" EXIT
  for _ in {1..30}; do
    ! curl --silent --fail --noproxy '*' --max-time 5 --output /dev/null "http://127.0.0.1:$port/api/health" || break
    kill -0 "$tunnel" 2> /dev/null || { echo "The way to the dashboard did not open."; exit 1; }
    sleep 1
  done
  curl --silent --fail --noproxy '*' --max-time 5 --output /dev/null "http://127.0.0.1:$port/api/health" ||
    { echo "The dashboard does not answer. Is it running? See: make server-status"; exit 1; }
  page="http://localhost:$port/d/blurt?kiosk"
  echo "The LIVE dashboard is open: $page"
  echo "Only this laptop can see it. Keep this window open, and press Ctrl+C to close it."
  { open "$page" || xdg-open "$page"; } > /dev/null 2>&1 || true
  wait "$tunnel"
}

keep_out() {
  case "${NAME:-}" in '' | *[!a-z0-9-]*) echo "Say who: make server-keep-out name=asha"; exit 2 ;; esac
  on_server "$THERE keep-out $NAME"
}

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

reports() {
  # It asks what to do with each one, so it needs a person's own terminal
  if [ ! -t 0 ]; then
    echo "Nobody is at the keyboard. Run it in your own terminal: make server-reports"
    exit 1
  fi
  ssh -t "$SERVER" "$THERE reports"
}

ideas() {
  if [ ! -t 0 ]; then
    echo "Nobody is at the keyboard. Run it in your own terminal: make server-ideas"
    exit 1
  fi
  ssh -t "$SERVER" "$THERE ideas"
}

status() {
  if only_the_app; then on_server status; else on_server "$THERE status"; fi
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

if only_the_app; then
  case "${1:-}" in
    deploy-app | undo-app | logs | status | dashboard) ;;
    *)
      echo "Your login is only for the web app: make deploy-app, undo-app, server-status, server-logs and dashboard on=live."
      echo "For the rest, ask the backend lead."
      exit 1
      ;;
  esac
fi

case "${1:-}" in
  setup | deploy | logs | status | db) "$1" ;;
  deploy-api) deploy_api ;;
  deploy-app) deploy_app ;;
  undo-app) undo_app ;;
  let-in) let_in ;;
  keep-out) keep_out ;;
  dashboard) dashboard ;;
  reset-limits) reset_limits ;;
  reports) reports ;;
  ideas) ideas ;;
  backup | test-restore) on_server "$THERE $1" ;;
  *)
    echo "Use: make server-setup, deploy, deploy-api, deploy-app, undo-app, server-logs, server-status, server-db, server-reset-limits, server-reports, server-ideas, server-backup, server-test-restore, server-let-in, server-keep-out or dashboard on=live"
    exit 2
    ;;
esac
