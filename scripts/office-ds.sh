#!/usr/bin/env bash
# Document Server OnlyOffice BERSAMA utk banyak tenant cms (mode hybrid editor, docs/rencana-office-hybrid.md).
# Satu container `office-shared`, satu nama publik, satu rahasia JWT (milik operator; tak terlihat pengguna tenant).
#   office-ds.sh up                 pasang/perbarui container DS + tulis $BASE/_shared/office.env (chmod 600)
#   office-ds.sh attach <slug> [N]  sambungkan tenant: DS masuk ke jaringan tenant, .env tenant diisi, app+worker dibuat ulang;
#                                   N = batas editor Office bersamaan tenant itu (bawaan 4; kuota CE ±20 dibagi SELURUH tenant)
#   office-ds.sh detach <slug>      lepas tenant (jaringan + env)
#   office-ds.sh rotate-secret      rahasia JWT baru: DS dibuat ulang + semua tenant tersambung diperbarui (env, app+worker)
#   office-ds.sh status             kesehatan DS, RAM, tenant tersambung
# Env opsional: BASE (/root/cms-tenants) OFFICE_PUBLIC_URL (https://office.sdrive.team) OFFICE_PORT (8894) OFFICE_MEM (3g) OFFICE_IMAGE
# CATATAN: `attach` membuat ulang app+worker tenant dgn CMS_IMAGE yang berlaku -> tenant memakai image saat itu. Modul `office_edit`
# tetap diatur terpisah (CMS_MODULES/cmspanel); tanpa modul, env DS saja tak mengaktifkan apa pun.
set -euo pipefail
BASE="${BASE:-/root/cms-tenants}"
URL="${OFFICE_PUBLIC_URL:-https://office.sdrive.team}"
PORT="${OFFICE_PORT:-8894}"
MEM="${OFFICE_MEM:-3g}"
IMG="${OFFICE_IMAGE:-onlyoffice/documentserver:latest}"
NAME=office-shared
ENVF="$BASE/_shared/office.env"

set_env() {   # set_env <file> KEY VALUE  (ganti/ tambah; nilai tak dicetak)
  local f="$1" k="$2" v="$3"
  if grep -q "^$k=" "$f"; then
    awk -v k="$k" -v v="$v" 'BEGIN{FS=OFS="="} $1==k{print k"="v; next} {print}' "$f" > "$f.tmp" && cat "$f.tmp" > "$f" && rm -f "$f.tmp"
  else
    printf '%s=%s\n' "$k" "$v" >> "$f"
  fi
}

wait_health() {
  for _ in $(seq 1 60); do
    c=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT/healthcheck" || true)
    [ "$c" = 200 ] && return 0; sleep 5
  done
  echo "[GAGAL] DS belum sehat" >&2; return 1
}

cmd_up() {
  mkdir -p "$BASE/_shared"; umask 077
  if [ ! -f "$ENVF" ]; then
    SECRET=""
    # migrasi dari pemasangan awal per-tenant (cms) bila ada, supaya sesi/URL yang sudah dipakai tetap sama
    [ -f "$BASE/cms/.office_jwt" ] && SECRET=$(cat "$BASE/cms/.office_jwt")
    [ -n "$SECRET" ] || SECRET=$(head -c 24 /dev/urandom | base64 | tr -d '=+/')
    { echo "# DS OnlyOffice bersama (office-ds.sh); JANGAN di-cat/commit"; echo "CMS_OFFICE_URL=$URL"; echo "CMS_OFFICE_INTERNAL=http://onlyoffice"
      echo "CMS_OFFICE_JWT_SECRET=$SECRET"; } > "$ENVF"
    chmod 600 "$ENVF"; echo "[OK] $ENVF dibuat"
  fi
  SECRET=$(grep '^CMS_OFFICE_JWT_SECRET=' "$ENVF" | cut -d= -f2-)
  # container lama per-tenant (cms-onlyoffice) diganti; volume baru (DS tak menyimpan data penting: berkas ada di app tenant)
  docker rm -f cms-onlyoffice >/dev/null 2>&1 || true
  if docker inspect "$NAME" >/dev/null 2>&1; then
    echo "[INFO] $NAME sudah ada (tidak dibuat ulang; hapus dulu bila mau mengganti image/setelan)"
  else
    docker run -d --name "$NAME" --restart unless-stopped --memory "$MEM" -p "127.0.0.1:$PORT:80" \
      -e JWT_ENABLED=true -e JWT_HEADER=Authorization -e JWT_SECRET="$SECRET" \
      -e ALLOW_PRIVATE_IP_ADDRESS=true -e ALLOW_META_IP_ADDRESS=true \
      -v office-shared-data:/var/www/onlyoffice/Data -v office-shared-lib:/var/lib/onlyoffice -v office-shared-log:/var/log/onlyoffice \
      "$IMG" >/dev/null
    echo "[OK] container $NAME dijalankan"
  fi
  wait_health && echo "[OK] DS sehat di 127.0.0.1:$PORT -> $URL (rute tunnel Cloudflare harus menunjuk ke http://localhost:$PORT)"
}

