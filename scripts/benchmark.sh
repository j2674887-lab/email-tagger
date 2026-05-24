#!/usr/bin/env bash
# benchmark.sh — mierzy wydajność na zbiorze testowym
set -euo pipefail

echo "== Benchmark email-tagger =="
echo ""

# Generuj 100 przykładowych kontaktów
echo "Generowanie 100 kontaktów testowych..."
{
    echo "email,name,company,position,notes"
    for i in $(seq 1 100); do
        echo "kontakt${i}@firma${i}.pl,Kontakt ${i},Firma ${i},CEO,Notatka o firmie ${i}"
    done
} > /tmp/benchmark_100.csv

echo "📊 Benchmark na 100 kontaktach:"
time email-tagger estimate -i /tmp/benchmark_100.csv --batch 10

echo ""
echo "🧪 Test na próbce 5:"
time email-tagger sample -i /tmp/benchmark_100.csv --size 5 --privacy cloud-minimized 2>&1 || echo "(wymaga klucza API)"

rm -f /tmp/benchmark_100.csv
