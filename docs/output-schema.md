# Schema wyjściowy — output-schema.md

## Kolumny wynikowego CSV

| Kolumna | Typ | Opis |
|---------|-----|------|
| email | string | Adres email (oryginalny lub hash) |
| first_name | string? | Imię |
| last_name | string? | Nazwisko |
| name | string? | Pełna nazwa |
| company | string? | Firma |
| position | string? | Stanowisko |
| ... | ... | wszystkie oryginalne kolumny |
| **tag_branza** | string | Branża: e-commerce, saas, fintech, ... |
| **tag_rola** | string | Rola: founder, c_level, dyrektor, ... |
| **tag_intencja** | string | Intencja: potencjalny_klient, partner, ... |
| **tag_pewnosc** | float | Pewność klasyfikacji 0.0-1.0 |

## JSON Schema (prompts/contact_tagging.v1.schema.json)

```json
{
  "type": "object",
  "properties": {
    "branza": { "type": "string", "enum": ["saas", "e-commerce", ...] },
    "rola": { "type": "string", "enum": ["founder", "c_level", ...] },
    "intencja": { "type": "string", "enum": ["potencjalny_klient", ...] },
    "pewnosc": { "type": "number", "minimum": 0, "maximum": 1 }
  },
  "required": ["branza", "rola", "intencja", "pewnosc"]
}
```

## Kody błędów

| status | Znaczenie |
|--------|-----------|
| ok | Kontakt został poprawnie otagowany |
| error | Błąd API — tagi ustawione na "nieznane" |
| skipped | Pominięto (pusty email, brak danych po redakcji PII) |
