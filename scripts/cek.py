"""Portaldan ve yemek dosyasından veriyi çeker, denetler ve veri/ klasörüne yazar.

Bu script yayın yapmaz. Değişiklik varsa workflow bir "değişiklik isteği"
(pull request) açar; veri ancak sizin onayınızla yayına çıkar.

Güvenlik denetimleri:
- Portal verisinde yalnızca herkese_acik_alanlar listesindeki alanlar yazılır.
  Yanıta sonradan beklenmedik (örn. kişisel) bir alan eklenirse yayınlanmaz.
- Yanıt boşsa ya da zorunlu alanlar eksikse o kaynak yazılmaz.
- Kayıt sayısı eskisine göre %30'dan fazla düşerse o kaynak yazılmaz.
- Instagram: yalnızca belirli alanlar alınır; görseller yalnızca Instagram'ın kendi alan adlarından, boyut ve tür denetimiyle indirilir.
- Doktor takviminde yalnızca belirlenen aksiyonlar ve gerekli alanlar yazılır.
- Yemek dosyası katı bir biçim denetiminden geçer (tarih, öğün listeleri).
- Bir kaynakta hata olsa bile diğerleri işlenir; hata en sonda bildirilir.
"""
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

import requests

KOK = Path(__file__).resolve().parent.parent
VERI = KOK / "veri"

MAKS_DUSUS = 0.30  # kayıt sayısı bu oranın üzerinde düşerse durdur

# Portaldan gelen kaynaklar. Yeni kaynak eklemek için bir satır ekleyin.
KAYNAKLAR = [
    {
        "ad": "birimler",
        "url_env": "BIRIM_REHBER_URL",
        "herkese_acik_alanlar": ["adiSoyadi", "adres"],
    },
]


class Hata(Exception):
    pass


