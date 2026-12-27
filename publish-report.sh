#!/bin/bash
set -eu
org=${FLY_ORG:-personal}
cat current.html | fly sprites exec -o "$org" -s td-tiddly --stdin -- bash -ec 'mkdir -p scorecard; cat >scorecard/index.html'
fly sprites services register -o "$org" td-tiddly report --cwd /home/sprite/scorecard --port 8181 --restart always -- python3 -m http.server 8181
fly sprites config update -o "$org" td-tiddly --private-service report
fly sprites services start -o "$org" td-tiddly report
fly sprites services status -o "$org" td-tiddly report
