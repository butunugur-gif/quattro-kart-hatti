# -*- coding: utf-8 -*-
"""Gecikme kapısı denetimi — Instagram'a hiçbir şey çıkmaz, Graph API taklit edilir."""
import datetime as dt, importlib.util, json, os, shutil, sys, tempfile
sys.stdout.reconfigure(encoding="utf-8")

BETIK = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "yayinla.py")
os.environ["IG_TOKEN"], os.environ["IG_USER_ID"] = "test", "test"
os.environ.pop("KURU", None); os.environ.pop("SADECE", None)

TZ = dt.timezone(dt.timedelta(hours=3))
SIMDI = dt.datetime(2026, 12, 12, 7, 9, tzinfo=TZ)


def yukle():
    spec = importlib.util.spec_from_file_location("y", BETIK)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.dt.datetime = type("D", (dt.datetime,), {"now": staticmethod(lambda tz=None: SIMDI.astimezone(tz or TZ))})
    paylasilan = []
    m.istek = lambda yol, veri=None: (paylasilan.append((yol, (veri or {}).get("media_type", "child")))
                                      or {"id": "X%d" % len(paylasilan), "status_code": "FINISHED"})
    m.hazir_bekle = lambda cid: None
    return m, paylasilan


def kur(kok, ad, zaman, kart=2, story=0, erteleme=None, ilerleme=None):
    y = os.path.join(kok, "kuyruk", ad); os.makedirs(y)
    plan = {"zaman": zaman, "kartlar": ["%02d.jpg" % i for i in range(1, kart + 1)],
            "storyler": ["s%d.jpg" % i for i in range(1, story + 1)], "baslik": ad}
    if plan["kartlar"]:
        plan["aciklama"] = "aciklama.txt"
        open(os.path.join(y, "aciklama.txt"), "w", encoding="utf-8").write("açıklama")
    if erteleme is not None:
        plan["erteleme"] = erteleme
    json.dump(plan, open(os.path.join(y, "plan.json"), "w", encoding="utf-8"), ensure_ascii=False)
    if ilerleme is not None:
        json.dump(ilerleme, open(os.path.join(y, "ilerleme.json"), "w", encoding="utf-8"))
    return y


def oku(y):
    return json.load(open(os.path.join(y, "plan.json"), encoding="utf-8"))


hata = 0
def denetle(ad, bekl, bulunan):
    global hata
    tamam = bekl == bulunan
    hata += 0 if tamam else 1
    print(("  ✓ " if tamam else "  ✗ ") + ad + ("" if tamam else "\n      beklenen: %r\n      bulunan : %r" % (bekl, bulunan)))


kok = tempfile.mkdtemp(prefix="kapitest-")
try:
    os.chdir(kok)
    y1 = kur(kok, "a-zamaninda",   "2026-12-12T06:40:00+03:00")                       # 29 dk gecikme
    y2 = kur(kok, "b-az-gecikme",  "2026-12-12T05:40:00+03:00")                       # 1.5 sa
    y3 = kur(kok, "c-dortteker",   "2026-12-11T19:00:00+03:00", kart=10)              # 12.2 sa → ertelenir
    y4 = kur(kok, "d-yuva-dolu",   "2026-12-10T19:00:00+03:00", kart=3)               # 11+12 Ara 19.00 dolu
    y5 = kur(kok, "e-dolu-isgal",  "2026-12-13T19:00:00+03:00", kart=3)               # d'nin kaçacağı yuva
    y6 = kur(kok, "f-sinir-asildi","2026-12-10T07:00:00+03:00", kart=0, story=2, erteleme=2)
    y7 = kur(kok, "g-yarim-kalmis","2026-12-10T19:00:00+03:00", kart=2, ilerleme={"gonderi": "999"})
    y8 = kur(kok, "h-gelecek",     "2026-12-14T07:00:00+03:00", kart=0, story=1)

    m, paylasilan = yukle()
    m.main()
    print()
    denetle("a · zamanında (29 dk) paylaşıldı", True, os.path.exists(os.path.join(y1, "YAYINLANDI")))
    denetle("b · tolerans içinde (1.5 sa) paylaşıldı", True, os.path.exists(os.path.join(y2, "YAYINLANDI")))
    denetle("c · Dört Teker paylaşılmadı", False, os.path.exists(os.path.join(y3, "YAYINLANDI")))
    denetle("c · kendi saatinde (19.00) ertesi güne alındı", "2026-12-12T19:00:00+03:00", oku(y3)["zaman"])
    denetle("c · erteleme sayacı 1", 1, oku(y3)["erteleme"])
    denetle("c · ERTELENDI.txt yazıldı", True, os.path.exists(os.path.join(y3, "ERTELENDI.txt")))
    denetle("d · dolu yuvalar atlandı (11,12,13 dolu → 14 Ara)", "2026-12-14T19:00:00+03:00", oku(y4)["zaman"])
    denetle("e · gelecekteki iş kımıldamadı", "2026-12-13T19:00:00+03:00", oku(y5)["zaman"])
    denetle("f · erteleme sınırı aşıldı, paylaşıldı", True, os.path.exists(os.path.join(y6, "YAYINLANDI")))
    denetle("g · yarım kalmış iş ertelenmedi, bitirildi", True, os.path.exists(os.path.join(y7, "YAYINLANDI")))
    denetle("h · gelecek iş hiç işlenmedi", False, os.path.exists(os.path.join(y8, "YAYINLANDI")))
    denetle("h · gelecek işin saati değişmedi", "2026-12-14T07:00:00+03:00", oku(y8)["zaman"])

    # ikinci koşu: c artık gelecekte → dokunulmaz
    m2, p2 = yukle()
    m2.main()
    denetle("ikinci koşu · c hâlâ 12 Ara 19.00", "2026-12-12T19:00:00+03:00", oku(y3)["zaman"])
    denetle("ikinci koşu · c paylaşılmadı", False, os.path.exists(os.path.join(y3, "YAYINLANDI")))
finally:
    os.chdir(tempfile.gettempdir()); shutil.rmtree(kok, ignore_errors=True)

print("\nSONUÇ:", "TAMAM — kapı çalışıyor" if not hata else "%d DENETİM DÜŞTÜ" % hata)
sys.exit(1 if hata else 0)
