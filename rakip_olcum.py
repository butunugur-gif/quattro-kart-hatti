# -*- coding: utf-8 -*-
"""RAKIP OLCUMU (salt okur) - Graph API business_discovery ile baska hesaplarin
HERKESE ACIK profil + son gonderi verisi. Depoya hicbir sey yazmaz; sonuc yalniz
workflow artifact'i (rakip.json) olarak cikar, indirildikten sonra silinir.
Instagram'a yazma/paylasim YOK."""
import json, os, sys, time, urllib.parse, urllib.request, urllib.error

TOKEN = os.environ["IG_TOKEN"].replace("\ufeff", "").strip()
IG = os.environ["IG_USER_ID"].replace("\ufeff", "").strip()
API = "https://graph.facebook.com/v24.0/"
N = int(os.environ.get("ADET", "25"))
ALAN = ("username,name,biography,website,followers_count,follows_count,media_count,"
        "media.limit(%d){caption,like_count,comments_count,media_type,media_product_type,timestamp,permalink}" % N)

def cek(u):
    q = urllib.parse.urlencode({"fields": "business_discovery.username(%s){%s}" % (u, ALAN)})
    r = urllib.request.Request(API + IG + "?" + q, headers={"Authorization": "Bearer " + TOKEN})
    try:
        with urllib.request.urlopen(r, timeout=60) as y:
            return json.load(y).get("business_discovery", {})
    except urllib.error.HTTPError as e:
        return {"_hata": e.read().decode()[:300]}

sonuc = {}
for u in [x.strip() for x in os.environ["HESAPLAR"].split(",") if x.strip()]:
    d = cek(u)
    sonuc[u] = d
    print(u, "HATA" if "_hata" in d else "ok (%d gonderi)" % len(d.get("media", {}).get("data", [])))
    time.sleep(1.5)
os.makedirs("cikti", exist_ok=True)
with open("cikti/rakip.json", "w", encoding="utf-8") as f:
    json.dump(sonuc, f, ensure_ascii=False, indent=1)
