# Operacje — email-tagger

## Instalacja

```bash
# Podstawowa (OpenAI)
pip install email-tagger

# Z wsparciem lokalnego modelu
pip install email-tagger[local]

# Wszystko + dev
pip install email-tagger[all,dev]
```

## Wymagania systemowe

- Python 3.10+
- Dla OpenAI API: klucz API w `OPENAI_API_KEY`
- Dla lokalnego modelu: plik GGUF + `llama-cpp-python`

## Pliki wyjściowe

Po każdym runie (przy domyślnych ustawieniach):

| Plik | Opis |
|------|------|
| `otagowane.csv` | Główny wynik — oryginalne dane + tagi |
| `otagowane.report.json` | Raport: czas, koszt, dystrybucja tagów |
| `otagowane.errors.csv` | Błędy: email, komunikat błędu |

## Cache

Wyniki są cache'owane w `~/.email-tagger/cache.db` (SQLite).
Cache ma TTL 30 dni. Można go wyczyścić:
```bash
email-tagger cache clear
```

## Checkpoint i Resume

Przy każdym batchu zapisywany jest checkpoint.
Po przerwaniu (Ctrl+C, crash):
```bash
email-tagger classify -i kontakty.csv -o otagowane.csv --resume
```

## Rozwiązywanie problemów

### "Brak klucza API"
```bash
export OPENAI_API_KEY=sk-proj-...
```

### "Brak biblioteki openai"
```bash
pip install email-tagger[openai]
```

### "Przekroczono limit kosztów"
Zwiększ `--budzet` lub zmniejsz liczbę kontaktów.
