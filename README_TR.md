# Kullanım kılavuzu

## Kurulum

[Silkroad_PK2_Editor_v3_2_1.zip](releases/Silkroad_PK2_Editor_v3_2_1.zip) dosyasını indirin. Blender'da **Edit → Preferences → Get Extensions → Install from Disk** yolundan kurun. Eski sürüm etkinse önce devre dışı bırakın. Aynı dosya biçimlerini açan başka eklentiler kayıt çakışmasına yol açabilir.

3D Viewport'ta **N** tuşuna basıp **Silkroad** sekmesini açın. Gerekiyorsa **PK2 Motorunu Kur** düğmesini kullanın. Motor kurulumu internet bağlantısı gerektirir.

## PK2 dosyalarını açma

Panelden **TRSRO**, **iSRO** veya **vSRO** profilini seçin. Her profilin arşiv yolu ve anahtarı Blender sahnesinde ayrı saklanır. **Data.pk2** dosyasını seçin ve taramanın tamamlanmasını bekleyin. Aynı klasördeki Map.pk2, Media.pk2 ve Particles.pk2 dosyaları bağlı dosyaları bulmak için okunur. Harita dokularının yüklenmesi için Map.pk2 dosyasının da bulunması gerekir.

Dosya adına bir kez tıklayın. Model 3D görünüme, BAN klibi seçili iskelete yüklenir. Doku Image Editor’da, materyal Text Editor’da açılır. Shift + F5 ile 3D görünüme dönün.

## Modeller ve animasyonlar

Dokulu model veya karakter yüklemek için **BSR** dosyasını seçin. Mesh, materyal, doku ve varsa iskelet birlikte yüklenir. **Animasyonları da çıkar** seçeneği bağlı animasyonları da getirir.

**BMS** yalnızca mesh, **BSK** ise iskelet yükler. Tek bir **BAN** dosyası için önce uygun iskeleti seçin. Animasyondaki kemik adları seçili iskeletle uyuşmalıdır.

## Haritalar ve zindanlar

**NVM** harita zeminini açar. **Harita nesnelerini de çıkar** seçeneği ağaç, kaya ve diğer harita nesnelerini yükler. **DOF** zindan bloklarını açar; aynı seçenek zindandaki ek nesneleri de yükler. Büyük zindanların aktarımı birkaç dakika sürebilir.

## Kaydetme

Sahneyi `.blend` olarak kaydedebilir veya **FBX + PNG** olarak dışa aktarabilirsiniz. FBX için mesh ve gerekiyorsa iskeleti birlikte seçin. FBX dosyasını yanındaki doku klasörüyle birlikte taşıyın.

Bir satır seçip **Oyun dosyasını düzenle** düğmesine basın. **Oyun dosyasını dışa aktar** ayrı bir dosya oluşturur. **Düzenlemeyi PK2’ye kaydet** kaynak arşivi yedekler ve yeni baytları doğrular.

| Dosya | Blender’da düzenleme |
|---|---|
| BMS | Mesh ve UV. PK2’ye yazmak için sahnedeki kaynak mesh’i seçin. |
| BAN | Önce karakterin armature nesnesini seçin. Klip açılınca Action Editor üzerinden konum ve quaternion anahtarlarını düzenleyin. FPS, süre ve döngü bilgisi için **Gelişmiş → Dosya alanlarını düzenle** yolunu kullanın. |
| BSK | Kemiklerin dinlenme pozunu Edit Mode’da değiştirin. Bu akış mevcut kemik adlarını ve hiyerarşiyi kullanır. |
| BSR / BMT | Modelin mesh, iskelet ve animasyon yollarını veya materyalin renk, parlaklık ve doku alanlarını Text Editor içinde değiştirin. |
| NVM | 97 × 97 arazide yükseklikleri, yüzlerin tile_id değerlerini ve mevcut nesne yerleşimlerini değiştirin. |
| DOF | Blokları ve zindan nesnelerini sahnedeki oklarla taşıyın veya döndürün. Nesne ölçekleri de düzenlenebilir. |
| DDJ / DDS | 2D DXT1, DXT3 ve DXT5 dokuları Image Editor’da boyayın. Yazıcı mip seviyelerini ve sıkıştırma biçimini korur. |
| Metin ve diğer dosyalar | TXT ve CSV gibi dosyaları metin olarak düzenleyin. Bilinmeyen biçimlerde 2 MiB’a kadar hex düzenleme seçeneği vardır. |

Metin ve görüntü editörlerinde kayıt düğmeleri **N → Silkroad** sekmesindedir. 3D görünüme **Shift + F5** ile dönülür. NVM ve DOF düzenleyicileri mevcut kayıtlarla çalışır. Yürünebilirlik grafiği yeniden üretilmez. Oyun içi oynatma henüz test edilmedi.

## Dosya arama ve bağımlılıklar

Aramada BSR, BMS, BSK, BAN, NVM veya DOF seçerek yalnızca o türdeki dosyaları listeleyebilirsiniz. İsim alanını boş bırakabilir veya klasör yoluyla daraltabilirsiniz. Arama açık arşivi tarar. Bağımlılık çözümlemesi aynı klasördeki numaralı parçaları da okur.

Listeden bir dosya seçip **Bağımlılıkları kontrol et** düğmesine basın. Blender Text Editor içindeki **Silkroad dependency check** kaydı, mevcut aktarım ayarlarıyla bulunan dosyaları ve geldikleri arşivi gösterir. Ünlemle başlayan satırlar eksik veya okunamayan isteğe bağlı bağımlılıklardır. Zorunlu bir dosya eksikse hata panelde görünür.

İlk dosya penceresi Windows üzerinde iSRO için Silkroad/Data.pk2, TRSRO için SilkroadTR/Data.pk2 dosyasını önerir. Üç profil ayrı arşiv ve anahtar tutar. Destek, arşiv anahtarına ve dosyanın Joymax biçim sürümüne bağlıdır. Kurulu TRSRO ve iSRO istemcilerinden alınan sekiz oyun formatı Blender üzerinde düzenlenip bir test arşivine kaydedildi ve yeniden okundu.

## Hata kayıtları

İşlem sonucunu panelin durum satırından takip edebilirsiniz. Blender **Text Editor** içinde format bazlı `Silkroad import .NVM` gibi kayıtlar bulunur. `Silkroad dependency log` eksik bağlı dosyaları, `Silkroad PK2 errors` ise arşiv ve içe aktarma hatalarını gösterir.

Eksik doku veya iskelet kaydedilir; yüklenebilen geometri sahnede kalır. Zorunlu mesh eksikse işlem durur. Aktarım sırasında hata oluşursa bazı nesneler sahnede kalabilir.

## Testler

```text
python -m unittest discover -s tests -v
python -m pip install pk2api==1.5.0 --target engine
python tests/scan_assets.py "OYUN_KLASORU"
blender --background --factory-startup --python tests/blender_failure_checks.py
blender --background --factory-startup --python tests/blender_e2e.py -- "OYUN_KLASORU"
```

Gerçek oyun dosyalarıyla yapılan testlerin çıktıları `real_test_output` klasörüne yazılır. [Test raporu](TEST_REPORT.md) destek ve doğrulama sınırlarını açıklar.
