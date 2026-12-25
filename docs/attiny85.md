# Wersja ATtiny85

Od podziału firmware są dwie niezależne wersje, każda z własnymi źródłami i `Makefile`:

| | ATtiny13A | ATtiny85 |
| --- | --- | --- |
| Katalog | `firmware/attiny13a/` | `firmware/attiny85/` |
| Gotowe pliki | `dist/attiny13a/` | `dist/attiny85/` |
| Funkcje | minutnik (bez zmian) | zegar, minutnik, ramka postępu po obrysie okna, gładkie cyfry |
| Flash (`timer`) | 1012 z 1024 B | 3124 z 8192 B |
| RAM statyczny | 5 z 64 B | 42 z 512 B |
| Zegar | 9,6 MHz | 8 MHz |
| Dalszy rozwój | zamknięta | [plan aktualizacji](attiny85-plan.md): etapy 1–4 wdrożone, został 5 |

Flagi `FEATURE_BAR`, `FEATURE_BELL` i `AUTO_SLEEP_S` już nie istnieją. Na ATtiny13A te funkcje się nie mieszczą (odpowiednio 1318, 1110 i 1038 B), więc ich kod usunięto. Warianty ATtiny25 i ATtiny45 też usunięto.

## Obsługa

1. Po włożeniu baterii miga godzina (12:00). „+” i „−” ją zmieniają, „run” przechodzi do minut, drugie „run” zatwierdza. Sekundy ruszają wtedy od zera.
2. Zegar pokazuje godzinę, a dwukropek jest na zmianę sekundę widoczny i sekundę zgaszony.
3. „run” otwiera minutnik: 2:00 i pełna ramka. „+” i „−” zmieniają czas (1:00–60:00), „run” rusza. Bez naciśnięcia przez 15 s wraca zegar.
4. „run” w trakcie odliczania zatrzymuje je i wraca do 2:00.
5. Po odliczeniu gra melodia i widać 0:00, potem wraca zegar.
6. „+” i „−” naraz w trybie zegara otwierają ustawianie, począwszy od bieżącej godziny. Jeśli nic się nie dzieje, przytrzymaj oba przez 1,5 s.

Przytrzymanie „run” przez 2 s na razie nic nie robi: dawne głębokie uśpienie zatrzymałoby zegar. Gaszenie i przygaszanie ekranu to etap 5.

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

## Weryfikacja

- Logika, czas, przyciski i dźwięk: `tools/sim/run.sh attiny85`.
- Obraz piksel po pikselu względem rysunku: `python3 tools/test_ui85.py`.
- Tablice cyfr i ramki generuje `python3 tools/gen_ui85.py` z kształtów w `tools/preview_ui85.py`.
- Na sprzęcie ta wersja **nie była sprawdzona**.
