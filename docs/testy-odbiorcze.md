# Testy odbiorcze

Wszystkie testy wykonuje **użytkownik** na zmontowanym urządzeniu zasilanym z baterii 3×AAA. Kolumna „Wynik” jest pusta, dopóki nie podasz wyniku: agent nie ma dostępu do sprzętu i **nie deklaruje, że coś działa**, dopóki nie dostanie wyniku testu.
„Symulacja” = test logiki firmware na komputerze (`tools/sim/run.sh`): to nie jest dowód działania sprzętu (zegar, OLED, głośnik, przyciski).

| # | Test | Oczekiwany wynik | Symulacja (host) | Wynik | Uwagi |
| --- | --- | --- | --- | --- | --- |
| 1 | Włożenie baterii lub wybudzenie | Ekran pokazuje 2:00 w ciągu 1 s | OK: pierwsza ramka po ok. 111 ms | | |
| 2 | Krótkie „run” w gotowości | Odliczanie rusza; od razu 1:59, potem co sekundę 1:58, 1:57, … | OK: 1:59 po ok. 35 ms od puszczenia, 120 ramek 1:59…0:00 bez pominięć | | |
| 3 | „+” i „−” w trakcie odliczania | Brak jakiejkolwiek reakcji | OK | | |
| 4 | Krótkie „run” w trakcie odliczania | Odliczanie staje, ekran 2:00 i nie rusza sam | OK | | |
| 5 | Pełny cykl 2:00 | Po ok. 120 s melodia C5 G4 C4 G4 C5 (1,2 s), potem ekran 2:00 | OK (4 × 150 ms i 600 ms, nuty 6–8 centów poniżej stroju) | | |
| 6 | „+” i „−” w gotowości | Zmiana o 1 min na kliknięcie; przytrzymanie ponad 0,5 s szybko przeskakuje przez kolejne wartości; zakres 1:00–60:00; „+” na 60:00 i „−” na 1:00 bez zmiany | OK (61×„+” i 62×„−”; przytrzymanie w obie strony) | | |
| 7 | Odliczanie 10 minut ze stoperem | Różnica poniżej 6 s (1%) | tylko dla idealnego zegara: 600,000 s | | po kalibracji ([kalibracja.md](kalibracja.md)) |
| 8 | Przytrzymanie „run” 2 s | OLED gaśnie, minutnik śpi; pobór w uśpieniu (cel < 100 µA) | OK: komendy 0xAE, 0x8D 0x10, ADC i Timer0 wyłączone, tylko PCINT3 | | zmierzony pobór: ______ µA |
| 9 | Wybudzenie przyciskiem „run” | Ekran 2:00; to naciśnięcie nie uruchamia odliczania | OK (także przy drganiu styków) | | |
| 12 | Raport `avr-size` | Flash ≤ 1024 B, statyczny RAM ≤ 52 B | OK: **1012 B** flash, **5 B** RAM (zmierzone) | | |
| 13 | Instrukcja montażu | Weryfikacja sieci z listy kroków zgodna ze schematem | OK: wynik w [instrukcja-montazu.md](instrukcja-montazu.md) | | |

## Wersja ATtiny85

Tabela wyżej dotyczy ATtiny13A. Kolumna „Symulacja” oznacza to samo co wyżej: logikę, nie sprzęt.

| # | Test | Oczekiwany wynik | Symulacja | Wynik |
| --- | --- | --- | --- | --- |
| A1 | `test_display`, pełna ramka | Margines do krawędzi okna równy z każdej strony | nie dotyczy | OK (użytkownik, 25.12.2026) |
| A2 | Włożenie baterii | 2:00 i pełna ramka | OK | |
| A3 | „+” i „−” | Zmiana o 1 min, zakres 1:00–60:00, przytrzymanie przyspiesza | OK | |
| A6 | Pełny cykl 2:00 | Ramka ubywa płynnie od godziny 12, 0:00 podczas melodii, potem 2:00 | OK | odliczanie i ramka OK (użytkownik, 25.12.2026); powrót do 2:00: |
| A8 | Dokładność przez dobę | Zapisz różnicę | nie dotyczy | ok. 15 minut spóźnienia na dobę (użytkownik, 26.12.2026); zegar usunięty |
| A9 | Melodia z `synth_patch.h` | Brzmi jak w `tools/synth/index.html`, bez trzasków i zniekształceń | OK, próbki zgodne ze stroną | |
| A10 | 10 minut bez naciśnięcia | Ekran gaśnie, „run” budzi i pokazuje 2:00 | OK | |
| A11 | Przytrzymanie „run” 2 s | Ekran gaśnie od razu, „run” budzi | OK | |
| A12 | Pobór prądu w uśpieniu | Cel poniżej 100 µA; pomiar jak w teście 8 | nie dotyczy | ______ µA |

Numery A4, A5 i A7 dotyczyły usuniętego zegara.

## Jak zmierzyć pobór w uśpieniu (testy 8 i A12)

1. Wyjmij jedną nóżkę baterii (np. przewód + z T+30), włącz między nią a szynę amperomierz (zakres µA lub mA, w zależności od multimetru).
2. Włącz urządzenie (amperomierz w obwodzie może zakłócać start: zmostkuj go na czas startu), potem przytrzymaj „run” 2 s i odczytaj prąd po ok. 5 s.
3. Jeśli prąd przekracza 100 µA, rozłącz kolejno i mierz: (a) moduł OLED (przewód VCC; wiele modułów ma w środku stały pobór regulatora/diody), (b) dioda LED, (c) R1, R5 (pull-upy nie pobierają prądu, ale sprawdź zwarcia). Z reguły to **moduł OLED** jest przyczyną.
