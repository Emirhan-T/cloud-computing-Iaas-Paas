# IaaS: tek Azure VM

## Son uygunluk sonucu

05.12.2026 tarihinde kullanıcının Cloud Shell'de çalıştırdığı güncel kontrol 29 uygun aday buldu. Tercih `denmarkeast / Standard_B1ms / alan 1`: 1 vCPU, 2 GiB RAM, x64, Gen2 desteği. Kullanıcının paylaştığı oluşturma çıktısı VM'nin `VM running` durumunda ve `9.205.250.207` genel IP adresinde olduğunu doğruladı. Kaynak grubu Italy North'ta, VM Denmark East'tedir. Önceki D2als_v7 fiyatı bu yeni modele uygulanmaz. Uygulama kurulumu henüz yapılmadı; HTTP kuralı da henüz açılmadı.

Otomatik kapanma kurulamadı: Italy North ve Denmark East schedules hizmetini desteklemiyor. Switzerland North denemesi de `InvalidScheduleLocation` ile reddedildi; zamanlamanın VM ile aynı bölgede olması gerekiyor. Otomatik kapanma etkin değildir. Test sonunda `az vm deallocate -g rg-bulut-market-iaas -n vm-bulut-market` çalıştırılmalıdır.

## Cloud Shell ile devam

Güncel `dist/bulut-market-iaas.tar.gz` paketini Azure portalındaki Cloud Shell > Bash > Dosyaları yönet > Karşıya yükle üzerinden yükleyin. Ardından:

```sh
mkdir -p ~/bulut-market
tar -xzf ~/bulut-market-iaas.tar.gz -C ~/bulut-market
bash ~/bulut-market/deploy/iaas/check-cloud.sh
```

Bu adım kaynak oluşturmaz. İlk çalıştırmada VM kataloğunu indirir, izinli beş bölgede kullanılabilirlik ve gerçek makine ailesi kotasını karşılaştırır. Geçerli katalog dosyası varsa yeniden indirilmeksizin kullanılır. Çıktıdaki uygun aday listesinden model ve bölge seçildikten sonra oluşturma betiği bu seçime göre güncellenir. VM oluşturma için kullanıcının verdiği onay geçerlidir; bu kontrolün amacı ilk adayda görülen kota hatasını tekrarlamamaktır.

## İlk başarısız denemenin kaydı — 05.12.2026

Kullanıcı VM oluşturulmasını, deneme yapılmasını ve ekran görüntülerinin alınmasını onayladı. `rg-bulut-market-iaas` kaynak grubu oluşturuldu ve uygulama paketi Cloud Shell'e yüklendi. `Standard_D2als_v7` oluşturma denemesi `QuotaExceeded` ile reddedildi: Italy North bölgesinde `StandardDalsv7Family` kotası 0, gereken çekirdek sayısı 2. VM oluşturulmadı ve uygulama Azure'a kurulamadı. Önceki bölümdeki boyut/fiyat bilgisi çalışan bir sunucuya değil ilk adaya aittir.

Sonrasında SKU kataloğu Cloud Shell'de `/tmp/bulut-all-skus.json` konumuna alındı. Uygunluk betiğinde Azure'un metin olarak döndürdüğü kota sayıları için tür dönüşümü düzeltildi; bölge ve alan kısıtları da kontrol ediliyor. Düzeltilmiş betiğin Azure'da yeniden çalıştırılması gerekiyor. Yerel regresyon kontrolü `tests/test_vm_discovery.py` içindedir.

Devam noktası: Cloud Shell oturumu ve geçici dosya hâlâ varsa güncel `find_vm.py` dosyasını çalıştır, gerçek aile kotası yeterli bir aday seç, güncel fiyatını kontrol et ve sonra VM'yi oluştur. Oturum sona erdiyse geçici katalog yeniden indirilmelidir. `create-vm.sh` içindeki ilk aday mevcut kotayla kullanılamaz; seçilen modele/bölgeye göre güncellenmeden tekrar çalıştırılmamalıdır.

Beş gerçek Azure ekran görüntüsü `outputs/iaas-screenshots/` klasörüne kaydedildi. Bunlar hazırlık, kaynak grubu ve hata/kota kayıtlarıdır; çalışan VM veya Azure mağaza demosu kanıtı değildir. Tarayıcı erişimi otomatik onay incelemesinin kullanım sınırı reddi nedeniyle durdu. Bu ret Azure hesabındaki kota hatasından ayrı bir araç engelidir.

```text
Tarayıcı → Azure VM:80 → Nginx → Gunicorn / Flask:8000 → PostgreSQL:5432
```

Uygulama ve veritabanı aynı Ubuntu VM'de çalışır. İşletim sistemi, Nginx, Python süreci ve PostgreSQL yönetimi bize aittir. Bu aşama IaaS'tır; Azure App Service ve yönetilen veritabanı sonraki PaaS aşamasıdır.

## Azure ayarları

05.12.2026 hesap kontrolünde mevcut öğrenci aboneliğinin izinli bölgeleri Italy North, Denmark East, Switzerland North, Poland Central ve Germany West Central olarak görüldü. Compute, Network ve Storage hizmetlerinin kaydı başlatıldı; Compute kaydının tamamlandığı doğrulandı. Küçük B serisi boyutlarında abonelik kısıtı görüldü. Italy North için Azure CLI sorgusu `Standard_D2als_v7` boyutunu kısıtsız listeledi. Önerilen güncel aday bu boyuttur: 2 vCPU, 4 GiB RAM. Linux normal kullanım liste fiyatı 0,0944 USD/saat; 10 saat 0,944 USD, 730 saat 68,912 USD eder. Disk, genel IP ve olası veri çıkışı ayrıca ücretlenir. Bu aday sürekli açık tutulmak yerine ders demosu için kullanılmalıdır.

