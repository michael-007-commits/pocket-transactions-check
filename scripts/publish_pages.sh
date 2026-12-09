#!/usr/bin/env bash
# Публікує вміст web/ у гілку gh-pages, з якої GitHub Pages віддає сайт.
# Запуск з кореня репозиторію: bash scripts/publish_pages.sh
# Гілка gh-pages перезаписується повністю: правки роби в web/, а не в gh-pages.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REMOTE="$(git -C "$ROOT" remote get-url origin)"
SHA="$(git -C "$ROOT" rev-parse --short HEAD)"

if [ -n "$(git -C "$ROOT" status --porcelain -- web)" ]; then
  echo "Є незакомічені зміни в web/. Закомітьте їх на main, потім запустіть скрипт знову." >&2
  exit 1
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cp -R "$ROOT/web/." "$TMP/"
touch "$TMP/.nojekyll"
cd "$TMP"
git init -q -b gh-pages
git add -A
git -c user.name="pages-publish" -c user.email="pages-publish@localhost" \
  commit -q -m "Публікація web/ з main@$SHA"
git remote add origin "$REMOTE"
git push -q -f origin gh-pages
echo "Опубліковано web/ з main@$SHA у гілку gh-pages."
