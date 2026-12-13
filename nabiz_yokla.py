# -*- coding: utf-8 -*-
"""IG Nabzı YOKLAMA — jetonun hangi verilere erişebildiğini anlar.
Herkese açık Action kaydına SADECE yetenek sonucu (var/yok + hata kodu) basar;
hiçbir sayısal metrik (erişim, takipçi, profil ziyareti) basılmaz."""
import json, os, urllib.parse, urllib.request, urllib.error

TOKEN = os.environ["IG_TOKEN"].replace("﻿", "").strip()
IG = os.environ["IG_USER_ID"].replace("﻿", "").strip()
API = "https://graph.facebook.com/v24.0/"


def cagir(yol):
    r = urllib.request.Request(API + yol, headers={"Authorization": "Bearer " + TOKEN})
    try:
        with urllib.request.urlopen(r, timeout=60) as y:
            json.load(y)   # okunur ama BASILMAZ
        return True, ""
    except urllib.error.HTTPError as e:
        g = json.loads(e.read().decode())
        err = g.get("error", {})
        return False, "code=%s subcode=%s type=%s" % (
            err.get("code"), err.get("error_subcode"), err.get("type"))


testler = [
    ("TEMEL (takipci/medya sayisi)", "%s?fields=followers_count,media_count" % IG),
    ("HESAP INSIGHTS (erisim)", "%s/insights?metric=reach&period=day" % IG),
    ("HESAP INSIGHTS (profil ziyareti)",
     "%s/insights?metric=profile_views&period=day&metric_type=total_value" % IG),
    ("SON MEDYA listesi", "%s/media?fields=id,timestamp,media_type&limit=1" % IG),
]
print("=== IG NABZI YOKLAMA (sayi basilmaz) ===")
son_medya = None
for ad, yol in testler:
    ok, hata = cagir(yol)
    print("%-38s : %s%s" % (ad, "ERISILIYOR" if ok else "YOK", "" if ok else "  (%s)" % hata))

# son medyanin insight'ina da bak (kaydetme/paylasim medya duzeyinde)
r = urllib.request.Request(API + "%s/media?fields=id&limit=1" % IG,
                           headers={"Authorization": "Bearer " + TOKEN})
try:
    with urllib.request.urlopen(r, timeout=60) as y:
        d = json.load(y)
        son_medya = (d.get("data") or [{}])[0].get("id")
except Exception:
    pass
if son_medya:
    ok, hata = cagir("%s/insights?metric=reach,saved,shares" % son_medya)
    print("%-38s : %s%s" % ("MEDYA INSIGHTS (kaydet/paylasim)", "ERISILIYOR" if ok else "YOK",
                             "" if ok else "  (%s)" % hata))
else:
    print("%-38s : medya bulunamadi" % "MEDYA INSIGHTS")
print("=== YOKLAMA BITTI ===")
