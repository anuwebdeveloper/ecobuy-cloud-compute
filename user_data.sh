#!/bin/bash
set -euo pipefail

dnf update -y
dnf install -y python3 python3-pip git

mkdir -p /opt/ecobuy
git clone https://github.com/anuradha-bishnoi/ecobuy-cloud-compute.git /opt/ecobuy

python3 -m pip install --upgrade pip
python3 -m pip install -r /opt/ecobuy/requirements.txt

cat <<'EOF' > /etc/systemd/system/ecobuy.service
[Unit]
Description=EcoBuy Flask Auto-Scaling Web App
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/ecobuy
ExecStart=/usr/local/bin/gunicorn --workers 2 --threads 4 --bind 0.0.0.0:8080 app:app
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable ecobuy
systemctl start ecobuy