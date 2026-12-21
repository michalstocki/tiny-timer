# Film: ewolucja obudowy

[`ewolucja-obudowy.mp4`](ewolucja-obudowy.mp4): 1080 × 1920 px, 60 kl./s, 9,9 s, bez dźwięku. Scena: [`ewolucja-obudowy.blend`](ewolucja-obudowy.blend) (Blender 5.2, EEVEE).

| Od [s] | Wersja | Model w historii gita |
| --- | --- | --- |
| 0,0 | prostokątna (iteracja 2, płaski stos) | `81e6463~1:docs/obudowa/` |
| 1,0 | klin 1, pierwsza postać (trapez) | `97d3377:docs/obudowa-klin/` |
| 1,9 | klin 1, ostateczny (trójkąt) | `81e6463~1:docs/obudowa-klin/` |
| 2,8 | klin 2 | `81e6463~1:docs/obudowa-klin-2/` |
| 3,7 | klin 3 | `81e6463~1:docs/obudowa-klin-3/` |
| 4,6 | klin 4 | [`docs/obudowa-klin-4/`](../obudowa-klin-4/README.md) |
| 5,5 | klin 5 | [`docs/obudowa-klin-5/`](../obudowa-klin-5/README.md) |
| 6,4 | klin 6 | [`docs/obudowa-klin-6/`](../obudowa-klin-6/README.md) |
| 7,3 | klin 7 | [`docs/obudowa-klin-7/`](../obudowa-klin-7/README.md) |

Pominięty jest klin 3.1 (poprawka klina 3). Szare w modelach źródłowych panele przednie i klapki baterii mają w filmie biały kolor korpusu; pozostałe kolory są oryginalne.

## Przejścia

Dwa pierwsze przejścia (prostokątna → klin 1 trapez → klin 1) to „pączkowanie”: wersja kurczy się do 70 % (0,25 s), w najmniejszym punkcie zostaje podmieniona i następna rośnie z lekkim przestrzeleniem do 100 % (0,33 s). Skala liczy się od środka podstawy, więc model stoi na podłodze. Podmianę maskuje lekki morfing w modyfikatorze węzłów geometrii `morfing`: w ostatnich klatkach kurczenia punkty powłoki starej wersji przesuwają się w stronę najbliższego punktu powłoki nowej, a nowa zaczyna w połowie drogi ku starej i w ciągu 10 klatek wraca do własnego kształtu. Wnętrze (wyświetlacz, płytki) przesuwa się razem z najbliższym fragmentem powłoki. Morfing rzutuje na ukryte kopie wersji w kolekcji „bazy morfingu”. Dalsze kliny są do siebie podobne, więc między nimi zostaje twardy przeskok bez kurczenia, żeby różnice były widoczne (liczbę przejść z pączkowaniem ustawia stała `BUDDING`).

## Kamera

Kamera wisi na ramieniu obiektu `slonce` i zawsze patrzy w środek modelu. Całym ruchem steruje jeden parametr, `slonce["dzien"]` od 0 do 1: wysokość nad horyzontem idzie 20° → 50° → 32° (na końcu widać znaki na przyciskach klina 7), azymut od prawego boku (58°) przez front do lewego boku (−50°). Ruch jest typu ease-in-out, a ostatnie 0,5 s to nieruchome ujęcie. Tempo zmienia się w Graph Editorze na tej jednej krzywej.

## Ponowny render

Skrypt [`tools/enclosure/film_evolution.py`](../../tools/enclosure/film_evolution.py) pobiera modele z gita, buduje scenę, liczy klatki i skleja film. Komendy są w jego nagłówku, a czasy wersji, kąty i kolor tła w stałych na początku.
