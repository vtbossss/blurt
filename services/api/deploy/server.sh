#!/usr/bin/env bash
# Runs on the live server. From your laptop, use the `make` commands instead.
# Never prints a key or password.
#   server.sh config | deploy | version | logs | status | db | reset-limits [reader]
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../../.." && pwd)
ENV_FILE=$ROOT/.env
# The shared proxy reads one file for each app from here
ROUTES=${EDGE_APPS_DIR:-/srv/edge/apps}
PROXY=${EDGE_CONTAINER:-edge-caddy}
BACKUPS=${BACKUPS:-/var/backups/blurt}
KEEP_BACKUPS_DAYS=14

stop() {
  echo "$*" >&2
  exit 1
}

# On a laptop this would replace the backend you are working on
[ "$ROOT" = /srv/blurt ] || [ -n "${COMPOSE_PROJECT_NAME:-}" ] ||
  stop "This is for the live server. On your laptop, run: make dev"

compose() { docker compose --file "$HERE/compose.yaml" --env-file "$ENV_FILE" "$@"; }

get() { sed -n "s/^$1=//p" "$ENV_FILE" | tail -n 1; }

put() { # name, value. The value goes through the environment, not the command line
  local new
  new=$(mktemp "$ENV_FILE.XXXXXX")
  NAME=$1 VALUE=$2 awk '
    index($0, ENVIRON["NAME"] "=") == 1 { print ENVIRON["NAME"] "=" ENVIRON["VALUE"]; next }
    { print }
  ' "$ENV_FILE" > "$new"
  chmod 600 "$new"
  mv "$new" "$ENV_FILE"
}

config() {
  local name
  if [ ! -f "$ENV_FILE" ]; then
    (umask 077 && cp "$HERE/.env.example" "$ENV_FILE")
    echo "Made the server's settings file"
  fi
  chmod 600 "$ENV_FILE"
  for name in POSTGRES_PASSWORD API_DB_PASSWORD; do
    if [ -z "$(get $name)" ]; then
      put $name "$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')"
      echo "Made up a database password: $name"
    fi
  done

  # An AI agent has no keyboard here, so it is never asked for a key
  if [ -t 0 ]; then
    local key
    if [ -n "$(get SARVAM_API_KEY)" ]; then
      printf 'There is a Sarvam key. Paste a new one, or press Enter to keep it (it stays hidden): '
    else
      printf 'Paste your Sarvam key, or press Enter to skip (it stays hidden): '
    fi
    read -rs key
    echo
    case "$key" in
      '') ;;
      *[!A-Za-z0-9_-]*) stop "That does not look like a key, so nothing was saved. Try again." ;;
      *)
        put SARVAM_API_KEY "$key"
        echo "Saved the Sarvam key"
        ;;
    esac
  fi
  [ -n "$(get SARVAM_API_KEY)" ] ||
    echo "There is no Sarvam key yet, so speech will not work. To add it: make server-setup"
}

# Only for undoing a bad update. It stays on this server, so it does not help if the server dies
save_backup() {
  local file
  file=$BACKUPS/$(date -u +%Y%m%d-%H%M%S)-before-$TAG.dump
  [ -w "$BACKUPS" ] || stop "$BACKUPS is missing. Run this first: make server-setup"
  (umask 077 && compose exec -T postgres pg_dump --username blurt --format custom blurt > "$file.part")
  # A backup that cannot be read is worse than none, so check it now
  compose exec -T postgres pg_restore --list < "$file.part" > /dev/null
  mv "$file.part" "$file"
  find "$BACKUPS" -name '*.dump*' -mtime "+$KEEP_BACKUPS_DAYS" -delete
  echo "Saved a backup: $file"
}

