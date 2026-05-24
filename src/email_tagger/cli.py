"""
email_tagger.cli — Interfejs CLI dla email-tagger.

Używa biblioteki 'rich' dla ładnego terminala i 'argparse' dla CLI.

Komendy:
  classify    Główna komenda — tagowanie kontaktów
  validate    Sprawdza CSV i konfig bez wysyłania do API
  sample      Test na małej próbce przed pełnym runem
  estimate    Szacuje koszt bez wykonywania
  cache       Zarządzanie cache (stats, clear)

Użycie:
  email-tagger classify -i kontakty.csv -o otagowane.csv
  email-tagger validate -i kontakty.csv
  email-tagger sample -i kontakty.csv --size 5
  email-tagger estimate -i kontakty.csv --privacy cloud-minimized
  email-tagger cache stats
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table

from email_tagger.cache import ClassificationCache
from email_tagger.checkpoint import Checkpoint
from email_tagger.classifiers.contact_classifier import ContactClassifier
from email_tagger.cost_estimator import oszacuj_koszt
from email_tagger.io.artifacts import generuj_artefakty
from email_tagger.io.readers import wczytaj_csv
from email_tagger.metrics import RunMetrics
from email_tagger.privacy.policies import opis_profilu
from email_tagger.providers.factory import stworz_provider
from email_tagger.types import ArtifactPaths, PrivacyProfile

console = Console()
logger = logging.getLogger(__name__)


def _ustaw_logowanie(debug: bool = False) -> None:
    """Konfiguruje logowanie — w produkcie ciche, w debug verbose."""
    poziom = logging.DEBUG if debug else logging.WARNING
    logging.basicConfig(
        level=poziom,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


# =========================================================================
# WALIDACJA WEJŚCIA
# =========================================================================


def _waliduj_csv(sciezka: Path) -> int:
    """Waliduje plik CSV — zwraca liczbę wierszy lub kończy program."""
    try:
        df, ostrzezenia = wczytaj_csv(sciezka)
    except (FileNotFoundError, ValueError) as e:
        console.print(f"[red]❌ {e}[/red]")
        sys.exit(1)

    if ostrzezenia:
        for o in ostrzezenia:
            console.print(f"[yellow]⚠️  {o}[/yellow]")

    console.print(f"[green]✅ Plik poprawny: {len(df)} kontaktów[/green]")
    return len(df)


# =========================================================================
# PODGLĄD KONTAKTÓW
# =========================================================================


def _pokaz_podglad(df, liczba: int = 3) -> None:
    """Pokazuje podgląd pierwszych N kontaktów."""
    console.print("\n[bold]📋 Podgląd danych (pierwsze {}):[/bold]".format(liczba))
    tabela = Table(show_header=True, header_style="bold cyan")
    for kolumna in df.columns[:8]:  # max 8 kolumn w podglądzie
        tabela.add_column(kolumna[:15], max_width=25)
    for _, wiersz in df.head(liczba).iterrows():
        tabela.add_row(*[str(w)[:25] for w in wiersz[:8]])
    console.print(tabela)


# =========================================================================
# PROFIL PRYWATNOŚCI
# =========================================================================


def _pokaz_profil(profil: PrivacyProfile) -> None:
    """Wyświetla informacje o profilu prywatności."""
    opis = opis_profilu(profil)
    console.print(Panel(opis, title=f"🔒 Profil: {profil}", border_style="blue"))


# =========================================================================
# GŁÓWNA KOMENDA: CLASSIFY
# =========================================================================


def komenda_classify(args: argparse.Namespace) -> None:
    """
    Główna komenda: wczytuje CSV, klasyfikuje batchami, zapisuje wynik.

    Obsługuje: --validate-only, --sample, --dry-run, --resume, --budzet
    """
    sciezka_in = Path(args.input)
    sciezka_out = Path(args.output)
    batch_size = args.batch or 10
    model = args.model or "gpt-4o-mini"
    provider_name = args.provider or "openai"
    profil: PrivacyProfile = args.privacy or "cloud-minimized"
    debug = args.debug or False
    budzet_max = args.budzet or 0.0

    _ustaw_logowanie(debug)

    console.print(
        Panel.fit(
            "[bold]🧠 email-tagger v0.2.0[/bold]\nAI Contact Classifier — enterprise-grade",
            border_style="cyan",
        )
    )

    # --- Krok 1: Wczytaj i waliduj CSV ---
    try:
        df, ostrzezenia = wczytaj_csv(sciezka_in)
    except (FileNotFoundError, ValueError) as e:
        console.print(f"[red]❌ {e}[/red]")
        sys.exit(1)

    for o in ostrzezenia:
        console.print(f"[yellow]⚠️  {o}[/yellow]")

    _pokaz_podglad(df)
    _pokaz_profil(profil)

    # --- Krok 2: Init providera i cache ---
    console.print(f"\n[bold]🚀 Inicjalizacja providera:[/bold] {provider_name}/{model}")
    try:
        provider = stworz_provider(provider_name, model, profil)
    except (ImportError, ValueError) as e:
        console.print(f"[red]❌ {e}[/red]")
        sys.exit(1)

    cache = ClassificationCache() if not args.no_cache else None
    classifier = ContactClassifier(provider, profil, cache)
    checkpoint = Checkpoint(Path(args.output + ".checkpoint.json"))

    # --- Krok 3: Sprawdź czy jest checkpoint do wznowienia ---
    start_indeks = 0
    if args.resume and checkpoint.czy_istnieje:
        dane = checkpoint.wczytaj()
        if dane:
            start_indeks = dane.get("indeks", 0) + 1
            console.print(f"[yellow]⏩ Wznawianie od indeksu {start_indeks}[/yellow]")

    # --- Krok 4: Estymacja kosztu ---
    estymata = oszacuj_koszt(provider, len(df) - start_indeks, batch_size)
    console.print(
        Panel(
            f"Szacowany koszt: [bold]${estymata.estimated_cost_usd:.6f}[/bold]\n"
            f"Tokeny input: ~{estymata.estimated_input_tokens:,}"
            f" | output: ~{estymata.estimated_output_tokens:,}\n"
            f"Batchy: {estymata.estimated_batches} (po {batch_size})",
            title="💰 Kosztorys",
            border_style="green",
        )
    )

    # --- Krok 5: Budżet ---
    if budzet_max > 0 and estymata.estimated_cost_usd > budzet_max:
        console.print(
            f"[red]❌ Szacowany koszt (${estymata.estimated_cost_usd:.4f}) przekracza limit (${budzet_max:.2f})[/red]"
        )
        sys.exit(1)

    # --- Krok 6: Potwierdzenie ---
    if not args.yes:
        console.print("\n[bold]⚠️  Czy chcesz kontynuować?[/bold]")
        console.print(f"   Wysyłamy dane do [cyan]{provider_name}/{model}[/cyan]")
        console.print(f"   Profil prywatności: [blue]{profil}[/blue]")
        odp = input("   Wpisz 'tak': ").strip().lower()
        if odp != "tak":
            console.print("[red]Anulowano[/red]")
            sys.exit(0)

    # --- Krok 7: Przetwarzanie batchami ---
    console.print("\n[bold]📊 Przetwarzanie...[/bold]")

    kontakty = df.to_dict("records")
    metrics = RunMetrics(
        total_records=len(kontakty),
        model=model,
        privacy_profile=profil,
    )
    metrics.rozpocznij()
    bledy: list[dict] = []

    # Przygotuj kolumny wynikowe
    df["tag_branza"] = "nieznane"
    df["tag_rola"] = "nieznane"
    df["tag_intencja"] = "nieznane"
    df["tag_pewnosc"] = 0.0

    progress = Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeElapsedColumn(),
        console=console,
    )

    with progress:
        zadanie = progress.add_task("[cyan]Tagowanie kontaktów...", total=len(kontakty) - start_indeks)

        for idx in range(start_indeks, len(kontakty)):
            kontakt = kontakty[idx]
            email = kontakt.get("email", "")

            try:
                wynik = classifier.klasyfikuj(kontakt)

                df.at[idx, "tag_branza"] = wynik.tag_branza
                df.at[idx, "tag_rola"] = wynik.tag_rola
                df.at[idx, "tag_intencja"] = wynik.tag_intencja
                df.at[idx, "tag_pewnosc"] = wynik.tag_pewnosc

                if wynik.status == "error":
                    metrics.dodaj_blad()
                    bledy.append({"email": email, "blad": wynik.blad})
                else:
                    metrics.dodaj_wynik(
                        {
                            "tag_branza": wynik.tag_branza,
                            "tag_rola": wynik.tag_rola,
                            "tag_intencja": wynik.tag_intencja,
                        }
                    )

            except Exception as e:
                metrics.dodaj_blad()
                bledy.append({"email": email, "blad": str(e)[:200]})

            # Checkpoint co batch
            if (idx + 1) % batch_size == 0:
                checkpoint.zapisz(
                    idx,
                    len(kontakty),
                    model=model,
                    privacy=profil,
                )

            progress.update(zadanie, advance=1)

    metrics.zakoncz()

    # Usuń checkpoint po sukcesie
    if not args.keep_checkpoint:
        checkpoint.usun()

    # --- Krok 8: Generuj artefakty ---
    sciezki = ArtifactPaths(
        output_csv=sciezka_out,
        run_report=sciezka_out.with_suffix(".report.json"),
        errors_csv=sciezka_out.with_suffix(".errors.csv"),
        checkpoint=sciezka_out.with_suffix(".checkpoint.json"),
        metrics_json=sciezka_out.with_suffix(".metrics.json"),
    )

    generuj_artefakty(df, bledy, metrics, sciezki)

    # --- Krok 9: Podsumowanie ---
    console.print("\n[bold green]✅ Przetwarzanie zakończone![/bold green]")
    tabela = Table(show_header=False, border_style="green")
    tabela.add_column("Metryka", style="cyan")
    tabela.add_column("Wartość", style="white")
    tabela.add_row("Przetworzono", f"{metrics.processed}")
    tabela.add_row("Błędy", f"{metrics.errors}" if metrics.errors else "[green]0[/green]")
    tabela.add_row("Cache HIT", f"{metrics.cache_hits}" if metrics.cache_hits else "0")
    tabela.add_row("Koszt API", f"${metrics.total_cost_usd:.6f}")
    tabela.add_row("Czas", f"{metrics.duration_seconds:.1f}s")
    tabela.add_row("Wynik", str(sciezki.output_csv))
    tabela.add_row("Raport", str(sciezki.run_report))
    console.print(tabela)


# =========================================================================
# POZOSTAŁE KOMENDY
# =========================================================================


def komenda_validate(args: argparse.Namespace) -> None:
    """Sprawdza poprawność CSV bez wysyłania do API."""
    sciezka = Path(args.input)
    liczba = _waliduj_csv(sciezka)
    console.print(f"[green]✅ Plik gotowy do przetworzenia ({liczba} kontaktów)[/green]")


def komenda_sample(args: argparse.Namespace) -> None:
    """Testuje klasyfikację na małej próbce."""
    sciezka = Path(args.input)
    size = args.size or 5
    model = args.model or "gpt-4o-mini"
    profil: PrivacyProfile = args.privacy or "cloud-minimized"

    try:
        df, _ = wczytaj_csv(sciezka)
    except (FileNotFoundError, ValueError) as e:
        console.print(f"[red]❌ {e}[/red]")
        sys.exit(1)

    probka = df.head(size)
    _pokaz_podglad(probka, size)

    provider = stworz_provider("openai", model, profil)
    classifier = ContactClassifier(provider, profil)

    console.print(f"\n[bold]🧪 Testowanie na {size} kontaktach...[/bold]")

    for idx, kontakt in enumerate(probka.to_dict("records")):
        console.print(f"\n[cyan]{idx + 1}. {kontakt.get('email', '?')}[/cyan]")
        wynik = classifier.klasyfikuj(kontakt)
        console.print(
            f"   Branża: [green]{wynik.tag_branza}[/green] "
            f"| Rola: [blue]{wynik.tag_rola}[/blue] "
            f"| Intencja: [yellow]{wynik.tag_intencja}[/yellow] "
            f"| Pewność: {wynik.tag_pewnosc:.2f}"
        )
        if wynik.status == "error":
            console.print(f"   [red]Błąd: {wynik.blad}[/red]")


def komenda_estimate(args: argparse.Namespace) -> None:
    """Szacuje koszt bez wykonywania."""
    sciezka = Path(args.input)
    model = args.model or "gpt-4o-mini"
    profil: PrivacyProfile = args.privacy or "cloud-minimized"
    batch_size = args.batch or 10

    liczba = _waliduj_csv(sciezka)
    provider = stworz_provider("openai", model, profil)
    estymata = oszacuj_koszt(provider, liczba, batch_size)

    console.print(
        Panel(
            f"Kontakty: {estymata.total_records}\n"
            f"Model: {estymata.model}\n"
            f"Tokeny input: ~{estymata.estimated_input_tokens:,}\n"
            f"Tokeny output: ~{estymata.estimated_output_tokens:,}\n"
            f"Batchy: {estymata.estimated_batches} (po {batch_size})\n"
            f"[bold]Szacowany koszt: ${estymata.estimated_cost_usd:.6f}[/bold]",
            title="💰 Kosztorys",
            border_style="green",
        )
    )


def komenda_cache(args: argparse.Namespace) -> None:
    """Zarządzanie cache."""
    cache = ClassificationCache()

    if args.cache_action == "stats":
        stats = cache.statystyki()
        console.print(
            Panel(
                f"Ścieżka: {stats['sciezka']}\nWpisy: {stats['wpisy']}\nRozmiar: {stats['rozmiar_mb']} MB",
                title="📦 Cache stats",
                border_style="blue",
            )
        )
    elif args.cache_action == "clear":
        cache.czysc_stare(dni=0)  # usuwa wszystko
        console.print("[green]✅ Cache wyczyszczony[/green]")


# =========================================================================
# PARSER ARGUMENTÓW
# =========================================================================


def _build_parser() -> argparse.ArgumentParser:
    """Buduje parser argumentów CLI z subkomendami."""
    parser = argparse.ArgumentParser(
        prog="email-tagger",
        description="🧠 AI Email Contact Tagger — enterprise-grade klasyfikacja kontaktów",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Przykłady:
  email-tagger classify -i kontakty.csv -o otagowane.csv
  email-tagger classify -i kontakty.csv -o out.csv --privacy strict-local --budzet 0.50
  email-tagger classify -i kontakty.csv -o out.csv --provider openai --model gpt-4o-mini --batch 20
  email-tagger validate -i kontakty.csv
  email-tagger sample -i kontakty.csv --size 10
  email-tagger estimate -i kontakty.csv --privacy cloud-minimized
  email-tagger cache stats
        """,
    )
    parser.add_argument("--debug", action="store_true", help="Włącz logowanie debug")

    sub = parser.add_subparsers(dest="command", required=True)

    # --- classify ---
    p_classify = sub.add_parser("classify", help="Główna komenda — tagowanie kontaktów")
    p_classify.add_argument("-i", "--input", required=True, help="Ścieżka do CSV")
    p_classify.add_argument("-o", "--output", required=True, help="Ścieżka wyjściowa CSV")
    p_classify.add_argument("-b", "--batch", type=int, default=10, help="Rozmiar batcha")
    p_classify.add_argument("-m", "--model", default="gpt-4o-mini", help="Model AI")
    p_classify.add_argument(
        "--provider",
        default="openai",
        choices=["openai", "local"],
        help="Provider AI",
    )
    p_classify.add_argument(
        "--privacy",
        default="cloud-minimized",
        choices=["strict-local", "cloud-minimized", "enterprise"],
        help="Profil prywatności",
    )
    p_classify.add_argument(
        "--budzet",
        type=float,
        default=0.0,
        help="Max koszt w USD (0 = brak limitu)",
    )
    p_classify.add_argument("--resume", action="store_true", help="Wznów przerwany run")
    p_classify.add_argument("--no-cache", action="store_true", help="Wyłącz cache")
    p_classify.add_argument(
        "--keep-checkpoint",
        action="store_true",
        help="Nie usuwaj checkpointu po sukcesie",
    )
    p_classify.add_argument("-y", "--yes", action="store_true", help="Automatycznie potwierdź")

    # --- validate ---
    p_val = sub.add_parser("validate", help="Sprawdź CSV bez wysyłania do API")
    p_val.add_argument("-i", "--input", required=True, help="Ścieżka do CSV")

    # --- sample ---
    p_samp = sub.add_parser("sample", help="Test na małej próbce")
    p_samp.add_argument("-i", "--input", required=True, help="Ścieżka do CSV")
    p_samp.add_argument("--size", type=int, default=5, help="Liczba kontaktów do testu")
    p_samp.add_argument("-m", "--model", default="gpt-4o-mini", help="Model AI")
    p_samp.add_argument(
        "--privacy",
        default="cloud-minimized",
        choices=["strict-local", "cloud-minimized", "enterprise"],
        help="Profil prywatności",
    )

    # --- estimate ---
    p_est = sub.add_parser("estimate", help="Szacuj koszt bez wykonywania")
    p_est.add_argument("-i", "--input", required=True, help="Ścieżka do CSV")
    p_est.add_argument("-m", "--model", default="gpt-4o-mini", help="Model AI")
    p_est.add_argument(
        "--privacy",
        default="cloud-minimized",
        choices=["strict-local", "cloud-minimized", "enterprise"],
        help="Profil prywatności",
    )
    p_est.add_argument("-b", "--batch", type=int, default=10, help="Rozmiar batcha")

    # --- cache ---
    p_cache = sub.add_parser("cache", help="Zarządzanie cache")
    p_cache.add_argument("cache_action", choices=["stats", "clear"], help="Akcja na cache")

    return parser


# =========================================================================
# ENTRYPOINT
# =========================================================================


def app() -> None:
    """Główny entrypoint CLI."""
    parser = _build_parser()
    args = parser.parse_args()

    # Mapowanie komend na funkcje
    komendy = {
        "classify": komenda_classify,
        "validate": komenda_validate,
        "sample": komenda_sample,
        "estimate": komenda_estimate,
        "cache": komenda_cache,
    }

    fn = komendy.get(args.command)
    if fn:
        fn(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    app()
