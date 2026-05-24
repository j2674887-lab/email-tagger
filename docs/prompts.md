# Prompt design — kontakt tagging

Prompt systemowy znajduje się w:
- `prompts/contact_tagging.system.txt` — edytowalny plik tekstowy
- `src/email_tagger/providers/openai_provider.py` — wersja wbudowana

## Struktura prompta

```
System: Jesteś asystentem do klasyfikacji kontaktów biznesowych.
        [lista kategorii i zasad]

User:   Otaguj poniższy kontakt:
        Firma: Acme Corp
        Stanowisko: CEO
        Email (hash): a1b2c3d4e5f6...
```

## Jak edytować taksonomię

1. Otwórz `prompts/contact_tagging.system.txt`
2. Zmień listę branż/rol/intencji
3. Zaktualizuj enums w `src/email_tagger/models.py`
4. Zaktualizuj JSON Schema w `prompts/contact_tagging.v1.schema.json`

## Structured Outputs używają response_format={"type": "json_object"}

Wymusza na modelu odpowiedź w czystym JSON.
Output jest walidowany przez Pydantic `TagResult` przed zapisem.
