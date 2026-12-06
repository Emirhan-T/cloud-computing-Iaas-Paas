# Bulut Market

Online Retail II verileriyle çalışan basit e-ticaret ders projesi. Ürün listesi, sepet, demo sipariş ve canlı satış paneli içerir. Ödeme alınmaz.

## Çalıştırma

Python 3.10 veya üzeri gerekir. Proje klasöründe:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Tarayıcı: http://127.0.0.1:8000

Hazırlanmış küçük veri örneği `data/demo.json` içinde bulunur. Uygulama başlarken Excel dosyasını yeniden okumaz. Örneği yeniden üretmek için:

```sh
python scripts/prepare_data.py
```

## Demoyu gösterme

1. Mağazadan ürün seçip sepete ekle, demo sipariş oluştur.
2. Satış panelinde sipariş ve satış toplamını gör.
3. Ayrı terminalde `.venv/bin/python scripts/send_orders.py --url http://127.0.0.1:8000` çalıştır. Panelde **Akışı başlat** düğmesine bas. Gönderici her 3 saniyede bir gerçek `POST /api/ingest` isteği gönderir; panel 2 saniyede bir yenilenir.
4. Akışı duraklat veya devam ettir. **Demoyu sıfırla**, mağaza siparişleri dahil tüm demo siparişlerini siler ve stokları geri getirir.

SQLite verileri `instance/shop.db` içinde saklanır. Sayfayı yenilemek satışları sıfırlamaz. Bu yerel sürüm tek ortak demo mağazasıdır; kullanıcı girişi ve yönetici yetkilendirmesi içermez. IaaS sürümü Azure VM üzerinde test edildi; PaaS sürümü de Container Apps ve yönetilen PostgreSQL üzerinde test edildi.

## Veri kullanımı

- Kaynak: `data/online_retail_II.xlsx`, `Year 2010-2011` sayfasının ilk 12.000 veri satırı.
- Pozitif adet/fiyat ve ürün açıklaması bulunan, standart ürün koduna sahip satış satırları seçilir. İptal, negatif ve ücretsiz kayıtlar bu basit demoya alınmaz.
- Sıklığı en yüksek 24 ürün ve bu ürünlerden kalem içeren ilk 120 fatura örneklenir. Seçilen ürünler dışındaki fatura kalemleri dahil değildir; gösterilen tutarlar tarihsel tam fatura toplamları değildir.
- Aynı faturanın seçili ürünleri tek sipariştir. Tekrarlanan akış kaydı ikinci kez işlenmez.
- Kaynak tarihleri korunur; panelde ayrıca siparişin demo sisteminde işlendiği saat gösterilir.
- Stoklar kaynakta bulunmadığı için örnek akıştaki talep + 50 (en az 200) olarak üretilir.
- Tutarlar GBP (£) cinsinden, kuruş/pence karşılığı tam sayı olarak hesaplanır. Türkçe ürün adları gösterim içindir; orijinal açıklamalar korunur.
- Ürün çizimleri temsili, yerel SVG çizimleridir; gerçek ürün fotoğrafı değildir.

## Tamamlanan Azure aşamaları

IaaS kurulum dosyaları ve kısa rehber: [deploy/iaas/README.md](deploy/iaas/README.md).

1. **IaaS:** Uygulama ve PostgreSQL bir Ubuntu Azure VM üzerinde çalıştırıldı. Nginx, Gunicorn, servisler ve veritabanı proje tarafından yönetildi.
2. **PaaS:** Aynı uygulama Azure Container Apps üzerinde, veritabanı Azure Database for PostgreSQL üzerinde çalışıyor. App Service kota engeli nedeniyle Container Apps seçildi.

Uygulama `DATABASE_URL` ortam değişkenini destekler. Örnek bağlantı:

```text
postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require
```

Bağlantıyı kaynak koda yazmayın. PostgreSQL üzerinde şema ve örnek ürünler ilk açılışta oluşturulur. SQLite'daki siparişler bağlantı değişince otomatik taşınmaz; geçişte demo sıfırdan başlatılabilir veya ayrıca veri aktarımı yapılabilir.

Linux sunucu başlatma komutu:

