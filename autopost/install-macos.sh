#!/bin/bash
#
# Устанавливает автопостинг как launchd-задачу на macOS.
# Запусти один раз:  bash autopost/install-macos.sh
#
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLIST_SRC="$DIR/autopost/com.cadre.autopost.plist"
PLIST_DST="$HOME/Library/LaunchAgents/com.cadre.autopost.plist"

chmod +x "$DIR/autopost/generate.sh"

# подставляем реальный путь проекта вместо __DIR__
sed "s|__DIR__|$DIR|g" "$PLIST_SRC" > "$PLIST_DST"

# перезагружаем задачу
launchctl unload "$PLIST_DST" 2>/dev/null || true
launchctl load "$PLIST_DST"

echo "✅ Автопостинг установлен."
echo "   Расписание: вторник и пятница, 10:00 (см. plist, можно менять)."
echo "   Проверить:  launchctl list | grep cadre"
echo "   Тест сейчас: bash autopost/generate.sh"
echo "   Снять:      launchctl unload \"$PLIST_DST\" && rm \"$PLIST_DST\""
