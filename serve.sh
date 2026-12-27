set -eu
cd /home/sprite/drive
case "$1" in
silver) exec ./silverbullet --single -L 0.0.0.0 -p 8080 "$PWD/$2/space";;
otter) export REPOSITORY="$PWD/$2/space" SECRET_KEY="$(cat "$2/key")" SQLALCHEMY_DATABASE_URI="sqlite:///$PWD/$2/db.sqlite" DISABLE_REGISTRATION=true; exec env/bin/gunicorn --bind 0.0.0.0:8080 otterwiki.server:app;;
tiddly) exec node_modules/.bin/tiddlywiki "$2/space" --listen host=0.0.0.0 port=8080;;
esac
