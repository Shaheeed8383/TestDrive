#!/usr/bin/env bash
set -euo pipefail
org=${FLY_ORG:-personal}
python3 build_demo.py
tar czf - showcase.py public/index.html public/demo.mp4 | fly sprites exec -o "$org" -s td-tiddly --stdin -- bash -ec 'mkdir -p tdshow && tar xzf - -C tdshow'
fly sprites services register -o "$org" td-tiddly showcase --port 8383 --cwd /home/sprite/tdshow/public --restart always -- python3 ../showcase.py
fly sprites config update -o "$org" td-tiddly --url-auth sprite --public-service showcase
fly sprites services restart -o "$org" td-tiddly showcase
fly sprites services status -o "$org" td-tiddly showcase
