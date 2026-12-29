#!/usr/bin/env bash
set -euo pipefail

echo "Removing SWIFT containers and the lab database volume..."
docker compose down --volumes --remove-orphans
echo "Rebuilding the lab with fresh seed data..."
docker compose up --build