```sh
gunicorn --bind 0.0.0.0:8000 --workers 1 --threads 4 'app:create_app()'
```

Gönderici ayrı bir süreçte HTTP ile çalışır; uygulama içinde otomatik sipariş üreten görev yoktur. API içindeki kilitleme tek süreç için tasarlandığından tek worker ve tek uygulama örneği kullanılmalıdır. Demo için yatay ölçekleme kapalı tutulur. Azure üzerinde gerçek kaynaklarla test yapıldı. Test sonunda VM serbest bırakıldı; Container Apps uygulaması ve yönetilen PostgreSQL durduruldu. Kaynakların silinmemiş olması nedeniyle depolama ve Registry ücretleri sürebilir.

## Kontrol

```sh
python -m unittest discover -s tests -v
```


## HTTP ile Excel göndericisi

Azure hedefi için bilgisayarında `python3 scripts/send_orders.py --url http://9.205.250.207` çalıştır. Gönderici yalnızca Python standart kütüphanesini kullanır; veritabanına bağlanmaz. Akış panelden başlatılıp duraklatılır. Gönderici kapalıyken Excel siparişleri ilerlemez. Her fatura `/api/ingest` üzerinden gelir, kaynak veriyle eşleştirilir ve tek işlemde sipariş, stok ve akış konumu kaydedilir. Tekrarlanan fatura HTTP 200, yeni fatura HTTP 201 döndürür. Kaynakla eşleşmeyen veya sırasız yeni fatura reddedilir. Genel demo API'sidir; gerçek ticari kullanım için kimlik doğrulama gerekir.

Mevcut VM güncellemesi: yeni paketi Cloud Shell'e yükle, aç ve `bash deploy/iaas/update-http-cloud.sh PAKET_YOLU` çalıştır. VM yeniden başlatılır, kod güncellenir; mevcut demo siparişleri silinmez. HTTP güncellemesi Azure üzerinde kullanıcının HTTP 201 gönderici ve eşleşen satış paneli görüntüleriyle doğrulandı. Yerelde gerçek HTTP sunucusu ve ayrı gönderici fonksiyonuyla test edildi; 6 test geçti.


PaaS hazırlık ve kontrol rehberi: [deploy/paas/README.md](deploy/paas/README.md). PaaS sürümü Container Apps + yönetilen PostgreSQL üzerinde dağıtıldı; HTTPS sağlık kontrolü geçti.


PaaS mağazası: https://bulut-market-web.purplemoss-5b5e85e9.switzerlandnorth.azurecontainerapps.io . 05.12.2026 kullanıcı çıktısı, PostgreSQL secret bağlantısından sonra HTTPS sağlık kontrolünün geçtiğini doğruladı. PaaS panelinde bir mağaza ve beş HTTP siparişi, toplam £380,40 ve 158 ürün doğrulandı. Sonrasında uygulama Stopped, PostgreSQL Stopped ve VM deallocated durumları kontrol edildi. Demo adresi kaynaklar durduğu için şu an hizmet vermeyebilir.


## Rapor ve ekran görüntüleri

- [19 sayfalık proje raporu](outputs/rapor/Bulut-Market-IaaS-PaaS-Raporu.docx)
- [IaaS HTTP gönderici kanıtı](outputs/iaas-screenshots/11-http-post-gonderici.png)
- [PaaS satış paneli](outputs/paas-screenshots/01-paas-magaza-ve-http-siparisleri.png)

## Veri kaynağı ve lisans

Chen, D. (2012), [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), UCI Machine Learning Repository, DOI: 10.24432/C5CG6D. Kaynak veri CC BY 4.0 lisansı altındadır; `data/demo.json` bu veriden hazırlanan küçük örnektir. Depodaki kod lisansı [LICENSE](LICENSE) dosyasında bulunur. Ham Excel dosyası depoya eklenmedi; hazır örnekle uygulama doğrudan çalışır.

Dağıtım betiklerindeki kaynak adları ve abonelik kontrolleri bu ders demosuna aittir. Başka bir hesapta kullanmadan önce uyarlanmalıdır; bazı dosyalar başarısız denemelerin sorun giderme geçmişini de içerir.
