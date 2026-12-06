# PaaS: Container Apps + yönetilen PostgreSQL


## Doğrulanan güncel durum — 05.12.2026

Kullanıcının Cloud Shell çıktısı `PaaS + PostgreSQL hazır. HTTPS sağlık kontrolü: ok` döndürdü. Container App `bulut-market-web`, Switzerland North Consumption üzerinde; yönetilen PostgreSQL `pg-bulut-market-pl-9e7b4803`, Poland Central, Standard_B1ms / 32 GiB üzerinde çalışıyor. HTTPS adresi: https://bulut-market-web.purplemoss-5b5e85e9.switzerlandnorth.azurecontainerapps.io

Akış: Cloud Shell göndericisi → HTTPS POST /api/ingest → Container Apps / Flask → Azure Database for PostgreSQL. DATABASE_URL bir Container Apps secret referansıdır; parola bu belgeye yazılmaz. Yeni PaaS veritabanı başlangıç verileriyle açılmıştır; IaaS siparişleri taşınmamıştır. Kullanıcının PaaS satış paneli görüntüsü sepet ve HTTP akışı testini doğruladı: #1 mağaza siparişi GBP6.64; #2–6 Excel HTTP; toplam6 sipariş, GBP380.40 ve158 ürün. Görüntü outputs/paas-screenshots klasöründe saklandı. Uygulama katmanı için App Service kullanılmadı; tüm uygun bölgelerdeki App Service kotaları 0 olduğu için Container Apps'e geçildi.

Çalışan image digest: sha256:7ef30455be634b1c436c93b1c5877283d8e67c5b890e7987615006bfd2b3baa0. ACR cabd5d3f62f0acr, pull kimliği id-bulut-market. Önceki başarısız bulut-market-paas kaynağı ve olası eski PostgreSQL kaydı henüz temizlenmedi; gerçek kaynak listesi incelenmeden temizlik tamamlandı sayılmaz. VM'nin son durumu da test sonunda tekrar kontrol edilmeli. Ücretli PostgreSQL ve ACR için test sonrası maliyet sonlandırma adımı bekleniyor.

Aşağıdaki bölümler hazırlık ve sorun giderme geçmişini içerir; güncel dağıtım özeti bu bölümdür.

IaaS sürümünün devamıdır: aynı Flask uygulaması, kaynak verisi ve ayrı HTTP göndericisi kullanılır. Yeni PostgreSQL veritabanı demo başlangıç verileriyle açılacak; IaaS siparişleri otomatik taşınmaz. VM'yi yeni denemeye kadar deallocate durumunda tut.

## Hazırlık

`python3 scripts/package_paas.py` paketi oluşturur. Cloud Shell'e `dist/bulut-market-paas.tar.gz` yükleyip:

```bash
mkdir -p ~/bulut-paas
tar -xzf ~/bulut-market-paas.tar.gz -C ~/bulut-paas
python3 ~/bulut-paas/deploy/paas/check_cloud.py
```

Kontrol kaynak oluşturmaz; öğrenci hesabında izinli olduğu daha önce görülen beş bölgede App Service Linux F1/B1 ve küçük PostgreSQL B SKU kataloglarını sorgular. Katalog sonucu gerçek kota/kapasite garantisi değildir. Kaynak sağlayıcısı kayıtlı değilse kayıt işlemi sonraki adımda yapılır. Mevcut abonelik politikası veya bölgeler değişmişse ayrıca doğrulanmalıdır.

## Dağıtım ayarları

Uygun bölge ve fiyat doğrulandıktan sonra ayrı `rg-bulut-market-paas` grubu, tek örnekli Linux planı, Python 3.12 web uygulaması ve küçük PostgreSQL Flexible Server oluşturulacak. SKU ve konum henüz seçilmedi. Öğrenci hesabı yükseltilmez; daha büyük SKU'ya otomatik geçiş yapılmaz.

