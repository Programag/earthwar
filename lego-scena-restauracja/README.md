# Scena w restauracji (LEGO, stop-motion) – 9,7 s

Odtworzenie przesłanego klipu: cztery ujęcia o tym samym układzie i czasie trwania, w tym samym
„filmowym” kadrze. Obraz z zaokrąglonymi rogami na czarnym tle, żółte napisy pod spodem, ciepłe światło
i rozmyte tło.

| Czas | Ujęcie |
|---|---|
| 0,0–1,6 s | Mężczyzna w czarnym garniturze wita gościa, machając rękami. W tle kwiaty w złotym wazonie, jasne okno i bordowa kotara. Napis: *„Ah, Landa, you are here.”* |
| 1,6–4,2 s | Zbliżenie blondynki w zielonym żakiecie. Uśmiech zmienia się w zmartwioną minę, a z prawej wchodzi mężczyzna w czerni. |
| 4,2–5,3 s | Kamera przesuwa się na oficera w szarym mundurze. |
| 5,3–9,7 s | Zbliżenie uśmiechniętego oficera, w rogu zmartwiona kobieta, na końcu wyciemnienie. Napis: *„He’ll be running the security for the premiere.”* |

## Pliki

- `scena_restauracja_lego.mp4`: gotowy film, 1440×1080 (4:3), 30 kl./s.
  Animacja ma 15 póz na sekundę, czyli każda poza trwa 2 klatki, jak w prawdziwym stop-motion.
  Film nie ma dźwięku.
- `ujecie1_powitanie.ldr`, `ujecie2_kobieta.ldr`, `ujecie4_oficer.ldr`: przykładowe pozy z ujęć do otwarcia w BrickLink Studio.
- `klatki_studio.zip`: wszystkie 146 póz (`frame_001.ldr` … `frame_146.ldr`) do animacji poklatkowej w Studio.
- `zrodla/`: generator scen i póz (`film_gen.py`, `ldlib.py`), renderer (three.js) i skrypt montażu (`compose.py`).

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

1. Rozpakuj `klatki_studio.zip` i otwórz pierwszy plik w Studio (*File → Open*).
2. Ustaw kamerę jak w filmie:
   - **ujęcie 1** (klatki 1–25): zbliżenie mężczyzny,
   - **ujęcie 2** (26–63): zbliżenie kobiety,
   - **ujęcie 3** (64–80): przesunięcie kamery w lewo i lekko w górę,
   - **ujęcie 4** (81–146): zbliżenie oficera.
3. Dla każdej klatki kliknij **Render → Photoreal → Add to Queue**. Potem w zakładce **Queue** kliknij **Start rendering**.
4. Połącz obrazy w film z prędkością 15 kl./s, np.:
   `ffmpeg -framerate 15 -i frame_%03d.png -c:v libx264 -pix_fmt yuv420p scena.mp4`.
   Napisy i ramkę dodaj w edytorze wideo.

Rozmycie tła w filmie to efekt głębi ostrości, jak w aparacie telefonu. Jeśli Twój render ze Studio
ma ostre tło, możesz je rozmyć w edytorze wideo albo użyć ostrych klatek bez zmian.
