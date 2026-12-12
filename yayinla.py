# -*- coding: utf-8 -*-
"""Quattro Kart Hattı — zamanlanmış Instagram paylaşımı (GitHub Actions).

kuyruk/<klasör>/plan.json  →  {"zaman": "2026-12-02T21:00:00+03:00",
                                "kartlar": ["01.jpg", ...], "storyler": ["s1.jpg", ...],
                                "aciklama": "aciklama.txt"}
Zamanı gelmiş ve içinde YAYINLANDI dosyası olmayan her klasör paylaşılır; sonra işaretlenir.
KURU=1 → yalnız kapsayıcı oluşturur (Instagram'a hiçbir şey çıkmaz): bağlantı/görsel testi.
"""
import datetime as dt, json, os, sys, time, urllib.parse, urllib.request

TOKEN = os.environ["IG_TOKEN"].replace("﻿", "").strip()
IG = os.environ["IG_USER_ID"].replace("﻿", "").strip()
KURU = os.environ.get("KURU") == "1"
# kuru denemede yalnız adı bu parçalardan birini içeren klasörler (boş = hepsi); ör. "CURR"
SADECE = [x.strip() for x in os.environ.get("SADECE", "").split(",") if x.strip()]
# GECİKME KAPISI: yuvasını bu kadar çok kaçıran iş yanlış saatte paylaşılmaz, ileri tarihe alınır
TOLERANS = dt.timedelta(hours=float(os.environ.get("TOLERANS_SAAT", "2")))
ERTELEME_SINIRI = int(os.environ.get("ERTELEME_SINIRI", "2"))
REPO = os.environ.get("GITHUB_REPOSITORY", "butunugur-gif/quattro-kart-hatti")
API = "https://graph.facebook.com/v24.0/"
HAM = "https://raw.githubusercontent.com/%s/main/" % REPO


def istek(yol, veri=None):
    url = API + yol
    data = urllib.parse.urlencode(veri).encode() if veri is not None else None
    r = urllib.request.Request(url, data=data, headers={"Authorization": "Bearer " + TOKEN})
    # (#4/#17/#32) istek sınırı geçicidir; Meta'nın penceresi ~1 saat → toplam ~75 dk beklemeye kadar dene
    beklemeler = [120, 300, 600, 900, 1200, 1500]
    for deneme in range(len(beklemeler) + 1):
        try:
            with urllib.request.urlopen(r, timeout=60) as y:
                return json.load(y)
        except urllib.error.HTTPError as e:
            govde = e.read().decode()[:400]
            if deneme < len(beklemeler) and ('"is_transient":true' in govde or '"code":4,' in govde
                                             or '"code":17,' in govde or '"code":32,' in govde):
                print("geçici istek sınırı, %d sn bekleniyor..." % beklemeler[deneme])
                time.sleep(beklemeler[deneme])
                continue
            raise RuntimeError("%s → %s" % (yol.split("?")[0], govde))


def hazir_bekle(cid):
    # seyrek sor: istek sınırını kemirmesin (eskiden 5 sn'de bir)
    time.sleep(10)
    for _ in range(40):
        d = istek("%s?fields=status_code" % cid)
        if d.get("status_code") == "FINISHED":
            return
        if d.get("status_code") == "ERROR":
            raise RuntimeError("kapsayıcı hata: %s" % cid)
        time.sleep(15)
    raise RuntimeError("kapsayıcı zaman aşımı: %s" % cid)


def ilerleme_oku(yol):
    p = os.path.join(yol, "ilerleme.json")
    return json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else {}


def ilerleme_yaz(yol, ilr):
    # yarıda düşen koşuda paylaşılanlar bir daha paylaşılmasın
    json.dump(ilr, open(os.path.join(yol, "ilerleme.json"), "w", encoding="utf-8"), ensure_ascii=False)


def url(klasor, ad):
    return HAM + urllib.parse.quote("kuyruk/%s/%s" % (klasor, ad))


def paylas(klasor, plan):
    yol = os.path.join("kuyruk", klasor)
    ilr = {} if KURU else ilerleme_oku(yol)
    kartlar = plan.get("kartlar", [])
    if kartlar and not ilr.get("gonderi"):
        cocuk = [istek(IG + "/media", {"image_url": url(klasor, k), "is_carousel_item": "true"})["id"]
                 for k in kartlar]
        for c in cocuk:
            hazir_bekle(c)
        acik = open(os.path.join(yol, plan["aciklama"]), encoding="utf-8").read()
        kap = istek(IG + "/media", {"media_type": "CAROUSEL", "children": ",".join(cocuk), "caption": acik})["id"]
        hazir_bekle(kap)
        print("carousel kapsayıcı hazır:", kap, "(%d kart)" % len(cocuk))
        if not KURU:
            ilr["gonderi"] = istek(IG + "/media_publish", {"creation_id": kap})["id"]
            ilerleme_yaz(yol, ilr)
            print("PAYLAŞILDI gönderi:", ilr["gonderi"])
    for s in plan.get("storyler", []):
        if s in ilr.get("storyler", []):
            print("story zaten paylaşılmış, atlanıyor:", s)
            continue
        kap = istek(IG + "/media", {"media_type": "STORIES", "image_url": url(klasor, s)})["id"]
        hazir_bekle(kap)
        print("story kapsayıcı hazır:", s)
        if not KURU:
            print("PAYLAŞILDI story:", istek(IG + "/media_publish", {"creation_id": kap})["id"])
            ilr.setdefault("storyler", []).append(s)
            ilerleme_yaz(yol, ilr)
            time.sleep(3)


