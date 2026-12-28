#!/bin/bash
set -euo pipefail
org=${FLY_ORG:-personal}
test -s current.html
(cd partners && npm ci --ignore-scripts --no-audit --no-fund && node_modules/.bin/esbuild ui.js --bundle --minify --outfile=bundle.js)
tar czf - current.html partners/server.py partners/bundle.js | fly sprites exec -o "$org" -s td-tiddly --stdin -- bash -ec '
mkdir -p scorecard-v2; cd scorecard-v2; tar xzf -
uv pip install --python /home/sprite/drive/ai-env/bin/python "PyJWT[crypto]>=2.12,<3"
/home/sprite/drive/ai-env/bin/python -c "import json;from pathlib import Path; assert json.loads(Path(\"current.html\").read_text().split(\"const D=\",1)[1].split(\",\u0024=s=>\",1)[0])[\"apps\"]"
mv current.html index.html'
if [[ -n ${WORKOS_CLIENT_ID:-} ]]; then
 [[ "$WORKOS_CLIENT_ID" =~ ^client_[a-zA-Z0-9]+$ ]]
 printf '%s' "$WORKOS_CLIENT_ID" | fly sprites exec -o "$org" -s td-tiddly --stdin -- bash -ec 'cat >scorecard-v2/client_id'
fi
fly sprites config update -o "$org" td-tiddly --private-service report
fly sprites services register -o "$org" td-tiddly report --cwd /home/sprite/scorecard-v2 --port 8181 --restart always --env WORKOS_STAGING="${WORKOS_STAGING:-1}" --env PINECONE_INDEX="${PINECONE_INDEX:-test-drive}" -- /home/sprite/drive/ai-env/bin/python partners/server.py
fly sprites services restart -o "$org" td-tiddly report
fly sprites services status -o "$org" td-tiddly report
