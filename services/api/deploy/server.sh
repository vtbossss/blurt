#!/usr/bin/env bash
# Runs on the live server. From your laptop, use the `make` commands instead.
# Never prints a key or password.
#   server.sh config | deploy | deploy-api | deploy-app | version | app-version | logs | status | db | reset-limits [reader] | reports | ideas
#   server.sh check-up | dashboard-address | nightly | backup | test-restore | undo-app | recent-logs | let-in name | keep-out name
#   server.sh delete-old-versions api|web
set -euo pipefail
# At night, the server's timer looks for commands in fewer places than your login does
PATH=$PATH:/usr/local/bin:/usr/bin:/bin:/snap/bin
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../../.." && pwd)
ENV_FILE=$ROOT/.env
# The shared proxy reads one file for each app from here
ROUTES=${EDGE_APPS_DIR:-/srv/edge/apps}
PROXY=${EDGE_CONTAINER:-edge-caddy}
BACKUPS=${BACKUPS:-/var/backups/blurt}
# For people who may only look after the web app. See door.sh
DOOR=/usr/local/bin/blurt-door
VISITOR=blurt-app
KEYS=/var/lib/blurt-door/.ssh/authorized_keys
KEEP_BACKUPS_DAYS=14
# Of the backend and of the web app each
KEEP_VERSIONS=3
# Oracle keeps 10 GB for free. 14 copies of this size are 7 GB, so we never pay
LARGEST_COPY_MB=500
# Every day at this time on the server's clock. If that is UTC, it is 3 AM in India
NIGHTLY="30 21 * * *"
CHECK_UP="*/5 * * * *"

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
    index($0, ENVIRON["NAME"] "=") == 1 { print ENVIRON["NAME"] "=" ENVIRON["VALUE"]; found = 1; next }
    { print }
    # A setting that is newer than this file
    END { if (!found) print ENVIRON["NAME"] "=" ENVIRON["VALUE"] }
  ' "$ENV_FILE" > "$new"
  chmod 600 "$new"
  mv "$new" "$ENV_FILE"
}

# A database password that nobody has to type or see
make_up() { # name
  [ -z "$(get "$1")" ] || return 0
  put "$1" "$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')"
  echo "Made up a database password: $1"
}

ask_for_key() { # name, what to call it
  local key
  if [ -n "$(get "$1")" ]; then
    printf 'There is already %s. Paste a new one, or press Enter to keep it (it stays hidden): ' "$2"
  else
    printf 'Paste %s, or press Enter to skip (it stays hidden): ' "$2"
  fi
  read -rs key
  echo
  case "$key" in
    '') ;;
    *[!A-Za-z0-9_-]*) stop "That does not look like a key, so nothing was saved. Try again." ;;
    *)
      put "$1" "$key"
      echo "Saved it"
      ;;
  esac
}

config() {
  local name
  if [ ! -f "$ENV_FILE" ]; then
    (umask 077 && cp "$HERE/.env.example" "$ENV_FILE")
    echo "Made the server's settings file"
  fi
  chmod 600 "$ENV_FILE"
  for name in POSTGRES_PASSWORD API_DB_PASSWORD DASHBOARD_PASSWORD; do make_up "$name"; done

  # An AI agent has no keyboard here, so it is never asked for a key
  if [ -t 0 ]; then
    ask_for_key SARVAM_API_KEY "your Sarvam key"
    ask_for_key SARVAM_BACKUP_KEY "a backup Sarvam key from another account"
    ask_for_key RESEND_API_KEY "your Resend key, for login codes"
    config_backup_link
    config_open_library_email
  fi
  [ -n "$(get SARVAM_API_KEY)" ] ||
    echo "There is no Sarvam key yet, so speech will not work. To add it: make server-setup"
}

