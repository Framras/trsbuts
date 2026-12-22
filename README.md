## Trsbuts

T.C. Sağlık Bakanlığı **Ürün Takip Sistemi (ÜTS)** entegrasyonu – ERPNext v16.

ÜTS servisleri *Takip ve İzleme Web Servis Tanımları Dokümanı* rev. **1.1.02** (06.03.2025) esas alınarak
uygulanmıştır; canlı ÜTS **10.39.7** sürümüne karşı test ortamında doğrulanmalıdır.

### Gereksinimler

- Frappe / ERPNext v16 (Python 3.14)
- [`trtaxoffices`](https://github.com/Framras/trtaxoffices)

```bash
bench get-app https://github.com/Framras/trsbuts
bench --site <site> install-app trsbuts
```

### Kurulum

1. **TR UTS Integration Settings**: entegrasyonu etkinleştirin. Sunucular varsayılan olarak
   `https://utsuygulama.saglik.gov.tr` ve `https://utstest.saglik.gov.tr` gelir. Gönderim *Arka Planda*
   (kuyruk) veya *Anında* (belge onaylanırken; hata olursa belge durur) seçilebilir.
2. **TR UTS Company Settings**: şirket başına sistem token'ı (ÜTS → Kullanıcı → Sistem Kullanıcısı Tanımlama),
   ÜTS kurum numarası ve şirketin rolleri (üretici, ithalatçı, bayi, tıbbi hizmet sağlayıcı, sağlık hizmet sunucusu,
   satış merkezi). Önce *Test Ortamını Kullan* ile deneyin.
3. **Ürün**: ERPNext v16'da batch/seri numarası *Stok Ayarları → Activate Serial / Batch No for Item* ile açılır
   (trsbuts kurulumda bunu bir kez açar). *ÜTS'de Takip Edilir* işaretlenir; ürün numarası (UNO) boşsa GTIN/EAN barkodu kullanılır.
   Ürünler batch ve/veya seri numaralı olmalıdır. Batch'te *Üretici Lot No* ÜTS'ye bildirilen lottur.
4. **Müşteri / Tedarikçi**: *Vergi No ile ÜTS'de Ara* kurum numarasını getirir. *ÜTS Profili* boşsa kurum no,
   müşteri türü ve adres ülkesine göre belirlenir.

ÜTS alanları her formda kendi **ÜTS** sekmesindedir (fatura satırında satır formunun sekmesi).

### Hangi belge hangi bildirimi yapar

| ERPNext | Koşul | ÜTS bildirimi |
|---|---|---|
| Satın Alma İrsaliyesi / Faturası (stok) | Tedarikçi ÜTS'de kayıtlı | Alma (VBI kabul edilecekler listesinden) |
| | Yetki veren ithalatçı no girilmiş | Yetkili Bayi ile İthalat |
| | Yurt dışı / kayıtsız tedarikçi, şirket ithalatçı | İthalat (IEU, MEU, GBN) |
| Satın alma iadesi | İthalatın iadesi / almanın iadesi | Mahrecine İade Etme / Verme |
| Satış İrsaliyesi / Faturası (stok) | Geri çekme işaretli | Geri Çekme Verme |
| | Yurt dışı müşteri | İhracat (GBN) |
| | Bireysel müşteri | Tüketiciye Verme |
| | Kozmetik firma | Kozmetik Firmaya Verme |
| | ÜTS'de kayıtlı kurum | Verme |
| | Diğer | ÜTS'de Tanımsız Yere Verme |
| Satış iadesi | Özgün bildirime göre | Alma / Geri Çekme Alma / Tanımsız Yerden İade Alma / Tüketiciden İade Alma |
| Stok Girişi – Manufacture | Şirket üretici | Üretim (SİP alt ürünleri BOM tüketiminden) |
| Stok Girişi – *ÜTS Bildirimi* seçili | | HEK/Zayiat, İmha/Bertaraf, Yeniden İşleme, Islah/Düzeltici Faaliyet, Tüketim, Geri Çekme Verme; hasta bilgisi gerekenler (Kullanım, Geçici Kullanıma Verme, Kullanımdan Alma, Hastanın Vücudundan Çıkarma) taslak oluşur |
| Varlık (Asset) | Sağlık hizmet sunucusu / tıbbi hizmet sağlayıcı | Envanter (EK-1) |
| TR UTS Service Contract | Tıbbi hizmet sağlayıcı (EK-3) | Hizmet Sunum / Hizmet Sunum Sonlandırma; sarf için Stok Girişi → Tüketim |

Belge onaylanırken bildirimler önceden kurulup denetlenir; eksik ÜTS bilgisi (GBN, kurum no, menşei, üretim
tarihi …) stok kaydı oluşmadan belgeyi durdurur. Belge iptal edilince bildirim ÜTS'de iptal edilir (`…/iptal`). Alma ve geri çekme almanın iptali yoktur;
ÜTS iptali reddederse ERPNext iptali de durur.

Her bildirim bir **TR UTS Movement** belgesidir: satır başına ÜTS bildirim ID'si, durum ve mesaj tutulur,
hatalı satırlar *Yeniden Gönder* ile tekrar gönderilir (BKKI ile mükerrer kayıt engellenir).
Tüm istek/cevaplar (token hariç) **TR UTS Request Log**'a yazılır.

### Sorgular ve zamanlanmış işler

- Saatlik: kabul edilecek (verme / geri çekme verme) tekil ürünler → *TR UTS Individual Product to be Accepted*
  (liste ekranından *Almak İstemiyorum* işaretlenebilir).
- Günlük: almak istenmeyen bildirim listeleri, süresi dolan hizmet sözleşmeleri, gönderilemeyen bildirimlerin tekrarı.
- Batch: *ÜTS'den Sorgula* tekil ürün, bildirim, askıdaki ve sistem dışına çıkan kayıtlarını getirir.
- `trsbuts.api.query` / `trsbuts.api.package`: tüm sorgu (3.4) ve paket (3.5) servisleri.
- `trsbuts.efatura.get_invoice_uts_lines`: e-Fatura *ILAC_TIBBICIHAZ* satırları için UNO/LNO/SNO/URT.
- `trsbuts.efatura.line_ids`: trebelge'nin `trebelge_medicine_line_ids` kancası; *ILAC_TIBBICIHAZ* e-Faturasında
  her satırın tıbbi cihaz kimliklerini verir. Satırın *ÜTS Kimlikleri* doluysa onlar yazılır.

### Bilinen sınırlar

- Hizmet sunum sözleşmesi, TİTUBB'dan ürün çağırma ve ödünç (ODUNC_*) bildirimleri için ÜTS'de web servis yoktur;
  bunlar ÜTS arayüzünden yapılır.
- Bir SİP alt ürünü birden çok lottan tüketildiyse ÜTS her lotu paket adedi kadar kullanır (EK-2); stok girişi
  lot bazında bölünmelidir.
- IEU/MEU dokümandaki örneğe uygun olarak 3 haneli metin (`"038"`) gönderilir.

### Yapı

| Klasör | Görev |
|---|---|
| `UTSNotificationStrategy/` | Her ÜTS bildirimi için bir strateji: adres, kabul edilen alanlar, kurallar |
| `UTSPayloadBuilder/` | İstek gövdesini adım adım kuran builder ve director |
| `UTSSpecification/` | Birleştirilebilir doğrulama kuralları (lot/seri, SKT, menşei, DİĞER açıklaması) |
| `UTSMovementCoR/`, `UTSPartyCoR/` | Belgeden hangi bildirimin, tarafın hangi profilin çıkacağını belirleyen zincirler |
| `UTSDocumentAdapter/` | ERPNext belgelerini (Serial and Batch Bundle dahil) ÜTS satırlarına çeviren adaptörler |
| `UTSCommand/`, `UTSMovementState.py` | Gönder / iptal komutları ve satır durum geçişleri |
| `UTSTransport/`, `UTSConnection.py` | HTTP + yeniden deneme + kayıt dekoratörleri; şirket/ortam başına bağlantı |
| `UTSOffsetIterator.py` | `ADT`/`OFF` sayfalı sorgular |
| `UTSRepository.py` | Tüm veritabanı okumaları |

#### License

MIT