ZIP kökünde app.py ve requirements.txt bulunur. App Service build ayarı `SCM_DO_BUILD_DURING_DEPLOYMENT=true`, başlangıç komutu `bash deploy/paas/startup.sh` olacaktır. Tek Gunicorn worker kullanılır. DATABASE_URL uygulama ayarına SSL gerektiren PostgreSQL bağlantısı yazılır; parola ve bağlantı dizisi ekrana veya kaynak pakete yazılmaz. Veritabanı güvenlik duvarı uygulamanın çıkış IP adresleriyle sınırlandırılacak. Web uygulaması HTTPS kullanır. Ücretli plan/veritabanı demo sonrasında ayrıca maliyet açısından ele alınmalıdır; web uygulamasını durdurmak plan ücretini kesmez.

## Doğrulama

Sağlık kontrolü, sepet siparişi ve Cloud Shell'den HTTP göndericisi ile aynı demo tekrarlanır. Sunum için App Service genel bakış, PostgreSQL genel bakış, HTTPS mağaza ve HTTP 201 gönderici kayıtları alınır. Bu hazırlık dosyaları PaaS'ın dağıtıldığı anlamına gelmez.

Kaynaklar:
- https://learn.microsoft.com/en-us/azure/app-service/quickstart-python
- https://learn.microsoft.com/en-us/cli/azure/appservice
- https://learn.microsoft.com/en-us/cli/azure/postgres/flexible-server

05.12.2026 Cloud Shell sonucu: Microsoft.Web ve Microsoft.DBforPostgreSQL NotRegistered. İzinli beş bölgede F1/B1 Linux ve PostgreSQL B1ms katalogda listelendi. İlk deneme Switzerland North / F1; create-plan.sh kaynak kaydı ve ücretsiz plan oluşturma için hazırlandı. Azure'da gerçek plan kotası henüz doğrulanmadı. PostgreSQL henüz oluşturulmadı.

F1 Switzerland North gerçek oluşturma denemesi kota nedeniyle reddedildi: F1 App Service instances limit=0, usage=0, required=1. Plan oluşmadı. Kullanıcı sağlayıcı kayıt komutlarını çalıştırdı. Sonraki adım: check-quota.sh ile beş bölgenin Microsoft.Web location usages sorgusu; sonuç henüz alınmadı. Ücretli B1 planına henüz geçilmedi.

Kullanıcının beş bölge kota çıktısı: Switzerland North, Germany West Central ve Poland Central'da F1, B1 dahil listelenen tüm App Service SKU kotaları 0; Italy North ve Denmark East yalnızca *=0 döndürdü. Daha büyük App Service planı çözüm olarak denenmeyecek. Tam yönetilen uygulama barındırması için Azure Container Apps alternatifi araştırılıyor; kullanılabilirliği henüz doğrulanmadı. PostgreSQL oluşturulmadı. Mevcut PaaS paketi App Service içindir, Container Apps dağıtım paketi değildir.

Container Apps abonelik kota kontrolü: Switzerland North, Germany West Central, Poland Central ve Italy North için ManagedEnvironmentCount limit=1, used=0 görüldü. Denmark East bu API için desteklenen bölgelerde değil. Ortam adayı Switzerland North / env-bulut-market. Ortam oluşturulduktan sonra ortamın CPU kotası ayrıca sorgulanacak. create-environment.sh Log Analytics oluşturmadan (`--logs-destination none`) ortam oluşturmak için hazırlandı; Azure'da henüz çalıştırılmadı. Dedicated profil eklenmez; uygulama Consumption üzerinde çalışacak. App Service hazırlık dosyaları kullanılmayacak.

