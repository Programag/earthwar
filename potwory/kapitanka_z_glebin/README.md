# Kapitanka z Głębin – postać potwora do gry (3D)

Oryginalna postać: morski potwór w stylu anime. Ma pełną, krągłą sylwetkę i strój dopasowany do ciała, ale całkowicie zakrywający.

## Pliki

- `kapitanka_z_glebin_plansza.jpg`: plansza z widokiem 3/4, przodem, bokiem, tyłem i zbliżeniami twarzy, kurtki i kozaków.
- `kapitanka_z_glebin_*.png`: rendery 1000×1500.
- `kapitanka_z_glebin.glb`: model do gry (Unity, Godot, Unreal, Blender) z teksturami w środku.
- `kapitanka_cialo_pelne.glb`: pełne ciało bez ubrań i włosów, z głową i oczami, z własną teksturą skóry. Baza pod inne stroje. Biust i krocze są gładkie, jak u lalki.
- `tekstury/`: wszystkie tekstury PNG (2048×2048), a `atlas_tekstur.jpg` pokazuje je obok siebie.
- `porownanie_proporcji_T_poza.png`: sylwetka w pozie T na tle obrysu referencji.
- `zrodla/`: skrypty Blendera:
  - `monster.py`: budowa postaci;
  - `fit_sil.py`: dopasowanie proporcji;
  - `face_tex.py`: makijaż;
  - `bake_tex.py`: wypiekanie tekstur.

## Tekstury

- **Cięcia UV:** każda część ma własne rozłożenie UV, cięte jak w modelach do gier: tułów na przód i tył, ręce i nogi na połowy.
- **Wypieczone detale:**
  - przyciemnienia w zagłębieniach i fałdach (ambient occlusion);
  - jaśniejsze wypukłe krawędzie;
  - na ubraniach przeszycia wzdłuż obszyć i mankietów.
- **Skóra pełnego ciała:** zaróżowione kolana, łokcie, knykcie i pięty oraz paznokcie.
- **Twarz:** makijaż jest namalowany dokładnie na kształt głowy:
  - cień na całej górnej powiece;
  - gruba linia rzęs z „jaskółką”;
  - brwi;
  - rumieńce w kreski;
  - piegi;
  - usta na szczelinie ust modelu.
- **Oczy:** okrągłe gałki w oczodołach, z tęczówką namalowaną na teksturze.

## Postać

- **Potwór:**
  - złote oczy z pionową źrenicą, osadzone w oczodołach;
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
