set -eu
mkdir -p ~/drive
cd ~/drive
python3 -m venv env
. env/bin/activate
pip install -q playwright
case $1 in
otter) pip install -q otterwiki==2.28.2 gunicorn ;;
silver) curl -fsSL https://github.com/silverbulletmd/silverbullet/releases/download/2.12.1/silverbullet-server-linux-x86_64.zip -o sb.zip; unzip -o sb.zip; chmod +x silverbullet ;;
tiddly) npm install tiddlywiki@5.4.1 --no-audit --no-fund ;;
esac
sudo env/bin/playwright install-deps chromium
playwright install chromium --only-shell >/tmp/pwlog
python -c 'from playwright.sync_api import sync_playwright; p=sync_playwright().start();p.chromium.launch().close()'
