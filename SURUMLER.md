# Sürüm notları

Her sürümün başlığı `## <sürüm>` biçimindedir; GitHub'daki sürüm sayfasına bu bölüm konur
ve program içindeki güncelleme penceresinde de bu metin görünür.

## 4.1 – tasarım sihirbazı sıfırdan tasarlıyor (2026-11)

- Sihirbazda yalnız isterleri yazman yeterli (ör. dış çap en fazla, paket boyu en fazla, bataryadan akım en fazla). Gerilim, anma gücü/devri, soğutma, rotorun yeri ve malzemeler girdi sayfalarından alınır.
- Gerisini program seçer: oluk/kutup sayısı (yaygın dengeli seçenekler denenir), çaplar, mıknatıs, diş, oluk derinliği, tur, tel ve paket boyu. Tel her denemede oluğu doluluk sınırına kadar dolduracak biçimde seçilir.
- İstersen eskisi gibi şu anki tasarımdan başlayıp yalnız işaretli girdileri değiştirebilirsin (dış çap isteri verilirse tasarım o çapa ölçeklenir).
- Programın kendi denetimi HATA veren tasarımlar (ör. bakır oluğa sığmıyor) artık "uygun" sayılmaz.
- Hata ve uyarılar pencerenin altında, düğmelerin yanında görünür (önceden görünmeyen sayfaya yazılıyordu, düğmeye basınca bir şey olmuyor gibiydi).
- Sonuç tablosunda oluk/kutup, paket boyu, tur, mıknatıs, dış çap ve batarya akımı gösterilir.
- Başlangıç kurallarında akım yoğunluğu hedefi soğutmaya göre alınır; bakır sığmazsa paket boyu sığana kadar uzatılır.
- Rotor ve mil çeliğinde eski adlar ("Çelik 1010" gibi) artık "kütüphanede yok" diye görünmez, kütüphanedeki karşılığı yazılır.

## 4.0 – ilk açık kaynak sürüm (2026-11)

- Hesap baştan yazıldı: mıknatıs akısı alan çözümünden, dişler ve rotor kabı doyma ağıyla.
- FEMM ile 29 motorda karşılaştırıldı (Doğrulama sayfası); tezgâhta ölçülmüş bir motorla (Hyperion ZS4045) karşılaştırma: Örnek motorlar sayfası.
- 6 adımlı sürücü benzetimi; performans eğrileri (0 devirden boşta devre); zıt EMK, akı, hava aralığı, diş/boyunduruk grafikleri.
- FEMM'de çiz ve tara: motor FEMM'e çizilir, taranır, sonuçlar programla yan yana gösterilir.
- Tasarım sihirbazı, tasarım föyü, HTML rapor, DXF ve STL çıktısı.
- Yaklaşık ısıl model (açıkken sargı direnci hesaplanan sıcaklıkta alınır).
- Malzemeler yalnız kaynaklı katalog verisi; kendi malzemeni ekleyebilirsin.
- Güncelleme denetimi: yeni sürüm çıkınca program sorar (İndir ve kur / Daha sonra / Bu sürümü atla).
- Kurulum, istersen FEMM 4.2'yi de resmi sitesinden indirip kurar.
