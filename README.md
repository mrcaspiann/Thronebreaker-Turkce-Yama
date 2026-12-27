# Thronebreaker: The Witcher Tales – Türkçe Yama

Thronebreaker: The Witcher Tales için Türkçe yama. Diyaloglar, menüler, görevler, kartlar ve mektuplar Türkçe. Tek tıkla kurulum ve kaldırma.

**Hazırlayan:** [Mr. Caspian](https://steamcommunity.com/id/MrCaspian/) · **Steam rehberi:** [aç](https://steamcommunity.com/sharedfiles/filedetails/?id=3864418139)

## Yama Hakkında

Kraliçe Meve'in Nilfgaard'a karşı savaşını artık Türkçe yaşayın! Bu yama oyunun **İngilizce** metinlerinin yerine geçer ve oyunu baştan sona Türkçe yapar.

### Neler Türkçe?

- Ana menü, ayarlar ve öğreticiler
- Tüm diyaloglar, seçenekler ve anlatıcı metinleri
- Görevler, harita ve kamp ekranları
- Kart adları ve kart açıklamaları
- Mektuplar, belgeler ve bulmacalar

### Özellikler

- ~12.900 benzersiz metin çevrildi.
- Yazı tiplerine Türkçe karakterler eklendi: **ı İ ğ Ğ ş Ş**
- Büyük harfli yazılarda "İ" doğru görünecek şekilde hazırlandı.
- Yamada oyun dosyası yoktur; kurulum yalnızca farkları kendi dosyalarınıza uygular.
- Kayıt dosyalarına (save) dokunmaz, istediğiniz zaman kaldırılabilir.

*Not: Seslendirme değişmez. Açılıştaki "LOADING" yazısı İngilizce kalır.*

## İndirme

**[► Türkçe Yamayı İndir (GitHub)](https://github.com/mrcaspiann/Thronebreaker-Turkce-Yama/releases/latest)**

Açılan sayfada **Assets** kısmındaki **Thronebreaker-Turkce-Yama-v1.0.zip** dosyasına tıklayın (yaklaşık 1 MB).

Yama oyunun **Steam** sürümü için hazırlandı.

## Kurulum

1. Oyunu kapatın.
2. İndirdiğiniz zip dosyasını herhangi bir klasöre çıkarın.
3. **Kur.bat** dosyasına çift tıklayın. Oyun klasörü otomatik bulunur.
4. "Türkçe yama kuruldu!" yazısını görünce pencereyi kapatın.
5. Oyunda metin dili **English** olarak kalmalı (yama İngilizcenin yerine geçer).

**Oyun klasörü bulunamazsa:** Kur.bat klasörün yolunu sorar, yolu yapıştırın. (Steam > oyuna sağ tık > Yönet > Yerel dosyalara göz at)

*Kurulum orijinal dosyaları oyun klasöründeki "_tr_yama_yedek" klasörüne yedekler.*

## Kaldırma

**Kaldir.bat** dosyasını çalıştırın. Oyun orijinal hâline döner.

**Alternatif:** Steam > oyuna sağ tık > Özellikler > Yüklü Dosyalar > **Oyun dosyalarının bütünlüğünü doğrula**.

## Sık Sorulan Sorular

**Oyun hâlâ İngilizce.**  
Oyunun seçeneklerinde, Genel bölümünde metin dilinin English olduğunu kontrol edin.

**Oyun güncellendi, Türkçe gitti.**  
Kur.bat'ı tekrar çalıştırın.

**Sürüm uyuşmuyor uyarısı alıyorum.**  
Hiçbir dosya değiştirilmemiştir. Steam'den oyun dosyalarının bütünlüğünü doğrulayıp Kur.bat'ı tekrar çalıştırın. Uyarı sürerse oyun güncellenmiştir, lütfen yorumlarda bildirin.

**Kur.bat hata veriyor.**  
Sağ tıklayıp "Yönetici olarak çalıştır" deneyin.

**Antivirüs uyarı veriyor.**  
Kur.bat kısa bir PowerShell betiğini çalıştırır, Not Defteri ile okuyabilirsiniz.

**Kayıtlarım silinir mi?**  
Hayır. Yama kayıt dosyalarına dokunmaz.

**Oyunun tamamı test edildi mi?**  
Hayır, her bölüm baştan sona denetlenmedi. Gördüğünüz hataları bildirin.

**Çeviri hatası buldum.**  
Steam rehberinin yorumlarına veya GitHub'da [Issues](https://github.com/mrcaspiann/Thronebreaker-Turkce-Yama/issues) bölümüne yazın. Ekran görüntüsü ve oyunun neresinde olduğunu eklerseniz çok yardımcı olur.

## Yamayı kaynaktan derlemek (geliştiriciler için)

Bu repo oyun dosyası ve İngilizce metin tablosu içermez. Yama, kendi oyununuzdaki özgün dosyalardan derlenir.

Gerekenler: Windows, Python 3.10+, `numpy` ve `Pillow`. Repoyu, yama kurulu değilken, oyun klasörünün içine bir alt klasör olarak koyun (örneğin `Thronebreaker The Witcher Tales\_tr_patch`) ve orada sırayla çalıştırın:

```
py -X utf8 tools\extract.py
py -X utf8 tools\build.py
py -X utf8 tools\build.py --diger
py -X utf8 tools\make_paket.py
```

`extract.py` özgün dosyaları `backup` klasörüne kopyalar, `make_paket.py` ise `kurulum\yama.bin` dosyasını yazar.

### Klasörler
- `ceviri/ceviri.tsv`: çeviriler (`dosya<TAB>anahtar<TAB>Türkçe`).
- `STYLE.md`: çeviri üslup rehberi ve terimler.
- `tools/ubundle.py`: UnityFS okuma ve yazma. `tools/bc7.py`, `tools/fontpatch.py`: yazı tipi atlasına Türkçe harf ekleme.
- `kurulum/`: `Kur.bat`, `Kaldir.bat`, `yama.ps1`, `yama.bin`.

### Teknik notlar
- Oyun Unity 2022.3 (IL2CPP) kullanır. Metinler `StreamingAssets\localization\**\en-us` paketlerinde, kart metinleri `data_definitions` (ZIP) içindedir.
- `localization.json` ve `fonts.json`, her paketin açılmış verisinin CRC32 değerini tutar. Değişen paketlerin değeri güncellenmelidir.
- **Türkçe i sorunu:** Oyun bazı yazıları Windows bölge ayarına göre büyütür. Türkçe ve Azerbaycanca bölgede i → İ olur, ötekilerde i → I. Bu yüzden öteki bölgelerde metindeki `i` harfi U+0268 ile yazılır; yazı tiplerinde U+0268 → i, U+0197 → İ olarak çizilir. `yama.ps1` doğru sürümü kendisi seçer.
- **Yer tutucular olduğu gibi kalmalıdır:** `{Damage}`, `<keyword=...>`, `<b>`, `\n`.

## Teşekkürler

Yamayı beğendiyseniz Steam rehberine **puan vermeyi** ve **favorilere eklemeyi** unutmayın.

**Diğer Türkçe yamalarım:**

- [Blacksad: Under the Skin](https://steamcommunity.com/sharedfiles/filedetails/?id=3847568894)
- [SteamWorld Quest](https://steamcommunity.com/sharedfiles/filedetails/?id=3862697489)
- [Mafia: Definitive Edition](https://steamcommunity.com/sharedfiles/filedetails/?id=3852054131)
- [Red Dead Redemption 2](https://steamcommunity.com/sharedfiles/filedetails/?id=3862503227)
- [The Thaumaturge](https://steamcommunity.com/sharedfiles/filedetails/?id=3863766376)

*Bu yama gayriresmî ve ücretsiz bir hayran çalışmasıdır. CD PROJEKT RED ile bağlantısı yoktur. Bütün haklar sahiplerine aittir. Oyunun yasal bir kopyası gerekir.*