ensure_compose_env() {   # compose tenant lama belum meneruskan CMS_OFFICE_*: tambahkan (idempoten; cadangan compose.yml.bak-env)
  local f="$BASE/$1/compose.yml"
  python3 - "$f" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
need = {"CMS_OFFICE_URL": "${CMS_OFFICE_URL:-}", "CMS_OFFICE_INTERNAL": "${CMS_OFFICE_INTERNAL:-}", "CMS_OFFICE_APP_URL": "${CMS_OFFICE_APP_URL:-}",
        "CMS_OFFICE_JWT_SECRET": "${CMS_OFFICE_JWT_SECRET:-}", "CMS_OFFICE_MAX": "${CMS_OFFICE_MAX:-4}", "CMS_OFFICE_KEY_PREFIX": "${TENANT}"}
missing = [k for k in need if f"      {k}:" not in s]
if not missing:
    sys.exit(0)
a = "      CMS_SMTP_TLS: ${CMS_SMTP_TLS:-1}"
if a not in s:
    sys.exit("compose.yml: jangkar CMS_SMTP_TLS tak ditemukan; salin blok OnlyOffice dari docker/tenant.yml")
open(p + ".bak-env", "w").write(s)
add = "".join(f"\n      {k}: {need[k]}" for k in missing)
open(p, "w").write(s.replace(a, a + "\n      # OnlyOffice DS (modul office_edit; scripts/office-ds.sh)" + add, 1))
print("[OK] compose.yml: variabel Office ditambahkan:", ", ".join(missing))
PY
}

ensure_static_ip() {   # IP TETAP utk container app tenant: DS menyimpan cache DNS 5 menit (dnscache.ttl=300); tanpa IP tetap, setelah app dibuat
  # ulang (deploy/ganti env) DS menuju IP LAMA -> berkas tak terunduh, callback ditolak (ECONNREFUSED) sampai cache kedaluwarsa.
  local slug="$1" d="$BASE/$1" sub oct
  sub=$(grep '^TENANT_SUBNET=' "$d/.env" | cut -d= -f2-); oct=$(echo "$sub" | sed -E 's#^([0-9]+\.[0-9]+\.[0-9]+)\.0/[0-9]+$#\1#')
  [ -n "$oct" ] && [ "$oct" != "$sub" ] || { echo "TENANT_SUBNET tak dikenali ($sub): IP tetap dilewati" >&2; return 0; }
  set_env "$d/.env" TENANT_APP_IP "$oct.200"
  python3 - "$d/compose.yml" <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
if "ipv4_address: ${TENANT_APP_IP" in s:
    sys.exit(0)
a = s.index("\n  app:"); b = s.index("\n  worker:")
blk = s[a:b]
new = re.sub(r"\n    networks: \[net\]", "\n    networks:\n      net:\n        ipv4_address: ${TENANT_APP_IP}      # IP tetap (lihat scripts/office-ds.sh): cache DNS DS 5 menit", blk, count=1)
if new == blk:
    sys.exit("compose.yml: blok app/networks tak dikenali")
open(p + ".bak-ip", "w").write(s); open(p, "w").write(s[:a] + new + s[b:])
print("[OK] compose.yml: app memakai IP tetap")
PY
}

