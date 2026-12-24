# Kapitanka z Głębin – postać potwora do gry (3D)

Oryginalna postać: morski potwór w stylu anime. Ma pełną, krągłą sylwetkę i strój dopasowany do ciała, ale całkowicie zakrywający.

## Pliki

- `kapitanka_z_glebin_plansza.jpg`: plansza z widokiem 3/4, przodem, bokiem, tyłem i zbliżeniem twarzy.
- `kapitanka_z_glebin_hero.png`, `_przod.png`, `_bok.png`, `_tyl.png`, `_twarz.png`: rendery 1000×1500 (cieniowanie w stylu anime z obrysem).
- `kapitanka_z_glebin.glb`: model 3D do gry (Unity, Godot, Unreal, Blender). Ma zwykłe materiały PBR w kolorach postaci; obrysu w stylu anime w nim nie ma.
- `porownanie_proporcji_T_poza.png`: sylwetka postaci w pozie T (wypełnienie) na tle obrysu referencji (czerwona linia), obie w tej samej skali.
- `zrodla/`: skrypty Blendera, które budują postać (`monster.py`) i dopasowują proporcje (`fit_sil.py`).

## Postać

- **Potwór:**
  - żółte oczy z pionową źrenicą;
  - płetwy zamiast uszu;
  - włosy w stylu anime, których tylne pasma kończą się mackami z przyssawkami;
  - cztery macki wyrastające z dołu pleców jak ogon;
  - blada, liliowa skóra.
- **Strój kapitanki:**
  - dopasowana kurtka z wysokim kołnierzem, połami z tyłu, złotą lamówką, złotymi guzikami i kremowym żabotem; materiał gładko opina biust i nie wpada w zagłębienie między piersiami;
  - gorset w talii;
  - obcisłe spodnie;
  - skórzane rękawiczki z mankietami, z których wystają pazury;
  - wysokie kozaki z wywiniętą cholewką, grubą podeszwą i paskiem ze złotą sprzączką na kostce.
- **Model do gry:** skóra schowana pod ubraniem jest usunięta, tak jak w modelach do gier, więc nic nie prześwituje przez strój. Dodatkowe zbliżenia: `_kurtka.png`, `_kozaki.png`.
- **Proporcje:** sylwetkę od szyi w dół dopasowałem automatycznie do obrysu wskazanego modelu referencyjnego. Pokrycie obrysów w pozie T wynosi 96,7% z przodu i 96,4% z boku. Głowa z włosami jest zaprojektowana osobno.

## Licencje i źródła

- Model bazowy ciała: [„Free_Stylized_Female_Anime_Base_Body”](https://sketchfab.com/3d-models/fc8056b726d142bcb46bc24810fe5019), autor **Den_Setya**, licencja [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Zmieniłem proporcje i pozę, dodałem strój, głowę, oczy, włosy, płetwy i macki. Przy użyciu postaci w grze trzeba podać autora bazy.
- Referencja proporcji: z modelu „Fredina_Cally3D” (Sketchfab, CC BY) zmierzyłem tylko obrys sylwetki w pozie T. Jego geometrii ani wyglądu nie użyłem.
