# -*- coding: utf-8 -*-
"""TEŞHİS (yayın YOK): Reel videosu Meta'ya hangi yolla ulaşıyor? media_publish hiç çağrılmaz."""
import json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request
import yayinla as Y
AD = sys.argv[1] if len(sys.argv) > 1 else "08-until-by.mp4"
KAPAK = Y.HAM + "kuyruk/2027-01-04-1900-REEL-KADAR/kapak.jpg"


def durum(cid, sn=150):
    son = None
    for _ in range(sn // 10):
        d = Y.istek("%s?fields=status_code,status" % cid)
        if d.get("status_code") != "IN_PROGRESS":
            return d
        son = d; time.sleep(10)
    return son


def kap(**ek):
    v = {"media_type": "REELS", "caption": "deneme"}; v.update(ek)
    return Y.istek(Y.IG + "/media", v)


def yukle(uri, yol, tip=None):
    b = {"Authorization": "OAuth " + Y.TOKEN, "offset": "0", "file_size": str(os.path.getsize(yol))}
    k = ["curl", "-sS", "-i", "-X", "POST", uri, "--data-binary", "@" + yol, "--max-time", "300"]
    for a, d in b.items():
        k += ["-H", "%s: %s" % (a, d)]
    if tip:
        k += ["-H", "Content-Type: " + tip]
    r = subprocess.run(k, capture_output=True, text=True)
    return "\n".join(l for l in (r.stdout + r.stderr).splitlines()
                     if l.startswith(("HTTP", "{", "curl")) or "debug" in l.lower() or "error" in l.lower())[:700]


def imzali(ad):
    """Taslak sürümdeki dosyanın kısa ömürlü imzalı adresi (dosya herkese açılmaz)."""
    c = subprocess.run(["gh", "api", "repos/%s/releases" % Y.REPO], capture_output=True, text=True, check=True).stdout
    a = [x for s in json.loads(c) if s["tag_name"] == Y.REEL_SURUM for x in s["assets"] if x["name"] == ad][0]
    class Dur(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    try:
        urllib.request.build_opener(Dur).open(urllib.request.Request(a["url"], headers={
            "Authorization": "Bearer " + os.environ["GH_TOKEN"], "Accept": "application/octet-stream"}), timeout=60)
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 307):
            return e.headers["Location"]
        raise


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as t:
        yol = Y.surum_indir(AD, t)
        for ad, ek, tip in (("A sade", {}, None), ("B kapaklı", {"cover_url": KAPAK, "share_to_feed": "true"}, "application/octet-stream")):
            try:
                k = kap(upload_type="resumable", **ek)
                print("==", ad, "kap", {x: (v if x != "uri" else v.split("?")[0]) for x, v in k.items()})
                print(yukle(k.get("uri") or "https://rupload.facebook.com/ig-api-upload/v24.0/" + k["id"], yol, tip))
                print("   durum", durum(k["id"]))
            except Exception as e:
                print("   HATA", str(e)[:500])
    try:
        u = imzali(AD); print("== C imzalı adres, sunucu:", u.split("/")[2])
        k = kap(video_url=u, cover_url=KAPAK, share_to_feed="true"); print("   kap", k); print("   durum", durum(k["id"], 240))
    except Exception as e:
        print("   HATA", str(e)[:500])
