"""Elle düzenlenen dosyaları (haberler.json, ayarlar.json) denetler.
Bir değişiklik isteğinde hata varsa işlem kırmızı olur; böylece bozuk dosya onaylanmadan fark edilir."""
import json
import re
import sys
from pathlib import Path

VERI = Path(__file__).resolve().parent.parent / "veri"
hatalar = []

# Görseller veri/ klasöründeki dosya ya da güvenilir bir sunucudaki https adresi olabilir.
GUVENILIR_SUNUCULAR = ("dosyahastane.saglik.gov.tr", "sivasnumunedh.saglik.gov.tr")
GUVENILIR_SONEKLER = (".cdninstagram.com", ".fbcdn.net")


def gorsel_denetle(n, alan, g):
    if not isinstance(g, str):
        hatalar.append(f"{n}: '{alan}' metin olmalı.")
    elif g.startswith("https://"):
        from urllib.parse import urlsplit
        host = (urlsplit(g).hostname or "").lower()
        if not (host in GUVENILIR_SUNUCULAR or host.endswith(GUVENILIR_SONEKLER) or host.endswith(".github.io")):
            hatalar.append(f"{n}: görsel sunucusuna izin verilmiyor ({host}). Önce dosyayı veri/gorsel/ klasörüne yükleyin.")
    elif g.startswith("http://") or "://" in g:
        hatalar.append(f"{n}: görsel adresi https:// ile başlamalı.")
    elif not (VERI / g).is_file():
        hatalar.append(f"{n}: görsel dosyası bulunamadı ({g}). Önce veri/gorsel/ klasörüne yükleyin.")


def oku(ad):
    try:
        return json.loads((VERI / ad).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        hatalar.append(f"{ad}: okunamadı ya da JSON biçimi bozuk ({e}).")
        return None


haberler = oku("haberler.json")
if haberler is not None:
    if not isinstance(haberler, list):
        hatalar.append("haberler.json: bir liste ([ ... ]) olmalı.")
    else:
        idler = set()
        for i, h in enumerate(haberler, 1):
            n = f"haberler.json, {i}. kayıt"
            if not isinstance(h, dict):
                hatalar.append(f"{n}: bir nesne ({{ ... }}) olmalı.")
                continue
            for alan in ("id", "baslik", "tarih", "metin"):
                if not isinstance(h.get(alan), str) or not h[alan].strip():
                    hatalar.append(f"{n}: '{alan}' alanı eksik ya da boş.")
            if isinstance(h.get("tarih"), str) and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", h["tarih"]):
                hatalar.append(f"{n}: 'tarih' YYYY-AA-GG biçiminde olmalı (örn. 2026-12-15).")
            if h.get("id") in idler:
                hatalar.append(f"{n}: '{h.get('id')}' kimliği başka bir kayıtta da var.")
            idler.add(h.get("id"))
            g = h.get("gorsel")
            if g:
                gorsel_denetle(n, "gorsel", g)
            gs = h.get("gorseller")
            if gs is not None:
                if not isinstance(gs, list):
                    hatalar.append(f"{n}: 'gorseller' bir liste olmalı.")
                else:
                    for x in gs:
                        gorsel_denetle(n, "gorseller", x)
            l = h.get("link")
            if l and not (isinstance(l, str) and l.startswith("https://")):
                hatalar.append(f"{n}: 'link' https:// ile başlamalı.")

ayar = oku("ayarlar.json")
if ayar is not None:
    if not isinstance(ayar, dict) or ayar.get("sutun") not in (2, 3, "otomatik") or not isinstance(ayar.get("yemekKartiGoster"), bool):
        hatalar.append('ayarlar.json: "sutun" 2, 3 ya da "otomatik", "yemekKartiGoster" true ya da false olmalı.')
    elif isinstance(ayar, dict):
        if ayar.get("haberler", "uygulama") not in ("uygulama", "baglanti"):
            hatalar.append('ayarlar.json: "haberler" "uygulama" ya da "baglanti" olmalı.')
        adres = ayar.get("haberAdresi")
        if adres is not None and not (isinstance(adres, str) and adres.startswith("https://") and " " not in adres):
            hatalar.append('ayarlar.json: "haberAdresi" https:// ile başlamalı.')

for h in hatalar:
    print("HATA:", h)
if not hatalar:
    print("Dosyalar geçerli.")
sys.exit(1 if hatalar else 0)
