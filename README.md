# Hastane uygulaması: onaylı veri yayını

Her gece 03:00'te portaldan veri çekilir ve bir "değişiklik isteği" (pull request) açılır.
Siz onaylayıp birleştirmeden (merge) hiçbir veri uygulamaya yansımaz.

```
Portal → [her gece] → değişiklik isteği → SİZİN ONAYINIZ → GitHub Pages → Uygulama
```

## Kurulum (bir kez)

1. **GitHub hesabınızda iki adımlı doğrulamayı açın.** (Settings → Password and authentication)
2. **Yeni depo açın.** Ad: `hastane-veri`, görünürlük: **Public** (ücretsiz planda Pages ve kurallar için gerekli).
3. **Bu klasördeki her şeyi depoya yükleyin** (`.github`, `scripts`, `veri`, `README.md`).
   Chrome'da klasörleri sürükleyip bırakabilirsiniz. `.github` klasörü gelmediyse söyleyin.
4. **Portal adresini gizli saklayın.** Settings → Secrets and variables → Actions → *New repository secret*
   - Name: `BIRIM_REHBER_URL`
   - Secret: portalın `getBirimRehberList` adresinin tamamı
5. **Actions izinleri.** Settings → Actions → General → Workflow permissions:
   - "Read and write permissions" seçin
   - "Allow GitHub Actions to create and approve pull requests" kutusunu işaretleyin
6. **Pages.** Settings → Pages → Source: **GitHub Actions**
7. **İlk deneme.** Actions sekmesi → "Günlük veri çekme" → *Run workflow*.
   Bir değişiklik isteği açılır. İnceleyin, **Approve** ve **Merge** edin.
   Yayın bitince veri şu adreste olur: `https://KULLANICI_ADINIZ.github.io/hastane-veri/birimler.json`
8. **Onay kuralını kilitleyin (en son).** Settings → Rules → Rulesets → *New branch ruleset*
   - Target branches: `main` (Include default branch)
   - Açın: *Restrict deletions*, *Require a pull request before merging* (Required approvals: **1**), *Block force pushes*
   - "Bypass list" boş kalsın. Böylece siz dahil kimse onaysız doğrudan yayın yapamaz.

   Bu kuralı 7. adımdan sonra açın, yoksa ilk yüklemeyi de engeller.

## Her gün

- Bir e-posta gelir: "Veri güncellemesi, onayınız bekleniyor".
- *Files changed* sekmesinde farkı görürsünüz.
- Doğruysa **Approve → Merge**. Şüpheliyse **Close pull request**. Uygulama eski veriyi göstermeye devam eder.
- **Yalnızca yeni eklenen, değişen ve silinen kayıtlar** onayınıza gelir. Daha önce onayladığınız ve değişmeyen kayıtlar farkta görünmez, olduğu gibi kalır.
- Değişiklik yoksa o gün hiçbir şey açılmaz.
- Bir değişiklik isteği tek parça halinde onaylanır ya da kapatılır. Kapatırsanız aynı değişiklik ertesi gece yeniden önünüze gelir.

## Koruma katmanları

- Yalnızca `scripts/cek.py` içindeki `herkese_acik_alanlar` yayınlanır. Portal yanıtına yeni bir alan eklenirse görünmez.
- Yanıt boşsa, alanlar eksikse ya da kayıt sayısı %30'dan fazla düşmüşse değişiklik isteği hiç açılmaz, görev hata verir.
- Portal adresi depoda yazılı değil, GitHub Secrets içinde.

## Yemek listesi

Yemek listesi her ay hazırlanan bir JSON dosyasıdır (`ay` ve `gunler`). Dosya Drive, OneDrive ya da
hastane sunucusu gibi bir yerde durur, adı ve bağlantısı hep aynı kalır, siz her ay içeriğini değiştirirsiniz.
Günlük görev o bağlantıdan dosyayı çeker, biçimini denetler ve değişmişse onayınıza sunar.

1. Dosyayı giriş istemeyen bir bağlantıyla paylaşın.
   - Google Drive: dosyaya sağ tık, Paylaş, "Bağlantıya sahip herkes: Görüntüleyen". Bağlantıdaki dosya numarasını (`/d/` ile `/view` arası) alıp şu adresi yapın:
     `https://drive.google.com/uc?export=download&id=DOSYA_NUMARASI`
   - Her ay dosyayı silip yenisini yüklemeyin. Sağ tık, "Sürümleri yönet", "Yeni sürüm yükle" deyin, böylece bağlantı değişmez.
2. Bu adresi GitHub'da gizli alana ekleyin: Settings, Secrets and variables, Actions, New repository secret.
   Name: `YEMEK_URL`
3. Adres tanımlı değilse yemek adımı atlanır, diğer kaynaklar çalışmaya devam eder.
4. Dosyada hata varsa (eksik virgül, yanlış tarih, boş öğün) yemek yayına girmez, görev hata verir. Diğer kaynakların onay isteği yine açılır.

Dosya biçimi için `veri/yemek.json` örneğine bakın. Uygulama bu dosyayı okur ve bulunduğu günün menüsünü gösterir.

## Yeni veri eklemek (doktor takvimi, ...)

