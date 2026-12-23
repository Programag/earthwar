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
   **Obrót jej twarzy** zmierzono względem szyi, która przy obrocie zostaje na osi głowy.
   Jak na prawdziwej figurce, obraca się tylko głowa z nadrukiem twarzy, a peruka stoi w miejscu:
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

## Dopasowanie do obrysu oryginału (każda klatka)

Pozycje postaci są dopasowane do **obrysów wyciętych z oryginału**, klatka po klatce:

1. Z każdej klatki oryginału model segmentacji (Segment Anything) wycina obrys **całej sylwetki** każdej postaci,
   osobno głowę z włosami i osobno każdą dłoń (`zrodla/outlines.py`, `zrodla/align2.py`).
2. Ten sam obrys jest liczony dla mojej sceny (`zrodla/scenelab.py`).
3. Dla każdej klatki i postaci szukane jest przesunięcie i skala, przy których obrysy się pokrywają
   (korelacja FFT), a wynik zamieniany jest na przesunięcie postaci w 3D (`zrodla/pomiary/align.json`).
4. W ujęciu 1 kąty obu ramion i nadgarstków są dobrane tak, żeby dłonie leżały na obrysach dłoni z oryginału,
   a ramiona w obrysie sylwetki (`zrodla/armfit.py`, `zrodla/pomiary/armfit.json`).
5. Ostrość podąża za przesuniętą postacią.
6. **Bez drgań:** pomiar z pojedynczej klatki ma szum, więc przesunięcia są wygładzone w czasie
   (`zrodla/smooth_align.py`). Oficer stoi w oryginale nieruchomo, więc ma jedno stałe położenie.
   Kobieta i mężczyzna w czerni zmieniają położenie tylko płynnie. Mężczyzna w ujęciu 1 rusza się naprawdę,
   więc usuwany jest tylko szum pomiaru.
7. **Ręce w ujęciu 1** są dopasowane dla całej sekwencji naraz (`zrodla/armfit_dp.py`, algorytm Viterbiego):
   dłonie leżą na obrysach dłoni, ramiona w obrysie sylwetki, ruch jest płynny, dłonie nie zasłaniają twarzy,
   a ramię ma tylko taki zakres ruchu, jaki ma figurka. Gdy dłoni nie widać w oryginale, ręka zostaje opuszczona.
8. Oficer ma ręce z dłońmi, opuszczone wzdłuż ciała, i jak w oryginale jest cały lekko przechylony w prawo
   (linia oczu ok. 4,6°, zmierzona w oryginale). Przechylony jest wokół szyi, więc głowa zostaje na obrysie.
9. **Tło bez zmian światła:** w oryginale kamera się obraca, więc tło przesuwa się w kadrze dokładnie tyle co
   kobieta (zmierzone: krawędź kotary i jej oczy przesuwają się o tyle samo pikseli). Całe tło (złota ściana,
   ciemne drewno, lampy, kotary) przesuwa się więc razem, według zmierzonego ruchu kobiety w oryginale.
   Krawędź kotary leży w tym samym miejscu co w oryginale (różnica do ~12 px). Nic się nie rozjaśnia ani nie gaśnie w czasie.
   Kotary są matowe i ciemne, a tylne światło nie trafia w mężczyznę przy kamerze, więc nie ma jasnych błysków.

**Kontrola:** `porownanie_obrys.mp4` i `porownanie_obrys_klatki.jpg` pokazują mój film z nałożonym
obrysem oryginału (zielony) i obrysem moich postaci (czerwony). Średnie pokrycie sylwetek (IoU, 1,0 = idealnie):
mężczyzna 0,76, kobieta 0,81, oficer 0,53. Same głowy z włosami: 0,84–0,95.

**Kobieta:** obrót zmierzono w oryginale (jak daleko twarz jest odwrócona i ile twarzy zasłaniają włosy).
Do klatki ~94 cała postać stoi odwrócona o ok. 20° w stronę mężczyzny. Potem głowa obraca się w peruce
tylko o ok. 15°, a od klatki ~110 cała postać obraca się w stronę oficera.

## Ruch kamery i postaci (ujęcia 2–4)

**Kamera:**
- Do klatki 95 stoi nieruchomo, jak w oryginale. W klatce 66, przy podmianie głowy kobiety, raz lekko się przesuwa: w oryginale cały kadr zjeżdża wtedy o ~13 px.
- Potem płynnie jedzie w górę i w lewo po gładkiej krzywej (spline), w rytmie stop-motion oryginału.


**Tło:**
- za kobietą są dwie bordowo-brązowe kotary z fałdami (`czesci_wlasne/xcurtain.dat`),
- za jej lewym ramieniem stoi rozmyta postać,
- u góry po lewej jest miękka, stała ciepła poświata (bez lamp, które się włączają i gasną),
- jedna tylna ściana płynnie przechodzi z ciemnego brązu w złoto w czasie jazdy kamery,
- kotary przesuwają się tak, jak w oryginale (prawdziwa kamera także się obracała), więc odsłaniają złote tło.

## Fotorealizm (wygląd zdjęć stop-motion)

Klatki renderuje fizycznie silnik Cycles (Blender 4.2), metodą śledzenia promieni (path tracing). Dzięki temu są:
- światło odbite i miękkie cienie od dużych źródeł,
- jasne okno i lampy w tle, które same oświetlają postacie,
- prawdziwa głębia ostrości z przysłony.

Materiał udaje plastik ABS:
- lekkie prześwitywanie (najbardziej widać na żółtej skórze),
- zaokrąglone krawędzie z wypraski, które łapią światło,
- mikrorysy, odciski palców i zmienna szorstkość powierzchni.