def kayit_listesi(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for v in data.values():
            if isinstance(v, list):
                return v
    return []


def indir(url, ad):
    try:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        return r.json()
    except (requests.RequestException, ValueError) as e:
        raise Hata(f"{ad}: veri alınamadı ({type(e).__name__}).")


def yaz(dosya, veri):
    VERI.mkdir(exist_ok=True)
    dosya.write_text(
        json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


# ---------- Portal kaynakları ----------

def isle(kaynak):
    ad = kaynak["ad"]
    url = os.environ.get(kaynak["url_env"], "").strip()
    if not url:
        raise Hata(f"{kaynak['url_env']} tanımlı değil (GitHub Secrets).")

    data = indir(url, ad)
    alanlar = kaynak["herkese_acik_alanlar"]
    satirlar = [x for x in kayit_listesi(data) if isinstance(x, dict)]
    if not satirlar:
        raise Hata(f"{ad}: yanıt boş ya da beklenen biçimde değil.")

    temiz = []
    for x in satirlar:
        eksik = [a for a in alanlar if a not in x]
        if eksik:
            raise Hata(f"{ad}: kayıtta alan eksik: {', '.join(eksik)}")
        temiz.append({a: x[a] for a in alanlar})

    # Portal kayıtları farklı sırayla gönderse bile değişmemiş veri "değişmiş"
    # görünmesin diye sabit bir sıraya diz. Onaya yalnızca gerçek farklar gelir.
    temiz.sort(key=lambda x: tuple(str(x[a]) for a in alanlar))

    dosya = VERI / f"{ad}.json"
    eski_sayi = 0
    if dosya.exists():
        try:
            eski_sayi = len(json.loads(dosya.read_text(encoding="utf-8")))
        except ValueError:
            eski_sayi = 0
    if eski_sayi and len(temiz) < eski_sayi * (1 - MAKS_DUSUS):
        raise Hata(
            f"{ad}: kayıt sayısı {eski_sayi} iken {len(temiz)} oldu. İnceleme gerekir."
        )

    yaz(dosya, temiz)
    print(f"{ad}: {len(temiz)} kayıt yazıldı (önceki: {eski_sayi}).")


# ---------- Yemek listesi ----------

def metin(x):
    return isinstance(x, str) and 0 < len(x.strip()) <= 100


def yemek_temizle(data):
    if not isinstance(data, dict):
        raise Hata("yemek: dosya bir nesne olmalı ({ay, gunler}).")
    ay = data.get("ay")
    if not (isinstance(ay, str) and re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", ay)):
        raise Hata("yemek: 'ay' alanı YYYY-AA biçiminde olmalı (örn. 2026-12).")
    gunler = data.get("gunler")
    if not isinstance(gunler, list) or not gunler:
        raise Hata("yemek: 'gunler' boş ya da liste değil.")
    if len(gunler) > 31:
        raise Hata("yemek: bir ayda 31'den fazla gün olamaz.")

    temiz, gorulen = [], set()
    for g in gunler:
        if not isinstance(g, dict):
            raise Hata("yemek: gün kaydı bir nesne olmalı.")
        tarih = g.get("tarih")
        if not (isinstance(tarih, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", tarih)):
            raise Hata(f"yemek: geçersiz tarih: {tarih!r}")
        try:
            date.fromisoformat(tarih)
        except ValueError:
            raise Hata(f"yemek: var olmayan tarih: {tarih}")
        if not tarih.startswith(ay + "-"):
            raise Hata(f"yemek: {tarih} tarihi {ay} ayına ait değil.")
        if tarih in gorulen:
            raise Hata(f"yemek: {tarih} iki kez yazılmış.")
        gorulen.add(tarih)
        if not metin(g.get("gun")):
            raise Hata(f"yemek: {tarih} için 'gun' eksik.")
        kayit = {"tarih": tarih, "gun": g["gun"].strip()}
        for alan in ("kahvalti", "ogleAksam"):
            liste = g.get(alan)
            if not isinstance(liste, list) or not liste or not all(metin(x) for x in liste):
                raise Hata(f"yemek: {tarih} için '{alan}' geçersiz.")
            kayit[alan] = [x.strip() for x in liste]
        temiz.append(kayit)

    temiz.sort(key=lambda x: x["tarih"])
    return {"ay": ay, "gunler": temiz}


def isle_yemek():
    url = os.environ.get("YEMEK_URL", "").strip()
    if not url:
        print("yemek: YEMEK_URL tanımlı değil, atlandı.")
        return
    temiz = yemek_temizle(indir(url, "yemek"))
    yaz(VERI / "yemek.json", temiz)
    print(f"yemek: {len(temiz['gunler'])} gün yazıldı ({temiz['ay']}).")


# ---------- Doktor çalışma takvimi ----------

# Yalnızca aksiyon adı bu önekle başlayan kayıtlar alınır
# (örn. "Muayene (Uzm.Dr. ...)"). Diğerlerini (Poliklinik Değişikliği,
# Hafta Sonu Tatili ...) da almak için listeye ekleyin ya da listeyi boşaltın.
DOKTOR_AKSIYON_ONEKLERI = ("Muayene",)

# Yalnızca bu pencere içindeki günler yayınlanır: dünden başlayıp bugünden itibaren N gün sonrasına kadar.
# Geçmiş günler ve uzak gelecek, uygulamayı gereksiz büyütür ve onayı zorlaştırır.
DOKTOR_GUN_ONCE = 1
DOKTOR_GUN_SONRA = 30

# Portaldaki kişisel/dahili alanlar (personelId, cetvelId ...) bilerek alınmaz.
_TARIH = re.compile(r"^(\d{2})\.(\d{2})\.(\d{4}) (\d{2}):(\d{2})")
_AKSIYON = re.compile(r"^(.*?)\s*\((.*)\)\s*$")


def tr_baslik(metin):
    """'FİKRİYE CANÖZKAN' -> 'Fikriye Canözkan' (Türkçe İ/I dikkate alınır)."""
    parcalar = []
    for p in metin.split():
        p = p.replace("İ", "i").replace("I", "ı").lower()
        parcalar.append(p[:1].replace("i", "İ").upper() + p[1:] if p else p)
    return " ".join(parcalar)


def doktor_adi(ham):
    # "Uzm.Dr. FİKRİYE CANÖZKAN" -> "Uzm. Dr. Fikriye Canözkan"
    m = re.match(r"^((?:\S*\.\s*)*)(.*)$", ham.strip())
    unvan = re.sub(r"\.(?=\S)", ". ", m.group(1)).strip()
    ad = tr_baslik(m.group(2))
    return f"{unvan} {ad}".strip()


def calisma_temizle(x):
    ham = x.get("aksiyonAciklama")
    bas = _TARIH.match(str(x.get("tarihBas", "")))
    bit = _TARIH.match(str(x.get("tarihBit", "")))
    brans = str(x.get("bransAdi", "")).strip()
    if not (isinstance(ham, str) and bas and bit and brans):
        raise Hata("doktorlar: kayıtta tarih, branş ya da aksiyon eksik/bozuk.")
    m = _AKSIYON.match(ham.strip())
    aksiyon, doktor = (m.group(1), m.group(2)) if m else (ham.strip(), "")
    gun, ay, yil, sa, dk = bas.groups()
    _, _, _, sa2, dk2 = bit.groups()
    return {
        "tarih": f"{yil}-{ay}-{gun}",
        "bas": f"{sa}:{dk}",
        "bit": f"{sa2}:{dk2}",
        "brans": brans,
        "doktor": doktor_adi(doktor) if doktor else "",
        "servis": re.sub(r"\s*\([^()]*\)\s*$", "", " ".join(str(x.get("servisAdi", "")).split())),  # sondaki "(DOKTOR ADI)" kaldırılır
        "aksiyon": aksiyon,
    }


def tr_bugun():
    from datetime import datetime, timedelta, timezone

    return datetime.now(timezone(timedelta(hours=3))).date()


def isle_doktor():
    url = os.environ.get("DOKTOR_CALISMA_URL", "").strip()
    if not url:
        print("doktorlar: DOKTOR_CALISMA_URL tanımlı değil, atlandı.")
        return
    satirlar = [x for x in kayit_listesi(indir(url, "doktorlar")) if isinstance(x, dict)]
    if not satirlar:
        raise Hata("doktorlar: yanıt boş ya da beklenen biçimde değil.")

    secilen = [
        x for x in satirlar
        if str(x.get("aksiyonAciklama", "")).strip().startswith(DOKTOR_AKSIYON_ONEKLERI)
    ]
    temiz = [calisma_temizle(x) for x in secilen]
    from datetime import timedelta

    bugun = tr_bugun()
    ilk = (bugun - timedelta(days=DOKTOR_GUN_ONCE)).isoformat()
    son = (bugun + timedelta(days=DOKTOR_GUN_SONRA)).isoformat()
    temiz = [t for t in temiz if ilk <= t["tarih"] <= son]
    temiz = [dict(t) for t in {tuple(sorted(t.items())) for t in temiz}]  # tekrarları at
    temiz.sort(key=lambda t: (t["tarih"], t["brans"], t["doktor"], t["servis"], t["bas"]))

    dosya = VERI / "doktorlar.json"
    eski_sayi = 0
    if dosya.exists():
        try:
            eski_sayi = len(json.loads(dosya.read_text(encoding="utf-8")))
        except ValueError:
            eski_sayi = 0
    # Takvim penceresi kayabilir (geçmiş günler düşer); bu yüzden boşalmayı denetle.
    if eski_sayi and not temiz:
        raise Hata("doktorlar: süzme sonrası kayıt kalmadı. İnceleme gerekir.")
    # Her kayıt tek satırda: dosya küçülür, GitHub'da farkı gözle denetlemek kolaylaşır.
    govde = ",\n".join("  " + json.dumps(k, ensure_ascii=False, separators=(", ", ": ")) for k in temiz)
    dosya.write_text("[\n" + govde + "\n]\n" if temiz else "[]\n", encoding="utf-8")
    print(f"doktorlar: {len(temiz)} kayıt yazıldı ({len(satirlar)} kayıttan süzüldü, {ilk} ile {son} arası; önceki: {eski_sayi}).")


# ---------- Instagram gönderileri (haber olarak) ----------

IG_API = os.environ.get("IG_API", "https://graph.instagram.com")
IG_ADET = 10
IG_IZINLI_ALAN_SONEKLERI = (".cdninstagram.com", ".fbcdn.net")  # görsel yalnızca buralardan indirilir
IG_MAKS_GORSEL = 5 * 1024 * 1024
GORSEL_KLASOR = VERI / "gorsel"


def ig_get(yol, **params):
    try:
        r = requests.get(f"{IG_API}/{yol}", params=params, timeout=30)
        r.raise_for_status()
        return r.json()
    except (requests.RequestException, ValueError) as e:
        # Adres belirteç içerebileceği için hata metni yazılmaz, yalnızca türü.
        raise Hata(f"instagram: istek başarısız ({type(e).__name__}).")


def ig_gorsel_indir(url, hedef):
    from urllib.parse import urlparse

    u = urlparse(url)
    if u.scheme != "https" or not (u.hostname or "").endswith(IG_IZINLI_ALAN_SONEKLERI):
        raise Hata("instagram: beklenmeyen görsel adresi, atlandı.")
    try:
        r = requests.get(url, timeout=30, stream=True)
        r.raise_for_status()
        if not r.headers.get("content-type", "").startswith("image/"):
            raise Hata("instagram: görsel beklenirken başka bir içerik geldi.")
        veri = b""
        for parca in r.iter_content(65536):
            veri += parca
            if len(veri) > IG_MAKS_GORSEL:
                break
    except requests.RequestException as e:
        raise Hata(f"instagram: görsel indirilemedi ({type(e).__name__}).")
    if len(veri) > IG_MAKS_GORSEL:
        raise Hata("instagram: görsel çok büyük, atlandı.")
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes(veri)


def ig_tarih(ts):
    # "2026-12-10T08:15:00+0000" -> Türkiye saatiyle gün
    from datetime import datetime, timedelta, timezone

    d = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S%z").astimezone(timezone(timedelta(hours=3)))
    return d.strftime("%Y-%m-%d")


def isle_instagram():
    token = os.environ.get("IG_TOKEN", "").strip()
    if not token:
        print("instagram: IG_TOKEN tanımlı değil, atlandı.")
        return

    # Belirteç süresini uzatmayı dene (en iyi çaba; hata olursa devam).
    try:
        ig_get("refresh_access_token", grant_type="ig_refresh_token", access_token=token)
    except Hata:
        print("UYARI: instagram belirteci yenilenemedi. Süresi dolmak üzere olabilir.")

    yanit = ig_get(
        "me/media",
        fields="id,caption,media_type,media_url,thumbnail_url,permalink,timestamp",
        limit=IG_ADET,
        access_token=token,
    )
    gonderiler = [g for g in kayit_listesi(yanit) if isinstance(g, dict)]
    dosya = VERI / "instagram.json"
    eski = []
    if dosya.exists():
        try:
            eski = json.loads(dosya.read_text(encoding="utf-8"))
        except ValueError:
            eski = []
    if not gonderiler and eski:
        raise Hata("instagram: yanıt boş geldi, eski veri korundu.")

    haberler, tutulan = [], set()
    for g in gonderiler:
        gid = str(g.get("id", "")).strip()
        if not re.fullmatch(r"\d{5,40}", gid) or not g.get("timestamp"):
            continue
        metin_ham = str(g.get("caption") or "").strip()
        ilk = next((s for s in metin_ham.splitlines() if s.strip()), "")
        baslik = (ilk[:90] + "…") if len(ilk) > 90 else ilk
        baslik = baslik or "Instagram paylaşımı"
        link = str(g.get("permalink", ""))
        if not link.startswith("https://www.instagram.com/"):
            link = ""
        gorsel_url = g.get("thumbnail_url") if g.get("media_type") == "VIDEO" else g.get("media_url")
        gorsel = None
        if gorsel_url:
            ad = f"ig-{gid}.jpg"
            hedef = GORSEL_KLASOR / ad
            try:
                if not hedef.exists():
                    ig_gorsel_indir(gorsel_url, hedef)
                gorsel = f"gorsel/{ad}"
                tutulan.add(ad)
            except Hata as e:
                print(f"UYARI: {e}")
        kayit = {
            "id": f"ig-{gid}",
            "baslik": baslik,
            "tarih": ig_tarih(g["timestamp"]),
            "metin": metin_ham or baslik,
        }
        if gorsel:
            kayit["gorsel"] = gorsel
        if link:
            kayit["link"] = link
        haberler.append(kayit)

    haberler.sort(key=lambda h: (h["tarih"], h["id"]), reverse=True)
    if GORSEL_KLASOR.exists():  # artık listede olmayan eski Instagram görselleri silinir
        for f in GORSEL_KLASOR.glob("ig-*.jpg"):
            if f.name not in tutulan:
                f.unlink()
    yaz(dosya, haberler)
    print(f"instagram: {len(haberler)} gönderi yazıldı (önceki: {len(eski)}).")


def main():
    isler = [(k["ad"], lambda k=k: isle(k)) for k in KAYNAKLAR]
    isler.append(("yemek", isle_yemek))
    isler.append(("doktorlar", isle_doktor))
    isler.append(("instagram", isle_instagram))

    hatalar = 0
    for ad, calistir in isler:
        try:
            calistir()
        except Hata as e:
            print(f"HATA: {e}")
            hatalar += 1
    # Geçerli kaynaklar yazıldı; hata varsa görev sonunda başarısız sayılır.
    sys.exit(1 if hatalar else 0)


if __name__ == "__main__":
    main()
