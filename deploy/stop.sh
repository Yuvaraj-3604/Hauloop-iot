#!/usr/bin/env bash
pkill -f "$HOME/hauloop-iot/backend/main.py" && echo "stopped" || echo "not running"
