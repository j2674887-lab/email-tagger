#!/usr/bin/env bash
# release.sh — przygotowanie release
set -euo pipefail

VERSION="${1:-}"
if [ -z "$VERSION" ]; then
    echo "Użycie: ./scripts/release.sh v0.2.0"
    exit 1
fi

echo "== Release $VERSION =="

# 1. Uruchom testy
echo "🧪 Testy..."
python -m pytest tests/ -v --tb=short

# 2. Sprawdź typy
echo "🔍 Typy..."
python -m mypy src/email_tagger/

# 3. Lint
echo "🧹 Lint..."
python -m ruff check src/email_tagger/

# 4. Zbuduj pakiet
echo "📦 Build..."
python -m build

# 5. Tag (opcjonalnie)
echo "🏷️  Tag: git tag -a $VERSION -m 'Release $VERSION'"

echo "✅ Gotowe! Pliki w dist/"
