#!/bin/bash
#
# CADRE autopost: генерирует одну новую статью, публикует и пушит на GitHub.
# Запускается вручную или по расписанию (launchd/cron — см. install-macos.sh).
#
# Требования: установленный Claude Code CLI (`claude`), git, python3.
#
set -euo pipefail

# корень проекта = на уровень выше этого скрипта
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$DIR"

LOG="autopost/autopost.log"
echo "===== $(date '+%Y-%m-%d %H:%M:%S') start =====" >> "$LOG"

# 1) сгенерировать черновик через Claude (веб-поиск + написание файла в drafts/)
#    Флаги headless-режима могут отличаться по версии CLI — при необходимости поправь.
claude -p "$(cat autopost/article-prompt.md)" \
  --permission-mode acceptEdits \
  --allowedTools "WebSearch" "Write" "Read" \
  >> "$LOG" 2>&1 || { echo "claude generation failed" >> "$LOG"; exit 1; }

# 2) отрендерить все новые черновики в статьи + обновить главную/архив/RSS
python3 publish.py >> "$LOG" 2>&1

# 3) если есть изменения — закоммитить и запушить (это и есть деплой на GitHub Pages)
if [[ -n "$(git status --porcelain)" ]]; then
  git add -A
  git commit -m "Auto-publish: $(date '+%Y-%m-%d')" >> "$LOG" 2>&1
  git push >> "$LOG" 2>&1
  echo "published & pushed" >> "$LOG"
else
  echo "nothing to publish" >> "$LOG"
fi

echo "===== done =====" >> "$LOG"
