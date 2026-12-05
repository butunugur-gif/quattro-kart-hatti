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
REPO = os.environ.get("GITHUB_REPOSITORY", "butunugur-gif/quattro-kart-hatti")
API = "https://graph.facebook.com/v24.0/"
HAM = "https://raw.githubusercontent.com/%s/main/" % REPO


def istek(yol, veri=None):
    url = API + yol
    data = urllib.parse.urlencode(veri).encode() if veri is not None else None
    r = urllib.request.Request(url, data=data, headers={"Authorization": "Bearer " + TOKEN})
    for deneme in range(4):
        try:
            with urllib.request.urlopen(r, timeout=60) as y:
                return json.load(y)
        except urllib.error.HTTPError as e:
            govde = e.read().decode()[:400]
            # (#4/#17/#32) istek sınırı, geçici: bekle, yeniden dene
            if deneme < 3 and ('"is_transient":true' in govde or '"code":4,' in govde or '"code":17,' in govde):
                print("geçici istek sınırı, %d sn bekleniyor..." % (120 * (deneme + 1)))
                time.sleep(120 * (deneme + 1))
                continue
            raise RuntimeError("%s → %s" % (yol.split("?")[0], govde))


def hazir_bekle(cid):
    for _ in range(30):
        d = istek("%s?fields=status_code" % cid)
        if d.get("status_code") == "FINISHED":
            return
        if d.get("status_code") == "ERROR":
            raise RuntimeError("kapsayıcı hata: %s" % cid)
        time.sleep(5)
    raise RuntimeError("kapsayıcı zaman aşımı: %s" % cid)


def url(klasor, ad):
    return HAM + urllib.parse.quote("kuyruk/%s/%s" % (klasor, ad))


def paylas(klasor, plan):
    yol = os.path.join("kuyruk", klasor)
    kartlar = plan.get("kartlar", [])
    if kartlar:
        cocuk = [istek(IG + "/media", {"image_url": url(klasor, k), "is_carousel_item": "true"})["id"]
                 for k in kartlar]
        for c in cocuk:
            hazir_bekle(c)
        acik = open(os.path.join(yol, plan["aciklama"]), encoding="utf-8").read()
        kap = istek(IG + "/media", {"media_type": "CAROUSEL", "children": ",".join(cocuk), "caption": acik})["id"]
        hazir_bekle(kap)
        print("carousel kapsayıcı hazır:", kap, "(%d kart)" % len(cocuk))
        if not KURU:
            print("PAYLAŞILDI gönderi:", istek(IG + "/media_publish", {"creation_id": kap})["id"])
    for s in plan.get("storyler", []):
        kap = istek(IG + "/media", {"media_type": "STORIES", "image_url": url(klasor, s)})["id"]
        hazir_bekle(kap)
        print("story kapsayıcı hazır:", s)
        if not KURU:
            print("PAYLAŞILDI story:", istek(IG + "/media_publish", {"creation_id": kap})["id"])
            time.sleep(3)


def main():
    simdi = dt.datetime.now(dt.timezone.utc)
    yapilan = 0
    for klasor in sorted(os.listdir("kuyruk")):
        yol = os.path.join("kuyruk", klasor)
        if not os.path.isfile(os.path.join(yol, "plan.json")) or os.path.exists(os.path.join(yol, "YAYINLANDI")):
            continue
        plan = json.load(open(os.path.join(yol, "plan.json"), encoding="utf-8"))
        if dt.datetime.fromisoformat(plan["zaman"]) > simdi and not KURU:
            continue
        if KURU and SADECE and not any(x in klasor for x in SADECE):
            continue
        print("==>", klasor, "(kuru deneme)" if KURU else "")
        paylas(klasor, plan)
        if not KURU:
            open(os.path.join(yol, "YAYINLANDI"), "w").write(simdi.isoformat())
        yapilan += 1
    print("bitti; işlenen klasör:", yapilan)


if __name__ == "__main__":
    main()
