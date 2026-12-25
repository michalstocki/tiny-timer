# Wersja ATtiny85

Od podziału firmware są dwie niezależne wersje, każda z własnymi źródłami i `Makefile`:

| | ATtiny13A | ATtiny85 |
| --- | --- | --- |
| Katalog | `firmware/attiny13a/` | `firmware/attiny85/` |
| Gotowe pliki | `dist/attiny13a/` | `dist/attiny85/` |
| Funkcje | minutnik (bez zmian) | zegar, minutnik, ramka postępu po obrysie okna, gładkie cyfry |
| Flash (`timer`) | 1012 z 1024 B | 3394 z 8192 B |
| RAM statyczny | 5 z 64 B | 46 z 512 B |
| Zegar | 9,6 MHz | 8 MHz |
| Dalszy rozwój | zamknięta | [plan aktualizacji](attiny85-plan.md): etapy 1–5 wdrożone, zostały pomiary prądu i dokładności |

Flagi `FEATURE_BAR`, `FEATURE_BELL` i `AUTO_SLEEP_S` już nie istnieją. Na ATtiny13A te funkcje się nie mieszczą (odpowiednio 1318, 1110 i 1038 B), więc ich kod usunięto. Warianty ATtiny25 i ATtiny45 też usunięto.

## Obsługa

1. Po włożeniu baterii miga godzina (12:00). „+” i „−” ją zmieniają, „run” przechodzi do minut, drugie „run” zatwierdza. Sekundy ruszają wtedy od zera.
2. Zegar pokazuje godzinę, a dwukropek jest na zmianę sekundę widoczny i sekundę zgaszony.
3. „run” otwiera minutnik: 2:00 i pełna ramka. „+” i „−” zmieniają czas (1:00–60:00), „run” rusza. Bez naciśnięcia przez 15 s wraca zegar.
4. „run” w trakcie odliczania zatrzymuje je i wraca do 2:00.
5. Po odliczeniu gra melodia i widać 0:00, potem wraca zegar.
6. „+” i „−” naraz w trybie zegara otwierają ustawianie, począwszy od bieżącej godziny. Jeśli nic się nie dzieje, przytrzymaj oba przez 1,5 s.

7. Po 30 s bez naciśnięcia zegar przygasa. Dowolny przycisk przywraca pełną jasność i od razu działa normalnie. Minutnik i ustawianie nie przygasają.
8. Przytrzymanie „run” przez 2 s gasi ekran, a czas biegnie dalej. „run” tylko go zapala; „+” i „−” przy zgaszonym ekranie nie działają. Podczas ustawiania godziny ekranu nie da się zgasić.
9. Odliczanie przy zgaszonym ekranie trwa dalej, a sygnał sam zapala ekran.

## Programowanie

Wyprowadzenia, okablowanie i gniazdo programatora są takie same jak dla ATtiny13A ([programowanie.md](programowanie.md)). Inne są sygnatura i fuse'y:

```bash
cd firmware/attiny85
make                                    # buduje do build/
make sig   PORT=/dev/cu.usbmodemXXXX    # oczekiwana sygnatura 0x1e930b
make fuses PORT=/dev/cu.usbmodemXXXX    # lfuse 0xE2: 8 MHz bez dzielnika (fabrycznie 0x62)
make flash PROG=timer PORT=...
```

Zanim wgrasz `timer`, sprawdź programem `test_display`, czy margines ramki jest równy z każdej strony okna. Obraz można przesunąć w poziomie o 1–5 pikseli, np. `make clean && make flash PROG=test_display X_SHIFT=2 PORT=...` (wartość ujemna: w lewo). Tę samą wartość podaj potem dla `timer`.

`hfuse` zostaje fabryczny (**0xDF**), `efuse` też (0xFF). RSTDISBL i DWEN nie zmieniać.

## Kalibracja

Procedura jak w [kalibracja.md](kalibracja.md), z jedną różnicą: `OSCCAL` ma tu 8 bitów (0–255), w dwóch zachodzących na siebie zakresach 0–127 i 128–255. Trzymaj się zakresu, w którym leży wartość fabryczna, bo przejście 127 → 128 zwalnia zegar.

### Drobna korekta czasu (`TIME_TRIM`)

`OSCCAL` działa skokami, więc resztę błędu usuwa poprawka programowa. Najpierw skalibruj `OSCCAL`, potem:

1. Ustaw zegar i zatwierdź go („run”) w chwili, gdy telefon pokazuje pełną minutę. Urządzenie ma pracować na baterii.
2. Po co najmniej dobie poczekaj na zmianę minuty na urządzeniu i odczytaj, ile sekund wskazuje wtedy telefon. To jest różnica.
3. Przelicz ją na dobę: **różnica [s] × 24 / liczba godzin**. Gdy urządzenie się **spóźnia**, wartość jest **dodatnia**, gdy się spieszy, ujemna.
4. Wgraj firmware z tą wartością, np. dla spóźnienia 45 s na dobę:

```bash
make clean && make flash PROG=timer TIME_TRIM=45 PORT=...
```

Jeśli używasz też `OSCCAL_VAL` lub `X_SHIFT`, podaj je w tym samym poleceniu. Przy kolejnym pomiarze dodaj nowy wynik do poprzedniej wartości. Dozwolony zakres to od −4000 do 4000.

Poprawka jest stała, więc nie usuwa wpływu temperatury i napięcia baterii.

## Jasność

Pełna jasność to `CONTRAST` (domyślnie `0x7F`), przygaszona to `DIM_CONTRAST` (domyślnie `0x01`). Jeśli przygaszony zegar jest za ciemny lub za jasny, zmień drugą wartość, np. `make clean && make flash PROG=timer DIM_CONTRAST=0x10 PORT=...`. Pomiar prądu opisują [testy odbiorcze](testy-odbiorcze.md).

## Weryfikacja

- Logika, czas, przyciski i dźwięk: `tools/sim/run.sh attiny85`.
- Obraz piksel po pikselu względem rysunku: `python3 tools/test_ui85.py`.
- Tablice cyfr i ramki generuje `python3 tools/gen_ui85.py` z kształtów w `tools/preview_ui85.py`.
- Korekta czasu: `TIME_TRIM=300 tools/sim/run.sh attiny85` symuluje całą dobę (uruchamia się też razem z obiema wersjami).
- Na sprzęcie użytkownik sprawdził etapy 1–4 (testy A1–A7). Etap 5 **nie był jeszcze sprawdzony**.
