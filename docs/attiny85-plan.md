# Plan aktualizacji: ATtiny85 z zegarem i ramką po obrysie okna

Stan: **etapy 1–4 sprawdzone na sprzęcie; etap 5 wdrożony i sprawdzony w symulacji**. Zostały pomiary na sprzęcie: prąd i błąd dobowy. Rozmiar: 3394 z 8192 B flash.

![Podgląd ekranów w oknie obudowy](img/attiny85-podglad.svg)

Podgląd jest w skali okna 25,6 × 10,6 mm (`tools/preview_ui85.py`).

## Przyjęte założenia

Ustalone 25.12.2026.

| # | Temat | Decyzja | Skutek |
| --- | --- | --- | --- |
| 1 | Źródło czasu | **Wewnętrzny oscylator z kalibracją**, bez modułu DS3231 | Błąd 1% to 14 minut na dobę, a zależy też od temperatury i napięcia baterii. Godzinę trzeba będzie co jakiś czas poprawiać. Po wymianie baterii urządzenie znów o nią prosi. |
| 2 | Ekran w trybie zegara | **Przygasa po 30 s bez naciśnięcia**, godzina jest stale widoczna | Dowolny przycisk przywraca pełną jasność i od razu działa normalnie. Oszczędność trzeba zmierzyć; przy pełnej jasności szacuję 3–5 dni na ogniwach AAA (8–15 mA, ok. 1000 mAh). |
| 3 | „+” i „−” naraz | **Wykrywanie programowe**, bez zmian w płytce | Opis niżej. |
| 4 | Margines ramki | **Jednakowy z każdej strony**, 2,5 mm od krawędzi okna | Ramka jest węższa od matrycy: 118 ze 128 px. |
| 5 | Nieużywany minutnik | **Po 15 s wraca zegar** | „run” w trakcie odliczania wraca do 2:00, jak dotąd. |

Przytrzymanie „run” 2 s gasi ekran, a czas biegnie dalej; „run” tylko go zapala. Odliczanie też trwa dalej, a sygnał sam zapala ekran. Podczas ustawiania przytrzymanie nic nie robi. Głębokie uśpienie odpada, bo zatrzymałoby zegar, więc procesor czeka w lekkim uśpieniu.

### Wykrywanie „+” i „−” naraz

„+” zwiera PB4 wprost do masy, więc oba przyciski naraz wyglądają elektrycznie jak samo „+”. W trybie zegara te przyciski nie mają innej funkcji, więc wystarczą dwie reguły:

- przejście między „−” i „+” bez puszczenia po drodze oznacza oba przyciski: reakcja jest natychmiastowa;
- „+” przytrzymany 1,5 s też otwiera ustawianie. To obejmuje jedyną kolejność niewidoczną dla pierwszej reguły („+” wciśnięty pierwszy i puszczony ostatni).

Skutek uboczny: samo przytrzymanie „+” przez 1,5 s w trybie zegara też otworzy ustawianie.

## Działanie urządzenia

| Stan | Ekran | „+” / „−” | „run” | Przejście samoczynne |
| --- | --- | --- | --- | --- |
| Ustawianie godziny | miga godzina | zmiana 0–23, z zawijaniem | do minut | brak |
| Ustawianie minut | migają minuty | zmiana 0–59, z zawijaniem | zatwierdza, sekundy = 0 | brak |
| **Zegar** (domyślny) | GG:MM, dwukropek 1 s widoczny, 1 s zgaszony | oba naraz: ustawianie | do minutnika | po 30 s: przygaszenie |
| Minutnik gotowy | 2:00, pełna ramka | zmiana 1:00–60:00 | start | po 15 s: zegar |
| Odliczanie | M:SS, ramka ubywa | brak reakcji | stop, 2:00 | po 0:00: sygnał |
| Sygnał | 0:00, ramka pusta | brak reakcji | brak reakcji | koniec melodii: zegar |

- W opisie po zatwierdzeniu godziny miga „segment sekund”; przyjmuję, że chodzi o **minuty**.
- Pierwsze uruchomienie zaczyna od 12:00. Ustawianie wywołane ręcznie zaczyna od bieżącej godziny.
- Miganie: 0,5 s / 0,5 s. Po naciśnięciu „+” lub „−” cyfry są przez chwilę widoczne stale, żeby było widać zmianę.
- Format 24-godzinny, godzina bez zera wiodącego (9:05).
- Zegar liczy czas także podczas odliczania i sygnału.
- Ikona dzwonka znika: podczas sygnału widać samo 0:00.

