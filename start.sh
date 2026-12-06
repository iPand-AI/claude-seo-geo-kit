#!/usr/bin/env bash
# Loads .env (if present), then starts Claude Code in this folder.
cd "$(dirname "$0")"
if [ -f .env ]; then
  set -a
  . ./.env
  set +a
fi
exec claude "$@"
