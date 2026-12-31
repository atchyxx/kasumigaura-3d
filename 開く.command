#!/bin/bash
# ダブルクリックでThree.js版を開きます。終わったらこの窓を閉じてください。
cd "$(dirname "$0")/web" || exit 1
PORT=8767
(sleep 1; open "http://localhost:$PORT/") &
exec python3 -m http.server $PORT --bind 127.0.0.1
