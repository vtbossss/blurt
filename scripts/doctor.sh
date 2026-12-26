#!/usr/bin/env bash
# Checks that this laptop has what Blurt needs. Changes nothing.
set -uo pipefail
cd "$(dirname "$0")/.."

problems=0
good() { echo "  ok    $1"; }
bad() { echo "  FIX   $1"; echo "        $2"; problems=$((problems + 1)); }
note() { echo "  note  $1"; }

echo "Checking your laptop"

if ! command -v docker > /dev/null; then
  bad "Docker is not installed" "Get Docker Desktop: https://docs.docker.com/get-started/get-docker/"
elif ! docker info > /dev/null 2>&1; then
  bad "Docker is installed but not running" "Open Docker Desktop, wait until it says it is running, then try again"
else
  good "Docker is running"
  if docker compose up --help 2> /dev/null | grep -q -- --wait; then
    good "Docker Compose"
  else
    bad "Docker Compose is missing or too old" "Update Docker Desktop"
  fi
fi

if ! command -v node > /dev/null || ! command -v npm > /dev/null; then
  bad "Node is not installed" "Get the LTS version: https://nodejs.org"
else
  version=$(node --version)
  IFS=. read -r major minor _ <<< "${version#v}"
  # Expo, which runs the app, supports 22.13 and up, 24.3 and up, and 26 and up
  if [ "$major" -lt 22 ] || { [ "$major" = 22 ] && [ "$minor" -lt 13 ]; }; then
    bad "Node $version is too old. The app needs 22.13 or newer" "Get the LTS version: https://nodejs.org"
  elif [ "$major" = 23 ] || [ "$major" = 25 ] || { [ "$major" = 24 ] && [ "$minor" -lt 3 ]; }; then
    note "Node $version may work, but Expo does not support it. The LTS version is safer: https://nodejs.org"
  else
    good "Node $version"
  fi
fi

free_gb=$(($(df -Pk . | awk 'NR == 2 { print $4 }') / 1024 / 1024))
if [ "$free_gb" -lt 3 ]; then
  bad "Only $free_gb GB of disk space is free" "Free up at least 3 GB"
elif [ "$free_gb" -lt 10 ]; then
  note "$free_gb GB of disk space is free. Enough for the backend, tight for Android tools"
else
  good "$free_gb GB of disk space is free"
fi

echo
if [ "$problems" -gt 0 ]; then
  echo "Fix the $problems thing(s) marked FIX, then run make doctor again."
  exit 1
fi
echo "Your laptop is ready."
