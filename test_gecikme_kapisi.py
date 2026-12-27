# -*- coding: utf-8 -*-
"""Gecikme kapısı denetimi — Instagram'a hiçbir şey çıkmaz, Graph API taklit edilir."""
import datetime as dt, importlib.util, json, os, shutil, sys, tempfile
sys.stdout.reconfigure(encoding="utf-8")

BETIK = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "yayinla.py")
KUYRUK_GERCEK = os.path.join(os.path.dirname(os.path.abspath(BETIK)), "kuyruk")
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


def kur(kok, ad, zaman, kart=2, story=0, erteleme=None, ilerleme=None, reel=False):
    y = os.path.join(kok, "kuyruk", ad); os.makedirs(y)
    plan = {"zaman": zaman, "kartlar": ["%02d.jpg" % i for i in range(1, kart + 1)],
            "storyler": ["s%d.jpg" % i for i in range(1, story + 1)], "baslik": ad}
    if reel:
        plan.update(reel="x.mp4", kapak="kapak.jpg", kartlar=[])
    if plan["kartlar"] or reel:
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

    # ── REEL (27 Ara 2026) ──
    shutil.rmtree(os.path.join(kok, "kuyruk"))
    r1 = kur(kok, "r1-erken", "2026-12-12T07:24:00+03:00", kart=0, story=1, reel=True)       # 15 dk sonra → hazırlanır
    r2 = kur(kok, "r2-uzak", "2026-12-12T19:00:00+03:00", kart=0, story=1, reel=True)        # saatler sonra → dokunulmaz
    r3 = kur(kok, "r3-kacti", "2026-12-11T19:00:00+03:00", kart=0, story=1, reel=True)       # 12 sa → ertelenir
    r4 = kur(kok, "r4-cikmis", "2026-12-12T07:00:00+03:00", kart=0, story=1, reel=True, ilerleme={"reel_kap": "PUB1"})
    r5 = kur(kok, "r5-kart-erken", "2026-12-12T07:24:00+03:00", kart=2)                      # kart erken çıkmaz
    m3, p3 = yukle()
    sira = []
    m3.surum_indir = lambda ad, k: sira.append("indir") or "x"
    m3.imzali_adres = lambda ad: sira.append("adres") or "https://x"
    m3.video_yukle = lambda cid, y: sira.append("yukle")
    m3.saatini_bekle = lambda z: sira.append("bekle " + z.strftime("%H:%M"))
    def istek3(yol, veri=None):
        if yol.startswith("PUB1"):
            return {"status_code": "PUBLISHED"}
        if yol.endswith("media_publish"):
            sira.append("yayinla")
        elif veri:
            sira.append("kap " + veri["media_type"])
        return {"id": "K%d" % len(sira), "status_code": "FINISHED"}
    m3.istek = istek3
    m3.main()
    denetle("reel · sıra: indir, yükle, saatini bekle, yayınla, hikâye",
            ["adres", "kap REELS", "bekle 07:24", "yayinla", "kap STORIES", "yayinla",   # r1
             "kap STORIES", "yayinla"], sira)                                                       # r4: yalnız hikâye
    denetle("reel · erken hazırlanan işaretlendi", True, os.path.exists(os.path.join(r1, "YAYINLANDI")))
    denetle("reel · saati uzak olana dokunulmadı", False, os.path.exists(os.path.join(r2, "YAYINLANDI")))
    denetle("reel · kaçan Reel kendi saatinde ertesi güne alındı (12 Ara dolu)", "2026-12-13T19:00:00+03:00", oku(r3)["zaman"])
    denetle("reel · önceki koşuda çıkan ikinci kez paylaşılmadı", True, os.path.exists(os.path.join(r4, "YAYINLANDI")))
    denetle("reel · kart gönderisi saatinden önce çıkmaz", False, os.path.exists(os.path.join(r5, "YAYINLANDI")))

    # yedek yol: Meta imzalı adresi işleyemezse doğrudan yükleme devreye girer; hiçbiri olmazsa YAYIN YAPILMAZ
    sira.clear(); bozuk = {"n": 1}
    def bekle(cid):
        if bozuk["n"] > 0:
            bozuk["n"] -= 1
            raise RuntimeError("kapsayıcı hata")
    m3.hazir_bekle = bekle
    m3.reel_kapsayici("r1-erken", {"reel": "x.mp4", "kapak": "kapak.jpg"}, "a")
    denetle("reel · imzalı adres düşerse doğrudan yükleme", ["adres", "kap REELS", "indir", "kap REELS", "yukle"], sira)
    bozuk["n"] = 9; dustu = False
    try:
        m3.reel_kapsayici("r1-erken", {"reel": "x.mp4", "kapak": "kapak.jpg"}, "a")
    except RuntimeError:
        dustu = True
    denetle("reel · hiçbir yol hazır demezse yayın yok, koşu hata verir", (True, False), (dustu, "yayinla" in sira))

    # gerçek kuyruktaki Reel planları: dosyalar yerinde, açıklama sınırların içinde
    for ad in sorted(os.listdir(KUYRUK_GERCEK)):
        pj = os.path.join(KUYRUK_GERCEK, ad, "plan.json")
        pl = json.load(open(pj, encoding="utf-8")) if os.path.isfile(pj) else {}
        if pl.get("reel"):
            met = open(os.path.join(KUYRUK_GERCEK, ad, pl["aciklama"]), encoding="utf-8").read()
            denetle("reel planı · %s" % ad, (True, True, True),
                    (all(os.path.isfile(os.path.join(KUYRUK_GERCEK, ad, x)) for x in [pl["kapak"]] + pl["storyler"]),
                     len(met) <= 2200 and met.count("#") <= 5, "+03:00" in pl["zaman"]))
finally:
    os.chdir(tempfile.gettempdir()); shutil.rmtree(kok, ignore_errors=True)

print("\nSONUÇ:", "TAMAM — kapı çalışıyor" if not hata else "%d DENETİM DÜŞTÜ" % hata)
sys.exit(1 if hata else 0)
