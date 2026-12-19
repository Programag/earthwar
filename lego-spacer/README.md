# Ludzik LEGO na spacerze – film 10 s

| Plik | Co to jest |
|---|---|
| `spacer_ludzika_lego.mp4` | Gotowy film: 10 s, 1920×1080, 25 kl./s. Ludzik idzie chodnikiem wzdłuż ulicy, kamera jedzie obok niego, a w połowie ludzik odwraca głowę do kamery. |
| `ulica_scena.ldr` | Cała scena (ulica, kamienice, latarnie, drzewa i ludzik) w formacie LDraw. Otwiera się ją w BrickLink Studio. |
| `klatki_studio.zip` | 100 plików `klatka_001.ldr` … `klatka_100.ldr`. Każdy to scena z ludzikiem w kolejnej pozie chodu (10 kl./s × 10 s). Służą do zrobienia animacji poklatkowej w Studio. |
| `zrodla/` | Generator sceny i póz (`gen.py`) oraz renderer (three.js + Playwright), którym zrobiono film. |

Wszystkie elementy pochodzą z oficjalnej biblioteki LDraw, tej samej, której używa Studio. Są to m.in.:
- płyty drogowe 44336p01 i płyty 3811,
- cegły 3004 i 3005,
- latarnie z 3062b i 4740,
- drzewa 3471 i 2435,
- ludzik: 3626bp01, 3901, 973p0l, 3818/3819, 3820, 3815, 3816/3817.

## Jak to zrobić w BrickLink Studio

Moduł animacji w Studio (**Render → zakładka Animation**) obsługuje tylko efekty
**Building sequence** (model budowany klocek po klocku) i **Revolve** (kamera krąży wokół modelu).
Nie ma osi czasu ani klatek kluczowych dla rąk i nóg ludzika. Chodzący ludzik wymaga więc
animacji poklatkowej (stop-motion): każda poza to osobny model, który się renderuje i potem skleja w film.

1. **Scena:** otwórz `ulica_scena.ldr` przez *File → Open* lub *File → Import*.
   Studio wczytuje pliki LDraw (.ldr/.mpd). Możesz ją zapisać jako `.io` i dalej edytować.
2. **Klatki:** rozpakuj `klatki_studio.zip`. Dla każdego pliku `klatka_NNN.ldr`:
   - otwórz plik,
   - ustaw kamerę zawsze tak samo, np. widok z przodu obejmujący cały chodnik.
     Ludzik przechodzi ok. 28 wypustek, więc jedno ujęcie z daleka wystarczy,
   - kliknij **Render**, zakładka **Photoreal**, rozdzielczość np. 1920×1080,
     a potem **Add to Queue**.
3. W oknie Render, w zakładce **Queue**, kliknij **Start rendering**. Studio wyrenderuje wszystkie klatki po kolei.
4. **Sklejanie w film:** nazwij obrazy `klatka_001.png` … `klatka_100.png` i połącz je w dowolnym
   edytorze wideo (10 kl./s daje 10 s). Możesz też użyć ffmpeg:
   ```
   ffmpeg -framerate 10 -i klatka_%03d.png -c:v libx264 -pix_fmt yuv420p spacer.mp4
   ```

Chcesz płynniejszy ruch (więcej klatek)? Wygeneruj je ponownie z innym fps, np.
`python3 zrodla/gen.py 25` utworzy 250 klatek. Do uruchomienia potrzebny jest Python z numpy.
