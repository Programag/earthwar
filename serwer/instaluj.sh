#!/bin/bash
# Instaluje mapę kamer z szukaniem ludzi na czystym serwerze z Ubuntu 24.04 albo Debianem 12/13.
# Można go wkleić przy tworzeniu serwera (pole "Cloud config" / "User data") albo uruchomić jako root.
# Po instalacji mapa działa pod adresem https://ADRES-IP-Z-MYSLNIKAMI.sslip.io
set -euo pipefail
REPO=https://github.com/programag/earthwar.git
GALAZ=claude/inspiring-albattani-n167g1
DOM=/opt/mapa
export DEBIAN_FRONTEND=noninteractive

[ "$(id -u)" = 0 ] || { echo "Uruchom jako root (sudo)."; exit 1; }
APT=(apt-get -o DPkg::Lock::Timeout=600)   # świeży serwer bywa zajęty własnymi aktualizacjami
"${APT[@]}" update -q
"${APT[@]}" install -yq git ffmpeg python3-venv caddy curl ca-certificates

if [ -d "$DOM/.git" ]; then git -C "$DOM" pull -q --ff-only
else git clone -q --depth 1 -b "$GALAZ" "$REPO" "$DOM"; fi
python3 -m venv /opt/mapa-python
/opt/mapa-python/bin/pip install -q -r "$DOM/serwer/wymagania.txt"

# Program działa na osobnym, nietrwałym użytkowniku, bez prawa zapisu na dysku.
cat > /etc/systemd/system/mapa.service <<'U'
[Unit]
Description=Mapa kamer: szukanie ludzi
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=0

[Service]
Environment=PORT=8080 HOST=127.0.0.1 PYTHONDONTWRITEBYTECODE=1
ExecStart=/opt/mapa-python/bin/python /opt/mapa/serwer/serwer.py
Restart=always
RestartSec=10
DynamicUser=yes
ProtectHome=yes
ProtectSystem=strict
PrivateDevices=yes
NoNewPrivileges=yes
Nice=5

[Install]
WantedBy=multi-user.target
U

# Raz na godzinę pobiera z repozytorium nową wersję mapy i listy kamer.
cat > /etc/systemd/system/mapa-aktualizacja.service <<'U'
[Unit]
Description=Mapa kamer: nowa wersja z repozytorium
[Service]
Type=oneshot
ExecStart=/bin/bash -ec 'cd /opt/mapa; a=$$(git rev-parse HEAD); git pull -q --ff-only; if [ "$$a" != "$$(git rev-parse HEAD)" ]; then /opt/mapa-python/bin/pip install -q -r serwer/wymagania.txt; systemctl restart mapa; fi'
U
cat > /etc/systemd/system/mapa-aktualizacja.timer <<'U'
[Unit]
Description=Mapa kamer: sprawdzanie nowej wersji
[Timer]
OnBootSec=1h
OnUnitActiveSec=1h
[Install]
WantedBy=timers.target
U

IP=$(curl -4fsS -m 15 https://checkip.amazonaws.com || curl -4fsS -m 15 https://api.ipify.org)
[[ "$IP" =~ ^[0-9]+(\.[0-9]+){3}$ ]] || { echo "Nie udało się ustalić adresu IP."; exit 1; }
ADRES=${1:-https://${IP//./-}.sslip.io}
printf '%s {\n\treverse_proxy 127.0.0.1:8080\n}\n' "$ADRES" > /etc/caddy/Caddyfile

# Obrazy Oracle Cloud mają zaporę, która przepuszcza tylko SSH: otwieramy strony www.
if command -v iptables >/dev/null && iptables -S INPUT | grep -q -- '-j REJECT'; then
  for P in 80 443; do
    iptables -C INPUT -p tcp --dport $P -j ACCEPT 2>/dev/null || iptables -I INPUT 1 -p tcp --dport $P -j ACCEPT
  done
  if command -v netfilter-persistent >/dev/null; then netfilter-persistent save; fi
fi

systemctl daemon-reload
systemctl enable --now mapa mapa-aktualizacja.timer caddy
systemctl restart mapa
systemctl reload-or-restart caddy
echo "Gotowe: $ADRES"
