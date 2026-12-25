#!/usr/bin/env bash
# Start the EquipScan demo: backend, trained model, demo guidance and sample photos. See demo/README.md.
#
#   demo/run_demo.sh            model and photos from ~/equipscan-data (training/README.md)
#   PORT=9000 demo/run_demo.sh  another port
#
# The demo database is rebuilt at every start, so changes made during a demo are reset.
set -euo pipefail
cd "$(dirname "$0")/.."

PY=.venv/bin/python
MODEL=${EQUIPSCAN_MODEL:-$HOME/equipscan-data/runs/yolo_seed2/weights/best.pt}
PHOTOS=${EQUIPSCAN_DEMO_PHOTOS:-$HOME/equipscan-data/prepared/gym6/test}
PORT=${PORT:-8000}

if [ ! -x "$PY" ]; then
  echo "No .venv found. Set it up first: see backend/README.md and demo/README.md." >&2; exit 1
fi
if [ ! -f "$MODEL" ]; then
  echo "Trained model not found: $MODEL" >&2
  echo "Train it (training/README.md) or set EQUIPSCAN_MODEL to its best.pt." >&2; exit 1
fi
if ! "$PY" -c "import ultralytics" 2>/dev/null; then
  echo "ultralytics is not installed in .venv. See demo/README.md, step 1." >&2; exit 1
fi

export EQUIPSCAN_DATABASE_URL="sqlite:///$PWD/data/demo.db"
export EQUIPSCAN_SEED="$PWD/demo/demo_seed.json"
export EQUIPSCAN_MODEL="$MODEL"
export EQUIPSCAN_SECRET_KEY="$("$PY" -c 'import secrets; print(secrets.token_urlsafe(32))')"
if [ -d "$PHOTOS" ]; then
  export EQUIPSCAN_DEMO_PHOTOS="$PHOTOS"
else
  echo "Sample photos not found at $PHOTOS; the demo runs without them." >&2
fi

mkdir -p data
rm -f data/demo.db
"$PY" -m backend.manage seed > /dev/null
ADMIN_PASSWORD="$("$PY" -c 'import secrets; print(secrets.token_urlsafe(12))')"
EQUIPSCAN_ADMIN_PASSWORD="$ADMIN_PASSWORD" "$PY" -m backend.manage create-admin demo > /dev/null

echo
echo "  EquipScan demo"
echo "  -------------------------------------------------------------"
echo "  On this computer:   http://localhost:$PORT/"
# the address of the network card that reaches the internet, not Docker or virtual machine bridges
LAN_IP="$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{for (i = 1; i < NF; i++) if ($i == "src") print $(i + 1)}')"
if [ -n "$LAN_IP" ]; then
  echo "  On a phone (Wi-Fi): http://$LAN_IP:$PORT/   (phone and computer on the same Wi-Fi)"
fi
echo "  API docs and admin: http://localhost:$PORT/docs"
echo "  Admin login:        demo / $ADMIN_PASSWORD   (new password at every start)"
echo "  Model:              $MODEL"
echo "  Stop with Ctrl+C."
echo

exec .venv/bin/uvicorn backend.app:app --host 0.0.0.0 --port "$PORT"
