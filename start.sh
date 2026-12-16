#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")"

echo "========================================"
echo "       EV Chargers Serbia"
echo "========================================"

echo
echo "[1/6] Checking prerequisites..."

if ! command -v docker > /dev/null 2>&1; then
    echo "Error: Docker is not installed."
    exit 1
fi

if ! docker info > /dev/null 2>&1; then
    echo "Error: Docker is not running or is inaccessible."
    exit 1
fi

if ! docker compose version > /dev/null 2>&1; then
    echo "Error: Docker Compose is not available."
    exit 1
fi

if [[ ! -f .env ]]; then
    echo "Error: Missing .env file."
    echo "Create it using: cp .env.example .env"
    exit 1
fi

if ! grep -Eq '^OCM_API_KEY=[^[:space:]]+' .env ||
    grep -Eq '^OCM_API_KEY=your-key-here[[:space:]]*$' .env; then
    echo "Error: Configure OCM_API_KEY in the .env file."
    exit 1
fi

echo "Prerequisites checked successfully."

echo
echo "[2/6] Starting MiniStack and StackDeck..."

docker compose up -d --wait --wait-timeout 90

echo
echo "[3/6] Installing dependencies..."

./bin/npm ci

echo
echo "[4/6] Deploying infrastructure..."

./bin/npm run deploy

echo
echo "[5/6] Synchronizing charging stations..."

./bin/npm run invoke -- syncChargers

echo
echo "[6/6] Deploying website..."

./bin/npm run upload

echo
echo "========================================"
echo "       Deployment completed"
echo "========================================"
echo
echo "StackDeck: http://localhost:4577"