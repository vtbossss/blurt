#!/usr/bin/env bash
# Builds and checks the local .env files. Never prints a key or password.
#   config.sh build | check | phone | laptop | dashboard
set -euo pipefail
cd "$(dirname "$0")/.."

ROOT_ENV=.env
API_ENV=services/api/.env
APP_ENV=apps/client/.env

get() { # file, name
  [ -f "$1" ] || return 0
  sed -n "s/^$2=//p" "$1" | tail -n 1
}

put() { # file, name, value. The value goes through the environment, not the command line
  local new
  new=$(mktemp "$1.XXXXXX")
  NAME=$2 VALUE=$3 awk '
    index($0, ENVIRON["NAME"] "=") == 1 { print ENVIRON["NAME"] "=" ENVIRON["VALUE"]; done = 1; next }
    { print }
    END { if (!done) print ENVIRON["NAME"] "=" ENVIRON["VALUE"] }
  ' "$1" > "$new"
  chmod 600 "$new"
  mv "$new" "$1"
}

copy_example() { # file
  if [ -f "$1" ]; then
    echo "  kept     $1"
  else
    cp "$1.example" "$1"
    echo "  created  $1"
  fi
  chmod 600 "$1"
}

port_in_use() { (exec 3<> "/dev/tcp/127.0.0.1/$1") 2> /dev/null; }

free_port() { # first port to try
  local port=$1
  while port_in_use "$port"; do port=$((port + 1)); done
  echo "$port"
}

made_up_password() { od -An -N24 -tx1 /dev/urandom | tr -d ' \n'; }

laptop_address() {
  local interface
  if command -v ipconfig > /dev/null && command -v route > /dev/null; then
    interface=$(route -n get default 2> /dev/null | sed -n 's/.*interface: //p')
    [ -z "$interface" ] || ipconfig getifaddr "$interface" 2> /dev/null || true
  elif command -v ip > /dev/null; then
    ip route get 1.1.1.1 2> /dev/null | sed -n 's/.* src \([0-9.]*\).*/\1/p'
  fi
}

build() {
  echo "Building your local config"
  copy_example "$ROOT_ENV"
  copy_example "$API_ENV"
  copy_example "$APP_ENV"

  if [ -z "$(get $ROOT_ENV POSTGRES_PASSWORD)" ]; then
    put $ROOT_ENV POSTGRES_PASSWORD "$(made_up_password)"
    echo "  made up a database password"
    if docker volume inspect "${COMPOSE_PROJECT_NAME:-blurt}_postgres-data" > /dev/null 2>&1; then
      echo "  NOTE: an older Blurt database exists, with a different password."
      echo "        If the backend cannot connect, run: make reset"
    fi
  fi

  local api_port
  if [ -z "$(get $ROOT_ENV API_PORT)" ]; then
    api_port=$(free_port 8000)
    put $ROOT_ENV API_PORT "$api_port"
    # The app must call the port we just picked
    put $APP_ENV EXPO_PUBLIC_API_URL "http://localhost:$api_port"
    echo "  picked port $api_port for the backend"
  fi
  if [ -z "$(get $ROOT_ENV DB_PORT)" ]; then
    put $ROOT_ENV DB_PORT "$(free_port 5432)"
    echo "  picked port $(get $ROOT_ENV DB_PORT) for the database"
  fi

  dashboard

  if [ -z "$(get $API_ENV SARVAM_API_KEY)" ]; then
    # An AI agent or GitHub has no keyboard here, so it is never asked for a key
    if [ -t 0 ]; then
      local key
      printf '  Paste your Sarvam key, or press Enter to skip (it stays hidden): '
      read -rs key
      echo
      if [ -n "$key" ]; then
        put $API_ENV SARVAM_API_KEY "$key"
        echo "  saved your Sarvam key"
      fi
    fi
    if [ -z "$(get $API_ENV SARVAM_API_KEY)" ]; then
      echo "  no Sarvam key yet. That is fine for now. To add it, run in your own terminal: make config"
    fi
  fi
  echo "Config is ready."
}

check() {
  local problems=0 file name
  bad() { echo "  FIX   $1"; problems=1; }

  for file in $ROOT_ENV $API_ENV $APP_ENV; do
    [ -f "$file" ] || bad "$file is missing. Run: make config"
  done
  [ "$problems" = 0 ] || return 1

  [ -n "$(get $ROOT_ENV POSTGRES_PASSWORD)" ] || bad "POSTGRES_PASSWORD is empty in $ROOT_ENV. Run: make config"
  for name in API_PORT DB_PORT; do
    case "$(get $ROOT_ENV $name)" in
      '') bad "$name is empty in $ROOT_ENV. Run: make config" ;;
      *[!0-9]*) bad "$name in $ROOT_ENV must be a number" ;;
    esac
  done
  case "$(get $APP_ENV EXPO_PUBLIC_API_URL)" in
    http://*:"$(get $ROOT_ENV API_PORT)" | https://*) ;;
    *) bad "EXPO_PUBLIC_API_URL in $APP_ENV does not match the backend. Run: make config-laptop" ;;
  esac
  [ -n "$(get $API_ENV SARVAM_API_KEY)" ] || echo "  note  SARVAM_API_KEY is empty. Fine unless you run: make api-real"
  [ -n "$(get $API_ENV SARVAM_TTS_MODEL)" ] || echo "  note  SARVAM_TTS_MODEL is empty. Fine until we make recaps"

  [ "$problems" = 0 ] || return 1
  echo "Config looks good."
}

# `make dashboard` runs this too, for people who made their config before it existed
dashboard() {
  if [ ! -f $ROOT_ENV ]; then
    echo "Run this first: make config"
    exit 1
  fi
  if [ -z "$(get $ROOT_ENV DASHBOARD_PASSWORD)" ]; then
    put $ROOT_ENV DASHBOARD_PASSWORD "$(made_up_password)"
    echo "  made up a password for the dashboard"
  fi
  if [ -z "$(get $ROOT_ENV DASHBOARD_PORT)" ]; then
    put $ROOT_ENV DASHBOARD_PORT "$(free_port 3000)"
    echo "  picked port $(get $ROOT_ENV DASHBOARD_PORT) for the dashboard"
  fi
}

need_config() {
  if [ ! -f $ROOT_ENV ] || [ ! -f $APP_ENV ] || [ -z "$(get $ROOT_ENV API_PORT)" ]; then
    echo "Run this first: make config"
    exit 1
  fi
}

phone() {
  need_config
  local address
  address=$(laptop_address)
  if [ -z "$address" ]; then
    echo "Could not find this laptop's Wi-Fi address. Connect to Wi-Fi and try again."
    exit 1
  fi
  put $ROOT_ENV API_BIND 0.0.0.0
  put $APP_ENV EXPO_PUBLIC_API_URL "http://$address:$(get $ROOT_ENV API_PORT)"
  echo "A phone on the same Wi-Fi can now reach the backend at $(get $APP_ENV EXPO_PUBLIC_API_URL)"
  echo "So can anyone else on that Wi-Fi, so use a network you trust."
  echo "Now run: make dev"
  echo "Run this again if you change Wi-Fi. To undo it: make config-laptop"
}

laptop() {
  need_config
  put $ROOT_ENV API_BIND 127.0.0.1
  put $APP_ENV EXPO_PUBLIC_API_URL "http://localhost:$(get $ROOT_ENV API_PORT)"
  echo "Only this laptop can reach the backend now. Run: make dev"
}

case "${1:-}" in
  build | check | phone | laptop | dashboard) "$1" ;;
  *) echo "Use: make config, make config-check, make config-phone or make config-laptop"; exit 2 ;;
esac
