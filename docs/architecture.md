# Architektura email-tagger

## Warstwy

```
┌──────────────┐
│     CLI      │  cli.py — argparse + rich
├──────────────┤
│   Pipeline   │  classifiers/contact_classifier.py
├──────────────┤
│  Classifier  │  logika biznesowa + Pydantic
├──────────────┤
│  Providers   │  base.py ← openai_provider.py / local_provider.py
├──────────────┤
│  Privacy     │  redactor → payload_builder → API
├──────────────┤
│     IO       │  readers.py / writers.py / artifacts.py
└──────────────┘
```

## Provider Abstraction

Każdy provider implementuje `BaseProvider`:
- `klasyfikuj(dane: str) -> TagResult`
- `koszt_estymowany(input: int, output: int) -> float`

Dzięki temu podmiana OpenAI na lokalny model = zmiana jednego argumentu CLI.

## Structured Outputs

Wszystkie odpowiedzi AI są walidowane przez Pydantic modele z `models.py`.
To eliminuje problem parsowania JSON-a i daje gwarancję typu na wyjściu.

## Privacy Layer

Zanim jakiekolwiek dane trafią do API:
1. Redaktor wycina/maskuje PII
2. Polityka sprawdza które pola mogą zostać wysłane
3. Email jest hashowany (oprócz profilu enterprise)