put_routes_in_place() {
  local routes=$ROUTES/blurt.caddy old
  old=$(mktemp)
  [ ! -f "$routes" ] || cp "$routes" "$old"
  sed "s/__DOMAIN__/$(get DOMAIN)/" "$HERE/blurt.caddy" > "$routes"
  # If Caddy refuses the file, put the old one back. A broken file would stop every app on this
  # server the next time the proxy starts
  if ! docker exec "$PROXY" caddy reload --config /etc/caddy/Caddyfile 2> "$old.log"; then
    if [ -s "$old" ]; then cp "$old" "$routes"; else rm -f "$routes"; fi
    cat "$old.log" >&2
    rm -f "$old" "$old.log"
    stop "The proxy refused Blurt's addresses, so the old ones are back."
  fi
  rm -f "$old" "$old.log"
}

# What people are using now. Nothing if Blurt is not running
version() {
  local container
  container=$(compose ps --quiet api 2> /dev/null) || true
  [ -z "$container" ] || docker inspect --format '{{.Config.Image}}' "$container" | sed 's/^blurt-api://'
}

start_backend() { compose up --detach --wait --wait-timeout 45 api; }

deploy() {
  local before
  [ -f "$ENV_FILE" ] || stop "The server has no settings yet. Run this first: make server-setup"
  [ "$(docker inspect --format '{{.State.Running}}' "$PROXY" 2> /dev/null)" = true ] ||
    stop "The shared proxy is not running. See services/api/deploy/README.md"

  # Two people deploying at once would get in each other's way
  exec 9> "$ROOT/.git/blurt-deploy.lock"
  flock --nonblock 9 || stop "Someone else is deploying right now. Try again in a few minutes."

  TAG=$(git -C "$ROOT" describe --always --dirty)
  export TAG
  before=$(version)
  echo "Building version $TAG"
  compose build --quiet api
  # Most broken versions fail here, before we change anything
  compose run --rm --no-deps api python -c "import app.main" ||
    stop "Version $TAG is broken, so nothing was changed."
  compose up --detach --wait --quiet-pull postgres
  save_backup
  echo "Updating the database"
  compose run --rm update-database
  echo "Starting the backend"
  if ! start_backend; then
    compose logs --tail 40 api
    [ -n "$before" ] || stop "Version $TAG did not start. Fix it and deploy again."
    echo "Version $TAG did not start. Going back to $before"
    # "live" is always the last version that worked
    docker tag blurt-api:live "blurt-api:$before"
    export TAG=$before
    start_backend || stop "Version $before did not start either. Blurt is DOWN. See: make server-logs"
    stop "Blurt is back on version $before. The database keeps the new changes."
  fi
  docker tag "blurt-api:$TAG" blurt-api:live
  put_routes_in_place
  echo "Version $TAG is running."
  [ -n "$(get SARVAM_API_KEY)" ] ||
    echo "There is no Sarvam key yet, so speech will not work. To add it: make server-setup"
}

logs() { compose logs --follow --tail 100; }

# Read-only, so a typing mistake cannot change what readers saved
db() {
  local keyboard=()
  [ -t 0 ] || keyboard=(--no-TTY)
  compose exec "${keyboard[@]}" --env PGOPTIONS="-c default_transaction_read_only=on" \
    --env PSQL_HISTORY=/dev/null postgres psql --username blurt blurt
}

# Asks before it changes anything
reset_limits() { compose exec api python -m app.reset_limits ${1:+--reader "$1"}; }

status() {
  local running
  running=$(version)
  echo "Version: ${running:-nothing is running}"
  echo
  compose ps --format 'table {{.Service}}\t{{.Status}}'
  echo
  compose ps --quiet | xargs -r docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}'
  echo
  echo "Shared proxy: $(docker inspect --format '{{.State.Status}}' "$PROXY" 2> /dev/null || echo missing)"
  echo "Disk: $(df -h / | awk 'NR == 2 { print $4 " free of " $2 }')"
  echo "Memory: $(free -h | awk 'NR == 2 { print $7 " free of " $2 }')"
}

case "${1:-}" in
  config | deploy | version | logs | status | db) "$1" ;;
  reset-limits) reset_limits "${2:-}" ;;
  *) stop "Use: server.sh config, deploy, version, logs, status, db or reset-limits" ;;
esac
