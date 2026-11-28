#!/usr/bin/env bash
# Jalankan uji browser Office (Playwright) terhadap SATU tenant di host Docker (ultra-WSL). Menyiapkan data uji zz_uji_* di DB tenant,
# menjalankan skrip di container Playwright (batas RAM 3 GB), lalu membersihkan. Prasyarat: image mcr.microsoft.com/playwright/python:v1.49.0-noble,
# modul office_edit AKTIF + DS tersambung di tenant itu (office-ds.sh attach), folder kerja /root/coedit.
#   bash scripts/office_browser_run.sh <slug> <skrip.py> [SCEN] [NU]        jalankan di latar belakang, log: /root/coedit/run.log
#   bash scripts/office_browser_run.sh <slug> clean                          hapus data uji
# skrip.py: office_coedit_browser.py (24 cek) | office_coedit_attrib.py (13) | office_hard_browser.py (SCEN=reliab|kick|quota|load; load: NU=10)
set -euo pipefail
SLUG="${1:?slug tenant}"; SCRIPT="${2:?skrip.py atau clean}"; SCEN="${3:-reliab}"; NU="${4:-0}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"; W=/root/coedit; APP="cms-$SLUG-app"; IMG=mcr.microsoft.com/playwright/python:v1.49.0-noble
mkdir -p "$W/out"; chmod 700 "$W"
docker rm -f coedit-pw >/dev/null 2>&1 || true
if [ "$SCRIPT" = clean ]; then
  docker exec -i -e CMS_LIVE_TEST=1 -e MODE=cleanup "$APP" python - < "$REPO/scripts/office_coedit_setup.py"; shred -u "$W/setup.json" 2>/dev/null || true; exit 0
fi
cp "$REPO"/scripts/office_coedit_*.py "$REPO"/scripts/office_hard_browser.py "$W/"
docker exec -i -e CMS_LIVE_TEST=1 -e MODE=setup -e NU="$NU" -e SAME="${SAME:-0}" "$APP" python - < "$REPO/scripts/office_coedit_setup.py" > "$W/setup.json"; chmod 600 "$W/setup.json"
rm -f "$W/run.log" "$W"/out/*
nohup docker run --rm --name coedit-pw --network host --ipc=host --memory 3g --memory-swap 3g \
  -e SCEN="$SCEN" -e BASE="https://$SLUG.sdrive.team" -e EXPECT_MAX="${EXPECT_MAX:-4}" -e WAVE="${WAVE:-0}" -v "$W":/data "$IMG" \
  sh -c "pip install -q playwright==1.49.0 >/dev/null 2>&1; python3 -u /data/$SCRIPT" > "$W/run.log" 2>&1 &
echo "dimulai: tenant=$SLUG skrip=$SCRIPT SCEN=$SCEN NU=$NU  (hasil: tail -f $W/run.log ; bersihkan: $0 $SLUG clean)"
