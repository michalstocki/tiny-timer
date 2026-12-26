# Wersja ATtiny85

Od podziału firmware są dwie niezależne wersje, każda z własnymi źródłami i `Makefile`:

| | ATtiny13A | ATtiny85 |
| --- | --- | --- |
| Katalog | `firmware/attiny13a/` | `firmware/attiny85/` |
| Gotowe pliki | `dist/attiny13a/` | `dist/attiny85/` |
| Funkcje | minutnik (bez zmian) | minutnik, ramka postępu po obrysie okna, gładkie cyfry, syntezowana melodia, usypianie po 10 minutach |
| Flash (`timer`) | 1012 z 1024 B | 3902 z 8192 B |
| RAM statyczny | 5 z 64 B | 54 z 512 B |
| Taktowanie | 9,6 MHz | 8 MHz |
| Dalszy rozwój | zamknięta | otwarty |

Flagi `FEATURE_BAR`, `FEATURE_BELL` i `AUTO_SLEEP_S` już nie istnieją. Na ATtiny13A te funkcje się nie mieszczą (odpowiednio 1318, 1110 i 1038 B), więc ich kod usunięto. Warianty ATtiny25 i ATtiny45 też usunięto.

## Obsługa

1. Po włożeniu baterii ekran pokazuje 2:00 i pełną ramkę. „+” i „−” zmieniają czas (1:00–60:00), „run” rusza.
2. „run” w trakcie odliczania zatrzymuje je i wraca do 2:00.
3. Po odliczeniu gra melodia i widać 0:00, potem wraca 2:00.
4. Po **10 minutach bez naciśnięcia** urządzenie samo zasypia. Czas liczy się od ostatniego naciśnięcia albo od końca melodii; podczas odliczania urządzenie nie zasypia.
5. Przytrzymanie „run” przez 2 s usypia od razu, także w trakcie odliczania (odliczanie przepada).
6. „run” budzi urządzenie i pokazuje 2:00, ale nie rusza odliczania. „+” i „−” nie budzą.

W uśpieniu ekran, przetwornik i oscylator są wyłączone. Czas do uśpienia można zmienić, np. `make clean && make flash PROG=timer AUTO_SLEEP_MIN=5 PORT=...`.

Funkcję zegara usunięto 26.12.2026: oscylator wewnętrzny spóźniał się o ok. 15 minut na dobę.

![Podgląd ekranów w oknie obudowy](img/attiny85-podglad.svg)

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

Spóźnienie 15 minut na dobę to ok. 1%, czyli ok. 1,2 s na 2 minuty i ok. 37 s na godzinę. Zegar się **spóźnia**, więc `OSCCAL` trzeba **zwiększyć**.

## Dobór dźwięku końcowego

Otwórz w przeglądarce `tools/synth/index.html`. Strona gra melodię z wybraną barwą, tempem i przebiegiem głośności, licząc te same próbki co układ (8 bitów, 15 625 Hz, PWM 31,25 kHz na PB1). Schemat się nie zmienia.

1. Dobierz dźwięk i pobierz `synth_patch.h`.
2. Podmień nim `firmware/attiny85/src/synth_patch.h`.
3. Posłuchaj na głośniku urządzenia: `make flash PROG=test_synth PORT=...`. Program powtarza melodię co 1,5 s.

Program `timer` gra to samo brzmienie: po podmianie pliku wystarczy `make flash PROG=timer PORT=...`. Ustawienia bieżącego brzmienia są zapisane w `synth_patch.h`, więc stronę można od nich zacząć (pole „Wczytaj ustawienia”).

## Weryfikacja

- Logika, czas, przyciski i dźwięk: `tools/sim/run.sh attiny85`.
- Obraz piksel po pikselu względem rysunku: `python3 tools/test_ui85.py`.
- Dźwięk z laboratorium: `python3 tools/synth/test_synth.py` wykonuje skompilowany kod AVR i porównuje go ze stroną próbka po próbce.
- Tablice cyfr i ramki generuje `python3 tools/gen_ui85.py` z kształtów w `tools/preview_ui85.py`.
- Na sprzęcie użytkownik sprawdził obraz, przyciski i odliczanie (testy A1 i A6). Nowa melodia w minutniku i usypianie **nie były jeszcze sprawdzone**.
