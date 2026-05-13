#!/usr/bin/env bash
set -Eeuo pipefail

# Configuration - Change these to match your setup
EMAIL_TO="your-email@example.com"
ROOT_DIR="$HOME/arduino-cloud-backup"
PY_SCRIPT="$ROOT_DIR/backup-arduino-cloud-sketches.py"

# Internal Paths
BACKUPS_DIR="$ROOT_DIR/backups"
WORK_DIR="$ROOT_DIR/work"
STATE_DIR="$ROOT_DIR/state"
LOG_FILE="$ROOT_DIR/backup.log"

# Setup Keyring Access for Cron
export XDG_RUNTIME_DIR="/run/user/$(id -u)"
export DBUS_SESSION_BUS_ADDRESS="unix:path=${XDG_RUNTIME_DIR}/bus"

mkdir -p "$BACKUPS_DIR" "$WORK_DIR" "$STATE_DIR"

STAMP="$(date +%Y-%m-%d_%H-%M-%S)"
TEMP_DIR="$WORK_DIR/run-$STAMP"
ZIP_FILE="$BACKUPS_DIR/arduino-cloud-$STAMP.zip"

cleanup() { rm -rf "$TEMP_DIR"; }
trap cleanup EXIT

echo "Starting Backup: $(date)" >> "$LOG_FILE"
python3 "$PY_SCRIPT" "$TEMP_DIR" >> "$LOG_FILE" 2>&1

# (Rest of your hashing/zipping logic follows here...)
# For the public version, we keep it simple so users can adapt it.
cd "$WORK_DIR" && zip -qr "$ZIP_FILE" "run-$STAMP"
echo "Backup saved to $ZIP_FILE" >> "$LOG_FILE"