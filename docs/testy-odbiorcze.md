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
| A2 | Włożenie baterii | Miga godzina, 12:00 | OK | OK (użytkownik, 25.12.2026) |
| A3 | Ustawienie godziny i minut | „run” przechodzi do minut, potem zatwierdza | OK | OK (użytkownik, 25.12.2026) |
| A4 | Zegar | Dwukropek na zmianę 1 s widoczny, 1 s zgaszony | OK | OK (użytkownik, 25.12.2026) |
| A5 | „+” i „−” naraz, w różnej kolejności | Otwiera ustawianie od bieżącej godziny, najpóźniej po 1,5 s | OK, 4 kolejności | OK (użytkownik, 25.12.2026) |
| A6 | Pełny cykl 2:00 | Ramka ubywa płynnie od godziny 12, 0:00 podczas melodii, potem zegar | OK | OK (użytkownik, 25.12.2026) |
| A7 | Gotowy minutnik bez naciśnięcia | Po 15 s wraca zegar | OK | OK (użytkownik, 25.12.2026) |
| A8 | Zegar względem telefonu przez dobę | Zapisz różnicę, potem ustaw [`TIME_TRIM`](attiny85.md#drobna-korekta-czasu-time_trim) | tylko dla idealnego zegara; korekta 300 i −45 s na dobę OK | |
| A9 | Zegar bez naciśnięcia | Po 30 s przygasa, ale jest czytelny; dowolny przycisk przywraca jasność | OK | |
| A10 | Przytrzymanie „run” 2 s w trybie zegara | Ekran gaśnie; „run” go zapala i godzina się zgadza | OK | |
| A11 | Przytrzymanie „run” 2 s podczas odliczania | Ekran gaśnie, po odliczeniu zapala się i gra melodia | OK | |
| A12 | Pobór prądu | Zapisz trzy wartości z tabeli niżej | nie dotyczy | |

### Jak zmierzyć pobór (test A12)

1. Włącz multimetr na zakresie **mA** (nie µA) szeregowo między plus baterii a szynę zasilania.
2. Ustaw godzinę i odczytaj prąd w trzech stanach. Dwukropek co sekundę zmienia pobór, więc zapisz wartość środkową.

| Stan | Jak go uzyskać | Prąd |
| --- | --- | --- |
| Pełna jasność | do 30 s po naciśnięciu „+” | ______ mA |
| Przygaszony | po 30 s bez naciśnięcia | ______ mA |
| Ekran zgaszony | „run” przez 2 s | ______ mA |

Szacowany czas pracy w godzinach to pojemność ogniw w mAh podzielona przez prąd w mA. Przy zgaszonym ekranie prąd będzie dużo wyższy niż w uśpieniu ATtiny13A, bo procesor dalej liczy czas.

## Jak zmierzyć pobór w uśpieniu (test 8)

1. Wyjmij jedną nóżkę baterii (np. przewód + z T+30), włącz między nią a szynę amperomierz (zakres µA lub mA, w zależności od multimetru).
2. Włącz urządzenie (amperomierz w obwodzie może zakłócać start: zmostkuj go na czas startu), potem przytrzymaj „run” 2 s i odczytaj prąd po ok. 5 s.
3. Jeśli prąd przekracza 100 µA, rozłącz kolejno i mierz: (a) moduł OLED (przewód VCC; wiele modułów ma w środku stały pobór regulatora/diody), (b) dioda LED, (c) R1, R5 (pull-upy nie pobierają prądu, ale sprawdź zwarcia). Z reguły to **moduł OLED** jest przyczyną.