cmd_attach() {
  local slug="${1:?slug tenant}" max="${2:-4}" d="$BASE/${1}"
  [ -f "$d/.env" ] && [ -f "$d/compose.yml" ] || { echo "tenant $slug tidak ditemukan di $BASE" >&2; exit 1; }
  [ -f "$ENVF" ] || { echo "jalankan 'office-ds.sh up' dulu" >&2; exit 1; }
  docker inspect "$NAME" >/dev/null 2>&1 || { echo "container $NAME belum ada: 'office-ds.sh up'" >&2; exit 1; }
  ensure_compose_env "$slug"
  local net="cms-${slug}_net"
  if docker network inspect "$net" --format '{{range .Containers}}{{.Name}} {{end}}' | grep -qw "$NAME"; then
    echo "[INFO] $NAME sudah di $net"
  else
    docker network connect --alias onlyoffice "$net" "$NAME"; echo "[OK] $NAME masuk $net (alias onlyoffice)"
  fi
  cp -p "$d/.env" "$d/.env.bak-office-$(date +%Y%m%d-%H%M%S)"
  ensure_static_ip "$slug"
  for k in CMS_OFFICE_URL CMS_OFFICE_INTERNAL CMS_OFFICE_JWT_SECRET; do
    set_env "$d/.env" "$k" "$(grep "^$k=" "$ENVF" | cut -d= -f2-)"
  done
  set_env "$d/.env" CMS_OFFICE_APP_URL "http://cms-${slug}-app:8879"
  set_env "$d/.env" CMS_OFFICE_MAX "$max"
  (cd "$d" && docker compose -f compose.yml up -d --force-recreate --no-deps app worker 2>&1 | tail -3)
  echo "[OK] tenant $slug tersambung (batas $max editor). Aktifkan modul: tambahkan office_edit ke CMS_MODULES (cmspanel)."
}

cmd_detach() {
  local slug="${1:?slug tenant}" d="$BASE/${1}"
  docker network disconnect "cms-${slug}_net" "$NAME" 2>/dev/null && echo "[OK] jaringan dilepas" || echo "[INFO] tak tersambung"
  [ -f "$d/.env" ] && { cp -p "$d/.env" "$d/.env.bak-office-$(date +%Y%m%d-%H%M%S)"; sed -i '/^CMS_OFFICE_\(URL\|INTERNAL\|APP_URL\|JWT_SECRET\|MAX\)=/d' "$d/.env"
    (cd "$d" && docker compose -f compose.yml up -d --force-recreate --no-deps app worker 2>&1 | tail -2); echo "[OK] env dihapus, app+worker dibuat ulang"; }
}

cmd_status() {
  docker inspect "$NAME" --format 'status={{.State.Status}} restart={{.RestartCount}} oom={{.State.OOMKilled}}' 2>/dev/null || { echo "$NAME belum ada"; exit 0; }
  echo "health=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT/healthcheck")"
  docker stats --no-stream --format 'mem={{.MemUsage}} cpu={{.CPUPerc}}' "$NAME"
  echo "tenant tersambung:"; docker inspect "$NAME" --format '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}' | tr ' ' '\n' | grep '^cms-.*_net$' | sed 's/^cms-//; s/_net$//; s/^/  - /'
}

cmd_rotate() {
  [ -f "$ENVF" ] || { echo "belum ada $ENVF" >&2; exit 1; }
  umask 077
  cp -p "$ENVF" "$ENVF.bak-$(date +%Y%m%d-%H%M%S)"
  set_env "$ENVF" CMS_OFFICE_JWT_SECRET "$(head -c 24 /dev/urandom | base64 | tr -d '=+/')"
  local nets t
  nets=$(docker inspect "$NAME" --format '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}' 2>/dev/null | tr ' ' '\n' | grep '^cms-.*_net$' | sed 's/^cms-//; s/_net$//' || true)
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  cmd_up
  for t in $nets; do cmd_attach "$t" "$(grep '^CMS_OFFICE_MAX=' "$BASE/$t/.env" | cut -d= -f2- || echo 4)"; done
  echo "[OK] rahasia JWT diganti; tenant diperbarui: ${nets:-tidak ada}"
}

case "${1:-}" in
  up) cmd_up;; rotate-secret) cmd_rotate;; attach) shift; cmd_attach "$@";; detach) shift; cmd_detach "$@";; status) cmd_status;;
  *) sed -n 2,12p "$0"; exit 1;;
esac