# Only Open Library sees it. It is not a secret, but this repo is public, so it is only in here
config_open_library_email() {
  local email
  if [ -n "$(get OPEN_LIBRARY_EMAIL)" ]; then
    printf 'Open Library knows an email address of ours. Type a new one, or press Enter to keep it: '
  else
    printf 'Type an email address for Open Library, which makes searches faster, or press Enter to skip: '
  fi
  read -r email
  [ -n "$email" ] || return 0
  [[ $email =~ ^[A-Za-z0-9._+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$ ]] ||
    stop "That does not look like an email address, so nothing was saved. Try again."
  put OPEN_LIBRARY_EMAIL "$email"
  echo "Saved it. The backend uses it after the next deploy"
}

# Where copies of our backups go. It can only add files, but it is still a secret
config_backup_link() {
  local link
  if [ -n "$(get BACKUP_LINK)" ]; then
    printf 'There is a link for backups. Paste a new one, or press Enter to keep it (it stays hidden): '
  else
    printf "Paste Oracle's link for backups, or press Enter to skip (it stays hidden): "
  fi
  read -rs link
  echo
  [ -n "$link" ] || return 0
  # Oracle leaves out the last slash in some places
  link=${link%/}/
  case "$link" in
    *[!A-Za-z0-9_.~%:/-]*) stop "That does not look like Oracle's link, so nothing was saved. Try again." ;;
    https://*.oraclecloud.com/p/*/b/*/o/ | https://*.customer-oci.com/p/*/b/*/o/)
      put BACKUP_LINK "$link"
      echo "Saved the link for backups. To try it now: make server-backup"
      ;;
    *) stop "That does not look like Oracle's link, so nothing was saved. Try again." ;;
  esac
}

# Sets SAVED to the new file
save_backup() { # why, for its name
  local file
  file=$BACKUPS/$(date -u +%Y%m%d-%H%M%S)-$1.dump
  [ -w "$BACKUPS" ] || stop "$BACKUPS is missing. Run this first: make server-setup"
  (umask 077 && compose exec -T postgres pg_dump --username blurt --format custom blurt > "$file.part")
  # A backup that cannot be read is worse than none, so check it now
  compose exec -T postgres pg_restore --list < "$file.part" > /dev/null
  mv "$file.part" "$file"
  find "$BACKUPS" -name '*.dump*' -mtime "+$KEEP_BACKUPS_DAYS" -delete
  echo "Saved a backup: $file"
  SAVED=$file
}

# Put a copy outside this server, in case the server dies
copy_away() { # file
  local link name ours theirs
  link=$(get BACKUP_LINK)
  if [ -z "$link" ]; then
    echo "WARNING: there is no copy outside this server. To add Oracle's link: make server-setup"
    return 0
  fi
  [ "$(stat -c %s "$1")" -le $((LARGEST_COPY_MB * 1024 * 1024)) ] ||
    stop "The backup is over $LARGEST_COPY_MB MB, so it was not copied. It could cost money."
  # One of 14 names, so each new copy replaces the one from 14 days ago. Nothing else has to
  # delete them, and there are never more
  name=blurt-$(($(date -u +%s) / 86400 % KEEP_BACKUPS_DAYS + 1))-of-$KEEP_BACKUPS_DAYS.dump
  # The link goes in through a pipe, because other people on this server can see command lines
  theirs=$(printf 'url = "%s%s"\n' "$link" "$name" |
    curl --config - --fail --silent --show-error --upload-file "$1" --max-time 900 --retry 3 \
      --dump-header - --output /dev/null | tr -d '\r' | sed -n 's/^opc-content-md5: *//Ip' | tail -n 1) ||
    stop "The copy did not reach Oracle. The backup is still on this server."
  ours=$(openssl dgst -md5 -binary "$1" | base64)
  # Oracle says what it received, so we know that the copy is complete
  [ "$theirs" = "$ours" ] || stop "Oracle's copy is not the same as ours. Try again: make server-backup"
  touch "$BACKUPS/.copied"
  echo "Copied it to Oracle as $name"
}

backup() {
  # Not while a deploy changes the database. A deploy saves its own
  exec 9> "$ROOT/.git/blurt-deploy.lock"
  flock --timeout 900 9 || stop "A deploy is taking very long, so there is no backup. Try again later."
  save_backup "${1:-by-hand}"
  copy_away "$SAVED"
}

nightly() {
  echo "--- $(date -u '+%Y-%m-%d %H:%M UTC')"
  backup nightly
}

