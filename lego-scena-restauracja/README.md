# Scena w restauracji (LEGO, stop-motion) – odtworzenie 1:1, 9,67 s, z dźwiękiem

Ta wersja powstała z analizy oryginalnego klipu klatka po klatce: **każda z 248 klatek obrazu odpowiada
dokładnie tej samej klatce oryginału**. Ułożenie postaci i ruch kamery nie są wymyślone, tylko
zmierzone w oryginale.

## Jak to zostało zmierzone

1. **Ujęcie 1 (klatki 0–48):** w każdej klatce wykryte są twarz mężczyzny (żółta plama), oboje oczu i obie dłonie.
   - Z oczu i szerokości twarzy wynika położenie kamery oraz skręt i przechylenie głowy.
   - Z pozycji dłoni dobierane są kąty obu ramion.
   - Dopasowano też wspólne parametry kamery: obiektyw ~60° (iPhone z bardzo bliska), lekko pochylony w dół.
   - Dłonie, które wychodzą poza kadr, zostają tuż za krawędzią na tej samej wysokości.
2. **Ujęcia 2–4 (klatki 49–247):** oczy kobiety i oficera są śledzone w każdej klatce.
   - Z nich wynika tor kamery. Przez ~2 s kamera stoi, potem jedzie w lewo i w górę (klatki ~96–177).
   - Wzajemne ustawienie postaci w 3D wynika z klatek, w których widać oczy obojga.
   - Mężczyzna w czerni wchodzi z prawej w klatkach 54–66. Jego tor odczytano z położenia głowy i dłoni.
3. **Podmiana twarzy kobiety** (uśmiech na zmartwienie) jest dokładnie w tej samej klatce co w oryginale (nr 66).
   **Obrót jej głowy** zmierzono względem szyi, która przy obrocie zostaje na osi głowy:
   - do klatki ~87 twarz jest frontalna,
   - potem w kolejnych krokach stop-motion obraca się w lewo kadru, w stronę oficera, aż do ok. 38–39°.
   Solver kamery uwzględnia, że oczy przesuwają się przez obrót głowy, a nie przez ruch kamery.
   Tor kamery i przechylenia głów są wygładzone, żeby szum pomiaru nie powodował drgań.
4. **Rytm animacji:** ujęcie 1 ma nową pozę w każdej klatce, a dalej kolejne pozy trwają po 2 klatki, jak w oryginale.
5. **Czasy cięć, napisów, wyciemnienia** (8,13–8,5 s) **i czarnego ekranu do końca** są takie same jak w oryginale.
   Wielkość i położenie napisów też zmierzono.
6. Na koniec render porównano z oryginałem przez nakładanie obrazów. Na tej podstawie poprawiono:
   - skalę głów (prawdziwe głowy są większe względem rozstawu oczu niż nadruki LDraw),
   - kolory (np. złote włosy i grafitowy mundur zmierzone z pikseli oryginału),
   - tło.

Ścieżka dźwiękowa pochodzi z przesłanego klipu. Prawa do niej mają jego autor i twórcy filmu,
o tym trzeba pamiętać przy publikacji.

## Oświetlenie i „kinowy” wygląd

Oświetlenie i obróbkę porównano z oryginałem i odtworzono je w kilku krokach:
- **Światło dla każdego ujęcia osobno:**
  - miękkie, ciepłe światło główne z boku, dzięki któremu twarze mają cieniowanie,
  - mocne światła konturowe z tyłu, jak okno i lampy w oryginale, które dają świetliste krawędzie włosów, ramion i głów,
  - bardzo mało światła wypełniającego.
- **Błyszczący plastik:** odbicia otoczenia na głowach, włosach i czarnym garniturze.
- **Bokeh** liczony z mapy głębi, jak w obiektywie makro iPhone'a. Tło jest gładko rozmyte, jasne punkty rozlewają się w krążki, a ostra postać nie „przecieka” w tło.
- **Halacja:** ciepła poświata wokół jasnego okna i lamp, nachodząca na krawędzie postaci.
- **Gradacja kolorów:** każda klatka ma dopasowany histogram jasności i kolor do tej samej klatki oryginału. Średnia jasność różni się od oryginału o ok. 1–2 na 255, a ujęcie 2 jest ciemne jak w oryginale.
- **Wykończenie:** lekka miękkość obiektywu, ziarno, winieta i ramka z zaokrąglonymi rogami.

## Pliki

- `scena_restauracja_lego.mp4`: gotowy film, 1440×1080 (4:3), 30 kl./s, z dźwiękiem.
- `klatki_studio.zip`: 248 modeli LDraw (`ref_000.ldr` … `ref_247.ldr`), po jednym na każdą klatkę oryginału.
  Otwierają się w BrickLink Studio.
- `ujecie1_powitanie.ldr`, `ujecie2_kobieta.ldr`, `ujecie4_oficer.ldr`: przykładowe klatki z każdego ujęcia.
- `zrodla/`: generator scen i świateł (`film3_gen.py`, `ldlib.py`), renderer z mapą głębi (`film2.html`, `shoot3.js`),
  postprodukcja: bokeh, halacja i gradacja (`post.py`), montaż z napisami (`compose.py`).
- `zrodla/pomiary/`: skrypty pomiarowe i ich wyniki: tor kamery, pozy rąk, śledzenie oczu.

## Czym się różni od oryginału

- **Twarze i stroje** to standardowe elementy z biblioteki LDraw (której używa też Studio):
  - mężczyzna ma klasyczną twarz bez kresek na policzkach,
  - mundur oficera to szara marynarka z krawatem, bez odznaczeń,
  - kobieta w ujęciu 4 ma otwarte, zmartwione oczy (w oryginale spuszcza wzrok).
- W kilku krótkich klatkach przejściowych ujęcia 1 (opuszczone ręce: klatki 5–6, 18–20, 26–28)
  model LDraw nie sięga dokładnie tam, gdzie były ręce prawdziwej figurki. Różnica to do kilkunastu procent kadru.
- **Tło** jest odtworzone z grubsza (okno, „schodkowa” zasłona, kwiaty, złota ściana, lampy, goście),
  bo w oryginale jest mocno rozmyte.
- Brak znaku wodnego autora oryginału.

## BrickLink Studio

Studio nie animuje rąk ani głów ludzików. Moduł Animation ma tylko efekty *Building sequence* i *Revolve*.
Scenę robi się więc poklatkowo:
1. Otwórz kolejne pliki `ref_NNN.ldr`.
2. Ustaw kamerę jak w odpowiadającej klatce oryginału.
3. Kliknij **Render → Add to Queue**, a potem **Start rendering**.
4. Połącz obrazy w 30 kl./s i dodaj dźwięk.
