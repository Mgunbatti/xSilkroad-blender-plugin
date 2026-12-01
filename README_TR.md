# Kullanım kılavuzu

## Kurulum

Blender'da **Edit → Preferences → Get Extensions → Install from Disk** yolundan `Silkroad_PK2_Editor_v3_0_0.zip` dosyasını kurun. Eski sürüm etkinse önce devre dışı bırakın. Aynı dosya biçimlerini açan başka eklentiler kayıt çakışmasına yol açabilir.

3D Viewport'ta **N** tuşuna basıp **Silkroad** sekmesini açın. Gerekiyorsa **PK2 Motorunu Kur** düğmesini kullanın. Motor kurulumu internet bağlantısı gerektirir.

## PK2 dosyalarını açma

Panelden **vSRO** veya **iSRO** profilini seçin. Her profilin arşiv yolu ve anahtarı Blender sahnesinde ayrı saklanır. **Data.pk2** dosyasını seçin ve taramanın tamamlanmasını bekleyin. Aynı klasördeki Map.pk2, Media.pk2 ve Particles.pk2 dosyaları bağlı dosyaları bulmak için okunur. Harita dokularının yüklenmesi için Map.pk2 dosyasının da bulunması gerekir.

Klasörlerde gezinin veya dosya adıyla arama yapın. BSR, BMS, BSK, BAN, NVM ve DOF dosyalarının adına tıklayarak içe aktarabilirsiniz. Satırı seçip **Seçili Modeli Blender’a Aktar** düğmesini de kullanabilirsiniz.

## Modeller ve animasyonlar

Dokulu model veya karakter yüklemek için **BSR** dosyasını seçin. Mesh, materyal, doku ve varsa iskelet birlikte yüklenir. **Animasyonları da çıkar** seçeneği bağlı animasyonları da getirir.

**BMS** yalnızca mesh, **BSK** ise iskelet yükler. Tek bir **BAN** dosyası için önce uygun iskeleti seçin. Animasyondaki kemik adları seçili iskeletle uyuşmalıdır.

## Haritalar ve zindanlar

**NVM** harita zeminini açar. **Harita nesnelerini de çıkar** seçeneği ağaç, kaya ve diğer harita nesnelerini yükler. **DOF** zindan bloklarını açar; aynı seçenek zindandaki ek nesneleri de yükler. Büyük zindanların aktarımı birkaç dakika sürebilir.

## Kaydetme

Sahneyi `.blend` olarak kaydedebilir veya **FBX + PNG** olarak dışa aktarabilirsiniz. FBX için mesh ve gerekiyorsa iskeleti birlikte seçin. FBX dosyasını yanındaki doku klasörüyle birlikte taşıyın.

BMS dosyaları PK2 arşivine geri yazılabilir. İşlemden önce arşiv yedeklenir ve yazılan dosya doğrulanır. Diğer beş biçim için PK2'ye geri yazma desteği yoktur.

## Dosya arama ve bağımlılıklar

Aramada BSR, BMS, BSK, BAN, NVM veya DOF seçerek yalnızca o türdeki dosyaları listeleyebilirsiniz. İsim alanını boş bırakabilir veya klasör yoluyla daraltabilirsiniz. Arama açık arşivi tarar. Bağımlılık çözümlemesi aynı klasördeki numaralı parçaları da okur.

Listeden bir dosya seçip **Bağımlılıkları kontrol et** düğmesine basın. Blender Text Editor içindeki **Silkroad dependency check** kaydı, mevcut aktarım ayarlarıyla bulunan dosyaları ve geldikleri arşivi gösterir. Ünlemle başlayan satırlar eksik veya okunamayan isteğe bağlı bağımlılıklardır. Zorunlu bir dosya eksikse hata panelde görünür.

İki profil aynı PK2 okuyucusunu kullanır. Destek, arşiv anahtarına ve dosyanın Joymax biçim sürümüne bağlıdır. Gerçek iSRO istemcisiyle doğrulama bekleniyor.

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
