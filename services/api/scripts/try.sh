#!/usr/bin/env bash
# Sends the requests in services/api/requests to a backend and checks its answers.
#   make api-try [on=local|live|https://...] [file=recording.m4a] [show=yes]
set -euo pipefail
cd "$(dirname "$0")/.."

HURL=ghcr.io/orange-opensource/hurl:8.1.0
ON=${ON:-local}
FILE=${FILE:-}
SHOW=${SHOW:-}

compose() { docker compose --progress quiet --project-directory ../.. --file ../../compose.yaml "$@"; }

run=(docker run --rm)
requests=$PWD/requests
tries=(health.hurl guest.hurl refused.hurl books.hurl you.hurl friends.hurl)
recording=beep.wav
free=no

case "$ON" in
  local)
    container=$(compose ps --quiet api 2> /dev/null) || container=""
    if [ -z "$container" ]; then
      echo "The backend is not running. Start it with: make dev"
      exit 1
    fi
    address=http://127.0.0.1:8000
    # Talk to it from inside its own network, so your port and your Docker do not matter
    run+=(--network "container:$container")
    [ "$(docker exec "$container" printenv SARVAM_MODE)" != fake ] || free=yes
    ;;
  live) address=https://$(sed -n 's/^DOMAIN=//p' deploy/.env.example)/api ;;
  http://* | https://*) address=${ON%/} ;;
  *)
    echo "Say where: make api-try on=local, on=live, or on=https://some-address"
    exit 2
    ;;
esac

if [ -n "$FILE" ]; then
  # A name on its own means the top folder, where you run make
  case "$FILE" in
    /*) ;;
    "~/"*) FILE=$HOME/${FILE#"~/"} ;;
    *) FILE=$(cd ../.. && pwd)/$FILE ;;
  esac
  if [ ! -f "$FILE" ]; then
    echo "There is no file at $FILE"
    exit 1
  fi
  # Hurl only opens files next to the requests, so give it a copy of both. Nothing goes in the repo
  requests=$(mktemp -d)
  trap 'rm -r "$requests"' EXIT
  recording=yours.${FILE##*.}
  cp requests/* "$requests/"
  cp "$FILE" "$requests/$recording"
fi

echo "Trying $address"
if [ "$free" = yes ]; then
  # Never on the live server, where real people would read the blurts, and the emails would be real
  tries+=(blurts.hurl login.hurl speech.hurl)
elif [ -n "$FILE" ]; then
  tries+=(speech.hurl)
  echo "This sends your recording to the real Sarvam, which uses credits."
else
  echo "Speech is left out, because it uses credits. To try it too, add: file=recording.m4a"
fi

# With this name, the dashboard does not count us as people. See app/api/usage.py
options=(--test --user-agent blurt-test --variable "address=$address" --variable "recording=$recording")
[ -z "$SHOW" ] || options+=(--very-verbose --jobs 1)
run+=(--volume "$requests:/requests:ro" --workdir /requests)
"${run[@]}" "$HURL" "${options[@]}" "${tries[@]}"
