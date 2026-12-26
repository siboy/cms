#!/bin/sh
PY=/root/venv/bin/python; APP=/root/dash-malam/app.py
cd /root || exit 1
for v in $(env | grep -o "^CLAUDE[A-Z_]*"); do unset "$v"; done
for P in "Q07 3" "Q08 2" "Q09 2" "Q13 2"; do
  set -- $P; ID=$1; RUN=$2; B=/root/dash-malam/kerja-malam/sesi/$ID-r0$RUN
  export TZ=WIB-7 JOB="$ID" RUN="$RUN" PATH="/root/dash-malam/bin:$PATH" AGEN="qc-$ID" ROLE=qc MODEL="$(cat $B.qcmodel)"
  QALLOW='Read,Glob,Grep,Write,Bash(/root/dash-malam/bin/aglog:*),Bash(aglog:*),Bash(hp-kb:*),Bash(ls:*),Bash(cat:*),Bash(head:*),Bash(tail:*),Bash(grep:*),Bash(sed:*),Bash(wc:*),Bash(/root/venv/bin/python:*)'
  timeout 900 claude -p "$(cat $B.qc.prompt)" --model "$(cat $B.qcmodel)" --max-budget-usd 1 --permission-mode acceptEdits --allowedTools "$QALLOW" --output-format json > "$B.qc.out.json" 2> "$B.qc.err.txt"
  RC=$?
  echo "$ID run $RUN: $($PY $APP --qc-selesai $ID $RUN $RC) rc=$RC"
done
echo SELESAI-SEMUA
