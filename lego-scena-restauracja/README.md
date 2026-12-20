# Scena w restauracji (LEGO, stop-motion) – 9,67 s, z dźwiękiem

Odtworzenie przesłanego klipu. Cztery ujęcia mają ten sam układ i ten sam czas co oryginał,
a także ten sam „filmowy” kadr: obraz z zaokrąglonymi rogami na czarnym tle, żółte napisy pod spodem,
ciepłe światło i rozmyte tło.

| Czas | Ujęcie | Animacja |
|---|---|---|
| 0–1,63 s | Mężczyzna w czarnym garniturze wita gościa: płynnie unosi ręce, gestykuluje i macha dłonią. Napis *„Ah, Landa, you are here.”* | „na jedynkach”, czyli 30 póz/s |
| 1,63–3,9 s | Zbliżenie blondynki. Z prawej wchodzi mężczyzna w czerni, a ona przestaje się uśmiechać (podmiana twarzy jak w stop-motion). Potem powoli spuszcza głowę, a kamera delikatnie najeżdża. | „na dwójkach”, czyli 15 póz/s |
| 3,9–5,35 s | Płynna jazda kamery na oficera w szarym mundurze. Napis *„Emmanuelle, this is Colonel Hans Landa of the SS”* | 15 póz/s |
| 5,35–8,5 s | Zbliżenie oficera, który mówi i lekko porusza głową, a w rogu zmartwiona kobieta. Napis *„He’ll be running the security for the premiere.”*, potem wyciemnienie (8,13–8,5 s) i czarny ekran do końca dźwięku. | 15 póz/s |

Ruchy są wyliczane z póz kluczowych i płynnie interpolowane. Kamera lekko się kołysze, jak przy filmowaniu z ręki.
Czasy napisów, cięć i wyciemnienia zmierzono klatka po klatce w oryginale.

## Pliki

- `scena_restauracja_lego.mp4`: gotowy film, 1440×1080 (4:3), 30 kl./s.
  **Ścieżka dźwiękowa pochodzi z przesłanego klipu.** Prawa do niej mają jego autor i twórcy filmu,
  o tym trzeba pamiętać przy publikacji.
- `ujecie1_powitanie.ldr`, `ujecie2_kobieta.ldr`, `ujecie4_oficer.ldr`: przykładowe pozy z ujęć do otwarcia w BrickLink Studio.
- `klatki_studio.zip`: wszystkie 155 póz (`frame_001.ldr` … `frame_155.ldr`) do animacji poklatkowej w Studio.
- `zrodla/`: generator scen i animacji (`film_gen.py`, `ldlib.py`), renderer (three.js) i skrypt montażu (`compose.py`).

## Użyte elementy (biblioteka LDraw / Studio)

- **Mężczyzna w czerni:** tułów 973p18 (garnitur z krawatem), głowa 3626cpx5, włosy 25972.
- **Kobieta:** tułów 973pbj w kolorze Sand Green, włosy 40251 (Bright Light Yellow).
  Głowa 3626cp8s jest dwustronna: z jednej strony uśmiech, z drugiej zmartwienie.
  Minę zmienia się, obracając głowę o 180°.
- **Oficer:** tułów 973pu3 w kolorze Dark Bluish Grey, głowa 3626bp01, włosy 21788 (Reddish Brown).
- **Dekoracje:** kotary ze stosów 3062b (Dark Red), filar z 3062b (Dark Brown), wazon z 3941 i 4740 (Pearl Gold),
  kwiaty 4728 i 3741, a w tle pięciu gości restauracji.

## Jak to zrobić w BrickLink Studio

Studio nie animuje rąk ani głów ludzików. Moduł Animation ma tylko efekty *Building sequence* i *Revolve*.
Scenę robi się więc poklatkowo:

1. Rozpakuj `klatki_studio.zip` i otwieraj kolejne pliki w Studio (*File → Open*).
2. Ustaw kamerę jak w filmie:
   - **ujęcie 1** (klatki 1–49): zbliżenie mężczyzny,
   - **ujęcie 2** (50–84): zbliżenie kobiety,
   - **ujęcie 3** (85–107): przesunięcie kamery w lewo i lekko w górę,
   - **ujęcie 4** (108–155): zbliżenie oficera.
3. Dla każdej klatki kliknij **Render → Photoreal → Add to Queue**. Potem w zakładce **Queue** kliknij **Start rendering**.
4. Połącz obrazy w edytorze wideo:
   - ujęcie 1 po 1 klatce filmu na pozę (30 kl./s),
   - pozostałe ujęcia po 2 klatki filmu na pozę,
   - na końcu dodaj napisy i dźwięk.

Rozmycie tła w filmie to efekt głębi ostrości, jak w aparacie telefonu. Jeśli Twój render ze Studio
ma ostre tło, możesz je rozmyć w edytorze wideo albo użyć ostrych klatek bez zmian.