Zasady stop-motion:
- Render jest szybki (ok. 5–6 s na klatkę, całość ok. 12 minut).
- Renderowanych jest tylko 125 unikalnych „zdjęć”. Tam, gdzie oryginał powtarza zdjęcie (animacja na „dwójkach”), powtarza je też film, razem z tym samym szumem i ziarnem.
- Każde zdjęcie ma własne drobne wahanie naświetlenia i balansu bieli.
- Dochodzi aberracja chromatyczna obiektywu telefonu.

## Twarze, stroje i fryzury

Nadruki twarzy zostały obrysowane ze zdjęć i nałożone na walec głowy jako wektorowe części LDraw (`czesci_wlasne/xhead_*.dat`).
Podglądy obrysów są w `zrodla/twarze/`. Źródła:
- **Mężczyzna** (kreski na policzkach i dołek): z klatek 0–3 oryginału.
- **Oficer i kobieta, strona uśmiechnięta** (klasyczna twarz LEGO): z ostrego, frontalnego zdjęcia klasycznej głowy od użytkownika.
  Zdjęcie dało też prawdziwą proporcję nadruku do głowy (oczy ±3,67 LDU od środka), według której przeliczono kamery.
- **Kobieta, strona zmartwiona:** z wizualizacji produktu „Sad Head” (The Minifig Co., https://minifigco.com/products/sad-head).
  Obrót głowy na zdjęciu (−33,6°) wyznaczono z położenia oczu, a białe odblaski przecinające nadruk wypełniono.

**Stroje** to tekstury zdjęciowe odwzorowane z oryginału (`czesci_wlasne/tex/`): przód tułowia zrzutowany przez dopasowaną kamerę.
- Mężczyzna: klatka 0.
- Oficer: kołnierz z klatki 200, pierś z klatki 140.

Na teksturach poprawiono trzy rzeczy:
- znak wodny autora oryginału wycięto i wypełniono otaczającą fakturą,
- runy na patkach i symbole na odznakach usunięto, a puste miejsca wypełniono z najbliższego otoczenia, w tej samej fakturze,
- bluzka kobiety jest w oryginale zasłonięta włosami, więc ma nadruk wektorowy.

**Fryzura kobiety** to część 85974 (długie fale z lokiem na czole), jak w oryginale.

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

## Stroje

Stroje odwzorowano z powiększonych kadrów oryginału jako własne nadruki na zwykłym tułowiu 973.
Wektorowe wersje nadruków (zapasowe) są w `czesci_wlasne/`:
- `xtorso_man.dat`:
  - czarna marynarka z szarą lamówką klap,
  - jasnoszara koszula,
  - czarny krawat w kropki,
  - biała poszetka, guzik i kieszenie.
- `xtorso_woman.dat`: bluzka w kolorze piaskowej zieleni (Sand Green), w wojskowym stylu:
  - ciemny kołnierz,
  - listwa z guzikami,
  - kieszenie z patkami.
- `xtorso_officer.dat`: grafitowa bluza mundurowa:
  - czarne patki na kołnierzu ze srebrną lamówką,
  - brązowa koszula z czarnym krawatem,
  - srebrne obszycie klap i guziki,
  - baretki, wstążka, krzyż i dwie odznaki.

  Symbole nazistowskie (runy, orzeł, swastyka) celowo pominięto.

Ręce i nogi mają kolory strojów: czarne, piaskowa zieleń i grafitowe.

**BrickLink Studio:** przed otwarciem klatek skopiuj trzy pliki z `czesci_wlasne/` do folderu części własnych Studio:
- Windows: `C:\Users\<użytkownik>\AppData\Local\Stud.io\CustomParts\parts`
- macOS: `~/Library/Application Support/Stud.io/CustomParts/parts`

Potem uruchom Studio ponownie.

## Pliki

- `scena_restauracja_lego.mp4`: gotowy film, 1440×1080 (4:3), 30 kl./s, z dźwiękiem.
- `klatki_studio.zip`: 248 modeli LDraw (`ref_000.ldr` … `ref_247.ldr`), po jednym na każdą klatkę oryginału.
  Otwierają się w BrickLink Studio.
- `ujecie1_powitanie.ldr`, `ujecie2_kobieta.ldr`, `ujecie4_oficer.ldr`: przykładowe klatki z każdego ujęcia.
- `zrodla/`: generator scen i świateł (`film3_gen.py`, `ldlib.py`), renderer z mapą głębi (`film2.html`, `shoot3.js`),
  postprodukcja: bokeh, halacja i gradacja (`post.py`), montaż z napisami (`compose.py`).
- `zrodla/pomiary/`: skrypty pomiarowe i ich wyniki: tor kamery, pozy rąk, śledzenie oczu, dopasowanie do obrysów.
- `porownanie_obrys.mp4`, `porownanie_obrys_klatki.jpg`: mój film z nałożonym obrysem oryginału.

## Czym się różni od oryginału

- **Twarze** są obrysowane z oryginału, więc kształty się zgadzają, ale to wektorowe uproszczenie zdjęcia, a nie skan nadruku.
- **Fryzury mężczyzn** (3901) to najbliższe dostępne części, a nie identyczne.
- **Stroje** to odtworzone nadruki (patrz wyżej), uproszczone względem oryginału i bez symboli nazistowskich.
- **Obrysy nie pokrywają się wszędzie idealnie.** Najsłabiej: oficer na lewej krawędzi kadru w ujęciu 2
  (widać go tylko częściowo), mężczyzna w czerni przy prawej krawędzi przy wejściu i na końcu jazdy kamery,
  tułów oficera w zbliżeniu oraz górna część fryzury kobiety (inna część niż w oryginale).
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
