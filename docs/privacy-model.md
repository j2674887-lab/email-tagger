# Model prywatności email-tagger

## Zasady

1. **Dane wrażliwe nie opuszczają maszyny bez zgody użytkownika**
2. **Użytkownik kontroluje które pola idą do API** (profil prywatności)
3. **PII są maskowane przed wysłaniem** — chyba że profil enterprise wyraźnie zezwala
4. **Każdy run wymaga potwierdzenia** — chyba że `--yes`

## Profile

| Profil | Email | Inne PII | Zgoda | Użycie |
|--------|-------|----------|-------|--------|
| strict-local | hash | maskowane | nie | lokalny model |
| cloud-minimized | hash | maskowane | tak | OpenAI (domyślny) |
| enterprise | czysty | maskowane | tak | OpenAI z umową DPA |

## Co NIGDY nie jest wysyłane

- Numery PESEL, NIP, REGON
- Numery kart kredytowych, kont bankowych
- Telefony (chyba że w profilu enterprise i jawnie w --fields)

## Logi

Logi aplikacji nie zawierają surowych danych kontaktowych.
Błędy API są logowane bez pełnego payloadu (obcięte do 100 znaków).