## Rozwiązania techniczne

**Ramka.** Okno ma końce półokrągłe (promień 5,3 mm), a piksele zajmują typowo tylko 22,4 × 5,6 mm. O marginesie decyduje więc wysokość matrycy: u góry i u dołu zostaje 2,5 mm. Ramka jest zwężona do **118 px** (kolumny 5–122), żeby po bokach i na łukach margines był taki sam. Jest to obrys okna przesunięty do środka o stałe 2,5 mm: dwa odcinki proste po 86 px i dwa półokręgi o promieniu 16 px, grubość 2 px. Każdy piksel ma numer położenia na ścieżce (0–265). Ramka gaśnie zgodnie z ruchem wskazówek od godziny 12.

Równy margines zakłada, że matryca leży dokładnie na środku okna. Trzeba to zmierzyć w etapie 1. Przesunięcie w poziomie da się skorygować programowo (z każdej strony jest 5 px zapasu), w pionie nie, bo ramka zajmuje całą wysokość matrycy.

**Płynność.** Ścieżka ma ok. 266 kroków, więc przy 2:00 ramka przesuwa się co ok. 0,45 s zamiast skokami co sekundę. Ekran jest odświeżany tylko wtedy, gdy coś się zmienia.

**Cyfry.** Czcionka 13 × 21 px rysowana w pełnej rozdzielczości, ok. 0,5 KB. Matryca nie ma odcieni szarości, więc wygładzenie wynika z kształtu, nie z antyaliasingu.

**Bez bufora obrazu.** Pełna klatka to 512 B, czyli cały RAM układu. Obraz jest nadal liczony kolumna po kolumnie, z tablic generowanych skryptem.

**Dźwięk.** Melodię gra Timer1 na tej samej nóżce co dawniej (OC1A = PB1), więc Timer0 liczy czas bez przerwy.

**Jasność.** Przygaszanie to zmiana kontrastu wyświetlacza (komenda 0x81), bez zmiany obrazu. Minutnik i sygnał zawsze mają pełną jasność.

**Dokładność czasu.** `OSCCAL` zmienia częstotliwość skokami, więc resztę błędu usuwa poprawka programowa `TIME_TRIM` (sekundy na dobę), która co jakiś czas dodaje lub pomija jedno tyknięcie 8 ms. Wartość wyznaczy [pomiar przez co najmniej dobę](attiny85.md#drobna-korekta-czasu-time_trim).

## Etapy

Każdy etap kończy się działającym firmware, symulacją i raportem rozmiaru.

| Etap | Zakres | Gotowe, gdy |
| --- | --- | --- |
| 1. Obraz ✔ | Generator tablic ramki i cyfr, nowy `render.c`, test wyświetlacza | Symulacja zgadza się z podglądem piksel w piksel; na sprzęcie margines ramki jest równy z każdej strony |
| 2. Podstawa czasu ✔ | Dźwięk na Timer1, ciągłe liczenie sekund, wykrywanie „+” i „−” naraz | Zegar nie gubi sekund podczas melodii; testy wszystkich kolejności naciśnięć |
| 3. Zegar ✔ | Ustawianie godziny i minut, wyświetlanie, dwukropek | Scenariusze: pierwsze włączenie, zawijanie 23→0 i 59→0, ponowne ustawianie, przejście przez północ |
| 4. Minutnik ✔ | Wejście z zegara, płynna ramka, 0:00 podczas sygnału, powroty do zegara | Pełny cykl zegar → minutnik → sygnał → zegar, godzina bez przesunięcia |
| 5. Pobór i dokładność (kod ✔, pomiary ✗) | Przygaszanie, gaszenie ekranu, poprawka czasu, pomiar prądu | Zmierzony prąd przy pełnej i zmniejszonej jasności oraz błąd dobowy po korekcie |

Etapy 1 i 2 są niezależne, etapy 3–5 idą po kolei. Do sprawdzenia na Twoim sprzęcie: położenie matrycy względem okna (etap 1), odczyty przycisków (etap 2), prąd i dokładność (etap 5).
