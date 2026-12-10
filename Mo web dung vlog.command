#!/bin/zsh
# Bấm đúp để mở web dựng vlog trên máy này.
cd "$(dirname "$0")"
(sleep 1.5 && open http://localhost:3458) &
exec python3 may_chu.py
