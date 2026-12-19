# Obudowa minutnika: wariant „klin 7”

Kolejna iteracja po [klinie 6](../obudowa-klin-6/README.md), po wydruku i złożeniu klina 6. Bryła, okno wyświetlacza, gniazda styków, koszyk ogniw i rozstaw wnętrza są bez zmian, bo w klinie 6 pasowały. Zmienia się podział na części:

- **Skorupa** to jeden kawałek: góra, front, tył i oba boki.
- Od spodu zamyka ją **płyta dna na 4 wkręty**.
- W płycie dna jest **koszyk ogniw i klapka**.

Płytka przycisków dostaje **listwę nośną**, a kapsle **blokadę obrotu** i **czarne znaki drukowane w jednym wydruku z kapslem** (druk dwukolorowy).

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --python tools/enclosure/build_wedge7.py                 # -> docs/obudowa-klin-7/
/Applications/Blender.app/Contents/MacOS/Blender --background --python tools/enclosure/build_wedge7.py -- --norender   # bez renderów
/Applications/Blender.app/Contents/MacOS/Blender --background docs/obudowa-klin-7/obudowa-klin-7.blend --python tools/enclosure/check_wedge7.py
python3 tools/enclosure/make_3mf.py --check   # projekty Bambu Studio 3MF z kolorami (po build_wedge7.py), z próbnym cięciem
TT_BB_EXTRA=2 TT_OUT=/tmp/k7tt /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/enclosure/build_wedge7.py -- --norender   # podgląd z płytką TT-BTN 54 mm
```

Skrypty:
- [`build_wedge7.py`](../../tools/enclosure/build_wedge7.py): model, pliki do druku już ułożone w pozycji druku.
- [`render_wedge7.py`](../../tools/enclosure/render_wedge7.py): rendery.
- [`check_wedge7.py`](../../tools/enclosure/check_wedge7.py): kolizje, składanie, dostęp wkrętaka, materiał nad otworami, nawisy.
- [`make_3mf.py`](../../tools/enclosure/make_3mf.py): projekty 3MF do druku dwukolorowego, składane wierszem poleceń Bambu Studio (profil X2D 0.4, 0.20 mm Standard, Bambu PLA Basic). Opcja `--check` tnie każdy projekt i podaje czas, masę i liczbę przełączeń dysz.

Bryłę liczy dalej `wedge6_geom.py`, układ wnętrza `wedge5_solver.py`.

Pliki do druku:

| plik | część | kolor |
|---|---|---|
| `skorupa.stl` | skorupa | biały |
| `dno.stl` | płyta dna z koszykiem | biały |
| `klapka.stl` | klapka ogniw | biały |
| `listwa.stl` | listwa nośna płytki przycisków | dowolny, niewidoczna |
| **`kapsle-plus-minus.3mf`** | kapsle „−” i „+” ze znakami: gotowy projekt Bambu Studio | biały + czarny |
| **`kapsel-run.3mf`** | kapsel „run” ze znakiem „▶”: gotowy projekt Bambu Studio | biały + czarny |
| `kapsle-plus-minus.stl`, `kapsle-plus-minus-znaki.stl` | to samo co `kapsle-plus-minus.3mf`, jako dwie części (kapsle, znaki) | biały, czarny |
| `kapsel-run.stl`, `kapsel-run-znak.stl` | to samo co `kapsel-run.3mf` | biały, czarny |

Wszystkie trzy kapsle są białe z czarnymi znakami. Kapsel „run” ma osobny projekt, bo wcześniej był pomarańczowy i w jednym wydruku byłyby trzy filamenty. Teraz kolory są te same, więc oba projekty można wydrukować jeden po drugim z tymi samymi szpulami.

## Co się zmieniło i dlaczego (uwagi z wydruku klina 6)

| # | problem w klinie 6 | rozwiązanie w klinie 7 |
|---|---|---|
| 1 | pokrywa odblokowuje się po ściśnięciu, zatrzaski słabo trzymają | brak zatrzasków; płyta dna przykręcona 4 wkrętami ST2,2 × 9,5 z łbem stożkowym |
| 2 | szczeliny przy „uszach” po bokach | boki są częścią skorupy, a jedyny szew biegnie poziomo wokół dna, na wysokości 3 mm. Szczelina cienia 0,6 mm jest celowa: dno cofnięte po normalnej, więc nierówności druku nie tworzą nierównej szczeliny |
| 3 | za duże szczeliny wokół przycisków | luz 0,15 mm zamiast 0,3 (otwór Ø9,9 na kapsel Ø9,6; pigułka „run” tak samo) |
| 4 | płytka przycisków ugina się pod „+” i „−” | listwa nośna pod obiema długimi krawędziami płytki, 4 wkręty przy końcach (szczegóły niżej) |
| 5 | kapsle się obracają | żeberko 1,2 × 0,8 mm na boku kapsla w rowku otworu (luz 0,15, obrót najwyżej ok. ±1,6°). Rowek kończy się 1,6 mm pod powierzchnią, z zewnątrz go nie widać |
| 6 | wkręt płytki głównej wrażliwy na długość, cienkie dno tunelu | płytka główna bez wkrętu: górną krawędzią w dwóch zaczepach, dolną dociskają żebra dna |
| 7 | detale za drobne na FDM | język klapki 2,0 × 1,2 mm na 28,7 mm przy lewym końcu (był 14 × 2 × 0,8 mm); ucho klapki 8 mm szerokie, 2,0–2,8 mm grube; przylga klapki 1,0 × 1,2 mm; wargi zaczepów 1,2 mm; brak zakładki wokół krawędzi |
| 8 | schodki na krzywiznach | każda część ma ustaloną pozycję druku (niżej). Kapsle drukują się na boku, kołnierzem na stole. Dno jest płaskie i leży na stole, więc nie ma już krzywizny łagodnie odchodzącej od stołu |

## Model

### Podział i dno

- Skorupa kończy się poziomo na **z = 3,0**. W tym miejscu zaokrąglenie podstawy ma już nachylenie ok. 50°, więc krawędź skorupy nie jest ostra.
- Płyta dna ma 3 mm grubości. Jej obrys to przekrój bryły na z = 3, cofnięty o 0,6 mm (szczelina cienia). Dolna krawędź ma fazkę 0,6 × 45°, która przy okazji ukrywa „stopę słonia”.
- **Kołnierz centrujący**: 1,5 mm wysokości, 1,2 mm grubości, 0,15 mm luzu do najwęższego miejsca otworu skorupy. Biegnie odcinkami tam, gdzie nie ma koszyka, głośnika i słupków.
- Wszystko, co dno ma nad płaszczyzną podziału, mieści się w pionowym rzucie otworu skorupy na z = 3. Ścianki wnętrza przy dnie zbiegają się do środka, a bez tego dna nie dałoby się zdjąć pionowo.
- **4 wkręty ST2,2 × 9,5, łeb stożkowy** w środkach zaokrągleń narożników: (7,4; 12,7), (7,4; 54,3), (66,7; 54,3) i (68,9; 12,7):
  - środek to środek okręgu dopasowanego do łuku narożnika obrysu dna (promień ok. 5,5 mm). Wkręt jest 5,4 mm od krawędzi płyty, a wpust łba ma 2,7 mm materiału do krawędzi przy samym spodzie (na fazce);
  - wcześniej wkręty stały 2,6 mm od krawędzi, a wpust łba przecinał fazkę: nacisk łba mógł rozsadzić cienki brzeg;
  - **wyjątek: prawy przedni** (68,9; 12,7). W środku jego zaokrąglenia (66,7; 12,7) stoi ścianka gniazd styków (do x 66,6, od y 9,9), więc przesunąłem go tylko w y, do linii lewego przedniego. Od spodu stoi o 2,2 mm bliżej prawej krawędzi niż pozostałe. Ma 3,3 mm do krawędzi, przy samym spodzie 0,55 mm materiału za wpustem łba, a 0,6 mm wyżej, nad fazką, już 1,75 mm;
  - słupki skorupy Ø5, otwór pilotowy Ø1,8 do z 13, czyli 6,5 mm gwintu. Słupki kończą się na z 15. Ćwiartka od osi słupka do narożnika jest wypełniona, więc słupek jest wtopiony w obie ścianki, mimo że stoi dalej od krawędzi;
  - prawy przedni słupek ma płaski bok od strony ścianki gniazd styków (luz 0,3 mm, ścianka otworu 1,1 mm);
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
- **Wierzch wszystkich trzech kapsli** to powierzchnia bryły odsunięta o 0,15 mm do środka, więc kapsle przedłużają krzywiznę góry. „Run” leży tak samo jak „+” i „−”, bez wgłębienia wokół. Wcześniej leżał w eliptycznym wgłębieniu 11 × 6 mm i 2 mm głębokości, z wypukłym wierzchem (kula R 25, 0,6 mm pod grzbietem). Porównanie trzech wersji (wypukły w wgłębieniu, na krzywiźnie, wklęsły w wgłębieniu) zrobiłem na renderach przed wyborem.
- **Znaki** mają 0,6 mm głębokości mierzonej po normalnej: dno wnęki to powierzchnia kapsla odsunięta o kolejne 0,6 mm. Głębokość jest więc stała na całej powierzchni.
- **Kształt znaków**:
  - „+” i „−” mają ramiona 3,6 × 0,8 mm z w pełni zaokrąglonymi końcami; środek krzyża jest ostry. Wcześniej ramiona miały 5,0 × 1,2 mm i ostre narożniki.
  - Grubość jest wielokrotnością 0,2 mm, bo przy druku na boku jedno ramię „+” powstaje z warstw 0,2 mm, a drugie z linii dyszy 0,4 mm. 0,8 mm to dwie linie, czyli najcieńszy znak, który drukuje się pewnie.
  - „Play” ma obrys 3,75 × 4,0 mm (był 4,5 × 4,8) i narożniki zaokrąglone promieniem 0,5 mm. Trójkąt jest przy tym powiększony tak, żeby zaokrąglony miał ten sam obrys i położenie co ostry.
  - Warianty grubości, długości i zaokrągleń porównałem na rysunkach w skali przed wyborem.
- Znaki są osobnymi bryłami (`kapsle-plus-minus-znaki.stl`, `kapsel-run-znak.stl`), które dokładnie wypełniają wnęki. Wierzch kapsla zostaje 0,15 mm pod powierzchnią skorupy, jak w klinie 6.
- Gniazdo na trzpień B3F jak w klinie 6. Żebra docisku są tylko na dwóch ściankach, które przy druku na boku stoją pionowo: ±Y we wszystkich trzech kapslach.

### Klapka (w płaskiej płycie dna)

- Otwór między wargami ścianek gniazd. Przylga od spodu: 1,0 mm szerokości, kołnierz klapki 1,2 mm. Luz klapki 0,15 mm.
- **Język** 2,0 × 1,2 mm wzdłuż lewego końca, na 28,7 mm długości, w kieszeni płyty pod lewą ścianką gniazd styków. Kieszeń sięga do z 2,8, a szczeliny styków zaczynają się na z 3,45, więc nad kieszenią zostaje 0,65 mm materiału.
- **Klapka jest trzymana na obu krótkich końcach**: z lewej przez język, z prawej przez wkręt. Wcześniej język był wzdłuż tylnej krawędzi, a przedni lewy narożnik leżał ok. 32 mm od osi język–wkręt. Luz z druku był tam wzmocniony ok. 2,4 razy. Teraz najdalej od tej osi leżą prawe narożniki, ok. 16 mm.
- **Ucho** przy prawym końcu (8 mm szerokości, 2,0 mm grubości, za ścianką gniazd 2,8 mm). Wkręt **ST2,2 × 6,5, łeb stożkowy** w punkcie (67,8; 27,25) wchodzi w blok płyty:
  - wkręt przesunięty o 1,2 mm w stronę środka, tak blisko szczelin styków, jak się da: otwór pilotowy zostaje 1,3 mm od szczeliny;
  - ucho kończy się 1,65 mm za otworem przelotowym (wcześniej 0,75 mm, a wpust łba wychodził poza koniec ucha). Za kieszenią ucha zostaje 1,45 mm ścianki płyty (wcześniej 1,15).
- Wnęka na paznokieć jest przy prawym końcu przedniej krawędzi (x 56,8–62,8). Kołyska z korytkami trzyma ogniwa jak w klinie 6. Klapka jest o 0,6 mm grubsza pod ogniwami, bo koszyk jest wyżej.
- Otwieranie: wykręcić wkręt, prawy koniec opuścić o co najmniej 10° (ok. 8 mm na prawym końcu), klapka obraca się wokół lewej krawędzi kołnierza, potem wysunąć ją w prawo. Zamykanie odwrotnie: język wsunąć pod lewą ściankę, opuścić klapkę na miejsce i wkręcić wkręt.

### Koszyk ogniw: przednia ścianka

- **Koszyk** (ogniwa, styki, klapka, strop) jest przesunięty o **0,75 mm do tyłu** względem rozwiązania solvera (`BASKET_SHIFT`).
- **Powód.** Wszystko, co dno ma nad płaszczyzną podziału, musi zmieścić się w pionowym rzucie otworu skorupy na z = 3 (krawędź ok. y 9,8). Przednia ścianka koszyka stała przedtem na y 9,15–10,15, więc po przycięciu zostawał z niej pasek 0,34 mm. Ten pasek wisiał 0,15–0,25 mm nad płytą, a przy druku zostałby pominięty albo wyszedłby jako luźna nitka. Teraz ścianka stoi na y 9,9–10,9: ma pełny 1 mm i łączy się z półką przylgi klapki.
- **Kolejność budowy.** Ścianki koszyka dokleja się dopiero po przycięciu stropu do strefy luzu od skorupy. Zaokrąglone dno tej strefy podcinało stopę ścianki, a granicę od skorupy i tak wyznacza ostrzejszy rzut otworu.
- **Miejsce na diodę D1.** Po przesunięciu koniec D1 (od strony elementów płytki głównej, 8,7 mm) sięgał górnego tylnego narożnika ścianki koszyka. W dnie jest wycięcie na D1 z luzem 0,3 mm na długości ok. 6 mm. Ścina tylko ten narożnik, a powierzchnia ścięcia jest skierowana w górę, więc nie tworzy nawisu.
- **Kontrola w skrypcie.** Skrypt budujący sprawdza styk z płytą obu ścianek koszyka (wcześniej tylko tylnej) i przerywa budowę, jeśli któraś stoi na płycie w mniej niż 95%.

### Koszyk ogniw: wysokość

- **Koszyk** (ogniwa, gniazda styków, strop, kołyska klapki) jest podniesiony o **0,6 mm** względem rozwiązania solvera (`BASKET_RAISE`, oś ogniw na z 8,0 zamiast 7,4).
- **Powód.** Oś z 7,4 była dobrana w klinie 5 pod język klapki 0,8 mm. Język 1,2 mm przy lewym końcu potrzebuje kieszeni do z 2,8 i ok. 0,6 mm materiału pod szczelinami styków, które zaczynają się teraz na z 3,45 zamiast 2,85. Szczeliny nie sięgają już w płytę, więc ścianki gniazd stoją na płycie całym obrysem.
- **Rezerwa na przewody OLED** za modułem wynosi 2 mm (`WIRE_H`, w solverze było 3 mm). Z montażu klina 6 wystarcza 1–2 mm odstępu modułu od sąsiednich elementów. Podniesiony strop nad przednim ogniwem wchodził w tę rezerwę na 0,16 mm, więc jest w niej wycięty: strop jest tam lokalnie cieńszy (ok. 0,64 mm zamiast 0,8, na długości ok. 9 mm).
- **Zapas do sztywnych elementów.** Między stropem a samym modułem OLED zostaje 0,4–0,5 mm w pionie. Bez rezerwy na przewody podniesienie o 1,2 mm kolidowałoby już z modułem.

## Kontrola (`check_wedge7.py`)

- Wszystkie części są szczelne (0 krawędzi nierozmaitościowych) i każda jest jedną bryłą. Ścianki gniazd i obie ścianki koszyka stoją na płycie w 100% (szczeliny styków zaczynają się 0,45 mm nad płytą).
- Booleany kontroli liczy solver Manifold. EXACT dawał fałszywe kolizje przy stykających się ścianach (płytka na podpórkach). Kontrola dodatnia: 1,00 mm³.

| próba | wynik |
|---|---|
| 1. kolizje w położeniu złożonym | **0** |
| 2. zdejmowanie dna z klapką, stykami i ogniwami pionowo w dół (0,3–25 mm) | **0** |
| 3a. płytka główna zsunięta 0,5 mm w dół skosu przy założonym dnie | 6,5 mm³ z dnem, czyli ogranicznik działa |
| 3b–c. bez dna: zsunięcie 0,5–2,5 mm, potem odsunięcie od ścianki 0,5–5 mm | **0**: płytkę da się wyjąć |
| 3d. odsunięcie od ścianki bez zsunięcia | koliduje: zaczepy trzymają |
| 4a–b. klapka: obrót prawym końcem w dół 3–15° i wysunięcie w prawo | swobodnie od 10° |
| 4c. klapka prosto w dół (bez wkrętu) | koliduje: język trzyma |
| 4d. klapka w prawo bez obrotu | koliduje: przylga trzyma |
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
- **Kapsle: na boku**, oś kapsla poziomo. Okrągłe mają żeberko blokady na górze. „Run” stoi na krótszym końcu pigułki: oś X kapsla (wzdłuż bryły) jest pionowo, tak samo jak w okrągłych.
  - Wierzch kapsli zależy tylko od położenia w poprzek bryły, a ten kierunek leży w płaszczyźnie warstw. Wierzch jest więc pionową ścianką bez schodków, a krzywiznę rysuje sam obrys warstwy. Dotyczy to też „run”.
  - Cena za gładki „run”: wydruk ma 15,6 mm wysokości zamiast 11,8, więc wieża czyszcząca jest wyższa (78 warstw zamiast 59). Wcześniej pigułka leżała długim bokiem poziomo, a krzywizna jej wierzchu biegła wtedy w pionie wydruku, co dawało ryzyko prążków przy brzegach.
  - Kapsle nie mają modelowanych podpór: leżą krawędzią kołnierza wprost na stole. Wcześniej pod każdym była odrywana podpora (osobna bryła w pliku kapsla), ale przeszkadzała przy wysyłaniu projektu do druku.
  - **Druk dwukolorowy, dwa osobne wydruki**: `kapsle-plus-minus.3mf` (biały + czarny) i `kapsel-run.3mf` (biały + czarny). Szczegóły w następnej sekcji.
- Nie ma tu żadnych drobnych zatrzasków ani sprężystych elementów, więc PLA wystarczy.

### Kapsle w dwóch kolorach na X2D

Projekty 3MF zawierają już drukarkę **Bambu Lab X2D 0.4**, proces **0.20 mm Standard** i dwa filamenty **Bambu PLA Basic**. Każdy kapsel ze znakiem jest jednym obiektem z częściami. Korpus ma filament 1, a znak filament 2. Podpory slicera są wyłączone.

1. W Bambu Studio: **Plik → Otwórz projekt** i wybrać `kapsle-plus-minus.3mf` (albo `kapsel-run.3mf`). Na liście obiektów każda część ma swój numer filamentu, a w podglądzie widać kolory: biały korpus i czarny znak.
2. **Filamenty** po lewej: kliknąć ikonę synchronizacji z drukarką albo przy wysyłaniu przypisać filament 1 do szpuli białej, a filament 2 do czarnej w AMS.
3. **Przydział do dysz**: projekt ma tryb automatyczny (najmniej czyszczenia). Wtedy każdy kolor dostaje własną dyszę: korpus lewą (direct drive), znak prawą (bowden), więc między kolorami nie ma przepłukiwania, jest tylko przełączenie dyszy i wieża czyszcząca. Nie używać trybu „jakość” (prawa dysza tylko do podpór).
4. **Pokroić** i wysłać. Próbne cięcie z wiersza poleceń (`make_3mf.py --check`) daje:

| projekt | czas | filament 1 / 2 | warstw | przełączeń dysz |
|---|---|---|---|---|
| `kapsle-plus-minus.3mf` | ok. 17,5 min | 2,1 g / 0,5 g | 59 | 18 |
| `kapsel-run.3mf` | ok. 18 min | 2,2 g / 0,6 g | 78 | 20 |

Masy są z G-code i obejmują wieżę czyszczącą. Przełączenia dysz występują tylko na warstwach ze znakiem, po dwa na warstwę.

Bez plików 3MF (inny slicer albo zmiana profilu): wczytać razem `kapsle-plus-minus.stl` i `kapsle-plus-minus-znaki.stl`. Slicer zapyta, czy wczytać je jako jeden obiekt z wieloma częściami: odpowiedzieć „tak”. Potem części ze znakami przypisać czarny filament. Dla „run” to samo z `kapsel-run.stl` i `kapsel-run-znak.stl`.

Pozostałe części są jednokolorowe (białe), wystarczą pliki STL.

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
8. Włożyć ogniwa, język klapki wsunąć pod lewą ściankę gniazd, opuścić klapkę i przykręcić ją wkrętem.

## Do sprawdzenia i ryzyka

1. **Wargi zaczepów płytki głównej** (1,2 mm, zachodzą 1,7 mm) są drukowane jako nawis na podporach. Jeśli wyjdą zbyt grube, płytka wejdzie ciasno: wtedy przeszlifować wargę od strony płytki.
2. **Wkręty do tworzyw w PLA**: przy pierwszym wkręcaniu nie dokręcać na siłę. Słupki listwy mają tylko 3,5 mm gwintu (ograniczenie: ścianka frontu 1,6 mm nad nimi).
3. **Luz 0,15 mm** przy kapslach i klapce zakłada dobrze skalibrowany przepływ. Przy nadmiarze materiału kapsle mogą ocierać o otwory.
4. Rowek blokady osłabia ściankę przy otworze kapsla; nad rowkiem zostaje 1,6 mm materiału.
5. **Prawy przedni wkręt dna** nie stoi w środku zaokrąglenia (ścianka gniazd styków), więc ma najmniej materiału za wpustem łba: 0,55 mm na samym spodzie. Przy pierwszym wkręcaniu dokręcać ostrożnie. Pozostałe trzy mają 2,7 mm.
6. Kapsle leżą na stole bez podpór, stykając się z nim tylko krawędzią kołnierza. Korpus kapsla ma promień o 1,1 mm mniejszy od kołnierza (w „run” o 0,8 mm), więc jego spód jest nawisem nad stołem. Jeśli dolna część wyjdzie postrzępiona albo kapsel będzie się przewracał, włączyć w Bambu Studio podpory od stołu albo brim.
7. Ryzyka styków i ogniw z klina 6 (grubość blachy, sprężyny) zostają.
8. Projekty 3MF sprawdziłem cięciem z wiersza poleceń Bambu Studio, a nie otwarciem w oknie programu.

## Rendery

`renders/`:
- 01–08: widoki zewnętrzne;
- 09–13: dno zdjęte, wnętrze od spodu, listwa odsunięta, dno z koszykiem;
- 14–24: przekroje (przyciski, kapsel, wkręt listwy, zaczep i ogranicznik płytki głównej, szew, klapka, wkręt dna);
- 25: klapka zdjęta;
- 26–29: części w pozycji druku.

Wszystkie części obudowy są teraz białe, więc w przekrojach skorupa, dno i klapka różnią się tylko cieniem i szczelinami.
