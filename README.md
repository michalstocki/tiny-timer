# Minutnik na ATtiny13A i ATtiny85

Dwie niezależne wersje firmware: **ATtiny13A** (sam minutnik, zamknięta) i **ATtiny85** (minutnik z ramką postępu, syntezowaną melodią i automatycznym usypianiem, rozwijana dalej). Firmware w czystym C (`avr-gcc -Os`, bez Arduino core), instrukcja montażu na płytce stykowej, programowanie przez Arduino UNO, kalibracja i testy odbiorcze. Materiały dla użytkownika są po polsku.

| Co | Gdzie |
| --- | --- |
| Instrukcja montażu (kroki, adresy otworów, rysunki, sprawdzenia) | [docs/instrukcja-montazu.md](docs/instrukcja-montazu.md) |
| Programowanie: ArduinoISP, fuse'y, wgrywanie | [docs/programowanie.md](docs/programowanie.md) |
| Kalibracja czasu (OSCCAL) | [docs/kalibracja.md](docs/kalibracja.md) |
| Testy odbiorcze (tabela do wypełnienia) | [docs/testy-odbiorcze.md](docs/testy-odbiorcze.md) |
| Diagnostyka | [docs/diagnostyka.md](docs/diagnostyka.md) |
| Wersja ATtiny85: różnice, programowanie | [docs/attiny85.md](docs/attiny85.md) |
| Historyczny plan ATtiny85 (z usuniętym zegarem) | [docs/attiny85-plan.md](docs/attiny85-plan.md) |
| Netlista i mapa pinów | [docs/schemat.md](docs/schemat.md) |
| Gotowe pliki `.hex` i raport `avr-size` | `dist/` |
| Źródła firmware i `Makefile` | `firmware/attiny13a/`, `firmware/attiny85/` |
| Generator rysunków/instrukcji i weryfikacja sieci | `tools/breadboard/` |
| Symulacja logiki firmware na komputerze | `tools/sim/` |
| Laboratorium dźwięku melodii końcowej (ATtiny85) | `tools/synth/index.html` |

## Szybki start

```bash
cd firmware/attiny13a                   # albo firmware/attiny85
make                                    # buduje i drukuje rozmiary (avr-gcc z PATH lub z Arduino IDE)
make sig   PORT=/dev/cu.usbmodemXXXX    # Etap 1: sygnatura 0x1e9007, dla ATtiny85 0x1e930b (ATtiny w gnieździe programatora)
make fuses PORT=/dev/cu.usbmodemXXXX    # Etap 2
make flash PROG=test_tone PORT=...      # Etapy 3-5: test_tone, test_display, test_buttons
make flash PROG=timer PORT=...          # Etap 6
```

Weryfikacja bez sprzętu:

```bash
tools/sim/run.sh                     # obie wersje; tylko jedna: tools/sim/run.sh attiny85
SIM_TARGET=calib tools/sim/run.sh    # program kalibracyjny
python3 tools/test_ui85.py           # obraz ATtiny85 piksel po pikselu
python3 tools/synth/test_synth.py    # dźwięk z laboratorium względem kodu ATtiny85 (macOS)
cd tools/breadboard && python3 design.py && python3 test_design.py
```