`scripts/cek.py` içindeki `KAYNAKLAR` listesine bir satır ekleyin, yeni adresi de Secrets'a ekleyip
`gunluk-cek.yml` içindeki `env:` bölümüne yazın.

## Bilinmesi gerekenler

- Depo herkese açık olduğundan değişiklik istekleri ve veri de herkese açıktır. Yalnızca zaten herkese açık verileri yayınlayın.
- Portal belirli IP'lere izin veriyorsa GitHub'ın makineleri bağlanamayabilir. Bu durumda görev hata verir.
- GitHub, 60 gün hiç işlem olmayan depolarda zamanlanmış görevi durdurur. Değişiklik isteklerini onayladıkça bu olmaz.

## Doktor çalışma takvimi (yeni)
1. GitHub > Settings > Secrets and variables > Actions > New repository secret
   - Ad: `DOKTOR_CALISMA_URL`
   - Değer: Doktor çalışma takvimi adresi (sohbette verilen adres; buraya YAZMA, yalnızca secret olarak gir)
2. Her gece çekilir; yalnızca `aksiyonAciklama` değeri **"Muayene"** (ve "Sonuç/Kontrol Muayene") ile başlayan kayıtlar alınır; "Poliklinik Değişikliği" ve "Hafta Sonu Tatili" alınmaz
   (`scripts/cek.py` içindeki `DOKTOR_AKSIYON_ONEKLERI`). Başka aksiyon eklemek için
   listeye yaz; hepsini istersen listeyi boş bırak (`()`).
3. Yayınlanan alanlar: tarih, başlangıç/bitiş saati, birim, doktor adı, servis, aksiyon.
   Personel/cetvel numaraları yayınlanmaz.

## Uygulama ayarları (ayarlar.json)
`veri/ayarlar.json` dosyasını GitHub'da kalem simgesiyle düzenleyip değişikliği
onayladığında (Merge) ayarlar uygulamaya yansır:
- `"sutun"`: ana sayfa kutu düzeni: `2`, `3` ya da `"otomatik"` (ekran genişliği 425 ve üzeriyse 3'lü, altındaysa 2'li; tırnak içinde yazılır)
- `"yemekKartiGoster"`: ana sayfadaki "Bugünün menüsü" şeridi, `true` ya da `false`
Bu dosyayı gece çekimi değiştirmez; yalnızca sen düzenlersin.

## Haberler: elle ekleme ve Instagram (ikisi birlikte)
Uygulama iki dosyayı birleştirip en yeni üstte gösterir:
- `veri/haberler.json`: senin elle yazdığın haberler
- `veri/instagram.json`: Instagram'dan otomatik çekilenler (gece işi doldurur, sen onaylarsın)

### Elle haber eklemek
1. GitHub'da `veri/haberler.json` dosyasını aç, kalem simgesine bas.
2. Köşeli parantezin içine şöyle bir kayıt ekle (birden çok kayıt arasında virgül olur):
```json
[
  {
    "id": "2026-12-15-aşı",
    "baslik": "Grip aşısı randevuları başladı",
    "tarih": "2026-12-15",
    "metin": "Aşı için poliklinikten randevu alabilirsiniz.",
    "gorsel": "gorsel/asi.jpg",
    "link": "https://www.instagram.com/p/XXXX/"
  }
]
```
   - `id`, `baslik`, `tarih` (YYYY-AA-GG) ve `metin` zorunlu. `gorsel` ve `link` isteğe bağlı.
   - Görsel için önce `veri/gorsel/` klasörüne "Add file > Upload files" ile resmi yükle, sonra `gorsel` alanına `gorsel/dosyaadi.jpg` yaz. Dosya adında Türkçe karakter ve boşluk kullanma.
   - Haberi kaldırmak için kaydı sil.
3. Değişikliği yeni bir dal olarak kaydedip "Pull request" aç. `dogrula` denetimi dosyada yazım hatası varsa kırmızı olur ve neyin yanlış olduğunu söyler. Yeşilse Merge et; uygulamaya yansır.

### Instagram'dan otomatik çekmek
Gerekenler (bir kerelik, sen yapacaksın):
1. Instagram hesabı **Profesyonel** (İşletme ya da İçerik Üretici) olmalı.
2. developers.facebook.com'da bir uygulama oluştur ve "Instagram API with Instagram Login" ürününü ekle; kendi hesabını test kullanıcısı olarak bağla.
3. "Generate access token" ile **uzun ömürlü** (60 gün) bir belirteç üret.
4. GitHub > Settings > Secrets > Actions: ad `IG_TOKEN`, değer belirteç.

Notlar:
- Belirtecin süresi 60 gün. Gece işi her çalışışta süreyi uzatmayı dener; olmazsa günlükte "UYARI: instagram belirteci yenilenemedi" yazar. O zaman belirteci yenileyip secret'ı güncelle.
- Her gece son 10 gönderi alınır. Görseller Instagram'dan indirilip depoya (`veri/gorsel/`) kaydedilir, çünkü Instagram'ın görsel adresleri kısa sürede geçersiz olur.
- Başlık, gönderi metninin ilk satırıdır. Gönderide metin yoksa "Instagram paylaşımı" yazar.
- Çekilen gönderiler önce onay isteği olarak gelir, sen Merge edince yayına girer.