def yuvalar_oku():
    """Kuyruktaki bütün planların saatini topla: aynı yuvaya ikinci iş konmasın."""
    dolu = set()
    for ad in sorted(os.listdir("kuyruk")):
        p = os.path.join("kuyruk", ad, "plan.json")
        if not os.path.isfile(p):
            continue
        try:
            dolu.add(dt.datetime.fromisoformat(json.load(open(p, encoding="utf-8"))["zaman"]).isoformat())
        except Exception:
            pass
    return dolu


def sonraki_yuva(zaman, simdi, dolu):
    """Kaçan işi KENDİ saatinde (07.00 story / 19.00 gönderi) ilk boş güne taşı."""
    g = zaman
    for _ in range(14):
        g += dt.timedelta(days=1)
        if g > simdi + dt.timedelta(minutes=10) and g.isoformat() not in dolu:
            return g
    return None


def ertele(yol, plan, zaman, simdi, dolu, gecikme):
    """Yuvasını kaçırmış işi ileri tarihe planlar. True → bu koşuda paylaşılmaz."""
    sayi = int(plan.get("erteleme", 0))
    if sayi >= ERTELEME_SINIRI:
        print("   · %d kez ertelendi; daha bekletmiyorum, şimdi paylaşılıyor" % sayi)
        return False
    yeni = sonraki_yuva(zaman, simdi, dolu)
    if yeni is None:
        print("   · 14 gün içinde boş yuva yok; şimdi paylaşılıyor")
        return False
    plan["zaman"] = yeni.isoformat()
    plan["erteleme"] = sayi + 1
    plan.setdefault("erteleme_kaydi", []).append(
        {"eski": zaman.isoformat(), "yeni": yeni.isoformat(),
         "gecikme_saat": round(gecikme.total_seconds() / 3600, 1)})
    json.dump(plan, open(os.path.join(yol, "plan.json"), "w", encoding="utf-8"), ensure_ascii=False)
    open(os.path.join(yol, "ERTELENDI.txt"), "w", encoding="utf-8").write(
        "Yuvası %s idi, %.1f saat kaçtı (bilgisayar kapalı / cron gecikmesi).\n"
        "Yanlış saatte paylaşılmasın diye %s yuvasına alındı.\n" % (zaman.isoformat(),
                                                                    gecikme.total_seconds() / 3600, yeni.isoformat()))
    dolu.discard(zaman.isoformat())
    dolu.add(yeni.isoformat())
    print("   · ERTELENDİ → %s  (yuvasını %.1f saat kaçırmıştı)" % (yeni.isoformat(),
                                                                   gecikme.total_seconds() / 3600))
    return True


def main():
    simdi = dt.datetime.now(dt.timezone.utc)
    dolu = yuvalar_oku()
    yapilan = ertelenen = 0
    for klasor in sorted(os.listdir("kuyruk")):
        yol = os.path.join("kuyruk", klasor)
        if not os.path.isfile(os.path.join(yol, "plan.json")) or os.path.exists(os.path.join(yol, "YAYINLANDI")):
            continue
        plan = json.load(open(os.path.join(yol, "plan.json"), encoding="utf-8"))
        zaman = dt.datetime.fromisoformat(plan["zaman"])
        if zaman > simdi and not KURU:
            continue
        if KURU and SADECE and not any(x in klasor for x in SADECE):
            continue
        gecikme = simdi - zaman
        # yarısı paylaşılmış işi erteleme (kalanı bitsin); yalnız hiç başlamamışı ertele
        if not KURU and gecikme > TOLERANS and not ilerleme_oku(yol):
            print("==>", klasor, "— yuvasını kaçırdı")
            if ertele(yol, plan, zaman, simdi, dolu, gecikme):
                ertelenen += 1
                continue
        print("==>", klasor, "(kuru deneme)" if KURU else "")
        paylas(klasor, plan)
        if not KURU:
            open(os.path.join(yol, "YAYINLANDI"), "w").write(simdi.isoformat())
        yapilan += 1
    print("bitti; işlenen klasör: %d · ileri tarihe alınan: %d" % (yapilan, ertelenen))


if __name__ == "__main__":
    main()