Container Apps ortamı kullanıcı tarafından oluşturuldu: env-bulut-market / Switzerland North / Succeeded. `env list-usages -o table` boş çıktı; CPU kotası doğrulanmadı. Sonraki adım mevcut kaynak koduna Dockerfile ekleyip `az containerapp up --source` ile konteyner derlemesi/ilk açılış denemesi. Bu komut bir Container Registry oluşturabilir (ayrı ücretli kaynak). İlk açılış yalnızca geçici SQLite ile barındırma kontrolüdür; yönetilen PostgreSQL bağlanana kadar nihai PaaS veri katmanı değildir. SQLite konteyner yeniden başladığında kaybolabilir. Kaynak kodu Dockerfile ile yalnızca izinli uygulama dosyalarından kopyalanır; Python 3.12, tek Gunicorn worker, root olmayan kullanıcı kullanılır. Docker imajı henüz derlenmedi. Öğrenci hesabında ACR derleme kısıtı çıkarsa tekrar tekrar denenmeyecek; alternatif derleme yolu hazırlanacak.

ACR cabd5d3f62f0acr oluşturuldu; bulut derlemesi TasksOperationsNotAllowed ile reddedildi. Henüz mağaza konteyneri dağıtılmadı. build-on-vm.sh mevcut IaaS VM’de kısa süreli Docker build + izole health kontrolü + ACR push için hazırlandı. VM sistem kimliğine yalnızca ilgili registry kapsamında AcrPush verilir; kullanıcı parolası aktarılmaz. Betik dönüşte VM deallocate çağırır. Docker imajı henüz gerçek VM’de derlenmedi; betiğin ve üretilen iç Bash’in sözdizimi yerelde doğrulandı.

Kullanıcının VM derleme çıktısı başarılı: Docker image cabd5d3f62f0acr.azurecr.io/bulut-market:http-v3, digest sha256:0ba3a61a3d747a4ed3cc7005f0ecefefacea9cbf43f85d7816d66dddeb24c2b1. İzole konteyner /health ok döndürdü; BULUT_IMAGE_PUSH_OK ve Registry push digest görüldü. Başlangıçtaki bir ConnectionRefused denemesi retry sonrası düzeldi. Betik VM deallocate aşamasına girdi; paylaşılan çıktı henüz VM deallocated satırını içermiyor. Sonraki adım AcrPull yetkili kullanıcı atanmış kimlikle Container Apps uygulamasını tek replika en fazla ve Consumption CPU 0.25/RAM 0.5Gi ile oluşturmak. PostgreSQL henüz kurulmadı.

Container Apps create denemesi revision oluştururken BuildFailed / bash exit 125 ile başarısız: layer sha256:1535136a0b7eeab6b980def39426d30c342464822b7f9a1b45405d4603804024 için unsupported MIME type for compression application/vnd.docker.image.rootfs.diff.tar.gzip. Bu, VM'deki başarılı çalıştırma testinden ayrı, Azure imaj hazırlama aşaması hatasıdır. Neden henüz kesinleşmedi; yeniden derlemeden önce registry manifesti ve Container App kaynak ayarları sorgulanacak. Yeni PostgreSQL henüz oluşturulmadı.

Kullanıcının Registry manifest sorgusu üst mediaType OCI iken katmanlarda OCI gzip + Docker gzip karışımı olduğunu doğruladı. Container App failed, image http-v3, kind null. fix-image-format.py kaynaktaki tek mimarili manifestin yalnızca bilinen Docker gzip/config mediaType değerlerini OCI karşılıklarına çevirerek http-v4-oci yeni etiketi altında yayınlamak üzere hazırlandı. Blob/digest/size değerleri değiştirilmez; asıl etiket korunur. Azure CLI tokeni yalnızca bellekte kullanılır. Yerel regresyon testi karışık tiplerin düzelmesini, digest/size korunmasını, kaynak nesnenin değişmemesini ve bilinmeyen tiplerin reddini doğruladı. Registry'de düzeltme ve yeni imajla Container Apps update henüz uygulanmadı.

