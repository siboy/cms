#!/usr/bin/env bash
# Document Server OnlyOffice BERSAMA utk banyak tenant cms (mode hybrid editor, docs/rencana-office-hybrid.md).
# Satu container `office-shared`, satu nama publik, satu rahasia JWT (milik operator; tak terlihat pengguna tenant).
#   office-ds.sh up                 pasang/perbarui container DS + tulis $BASE/_shared/office.env (chmod 600)
#   office-ds.sh attach <slug> [N]  sambungkan tenant: DS masuk ke jaringan tenant, .env tenant diisi, app+worker dibuat ulang;
#                                   N = batas editor Office bersamaan tenant itu (bawaan 4; kuota CE ±20 dibagi SELURUH tenant)
#   office-ds.sh detach <slug>      lepas tenant (jaringan + env)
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

cmd_attach() {
  local slug="${1:?slug tenant}" max="${2:-4}" d="$BASE/${1}"
  [ -f "$d/.env" ] && [ -f "$d/compose.yml" ] || { echo "tenant $slug tidak ditemukan di $BASE" >&2; exit 1; }
  [ -f "$ENVF" ] || { echo "jalankan 'office-ds.sh up' dulu" >&2; exit 1; }
  docker inspect "$NAME" >/dev/null 2>&1 || { echo "container $NAME belum ada: 'office-ds.sh up'" >&2; exit 1; }
  grep -q "CMS_OFFICE_KEY_PREFIX" "$d/compose.yml" || { echo "compose.yml tenant belum meneruskan CMS_OFFICE_KEY_PREFIX/CMS_OFFICE_MAX: salin blok OnlyOffice dari docker/tenant.yml" >&2; exit 1; }
  local net="cms-${slug}_net"
  if docker network inspect "$net" --format '{{range .Containers}}{{.Name}} {{end}}' | grep -qw "$NAME"; then
    echo "[INFO] $NAME sudah di $net"
  else
    docker network connect --alias onlyoffice "$net" "$NAME"; echo "[OK] $NAME masuk $net (alias onlyoffice)"
  fi
  cp -p "$d/.env" "$d/.env.bak-office-$(date +%Y%m%d-%H%M%S)"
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

case "${1:-}" in
  up) cmd_up;; attach) shift; cmd_attach "$@";; detach) shift; cmd_detach "$@";; status) cmd_status;;
  *) sed -n 2,12p "$0"; exit 1;;
esac