# Writes down how the server is doing, for our dashboard. It runs here and not in the backend, so it
# also sees when the backend is down
answers() { # path, what the answer must contain
  local domain
  domain=$(get DOMAIN)
  # Through the proxy, the way people come in
  [[ "$(curl --silent --fail --max-time 10 --resolve "$domain:443:127.0.0.1" "https://$domain$1")" == *"$2"* ]] &&
    echo true || echo false
}

hours_since() { # file. Nothing if there is none
  [ ! -f "$1" ] || awk -v now="$(date +%s)" -v then="$(date -r "$1" +%s)" 'BEGIN { printf "%.2f", (now - then) / 3600 }'
}

check_up() {
  compose exec -T postgres psql --username blurt --quiet --set ON_ERROR_STOP=1 \
    --set backend_up="$(answers /api/health '"database":"ok"')" --set app_up="$(answers / '<title>Blurt</title>')" \
    --set memory="$(free | awk 'NR == 2 { printf "%.4f", 1 - $7 / $2 }')" \
    --set disk="$(df --output=pcent / | awk 'NR == 2 { printf "%.4f", $1 / 100 }')" \
    --set backup="$(hours_since "$(newest_backup)")" --set copy="$(hours_since "$BACKUPS/.copied")" \
    --set backend="$(version)" --set app="$(app_version)" blurt << 'SQL'
INSERT INTO server_checks (id, backend_up, app_up, memory_used, disk_used, backup_hours, copy_hours,
  backend_version, app_version)
VALUES (gen_random_uuid(), :'backend_up', :'app_up', :'memory', :'disk', NULLIF(:'backup', '')::float,
  NULLIF(:'copy', '')::float, NULLIF(:'backend', ''), NULLIF(:'app', ''));
SQL
}

# Two lines in this server's timetable. Keeps every other line, because other apps may have their own
schedule() {
  local old new problem
  if ! command -v crontab > /dev/null; then
    echo "WARNING: this server has no cron, so there are no nightly backups and no checks"
    return 0
  fi
  problem=$(mktemp)
  if ! old=$(crontab -l 2> "$problem") && ! grep -qi "no crontab" "$problem"; then
    rm -f "$problem"
    echo "WARNING: could not read this server's timetable, so it was not changed"
    return 0
  fi
  rm -f "$problem"
  new=$(
    [ -z "$old" ] || grep -vF "$HERE/server.sh " <<< "$old" || true
    echo "$NIGHTLY $HERE/server.sh nightly >> $BACKUPS/nightly.log 2>&1"
    echo "$CHECK_UP $HERE/server.sh check-up > /dev/null 2>> $BACKUPS/checks.log"
  )
  [ "$old" != "$new" ] || return 0
  crontab - <<< "$new"
  echo "The server saves a backup every night, and checks itself every 5 minutes"
}

# Our dashboard only looks. If it does not start, people never notice, so the deploy goes on
start_dashboard() {
  make_up DASHBOARD_PASSWORD
  echo "Starting our dashboard. The first time downloads about 1 GB"
  if compose run --rm prepare-dashboard &&
    compose up --detach --wait --wait-timeout 150 --force-recreate --quiet-pull dashboard; then
    echo "To open it: make dashboard on=live"
  else
    echo "WARNING: our dashboard did not start. Blurt itself is fine"
  fi
}

# Only this server can reach it there
dashboard_address() {
  local container
  container=$(compose ps --quiet dashboard 2> /dev/null) || true
  [ -n "$container" ] || stop "Our dashboard is not running. It starts with: make deploy-api"
  docker inspect --format '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$container"
}

# How many rows each table has. Never what is in them
count_rows() { # a command that runs psql
  "$@" psql --username blurt --no-align --tuples-only --field-separator ' ' --quiet blurt << 'SQL'
SELECT format('SELECT %L, count(*) FROM %I', tablename, tablename)
FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename COLLATE "C" \gexec
SQL
}

# Put the newest backup in an empty database of its own. The live one is only counted
test_restore() {
  local file box live restored
  file=$(newest_backup)
  [ -n "$file" ] || stop "There is no backup yet. Run this first: make server-backup"
  box=blurt-test-restore-$$
  # shellcheck disable=SC2064
  trap "docker rm --force --volumes $box > /dev/null 2>&1" EXIT
  echo "Restoring $file into an empty database"
  # No network and no password: nobody can reach it, and it is gone at the end
  docker run --detach --name "$box" --network none --memory 1g --env POSTGRES_USER=blurt \
    --env POSTGRES_HOST_AUTH_METHOD=trust postgres:17-alpine > /dev/null
  for _ in {1..60}; do
    # It answers here only once it has finished setting up
    ! docker exec "$box" pg_isready --quiet --host 127.0.0.1 --username blurt || break
    sleep 1
  done
  docker exec --interactive "$box" pg_restore --username blurt --dbname blurt --no-owner \
    --no-privileges --exit-on-error < "$file" || stop "The backup could NOT be restored."
  restored=$(count_rows docker exec --interactive "$box")
  live=$(count_rows docker compose --file "$HERE/compose.yaml" --env-file "$ENV_FILE" exec -T postgres)
  [ "$(cut -d ' ' -f 1 <<< "$restored")" = "$(cut -d ' ' -f 1 <<< "$live")" ] ||
    stop "The backup does not have the same tables as the live database."
  echo
  { echo "table in-the-backup live-now"; join <(echo "$restored") <(echo "$live"); } |
    awk '{ printf "  %-18s %14s %10s\n", $1, $2, $3 }'
  echo
  echo "The backup works. The live numbers can differ a little, because people used Blurt since."
}

newest_backup() { find "$BACKUPS" -name '*.dump' 2> /dev/null | sort | tail -n 1; }

say_backups() {
  local file
  file=$(newest_backup)
  echo "Newest backup: $([ -z "$file" ] && echo none || date -u -r "$file" '+%b %d, %H:%M UTC')"
  if [ -z "$file" ] || [ -n "$(find "$file" -mmin +2160)" ]; then
    echo "WARNING: there is no backup from the last day and a half. See $BACKUPS/nightly.log"
  fi
  if [ ! -f "$BACKUPS/.copied" ]; then
    echo "WARNING: no backup was ever copied to Oracle. See: make server-setup"
  else
    echo "Newest copy in Oracle: $(date -u -r "$BACKUPS/.copied" '+%b %d, %H:%M UTC')"
    if [ -n "$(find "$BACKUPS/.copied" -mmin +2160)" ]; then
      echo "WARNING: there is no copy from the last day and a half. See $BACKUPS/nightly.log"
    fi
  fi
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

# What people are using now. Nothing if it is not running
running() { # api or web
  local container
  container=$(compose ps --quiet "$1" 2> /dev/null) || true
  [ -z "$container" ] || docker inspect --format '{{.Config.Image}}' "$container" | sed 's/^blurt-[a-z]*://'
}
version() { running api; }
app_version() { running web; }

# Every deploy builds a version, and nothing else deletes them. Other apps share this server, so never
# use `docker image prune` here: it could delete theirs. This only touches our own, by name, and never
# "live", the one that is running, or the one that undo-app goes back to
delete_old_versions() { # api or web
  local image=blurt-$1 now before="" tags old tag deleted=""
  now=$(running "$1")
  # If Docker cannot say what is running, we cannot know what to keep
  [ -n "$now" ] || return 1
  [ "$1" != web ] || before=$(cat "$APP_BEFORE" 2> /dev/null) || true
  tags=$(docker image ls --format '{{.Tag}}' "$image") || return 1
  # Only names that a deploy makes up. The newest first. Without a change in the code, two of them can
  # be the same image, which counts once
  old=$(for tag in $tags; do
    [[ $tag =~ ^[0-9a-f]{7,40}(-dirty)?$ ]] || continue
    docker image inspect --format "{{.Created}} {{.Id}} $tag" "$image:$tag" || true
  done | sort -r | awk -v keep="$KEEP_VERSIONS" -v now="$now" -v before="$before" '
    !($2 in place) { place[$2] = ++images }
    place[$2] > keep && $3 != now && $3 != before { print $3 }') || return 1
  for tag in $old; do
    # Never with --force, so Docker refuses if a container still needs it
    if docker image rm "$image:$tag" > /dev/null; then deleted="$deleted $tag"; fi
  done
  [ -z "$deleted" ] || echo "Deleted old versions of $image, and kept the last $KEEP_VERSIONS:$deleted"
}

# The new version already works, so this never stops a deploy
clean_up() { # api or web
  delete_old_versions "$1" || echo "Could not delete old versions of blurt-$1. The next deploy tries again"
}

# Both deploys need this first. Sets TAG
get_ready() {
  [ -f "$ENV_FILE" ] || stop "The server has no settings yet. Run this first: make server-setup"
  [ "$(docker inspect --format '{{.State.Running}}' "$PROXY" 2> /dev/null)" = true ] ||
    stop "The shared proxy is not running. See services/api/deploy/README.md"

  # Two people deploying at once would get in each other's way
  exec 9> "$ROOT/.git/blurt-deploy.lock"
  flock --nonblock 9 || stop "Someone else is deploying right now. Try again in a few minutes."

  TAG=$(git -C "$ROOT" describe --always --dirty)
  export TAG
}

start_backend() { compose up --detach --wait --wait-timeout 45 api; }

# Only the backend and its database. The web app keeps running
deploy_api() {
  local before
  get_ready
  before=$(version)
  echo "Building the backend, version $TAG"
  compose build --quiet api
  # Most broken versions fail here, before we change anything
  compose run --rm --no-deps api python -c "import app.main" ||
    stop "Version $TAG is broken, so nothing was changed."
  compose up --detach --wait --quiet-pull postgres
  save_backup "before-$TAG"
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
  schedule
  start_dashboard
  echo "Version $TAG of the backend is running."
  clean_up api
  [ -n "$(get SARVAM_API_KEY)" ] ||
    echo "There is no Sarvam key yet, so speech will not work. To add it: make server-setup"
}

build_app() {
  echo "Building the web app, version $TAG. This takes a few minutes the first time"
  compose build --quiet web || stop "The web app of version $TAG is broken, so nothing was changed."
}

start_app() { compose up --detach --wait --wait-timeout 45 web; }

# Only the web app. The backend and the database keep running, and do not notice
deploy_app() {
  local before
  get_ready
  before=$(app_version)
  build_app
  echo "Starting the web app"
  if ! start_app; then
    compose logs --tail 20 web
    [ -n "$before" ] || stop "The web app did not start. Fix it and deploy it again."
    echo "The web app did not start. Going back to $before"
    docker tag blurt-web:live "blurt-web:$before"
    export TAG=$before
    start_app || stop "Version $before did not start either. The web app is DOWN. See: make server-logs"
    stop "The web app is back on version $before."
  fi
  docker tag "blurt-web:$TAG" blurt-web:live
  put_routes_in_place
  # For undo-app. The same version again is nothing to go back to
  if [ -n "$before" ] && [ "$before" != "$TAG" ]; then echo "$before" > "$APP_BEFORE"; fi
  echo "Version $TAG of the web app is running."
  clean_up web
}

APP_BEFORE=$ROOT/.git/blurt-app-before

# Back to the app's version before this one. Doing it twice brings the newer one back
undo_app() {
  local now before
  get_ready
  now=$(app_version)
  before=$(cat "$APP_BEFORE" 2> /dev/null) || true
  [ -n "$before" ] && [ "$before" != "$now" ] && docker image inspect "blurt-web:$before" > /dev/null 2>&1 ||
    stop "There is no earlier version of the web app to go back to."
  echo "Going back from $now to $before"
  export TAG=$before
  if ! start_app; then
    export TAG=$now
    start_app || stop "Neither version starts. The web app is DOWN. See: make server-logs"
    stop "Version $before does not start any more, so $now is still running."
  fi
  docker tag "blurt-web:$before" blurt-web:live
  echo "$now" > "$APP_BEFORE"
  echo "Version $before of the web app is running. The next deploy puts the newest one online again."
}

# Both. The backend goes first, because a new app can need it. If the app does not even build,
# nothing changes
deploy() {
  get_ready
  build_app
  deploy_api
  deploy_app
}

logs() { compose logs --follow --tail 100; }

# The app and the backend, never the database
recent_logs() { compose logs --no-color --tail 150 web api; }

# Lets someone in who may only look after the web app. Their public key comes in through a pipe
let_in() { # name
  local name=${1:-} key kind code owner new
  [[ $name =~ ^[a-z][a-z0-9-]{0,30}$ ]] || stop "Give them a short name, such as: make server-let-in name=asha"
  read -r key || true
  # Only the kind and the code. Whatever else is on the line could be a rule for the server
  read -r kind code _ <<< "$key"
  case "$kind" in ssh-ed25519 | ecdsa-sha2-nistp256 | ssh-rsa) ;; *) stop "That is not a public key. It starts with ssh-ed25519" ;; esac
  [[ $code =~ ^[A-Za-z0-9+/=]+$ ]] && ssh-keygen -lf - <<< "$kind $code" > /dev/null 2>&1 ||
    stop "That public key is not complete. Copy the whole line."
  owner=$(id -un)
  if ! id "$VISITOR" > /dev/null 2>&1; then
    # No password at all, so only a key works
    sudo useradd --system --home-dir "$(dirname "$(dirname "$KEYS")")" --shell /bin/sh "$VISITOR"
    sudo usermod --password '*' "$VISITOR"
  fi
  # All of this belongs to root, so the visitor cannot change what the key may do
  sudo install -d -m 755 -o root -g root "$(dirname "$(dirname "$KEYS")")" "$(dirname "$KEYS")"
  sudo install -m 755 -o root -g root "$HERE/door.sh" "$DOOR"
  new=$(mktemp)
  echo "$VISITOR ALL=($owner) NOPASSWD: $DOOR" > "$new"
  sudo visudo --check --quiet --file "$new" || stop "This server refuses the new rule, so nothing was opened."
  sudo install -m 440 -o root -g root "$new" /etc/sudoers.d/blurt-door
  {
    sudo cat "$KEYS" 2> /dev/null | grep -vE "blurt-door $name\"" || true
    echo "restrict,command=\"$DOOR $name\" $kind $code $name"
  } > "$new"
  sudo install -m 644 -o root -g root "$new" "$KEYS"
  rm -f "$new"
  if grep -qiE '^(allowusers|allowgroups) ' <<< "$(sudo sshd -T 2> /dev/null)"; then
    echo "WARNING: this server only lets some logins in. Until $VISITOR is one of them, $name cannot get in"
  fi
  echo "$name can now deploy the web app, undo that, and see the status, logs and dashboard. Nothing else."
  echo "Their login is: $VISITOR@this-server"
}

keep_out() { # name
  local name=${1:-} new
  [[ $name =~ ^[a-z][a-z0-9-]{0,30}$ ]] || stop "Say who, such as: make server-keep-out name=asha"
  grep -qx "$name" <<< "$(visitors)" || stop "$name cannot get in now."
  new=$(mktemp)
  sudo cat "$KEYS" | grep -vE "blurt-door $name\"" > "$new" || true
  sudo install -m 644 -o root -g root "$new" "$KEYS"
  rm -f "$new"
  # Also what they have open right now. A deploy that already started still ends well
  sudo pkill -u "$VISITOR" || true
  echo "$name can no longer get in."
}

visitors() { sed -n 's/.*blurt-door \([a-z0-9-]*\)".*/\1/p' "$KEYS" 2> /dev/null || true; }

say_visitors() {
  local names
  names=$(visitors | paste -sd ' ' -)
  [ -n "$names" ] || return 0
  echo "Can deploy only the web app: $names"
  tail -n 3 "$ROOT/.git/blurt-door.log" 2> /dev/null | sed 's/^/  /' || true
  cmp -s "$HERE/door.sh" "$DOOR" ||
    echo "WARNING: their door is an older one. To renew it, run make server-let-in again with their key"
}

# Read-only, so a typing mistake cannot change what readers saved
db() {
  local keyboard=()
  [ -t 0 ] || keyboard=(--no-TTY)
  compose exec "${keyboard[@]}" --env PGOPTIONS="-c default_transaction_read_only=on" \
    --env PSQL_HISTORY=/dev/null postgres psql --username blurt blurt
}

# Asks before it changes anything
reset_limits() { compose exec api python -m app.reset_limits ${1:+--reader "$1"}; }

# Shows only what was public already
reports() { compose exec api python -m app.look_at_reports; }

# Only ideas of books, from public pages
ideas() { compose exec api python -m app.look_at_ideas; }

status() {
  local backend app
  backend=$(version)
  app=$(app_version)
  echo "Backend: ${backend:-nothing is running}"
  echo "Web app: ${app:-nothing is running}"
  echo
  compose ps --format 'table {{.Service}}\t{{.Status}}'
  echo
  compose ps --quiet | xargs -r docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}'
  echo
  echo "Shared proxy: $(docker inspect --format '{{.State.Status}}' "$PROXY" 2> /dev/null || echo missing)"
  echo "Disk: $(df -h / | awk 'NR == 2 { print $4 " free of " $2 }')"
  echo "Memory: $(free -h | awk 'NR == 2 { print $7 " free of " $2 }')"
  say_backups
  say_visitors
}

case "${1:-}" in
  config | deploy | version | logs | status | db | nightly) "$1" ;;
  backup) backup ;;
  test-restore) test_restore ;;
  deploy-api) deploy_api ;;
  deploy-app) deploy_app ;;
  app-version) app_version ;;
  undo-app) undo_app ;;
  check-up) check_up ;;
  dashboard-address) dashboard_address ;;
  recent-logs) recent_logs ;;
  let-in) let_in "${2:-}" ;;
  keep-out) keep_out "${2:-}" ;;
  delete-old-versions)
    case "${2:-}" in api | web) delete_old_versions "$2" ;; *) stop "Say which: api or web" ;; esac
    ;;
  reset-limits) reset_limits "${2:-}" ;;
  reports) reports ;;
  ideas) ideas ;;
  *) stop "Use: server.sh config, deploy, deploy-api, deploy-app, version, app-version, logs, status, db, reset-limits, reports, ideas, backup, test-restore, undo-app, recent-logs, let-in, keep-out, check-up, dashboard-address or delete-old-versions" ;;
esac
