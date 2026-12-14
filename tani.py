# -*- coding: utf-8 -*-
"""Yayın ucu tanısı: jeton geçerli mi, yayın kotası ne durumda, story kapsayıcısı açılıyor mu.
Hiçbir şey PAYLAŞILMAZ — yalnız okuma + (istenirse) kapsayıcı denemesi."""
import json, os, urllib.parse, urllib.request

TOKEN = os.environ["IG_TOKEN"].replace("﻿", "").strip()
IG = os.environ["IG_USER_ID"].replace("﻿", "").strip()
API = "https://graph.facebook.com/v24.0/"


def sor(yol, veri=None):
    data = urllib.parse.urlencode(veri).encode() if veri is not None else None
    r = urllib.request.Request(API + yol, data=data,
                               headers={"Authorization": "Bearer " + TOKEN})
    try:
        with urllib.request.urlopen(r, timeout=60) as y:
            return True, json.load(y)
    except urllib.error.HTTPError as e:
        return False, e.read().decode()[:500]


for baslik, yol in [
    ("HESAP", "%s?fields=id,username,account_type,media_count,followers_count" % IG),
    ("YAYIN KOTASI (24 sa)", "%s/content_publishing_limit?fields=config,quota_usage" % IG),
    ("JETON İZİNLERİ", "me/permissions"),
    ("JETON SAHİBİ", "me?fields=id,name"),
    ("BAĞLI SAYFA/HESAP", "%s?fields=id,username,followers_count,media_count" % IG),
]:
    ok, d = sor(yol)
    print("=== %s ===" % baslik)
    print(json.dumps(d, ensure_ascii=False, indent=1) if ok else "HATA: " + str(d))
    print()

gorsel = os.environ.get("GORSEL", "")
if gorsel:
    for ad, veri in [
        ("STORY", {"media_type": "STORIES", "image_url": gorsel}),
        ("FEED (tek görsel)", {"image_url": gorsel, "caption": "deneme"}),
        ("KARUSEL PARÇASI", {"image_url": gorsel, "is_carousel_item": "true"}),
    ]:
        print("=== %s KAPSAYICI DENEMESİ (paylaşım YOK) ===" % ad)
        ok, d = sor("%s/media" % IG, veri)
        print(("  kapsayıcı AÇILDI: " + json.dumps(d)) if ok else "  HATA: " + str(d))
        print()
