# -*- coding: utf-8 -*-
"""IG LITE NABIZ — haftalık büyüme logu (takipçi + gönderi sayısı).
Bu iki sayı Instagram profilinde zaten herkese AÇIK; depo public olsa da sızıntı değil.
Asıl performans metrikleri (erişim/kaydetme/paylaşım) insights izni ister → TAM NABIZ, ayrı.
Çıktı: nabiz/buyume.csv  (tarih,takipci,gonderi)  — aynı gün iki kez yazılmaz.
"""
import csv, datetime as dt, json, os, urllib.request

TOKEN = os.environ["IG_TOKEN"].replace("﻿", "").strip()
IG = os.environ["IG_USER_ID"].replace("﻿", "").strip()
API = "https://graph.facebook.com/v24.0/"

r = urllib.request.Request(API + "%s?fields=followers_count,media_count" % IG,
                           headers={"Authorization": "Bearer " + TOKEN})
with urllib.request.urlopen(r, timeout=60) as y:
    d = json.load(y)
takipci = int(d.get("followers_count", 0))
gonderi = int(d.get("media_count", 0))

# TR saati (UTC+3)
bugun = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3)).date().isoformat()

os.makedirs("nabiz", exist_ok=True)
yol = os.path.join("nabiz", "buyume.csv")
satirlar, tarihler = [], set()
if os.path.isfile(yol):
    with open(yol, encoding="utf-8") as f:
        for s in csv.reader(f):
            if s:
                satirlar.append(s)
                tarihler.add(s[0])

if not satirlar:
    satirlar.append(["tarih", "takipci", "gonderi"])

onceki = None
for s in reversed(satirlar[1:]):
    onceki = s
    break

if bugun in tarihler:
    print("bugun zaten loglanmis:", bugun)
else:
    satirlar.append([bugun, str(takipci), str(gonderi)])
    with open(yol, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(satirlar)
    fark = ""
    if onceki and len(onceki) >= 2:
        try:
            fark = "  (önceki kayda göre %+d takipçi)" % (takipci - int(onceki[1]))
        except Exception:
            pass
    print("LITE NABIZ yazildi: %s  takipci=%d  gonderi=%d%s" % (bugun, takipci, gonderi, fark))
