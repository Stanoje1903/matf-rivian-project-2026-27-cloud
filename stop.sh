#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")"

echo "Stopping EV Chargers Serbia..."

docker compose down

echo "Application stopped successfully."