Kullanıcı fix-image-format.py çalıştırdı; 12 katmanlı http-v4-oci Registry'den yeniden okunarak doğrulandı. Yeni manifest digest sha256:7ef30455be634b1c436c93b1c5877283d8e67c5b890e7987615006bfd2b3baa0. Ardından Container Apps update BuildFailed / image not found or access hatasıyla reddedildi. Registry'de imajın varlığı daha önce doğrulandığından sonraki inceleme Container App registry identity eşlemesi ve ACR ARM token erişimi olacak; neden kesinleşmedi. Yeniden derleme gerekliliği henüz gösterilmedi.

Erişim kontrolleri: id-bulut-market principalId 9c627263-c1c3-4bf2-97b6-efc30d661eef, ACR scope üzerinde AcrPull doğrulandı. Container App registry server/identity eşleşmesi doğru ve ACR authentication-as-arm enabled. http-v4-oci show-metadata digest 7ef30455be634b1c436c93b1c5877283d8e67c5b890e7987615006bfd2b3baa0 doğrulandı; mediaType alanı null döndü (ham manifest daha önce doğrulanmıştı). Hata nedeni kesinleşmedi. Eski source-to-cloud oluşturmasından kalan kaynak ayarı ihtimalini ayırmak için aynı ortamda bulut-market-web adında temiz uygulama, doğrudan digest URI ile oluşturma denemesi hazırlanıyor. Bu bir teşhis hipotezidir, kanıtlanmış neden değildir. Başarısız bulut-market-paas kaynağı henüz silinmedi. PostgreSQL hâlâ oluşturulmadı.

Temiz bulut-market-web Container App oluşturma başarılı: Succeeded, https://bulut-market-web.purplemoss-5b5e85e9.switzerlandnorth.azurecontainerapps.io/. Henüz SQLite kullanıyor. Önceki bulut-market-paas başarısız kaynak olarak duruyor. connect-postgres.py Switzerland North / B1ms / 32 GiB / PostgreSQL16 / HA kapalı ile yönetilen DB kurup secretref üzerinden bağlamak üzere hazırlandı. Parola Cloud Shell’de 0600 dosyada ve Container Apps secret içinde tutulur; çıktıdan gizlenir. Demo için PostgreSQL güvenlik duvarı Azure kaynaklarına 0.0.0.0 özel kuralıyla erişim verir (yalnızca bu uygulamayla sınırlı değildir); SSL bağlantısı zorunludur. Yeni DB demo başlangıç verileriyle açılır. Betik henüz Azure’da çalıştırılmadı; yerelde sözdizimi doğrulandı.

connect-postgres.py kullanıcı çalıştırmasında PaaS HTTPS sağlık kontrolünü geçti. Switzerland North / Standard_B1ms / 32 GiB sunucu oluşturma SkuNotAvailable ile reddedildi. Yeni DB henüz bağlanmadı; uygulama SQLite ile devam ediyor. Boyutu büyütmeden Germany West Central / B1ms denemesi için yerel betik bölgesi güncellendi; kullanıcı Cloud Shell kopyasına aynı tek satır değişikliği uygulayacak. Sunucu oluşmamışsa mevcut parola dosyası korunarak tekrar denenir; var olan sunucu Ready değilse betik durur, kaynağı silmez. Germany oluşturması henüz doğrulanmadı.

Germany West Central B1ms yeniden oluşturma denemesi 'The location is restricted from performing this operation' ile reddedildi. Önceki geçici Ready-değil kaydının ardından doğrudan server show ResourceNotFound döndü. PostgreSQL bağlantısı tamamlanmadı. Bundan sonra yalnız SKU adlarının varlığına göre bölge denenmeyecek; subscription capabilities içindeki restricted/status/reason ve tier/SKU status alanları incelenecek. Container Apps HTTPS sağlık kontrolü geçti; mağaza halen SQLite ile çalışıyor.

