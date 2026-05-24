#!/usr/bin/env bash
# demo_run.sh — szybki demo dla użytkownika
set -euo pipefail

echo "== email-tagger DEMO =="
echo ""

# Generuj przykładowy CSV
cat > /tmp/contacts_demo.csv << 'CSV'
email,name,company,position
jan@example.com,Jan Kowalski,Acme Corp,CEO
anna@test.pl,Anna Nowak,SoftDev S.A.,CTO
biuro@firma.pl,,Firma XYZ,Office Manager
CSV

echo "📄 Przykładowy CSV:"
cat /tmp/contacts_demo.csv
echo ""

echo "📊 Walidacja pliku:"
email-tagger validate -i /tmp/contacts_demo.csv
echo ""

echo "📈 Estymacja kosztów:"
email-tagger estimate -i /tmp/contacts_demo.csv --privacy cloud-minimized
echo ""

echo "🧪 Test na próbce (wymaga OPENAI_API_KEY):"
echo "   email-tagger sample -i /tmp/contacts_demo.csv --size 3"
echo ""

echo "🏁 Pełny run:"
echo "   email-tagger classify -i kontakty.csv -o otagowane.csv"
echo "   email-tagger classify -i kontakty.csv -o out.csv --privacy strict-local --budzet 0.50"
echo "   email-tagger classify -i kontakty.csv -o out.csv --resume"
