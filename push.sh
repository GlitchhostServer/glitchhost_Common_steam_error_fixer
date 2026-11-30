#!/usr/bin/env bash
# Committet alle Änderungen, holt zuerst den Versions-Commit des GitHub-Bots
# (version.yml) und pusht dann.
#
#   ./push.sh "Commit-Nachricht"
#   ./push.sh                      (fragt nach der Nachricht)
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

branch="$(git branch --show-current)"
[ -n "$branch" ] || { echo "Fehler: kein Branch ausgecheckt." >&2; exit 1; }

git add -A
if git diff --cached --quiet; then
  echo "==> Keine neuen Änderungen zum Committen."
else
  msg="${*:-}"
  if [ -z "$msg" ]; then
    read -r -p "Commit-Nachricht: " msg
  fi
  [ -n "$msg" ] || { echo "Abbruch: keine Commit-Nachricht." >&2; exit 1; }
  git commit -m "$msg"
fi

# Der Workflow erhöht die Version per Bot-Commit -> vorher einsammeln
if git ls-remote --exit-code --heads origin "$branch" >/dev/null 2>&1; then
  echo "==> Hole Änderungen von origin/$branch …"
  git pull --rebase origin "$branch" || {
    echo "Fehler: Rebase-Konflikt. Konflikte lösen, dann 'git rebase --continue' und ./push.sh erneut." >&2
    exit 1
  }
fi

echo "==> Push nach origin/$branch …"
git push -u origin "$branch"
echo "==> Fertig."
