"""Serwer mapy: bez przerwy szuka ludzi na kamerach i podaje mapie gotową listę.

Każda kamera daje po jednej klatce na obieg. Klatka zostaje tylko w pamięci na czas
sprawdzenia: nic nie jest nagrywane, nie ma rozpoznawania twarzy ani tożsamości.
"""
import gzip, hashlib, json, os, queue, random, re, subprocess, threading, time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

import numpy as np
import onnxruntime as ort

KATALOG = Path(os.environ.get("KATALOG", Path(__file__).resolve().parent.parent))
PORT = int(os.environ.get("PORT", 8080))
HOST = os.environ.get("HOST", "")
OBIEG = int(os.environ.get("OBIEG", 300))        # co ile sekund sprawdzać kamerę bez ludzi
OBIEG_LUDZIE = int(os.environ.get("OBIEG_LUDZIE", 90))  # ... i kamerę, na której są ludzie
OBIEG_ZDJECIA = max(OBIEG, 300)                  # zdjęcia i tak zmieniają się co kilka minut
POBIERANIE = int(os.environ.get("POBIERANIE", 16))
MODELE = int(os.environ.get("MODELE", os.cpu_count() or 1))
PROG = 0.5
W, H = 832, 480
UA = "Mozilla/5.0 (X11; Linux x86_64) kamery-mapa/1.0"


# --- Klatka z kamery ---------------------------------------------------------

def tekst(url):
    with urlopen(Request(url, headers={"User-Agent": UA}), timeout=10) as r:
        return r.read(1_000_000).decode("utf-8", "replace"), r.url


def wariant(url):
    """Z listy jakości wybiera najmniejszą, na której widać jeszcze sylwetki."""
    for _ in range(3):
        t, baza = tekst(url)
        if "#EXT-X-STREAM-INF" not in t:
            return url
        v = [(int(m[1]) if (m := re.search(r"RESOLUTION=\d+x(\d+)", a)) else 0, b.strip())
             for a, b in re.findall(r"(#EXT-X-STREAM-INF[^\n]*)\n(?:#[^\n]*\n|\s*\n)*([^#\s][^\n]*)", t)]
        if not v:
            raise ValueError("pusta lista")
        v.sort(key=lambda x: x[0])
        url = urljoin(baza, next((x for x in v if x[0] >= 720), v[-1])[1])
    return url


def adres(kam):
    rodzaj, a = kam[3], kam[4]
    minuta = int(time.time() // 60)
    if rodzaj == "v":
        return wariant(a)
    if rodzaj == "k":
        return f"https://imgproxy.windy.com/_/full/plain/current/{a}/original.jpg?t={minuta}"
    if rodzaj == "y":
        return f"https://i.ytimg.com/vi/{a}/maxresdefault_live.jpg?t={minuta}"
    return f"{a}{'&' if '?' in a else '?'}t={minuta}"


def klatka(kam):
    """Zwraca klatkę RGB zmieszczoną w kadrze modelu (bez pasów)."""
    url = adres(kam)
    opcje = ["-skip_frame", "nokey", "-live_start_index", "-1"] if kam[3] == "v" else []
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-nostdin", "-threads", "1", "-protocol_whitelist", "http,https,httpproxy,tcp,tls,crypto",
         "-rw_timeout", "12000000", "-user_agent", UA, *opcje, "-i", url, "-an", "-frames:v", "1",
         "-vf", f"scale={W}:{H}:force_original_aspect_ratio=decrease", "-pix_fmt", "rgb24",
         "-c:v", "ppm", "-f", "image2pipe", "-"],
        capture_output=True, timeout=30)
    m = re.match(rb"P6\s+(\d+)\s+(\d+)\s+255\s", p.stdout)
    if not m:
        raise ValueError(" | ".join(p.stderr.decode("utf-8", "replace").split("\n")[:2])[:160] or "brak klatki")
    w, h = int(m[1]), int(m[2])
    return np.frombuffer(p.stdout, np.uint8, w * h * 3, m.end()).reshape(h, w, 3)


# --- Szukanie sylwetek -------------------------------------------------------

