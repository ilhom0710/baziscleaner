#!/usr/bin/env bash
# Oracle Cloud Always Free VM (Ubuntu) setup for BazisCleaner bot (24/7 polling).
# Run as a user with sudo:  bash deploy_oracle.sh
set -euo pipefail

APP_DIR="/opt/baziscleaner"

sudo apt-get update -y
sudo apt-get install -y python3 python3-venv python3-pip

sudo mkdir -p "$APP_DIR"
sudo chown -R "$USER:$USER" "$APP_DIR"

cp -r . "$APP_DIR/"
cd "$APP_DIR"

python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

if [ ! -f .env ]; then
  echo "Create .env with BOT_TOKEN=... before enabling the service"
  cp .env.example .env
  exit 1
fi

SERVICE_FILE="/etc/systemd/system/baziscleaner.service"
sudo tee "$SERVICE_FILE" > /dev/null <<EOF
[Unit]
Description=BazisCleaner Telegram Bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$APP_DIR
ExecStart=$APP_DIR/.venv/bin/python $APP_DIR/bot.py
Restart=always
RestartSec=5
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now baziscleaner
sudo systemctl status baziscleaner --no-pager
echo "Done. Logs: journalctl -u baziscleaner -f"