Abonelik capabilities sorgusu: Germany West Central OfferRestricted=Enabled ve provisioning restricted açıklaması; diğer izinli dört bölge OfferRestricted=Disabled. status/restricted alanları null, bu nedenle null alanlardan uygunluk çıkarımı yapılmadı. Sıradaki aday Poland Central: OfferRestricted=Disabled, önceki SKU kataloğunda B1ms var. Aynı B1ms/32 GiB ile bölge değişikliği hazırlandı; oluşturma henüz doğrulanmadı, anlık kapasite garanti edilmiyor.

Poland Central oluşturma, aynı adın Switzerland North için var olduğunu bildiren InvalidResourceLocation ile reddedildi (daha önce show ResourceNotFound dönmüştü). Eski kaynak silinmeden yeni ad pg-bulut-market-pl-9e7b4803 seçildi. Cloud Shell betiğinde SERVER ve yerel parola JSON dosyasındaki server metadata alanı birlikte güncellenmeli; parola aynı tutulur. Yeni sunucunun oluştuğu henüz doğrulanmadı.

Poland Central pg-bulut-market-pl-9e7b4803 B1ms/32GiB sunucu oluşturma tamamlandı ve betikte state Ready kontrolünü geçti. Veritabanı oluşturma db create adımında -d yerine --name gerektiği için durdu. Komut yerelde düzeltildi. Secret bağlantısı ve PostgreSQL ile uygulama sağlık kontrolü henüz yapılmadı.


Son test sonrası PostgreSQL stop, Container App revizyon durdurma ve IaaS deallocate doğrulaması henüz bekleniyor. Depolama ve ACR silinmedikçe ücret sürebilir. Portal genel bakış ekran görüntüleri ve HTTP201 terminalinin PaaS hedefiyle yeni görüntüsü henüz paylaşılmadı.

Kullanıcı test sonrası durdurma bloğunu çalıştırdı. Çıktıda Method Not Allowed, ardından PostgreSQL otomatik 7 gün başlatma mesajı ve state Stopped var. PostgreSQL stop doğrulandı. Method Not Allowed büyük olasılıkla single-mode son aktif revizyon deactivate komutundan; Container Apps'in durduğu doğrulanmadı. VM deallocate komutu hata göstermedi fakat son powerState henüz sorgulanmadı. Kalan kaynak envanteri ve revizyon durdurma kontrolü gerekli; tüm maliyetler sıfırlandı iddiası yok.

Kullanıcı durdurma doğrulaması: Container Apps ortamı Express olarak hata verdi; multiple revision mode desteklenmiyor (ExpressMultiRevisionModeNotSupported). set-mode ve deactivate başarısız, active revision sayısı1. Bu değer çalışan replika sayısı değildir. VM powerState VM deallocated doğrulandı. PostgreSQL önceki çıktıda Stopped. Express durdurma/ölçekleme davranışı ayrıca incelenmeli; tüm compute kapandı denemez.\n'

Resmî Express belgesinde start/stop destekleniyor; Container Apps Stop REST API 2026-07-01 yalnız Express ortamlarını desteklediğini belirtiyor. Sonraki kullanıcı komutu mevcut uygulamanın /stop endpoint'ine POST olacak; ardından properties.runningStatus kontrol edilecek. Stop sonucu henüz doğrulanmadı. Multiple-mode/deactivate yöntemi bu ortam için tekrar kullanılmayacak.

Son kullanıcı REST stop çıktısı properties.runningStatus=Stopped ile bulut-market-web durmasını doğruladı. PaaS resource list tam6 kaynak: env-bulut-market, cabd5d3f62f0acr, id-bulut-market, bulut-market-paas, bulut-market-web, pg-bulut-market-pl-9e7b4803. Önceki İsviçre PostgreSQL adı bu listede yok. Kaynaklar silinmedi. VM deallocated ve PG Stopped önceki çıktılarda doğrulandı; ACR ve depolama maliyeti devam edebilir.