def siatka():
    g, s = [], []
    for k in (8, 16, 32):
        x, y = np.meshgrid(np.arange(W // k), np.arange(H // k))
        g.append(np.stack((x, y), 2).reshape(-1, 2))
        s.append(np.full((x.size, 1), k))
    return np.concatenate(g), np.concatenate(s)


SIATKA, KROK = siatka()


def pokrycie(a, b):
    i = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i + 1e-9)


def ludzie(sesja, img):
    """Prostokąty [lewo, góra, prawo, dół, pewność] w ułamkach szerokości i wysokości obrazu."""
    h, w = img.shape[:2]
    kadr = np.full((H, W, 3), 114, np.float32)
    kadr[:h, :w] = img[:, :, ::-1]
    y = sesja.run(None, {"images": kadr.transpose(2, 0, 1)[None]})[0][0]
    p = y[:, 4] * y[:, 5]
    i = np.flatnonzero(p >= PROG)
    i = i[np.argsort(-p[i])]
    sr = (y[i, :2] + SIATKA[i]) * KROK[i]
    pol = np.exp(y[i, 2:4]) * KROK[i] / 2
    r = np.clip(np.concatenate((sr - pol, sr + pol), 1) / (w, h, w, h), 0, 1)
    wynik = []
    for b, q in zip(r.tolist(), p[i].tolist()):
        if all(pokrycie(b, c) < 0.5 for c in wynik):
            wynik.append([*b, q])
    return wynik


# --- Pilnowanie kamer --------------------------------------------------------

class Kamera:
    def __init__(self, dane):
        self.dane, self.ostatnio, self.start, self.co = dane, 0.0, 0.0, OBIEG
        self.zajeta, self.dziala = False, False
        self.boxy, self.stale, self.blad = [], [], ""

    def wynik(self, boxy, teraz):
        """Sylwetka, która od 10 minut tkwi w tym samym miejscu, to plakat albo pomnik."""
        for s in self.stale:
            b = next((b for b in boxy if pokrycie(s["b"], b) > 0.8), None)
            if b:
                s["n"], s["b"] = s["n"] + 1, b
            else:
                s["n"] = min(s["n"], 8) - 1
        self.stale = [s for s in self.stale if s["n"] > 0]
        for b in boxy:
            if not any(pokrycie(s["b"], b) > 0.8 for s in self.stale):
                self.stale.append({"b": b, "n": 1, "t": teraz})
        self.boxy = [b for b in boxy if not any(
            s["n"] > 5 and teraz - s["t"] > 600 and pokrycie(s["b"], b) > 0.8 for s in self.stale)]
        if self.dane[3] != "v":
            self.co = OBIEG_ZDJECIA
        else:
            self.co = OBIEG_LUDZIE if self.boxy else OBIEG


class Straznik:
    def __init__(self, kamery):
        self.kamery = [Kamera(k) for k in kamery]
        random.shuffle(self.kamery)
        self.blokada = threading.Lock()
        self.klatki = queue.Queue(maxsize=MODELE * 4)

    def nastepna(self):
        """Kamera najbardziej spóźniona; jeszcze niesprawdzone idą przodem."""
        teraz = time.time()
        with self.blokada:
            wolne = [k for k in self.kamery if not k.zajeta and teraz - k.start >= k.co]
            if not wolne:
                return None
            k = max(wolne, key=lambda k: (teraz - k.start) / k.co)
            k.zajeta, k.start = True, teraz
            return k

    def pobieraj(self):
        while True:
            k = self.nastepna()
            if not k:
                time.sleep(0.5)
                continue
            try:
                self.klatki.put((k, klatka(k.dane)))
            except Exception as e:
                with self.blokada:
                    k.zajeta, k.dziala, k.boxy, k.ostatnio, k.co = False, False, [], time.time(), OBIEG * 2
                    k.blad = f"{type(e).__name__}: {e}"[:160]

    def licz(self):
        o = ort.SessionOptions()
        o.intra_op_num_threads = 1
        o.inter_op_num_threads = 1
        sesja = ort.InferenceSession(str(KATALOG / "people.onnx"), o, providers=["CPUExecutionProvider"])
        while True:
            k, img = self.klatki.get()
            boxy, ok = [], True
            try:
                boxy = ludzie(sesja, img)
            except Exception as e:
                ok, k.blad = False, repr(e)[:160]
            with self.blokada:
                k.wynik(boxy, time.time())
                k.zajeta, k.dziala, k.ostatnio = False, ok, time.time()

    def stan(self):
        teraz = time.time()
        with self.blokada:
            spr = [k for k in self.kamery if k.ostatnio]
            return {
                "czas": int(teraz),
                "kamer": len(self.kamery),
                "sprawdzone": len(spr),
                "dziala": sum(k.dziala for k in spr),
                # najstarszy wynik wśród działających kamer, w sekundach
                "wiek": int(max((teraz - k.ostatnio for k in spr if k.dziala), default=0)),
                "ludzie": {k.dane[4]: [[round(v, 4) for v in b] for b in k.boxy] for k in self.kamery if k.boxy},
            }

    def start(self):
        for cel, ile in ((self.pobieraj, POBIERANIE), (self.licz, MODELE)):
            for _ in range(ile):
                threading.Thread(target=self.watek, args=(cel,), daemon=True).start()

    @staticmethod
    def watek(cel):
        try:
            cel()
        except BaseException:  # bez wątku serwer tylko udawałby, że działa: lepszy restart
            import traceback
            traceback.print_exc()
            os._exit(1)


# --- Strona i lista dla mapy -------------------------------------------------

def czytaj_kamery(html):
    i = html.index("const CAMS=") + len("const CAMS=")
    return json.JSONDecoder().raw_decode(html[i:])[0]


class Pamiec:
    """Gotowe odpowiedzi, żeby wielu widzów naraz nie obciążało serwera."""

    def __init__(self, straznik, html):
        self.straznik, self.blokada, self.do = straznik, threading.Lock(), 0
        self.strona = self.paczka(html.encode(), "text/html; charset=utf-8")
        self.lista = None

    @staticmethod
    def paczka(tresc, typ):
        z = gzip.compress(tresc, 6)
        return z, typ, '"' + hashlib.sha256(z).hexdigest()[:20] + '"'

    def daj(self, sciezka):
        if sciezka in ("/", "/index.html"):
            return self.strona
        if sciezka == "/ludzie.json":
            with self.blokada:
                if time.time() >= self.do:
                    t = json.dumps(self.straznik.stan(), separators=(",", ":")).encode()
                    self.lista, self.do = self.paczka(t, "application/json"), time.time() + 3
                return self.lista
        return None


class Obsluga(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version, sys_version = "mapa", ""
    timeout = 20
    pamiec = None

    def do_GET(self):
        sciezka = self.path.split("?")[0]
        if sciezka in ("/people.onnx", "/people-nano.onnx", "/people-find.onnx", "/people-real.onnx", "/people-quick.onnx"):
            return self.plik(KATALOG / sciezka[1:])
        x = self.pamiec.daj(sciezka)
        if not x:
            return self.wyslij(404, b"", "text/plain")
        if self.headers.get("If-None-Match") == x[2]:
            return self.wyslij(304, b"", x[1], x[2])
        self.wyslij(200, x[0], x[1], x[2], True)

    do_HEAD = do_GET

    def naglowki(self, kod, dlugosc, typ, znak=None, gz=False, cache="no-cache"):
        self.send_response(kod)
        for n, v in (("Content-Type", typ), ("Content-Length", str(dlugosc)), ("Cache-Control", cache),
                     ("Access-Control-Allow-Origin", "*"), ("X-Content-Type-Options", "nosniff")):
            self.send_header(n, v)
        if znak:
            self.send_header("ETag", znak)
        if gz:
            self.send_header("Content-Encoding", "gzip")
        self.end_headers()

    def wyslij(self, kod, tresc, typ, znak=None, gz=False):
        self.naglowki(kod, len(tresc), typ, znak, gz)
        if self.command != "HEAD":
            self.wfile.write(tresc)

    def plik(self, p):
        self.naglowki(200, p.stat().st_size, "application/octet-stream", cache="public, max-age=604800")
        if self.command != "HEAD":
            with p.open("rb") as f:
                while b := f.read(1 << 16):
                    self.wfile.write(b)

    def log_message(self, *a):
        pass


def dziennik(s):
    while True:
        time.sleep(60)
        x = s.stan()
        print(f"{x['sprawdzone']}/{x['kamer']} sprawdzonych, {x['dziala']} działa, "
              f"{len(x['ludzie'])} z ludźmi, najstarszy wynik {x['wiek']} s", flush=True)
        bledy = Counter(re.sub(r"https?://\S+|0x\w+", "…", k.blad)[:140] for k in s.kamery if k.ostatnio and not k.dziala)
        for b, n in bledy.most_common(3):
            print(f"  {n} x {b}", flush=True)


def main():
    html = (KATALOG / "index.html").read_text("utf-8")
    s = Straznik(czytaj_kamery(html))
    s.start()
    Obsluga.pamiec = Pamiec(s, html)
    threading.Thread(target=dziennik, args=(s,), daemon=True).start()
    print(f"Pilnuję {len(s.kamery)} kamer, port {PORT}", flush=True)
    ThreadingHTTPServer((HOST, PORT), Obsluga).serve_forever()


if __name__ == "__main__":
    main()