VM oluşturma betiği `deploy/iaas/create-vm.sh` içinde hazırdır. Azure CLI oturumu ve SSH ortak anahtar dosyası gerekir. Betik adı geçen öğrenci aboneliğini kontrol eder; sadece sahibinin IPv4 adresinden SSH erişimi, genel HTTP erişimi tanımlar. Otomatik kapanma ayarlanmaz. Kullanıcı oluşturma işlemini onaylamış ve VM’yi Cloud Shell ile oluşturmuştur.

```sh
bash deploy/iaas/create-vm.sh /path/to/bulut-market.pub YOUR_IP/32
```

`create-vm.sh` yalnızca altyapıyı oluşturur. Ardından aşağıdaki paket aktarma ve uygulama kurma adımları yapılır. Aynı adlarla önceden oluşturulmuş başka bir projede bu betiği kullanmayın. Yeniden çalıştırmada aynı VM korunur, proje ağ kuralları yeniden uygulanır.

- Yeni proje kaynak grubu: `rg-bulut-market-iaas`.
- VM adı: `vm-bulut-market`; Ubuntu 22.04 veya 24.04 LTS x64, ücretli ek yazılım olmadan.
- Boyut: şu an doğrulanan aday `Standard_D2als_v7` (2 vCPU, 4 GiB RAM). B1s/B2 gibi daha küçük boyutlar ancak abonelik kısıtları kalkarsa yeniden değerlendirilebilir.
- İşletim sistemi diski: Standard SSD, en küçük uygun boyut. Premium disk ve ücretli ek hizmetler seçilmez.
- SSH anahtarıyla oturum açılır. SSH (22) mümkünse yalnızca kendi IP adresine izin verir. Demo web erişimi için HTTP (80) kullanılır. 8000 ve PostgreSQL 5432 internete açılmaz.
- Otomatik kapatma: bölgesel hizmet kısıtı nedeniyle etkin değil; test sonunda VM elle serbest bırakılır.
- Gerçek SKU, bölge, fiyat, kota ve ağ ayarları portalda kontrol edilmeden kaynak oluşturulmaz.

Bu basit sürüm HTTP ve ortak demo paneli kullanır. Gerçek müşteri hesabı, ödeme veya kişisel veri işlenmez. Genel kullanıma açılacak mağaza için ayrıca HTTPS ve yönetici girişi eklenir.

## Paketi hazırlama

Bilgisayardaki proje klasöründe:

```sh
.venv/bin/python scripts/package_iaas.py
```

Paket yalnızca kodu, küçük örnek veriyi ve kurulum dosyalarını içerir. Ham Excel, yerel sipariş veritabanı, sanal ortam ve anahtarlar dahil değildir. Aşağıdaki `KEY_PATH`, `VM_IP` ve `VM_USER` yer tutucularını oluşturulan VM bilgileriyle değiştirin.

```sh
scp -i KEY_PATH dist/bulut-market-iaas.tar.gz VM_USER@VM_IP:~/
ssh -i KEY_PATH VM_USER@VM_IP
mkdir -p ~/bulut-market-release
tar -xzf ~/bulut-market-iaas.tar.gz -C ~/bulut-market-release
cd ~/bulut-market-release
sudo bash deploy/iaas/install.sh
```

Kurulum betiği Ubuntu üzerinde Python, PostgreSQL ve Nginx kurar. Veritabanı parolasını VM'de üretip sadece root'un okuyabildiği `/etc/bulut-market.env` dosyasında tutar. Tek Gunicorn worker kullanır; yeniden açılınca servis otomatik başlar. Yerel SQLite siparişleri taşınmaz; Azure demosu başlangıç verileriyle açılır. Betik yalnızca bu proje için ayrılmış yeni VM'de kullanılmalıdır; varsayılan Nginx sitesini değiştirir.

## Doğrulama ve sunum

1. `http://VM_IP/health` adresinin `{"status":"ok"}` döndürdüğünü kontrol et.
2. `http://VM_IP` adresinden mağazayı aç, demo sipariş oluştur.
3. Satış panelinden akışı başlat; tutar ve stok değişimini göster.
4. Azure portalındaki VM genel bakışı, boyutu ve ağ kurallarının ekran görüntüsünü sunum için al.
5. Test sonunda VM’yi serbest bırak; portalda serbest bırakılmış durumunu doğrula.

Günlükler ve servis durumu:

```sh
sudo systemctl status bulut-market --no-pager
sudo journalctl -u bulut-market -n 40 --no-pager
```

## Maliyet kontrolü

Azure portalındaki **Durdur / serbest bırak** işlemini kullan. İşletim sistemi içinden kapatmak aynı faturalama etkisini garanti etmez. VM serbest bırakılsa da disk ve genel IP gibi kaynakların maliyeti sürebilir. Bütçe uyarısı tek başına harcamayı durdurmaz. Ders demosu için kaynakları sürekli açık tutma.

Kurulum dosyalarının hazır olması Azure'a dağıtım yapıldığı anlamına gelmez. Gerçek dağıtımda VM adresi, seçilen boyut/bölge, maliyet tahmini ve sağlık kontrolü sonucu ayrıca kaydedilmelidir.

Kaynaklar:
- https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices
- https://learn.microsoft.com/en-us/azure/virtual-machines/linux/quick-create-portal
- https://learn.microsoft.com/en-us/azure/virtual-machines/auto-shutdown-vm
- https://learn.microsoft.com/en-us/azure/virtual-machines/states-billing
