# Obudowa minutnika: wariant „klin 7”

Kolejna iteracja po [klinie 6](../obudowa-klin-6/README.md), po wydruku i złożeniu klina 6. Bryła, okno wyświetlacza, gniazda styków, koszyk ogniw i rozstaw wnętrza są bez zmian, bo w klinie 6 pasowały. Zmienia się podział na części:

- **Skorupa** to jeden kawałek: góra, front, tył i oba boki.
- Od spodu zamyka ją **płyta dna na 4 wkręty**.
- W płycie dna jest **koszyk ogniw i klapka**.

Płytka przycisków dostaje **listwę nośną**, a kapsle **blokadę obrotu** i **wkładane znaki w drugim kolorze**.

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --python tools/enclosure/build_wedge7.py                 # -> docs/obudowa-klin-7/
/Applications/Blender.app/Contents/MacOS/Blender --background --python tools/enclosure/build_wedge7.py -- --norender   # bez renderów
/Applications/Blender.app/Contents/MacOS/Blender --background docs/obudowa-klin-7/obudowa-klin-7.blend --python tools/enclosure/check_wedge7.py
TT_BB_EXTRA=2 TT_OUT=/tmp/k7tt /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/enclosure/build_wedge7.py -- --norender   # podgląd z płytką TT-BTN 54 mm
```

Skrypty:
- [`build_wedge7.py`](../../tools/enclosure/build_wedge7.py): model, pliki do druku już ułożone w pozycji druku.
- [`render_wedge7.py`](../../tools/enclosure/render_wedge7.py): rendery.
- [`check_wedge7.py`](../../tools/enclosure/check_wedge7.py): kolizje, składanie, dostęp wkrętaka, materiał nad otworami, nawisy.

Bryłę liczy dalej `wedge6_geom.py`, układ wnętrza `wedge5_solver.py`.

Pliki do druku:

| plik | część | kolor |
|---|---|---|
| `skorupa.stl` | skorupa | główny |
| `dno.stl` | płyta dna z koszykiem | dowolny |
| `klapka.stl` | klapka ogniw | dowolny |
| `listwa.stl` | listwa nośna płytki przycisków | dowolny, niewidoczna |
| `kapsle.stl` | 3 kapsle i ich podpory | kolor kapsli |
| `kapsle-znaki.stl` | znaki „−”, „▶”, „+” | drugi kolor; ten sam układ współrzędnych co `kapsle.stl` |

## Co się zmieniło i dlaczego (uwagi z wydruku klina 6)

| # | problem w klinie 6 | rozwiązanie w klinie 7 |
|---|---|---|
| 1 | pokrywa odblokowuje się po ściśnięciu, zatrzaski słabo trzymają | brak zatrzasków; płyta dna przykręcona 4 wkrętami ST2,2 × 9,5 z łbem stożkowym |
| 2 | szczeliny przy „uszach” po bokach | boki są częścią skorupy, a jedyny szew biegnie poziomo wokół dna, na wysokości 3 mm. Szczelina cienia 0,6 mm jest celowa: dno cofnięte po normalnej, więc nierówności druku nie tworzą nierównej szczeliny |
| 3 | za duże szczeliny wokół przycisków | luz 0,15 mm zamiast 0,3 (otwór Ø9,9 na kapsel Ø9,6; pigułka „run” tak samo) |
| 4 | płytka przycisków ugina się pod „+” i „−” | listwa nośna pod obiema długimi krawędziami płytki, 4 wkręty przy końcach (szczegóły niżej) |
| 5 | kapsle się obracają | żeberko 1,2 × 0,8 mm na boku kapsla w rowku otworu (luz 0,15, obrót najwyżej ok. ±1,6°). Rowek kończy się 1,6 mm pod powierzchnią, z zewnątrz go nie widać |
| 6 | wkręt płytki głównej wrażliwy na długość, cienkie dno tunelu | płytka główna bez wkrętu: górną krawędzią w dwóch zaczepach, dolną dociskają żebra dna |
| 7 | detale za drobne na FDM | język klapki 2,0 × 1,2 mm na 38 mm długości (był krótki i cienki); ucho klapki 8 mm szerokie, 2,0–2,8 mm grube; przylga klapki 1,0 × 1,2 mm; wargi zaczepów 1,2 mm; brak zakładki wokół krawędzi |
| 8 | schodki na krzywiznach | każda część ma ustaloną pozycję druku (niżej). Kapsle drukują się na boku z modelowanymi podporami. Dno jest płaskie i leży na stole, więc nie ma już krzywizny łagodnie odchodzącej od stołu |

## Model

### Podział i dno

- Skorupa kończy się poziomo na **z = 3,0**. W tym miejscu zaokrąglenie podstawy ma już nachylenie ok. 50°, więc krawędź skorupy nie jest ostra.
- Płyta dna ma 3 mm grubości. Jej obrys to przekrój bryły na z = 3, cofnięty o 0,6 mm (szczelina cienia). Dolna krawędź ma fazkę 0,6 × 45°, która przy okazji ukrywa „stopę słonia”.
- **Kołnierz centrujący**: 1,5 mm wysokości, 1,2 mm grubości, 0,15 mm luzu do najwęższego miejsca otworu skorupy. Biegnie odcinkami tam, gdzie nie ma koszyka, głośnika i słupków.
- Wszystko, co dno ma nad płaszczyzną podziału, mieści się w pionowym rzucie otworu skorupy na z = 3. Ścianki wnętrza przy dnie zbiegają się do środka, a bez tego dna nie dałoby się zdjąć pionowo.
- **4 wkręty ST2,2 × 9,5, łeb stożkowy** w punktach (5,2; 10,8), (5,2; 56,2), (68,9; 10,8), (68,9; 56,2):
  - słupki skorupy Ø5, otwór pilotowy Ø1,8 do z 13, czyli 6,5 mm gwintu;
  - prawe słupki mają płaski bok od strony ścianki gniazd styków;
  - wpusty łbów w płycie.

### Płytka główna (bez wkrętu)

- **Dwa zaczepy** przy górnej krawędzi płytki:
  - warga po stronie elementów: 1,2 mm grubości, zachodzi 1,7 mm na płytkę, luz 0,15 mm;
  - czoło zaczepu nad krawędzią płytki.
- **4 podpórki Ø5,8** w miejscach otworów montażowych (strefy bez miedzi) trzymają płytkę 2,5 mm od ścianki, jak w klinie 6.
- **Dwa żebra dna** obejmują dolny narożnik płytki:
  - dociskają pas 0,4–1,4 mm przy krawędzi od strony elementów;
  - pod krawędzią mają ogranicznik z luzem 0,15 mm, więc przy założonym dnie płytka nie zsunie się w dół skosu i nie wypadnie z zaczepów.
- Montaż (dno zdjęte): płytkę wsunąć górną krawędzią pod wargi zaczepów, w górę skosu, i docisnąć do podpórek. Demontaż: zsunąć 2,5 mm w dół skosu i odchylić od ścianki.
- Lewy zaczep (od strony głośnika) nie ma ścianki bocznej, bo kolidowałaby z uchem listwy. W tę stronę płytkę ustala ucho listwy, 0,45 mm od krawędzi płytki, po założeniu listwy.

### Przyciski i listwa nośna

- Płytka przycisków wisi na dwóch słupkach skorupy na wkrętach M2 × 6, jak w klinie 6, ale 0,6 mm niżej (`BZ_CEIL` 7,4). Kapsel ma kołnierz 1,2 mm zamiast 0,6.
- **Listwa** to rama 3 mm pod płytką:
  - belki pod obiema długimi krawędziami, na długości 56 mm, czyli także pod TT-BTN;
  - okno 1,4..14,6 mm na luty przełączników i przewody;
  - wnęki na łby M2.
- **4 ucha listwy** na wkrętach **ST2,2 × 6,5, łeb stożkowy**:
  - położenie (x, y): (14,0; 22,8), (60,1; 22,8), (13,7; 44,2), (62,1; 44,2), czyli obok modułu wyświetlacza i poza zaczepami płytki głównej;
  - ucha leżą 2,6 mm poniżej listwy, dzięki czemu słupki skorupy są dłuższe: wkręt ma 3,5 mm gwintu, a jego czubek kończy się 1,5 mm przed dnem otworu pilotowego;
  - dno otworu pilotowego jest co najmniej 1,2 mm (prostopadle) od zewnętrznej powierzchni. Nad wkrętami listwy ścianka frontu ma tylko 1,6 mm, dlatego słupki nie mogą zaczynać się wyżej;
  - wszystkie 4 wkręty są dostępne pionowo od spodu po zdjęciu dna.
- Tylna belka kończy się na krawędzi płytki, bo za nią, niżej, są zaczepy płytki głównej. Listwa schodzi pionowo o 2,6 mm z gniazd słupków bez kolizji.
- **Obecna płytka uniwersalna (50 × 16)**: nie trzeba wiercić nowych otworów, listwa podpiera krawędzie od spodu.
- **TT-BTN (54 × 16, `docs/plytka-przyciskow/tt-buttons.kicad_pcb`)** pasuje do tej samej skorupy i listwy bez ponownego druku:
  - otwory M2 są w tych samych miejscach;
  - pady przewodów (y 2,92 i 13,08, Ø2) leżą w oknie listwy;
  - przy obu końcach zostaje miejsce na dodatkowe 2 mm płytki.
  Sprawdzone przebudową z `TT_BB_EXTRA=2`: 0 kolizji.

### Kapsle

- Okrągłe Ø9,6 („−”, „+”) z żeberkiem blokady po stronie +X. „Run” to pigułka 14 × 9,5, która sama się nie obraca.
- **Znaki** mają 0,6 mm głębokości mierzonej po normalnej: dno wnęki to powierzchnia kapsla odsunięta o 0,6 mm (dla „run” kula R 24,4 zamiast R 25). Głębokość jest więc stała na całej powierzchni.
- Znaki są osobnymi bryłami (`kapsle-znaki.stl`), które dokładnie wypełniają wnęki. Wierzch kapsla zostaje 0,15 mm pod powierzchnią skorupy, jak w klinie 6.
- Gniazdo na trzpień B3F jak w klinie 6. Żebra docisku są tylko na ściankach ±Y, które przy druku na boku stoją pionowo.

### Klapka (w płaskiej płycie dna)

- Otwór między wargami ścianek gniazd. Przylga od spodu: 1,0 mm szerokości, kołnierz klapki 1,2 mm. Luz klapki 0,15 mm.
- **Język** 2,0 × 1,2 mm wzdłuż tylnej krawędzi, na 38 mm długości, w kieszeni płyty z nakładką.
- **Ucho** przy prawym końcu (8 mm szerokości, 2,0 mm grubości, za ścianką gniazd 2,8 mm). Wkręt **ST2,2 × 6,5, łeb stożkowy** wchodzi w blok płyty.
- Z przodu jest wnęka na paznokieć. Kołyska z korytkami trzyma ogniwa jak w klinie 6.
- Otwieranie: wykręcić wkręt, przednią krawędź docisnąć w dół o co najmniej 10° (ok. 6 mm na przedniej krawędzi), wysunąć klapkę do przodu.

## Kontrola (`check_wedge7.py`)

- Wszystkie części są szczelne (0 krawędzi nierozmaitościowych) i każda jest jedną bryłą. Ścianki gniazd stoją na płycie (40% paska nad płytą, reszta to szczeliny styków i okna), ścianka koszyka w 100%.
- Booleany kontroli liczy solver Manifold. EXACT dawał fałszywe kolizje przy stykających się ścianach (płytka na podpórkach). Kontrola dodatnia: 1,00 mm³.

| próba | wynik |
|---|---|
| 1. kolizje w położeniu złożonym | **0** |
| 2. zdejmowanie dna z klapką, stykami i ogniwami pionowo w dół (0,3–25 mm) | **0** |
| 3a. płytka główna zsunięta 0,5 mm w dół skosu przy założonym dnie | 6,5 mm³ z dnem, czyli ogranicznik działa |
| 3b–c. bez dna: zsunięcie 0,5–2,5 mm, potem odsunięcie od ścianki 0,5–5 mm | **0**: płytkę da się wyjąć |
| 3d. odsunięcie od ścianki bez zsunięcia | koliduje: zaczepy trzymają |
| 4a–b. klapka: obrót przodem w dół 3–15° i wysunięcie do przodu | swobodnie od 10° |
| 4c. klapka prosto w dół (bez wkrętu) | koliduje: język trzyma |
| 5a–b. listwa sama i z płytką przycisków i kapslami pionowo w dół | **0** |
| 5c. kapsel „+” / „−” obrócony o 3° i 8° | koliduje: blokada działa |
| 6. wkrętak Ø3,2 pionowo do 4 wkrętów listwy | **0** (żadna część nie zasłania) |
| 7. otwory pilotowe (listwa i dno) bliżej niż 1,2 mm od zewnętrznej powierzchni | **0** |
| ten sam model z TT-BTN 54 mm: kolizje i próby 5a–b | **0** |

Geometria koszyka, gniazd i płytek styków jest taka sama jak w klinie 6, gdzie przeszły próby wsuwania płytek i wkładania ogniw. Tu płytki styków wkłada się jeszcze łatwiej, bo dno jest osobną częścią. Nie sprawdzałem niczego na fizycznym wydruku.

## Druk (PLA, X2D combo)

Ustawienia przyjęte w modelu: luz pasowań 0,15 mm, ścianki nośne ≥ 1,2 mm, nawisy ≤ 45° tam, gdzie się dało. Pliki STL są już ułożone w pozycji druku.

- **Skorupa: wariant A, krawędź podziału na stole, wierzchołek do góry.**
  - Na zewnątrz nawisów nie ma. Front i tył (60°), boki i zaokrąglenia drukują się czysto.
  - Schodki wyjdą tylko na łagodnym szczycie bryły i wokół przycisków (ostatnie ok. 6 mm wysokości). Pomoże zmienna wysokość warstwy w slicerze (np. 0,08–0,12 mm w górnych 8 mm), a resztę zgodnie z planem wyszlifować.
  - Wewnątrz zostają nawisy: płaski sufit nad płytką przycisków (ok. 480 mm² na wysokości 39 mm nad stołem), spody 4 słupków listwy (ok. 70 mm²), spody 2 słupków płytki przycisków (ok. 30 mm²), wargi zaczepów i listewki modułu. Wszystkie są dostępne od stołu przez otwarte dno, więc wystarczą **podpory drzewiaste tylko od stołu**, usuwane przez otwór.
  - Otwory głośnika w ściance końcowej (Ø2, poziome) wychodzą bez podpór.
- **Dno: spodem do stołu.** Płaska, widoczna powierzchnia leży na stole, a fazka 0,6 mm zbiera „stopę słonia”. Bez podpór:
  - łuki stropu koszyka (R 5,5; szczyt ok. 8 mm szeroki, niewidoczny) drukują się jak sklepienie;
  - kieszenie ucha klapki (sufity 8,5 mm szerokie) są krótkimi mostami;
  - wpusty łbów stożkowych mają 45°.
- **Klapka: kołnierzem do stołu**, bez podpór. Język wystaje 1,15 mm poza kołnierz. Wpust łba jest od strony stołu.
- **Listwa: górną (stykową) powierzchnią do stołu.** Gniazda słupków nad uchami to mosty 5,3 mm, bez podpór.
- **Kapsle: na boku**, oś kapsla poziomo, żeberko blokady na górze.
  - Kopułki drukują się warstwami prostopadłymi do powierzchni, więc bez schodków na wierzchu.
  - Pod każdym kapslem jest modelowana podpora (osobna bryła w `kapsle.stl`) ze szczeliną 0,2 mm do kapsla i kołnierza; odrywa się ją po druku.
  - **Drugi kolor znaków**: wczytać razem `kapsle.stl` i `kapsle-znaki.stl` jako jeden obiekt z wieloma częściami (slicer zapyta przy wczytywaniu dwóch plików naraz) i części „znaki” przypisać drugi filament.
- Nie ma tu żadnych drobnych zatrzasków ani sprężystych elementów, więc PLA wystarczy.

### Lista wkrętów

| ile | wkręt | gdzie |
|---|---|---|
| 4 | ST2,2 × 9,5, łeb stożkowy, do tworzyw | płyta dna |
| 5 | ST2,2 × 6,5, łeb stożkowy, do tworzyw | 4 × listwa, 1 × klapka |
| 2 | M2 × 6 | płytka przycisków w słupkach (jak w klinie 6) |

Kolejność montażu:
1. Kapsle włożyć od środka w otwory, żeberkiem w rowek.
2. Płytkę przycisków przykręcić M2 do słupków.
3. Listwę przykręcić 4 wkrętami.
4. Płytkę główną wsunąć w zaczepy.
5. Moduł wyświetlacza i głośnik założyć jak w klinie 6.
6. Płytki styków wsunąć w gniazda dna.
7. Dno przykręcić 4 wkrętami.
8. Włożyć ogniwa i przykręcić klapkę.

## Do sprawdzenia i ryzyka

1. **Wargi zaczepów płytki głównej** (1,2 mm, zachodzą 1,7 mm) są drukowane jako nawis na podporach. Jeśli wyjdą zbyt grube, płytka wejdzie ciasno: wtedy przeszlifować wargę od strony płytki.
2. **Wkręty do tworzyw w PLA**: przy pierwszym wkręcaniu nie dokręcać na siłę. Słupki listwy mają tylko 3,5 mm gwintu (ograniczenie: ścianka frontu 1,6 mm nad nimi).
3. **Luz 0,15 mm** przy kapslach i klapce zakłada dobrze skalibrowany przepływ. Przy nadmiarze materiału kapsle mogą ocierać o otwory.
4. Rowek blokady osłabia ściankę przy otworze kapsla; nad rowkiem zostaje 1,6 mm materiału.
5. Podpory kapsli mają szczelinę 0,2 mm. Jeśli slicer połączy je z kapslem (zależnie od wysokości warstwy), trzeba będzie zwiększyć szczelinę (`SUP_GAP`).
6. Ryzyka styków i ogniw z klina 6 (grubość blachy, sprężyny) zostają.

## Rendery

`renders/`:
- 01–08: widoki zewnętrzne;
- 09–13: dno zdjęte, wnętrze od spodu, listwa odsunięta, dno z koszykiem;
- 14–24: przekroje (przyciski, kapsel, wkręt listwy, zaczep i ogranicznik płytki głównej, szew, klapka, wkręt dna);
- 25: klapka zdjęta;
- 26–29: części w pozycji druku.
