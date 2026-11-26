# lljoye BLDC Motor Tasarım

Hobiciler, öğrenciler ve yarışma takımları için **ücretsiz ve açık kaynak** fırçasız doğru akım (BLDC) motor tasarım ve analiz programı.

Motorun ölçülerini, sargısını ve mıknatısını girersin; program birkaç saniyede devrini, momentini, akımını, verimini, kayıplarını,
akı yoğunluklarını ve (istersen) ısınmasını hesaplar. Motoru ücretsiz [FEMM](https://www.femm.info) programında tek tuşla çizip
taratabilir, sonuçları yan yana görebilirsin.

> Her şey biraz eğlenmek içindi. – Serhat Şakiroğlu (lljoye)

[![Son sürüm](https://img.shields.io/github/v/release/lljoyesrht/lljoye-bldc?label=s%C3%BCr%C3%BCm)](https://github.com/lljoyesrht/lljoye-bldc/releases/latest)
[![İndirme](https://img.shields.io/github/downloads/lljoyesrht/lljoye-bldc/total?label=indirme)](https://github.com/lljoyesrht/lljoye-bldc/releases)
[![Lisans: GPL-3.0](https://img.shields.io/badge/lisans-GPL--3.0-blue)](LICENSE)
[![YouTube](https://img.shields.io/badge/YouTube-lljoye-red?logo=youtube)](https://www.youtube.com/@lljoye01)

**[⬇ Son sürümü indir (Windows kurulum dosyası)](https://github.com/lljoyesrht/lljoye-bldc/releases/latest)**

![Sonuç tabloları](docs/ekran/1_sonuc_tablolari.png)

<table>
<tr>
<td width="50%"><img src="docs/ekran/2_performans.png" alt="Performans eğrileri"><br><b>Performans:</b> 0 devirden boşta devre moment, akım, verim, kayıplar</td>
<td width="50%"><img src="docs/ekran/7_olcum_karsilastirma.png" alt="Tezgâh ölçümüyle karşılaştırma"><br><b>Gerçek motorla karşılaştırma:</b> Hyperion ZS4045 tezgâh ölçümü</td>
</tr>
<tr>
<td><img src="docs/ekran/4_girdi_oluk.png" alt="Girdiler"><br><b>Girdiler:</b> her ölçü resimde gösterilir</td>
<td><img src="docs/ekran/5_sorunlar.png" alt="Sorunlar ve seçenekler"><br><b>Sorunlar ve seçenekler:</b> tasarım denetimi (simge + yazı)</td>
</tr>
<tr>
<td><img src="docs/ekran/3_zit_emk.png" alt="Zıt EMK dalgası"><br><b>Dalgalar:</b> zıt EMK, akı, hava aralığı ve diş akı yoğunluğu</td>
<td><img src="docs/ekran/6_dogrulama.png" alt="FEMM ile kıyas"><br><b>Doğrulama:</b> 29 motorda FEMM ile karşılaştırma</td>
</tr>
</table>

## İndir ve kur (Windows)

1. Sağdaki **Releases** bölümünden (ya da [son sürüm sayfasından](https://github.com/lljoyesrht/lljoye-bldc/releases/latest)) `lljoye_BLDC_kurulum_vX.Y.exe` dosyasını indir.
2. Çalıştır. Windows "tanınmayan uygulama" derse **Ek bilgi → Yine de çalıştır** (imzasız programlarda olağan).
3. Kurulum sırasında iki şey sorulur:
   - **Masaüstüne kısayol** konsun mu?
   - **FEMM 4.2 de kurulsun mu?** İşaretlersen FEMM resmi sitesinden indirilir (dosyanın SHA-256 parmak izi denetlenir) ve kendi kurulumu açılır.
     İstersen FEMM'i kendin de [femm.info](https://www.femm.info/wiki/Download) adresinden kurabilirsin. Program FEMM olmadan da çalışır;
     yalnız "FEMM: çiz ve tara" sayfası FEMM ister.

**Güncelleme:** Program açılışta GitHub'a yalnız "son sürüm hangisi?" diye sorar (senin hakkında hiçbir bilgi gönderilmez).
Yeni sürüm varsa **İndir ve kur**, **Daha sonra** ya da **Bu sürümü atla** seçebilirsin. Yeni kurulum eski sürümü kaldırıp yenisini kurar;
Motor Arşivin ve kendi malzemelerin (`%APPDATA%\lljoye BLDC`) silinmez. Denetim Destek sayfasından kapatılabilir.

## Neler var

- Girdiler: dış / iç rotor, diş (yoğunlaştırılmış) sargı, oluk ve mıknatıs ölçüleri, eğiklik, yıldız / üçgen bağlantı, 6 adımlı sürücü.
- Sonuçlar: tam yük ve yüksüz tabloları, zıt EMK ve akım dalgaları, performans eğrileri (0 devirden boşta devre), kayıplar, mıknatıs zayıflama denetimi.
- Sorunlar ve seçenekler: tasarımı iyi / uyarı / hata diye denetler; seçenek önerir ama hiçbirini kendisi uygulamaz.
- Tasarım sihirbazı: isterleri gir (gerilim, en büyük çap, en fazla akım…), gerisini program seçsin.
- FEMM: çiz ve tara, tasarım föyü (sargı talimatı), HTML rapor, DXF (lazer kesim / tel erozyon) ve STL (3D yazıcı) çıktısı.
- Renk körü dostu arayüz: hiçbir bilgi yalnız renkle verilmez (simge + yazı + çizgi tipi).

## Ne kadar doğru?

- **FEMM ile 29 motorda karşılaştırıldı** (iç / dış rotor, drone, gimbal, elektrikli bisiklet, ferrit ve iki kutuplu motorlar).
  Güncel sayılar programın **Doğrulama: FEMM ile kıyas** sayfasında; kaynak dosya `hakem/dogrulama.json`.
- **Tezgâhta ölçülmüş bir motorla karşılaştırıldı:** Hyperion ZS4045-12T (D. F. Silva, yüksek lisans tezi, Universidade Federal Fluminense, 2018).
  Programın **Örnek motorlar** sayfasında "Programla karşılaştır" düğmesiyle tekrarlanabilir: devir 8 ölçüm noktasının hepsinde ölçümden %2,6-4,2 düşük;
  akım her noktada 1,3-3,5 A düşük (tam yükte %3,7; hafif yükte ve boşta oransal fark büyük: sürtünme ve yüksek devirdeki demir kaybı eksik).
- Programda sonuç tutsun diye konmuş ayar katsayısı yoktur. Malzeme verileri yalnız kaynaklı kataloglardandır (Cogent/Surahammars, Arnold Magnetic Technologies,
  FEMM malzeme kütüphanesi); kullanıcı malzemesi "Kullanıcı girişi" diye işaretlenir.

## Bilinen sınırlar

- Vuruntu (cogging) momenti ve mıknatıs girdap kaybı hesaplanmaz (vuruntu için FEMM sayfası var).
- Isıl model yaklaşıktır; dış rotorda kötümserdir.
- Dağıtık sargı, gömülü mıknatıs, Halbach dizilimi, FOC sürüş ve demirsiz (plastik) stator yoktur.
- Endüktans, rotor kabı çok doymuş motorlarda fazla çıkar (Doğrulama sayfasında işaretli).

## Kaynaktan çalıştırma

```
python -m pip install -r arayuz/gereksinimler.txt
python arayuz/baslat.py
```

Windows paketi: `derleme\derle.bat` (adımlar: `derleme/DERLEME_TALIMATI.md`). `v4.1` gibi bir sürüm etiketi gönderildiğinde
GitHub Actions programı Windows'ta derler ve kurulum dosyasını sürüm sayfasına ekler (`.github/workflows/surum.yml`).
Yeni sürüm çıkarırken: `arayuz/cikti.py` içindeki `SURUM` ve `SURUMLER.md` güncellenir, sonra etiket gönderilir.

## Klasörler

| Klasör | İçerik |
|---|---|
| `arayuz/` | Qt arayüzü (PySide6), grafikler, çıktılar; `arayuz/sinama/` arayüz sınamaları |
| `yeni/` | hesap çekirdeği (`motor.analiz`), doğrulama betikleri |
| `malzeme/` | kaynaklı malzeme verileri (JSON) ve onları kataloglardan okuyan betikler; kataloglar telif nedeniyle depoda yok, bağlantıları `malzeme/kaynaklar/INDIR.txt` |
| `hakem/` | FEMM karşılaştırma seti (`set.json`, `dogrulama.json`, motor girdileri) ve FEMM betikleri |
| `derleme/` | PyInstaller ve Inno Setup dosyaları |

Sınamalar: `python arayuz/sinama/sina_cekirdek.py` (hesap), `sina4.py` … `sina6.py` (arayüz, ekransız çalışır).

## Lisans

GPL-3.0 (`LICENSE`). Programı kullanabilir, değiştirebilir ve paylaşabilirsin; değiştirdiğin sürümü paylaşırsan onun kaynak kodunu da aynı lisansla açman gerekir.
FEMM (David Meeker) ayrı bir programdır ve bu depoya dahil değildir.

## Bağlantılar

[YouTube](https://www.youtube.com/@lljoye01) · [Discord](https://discord.gg/2fvEV6uEP) · [Kick](https://kick.com/lljoye) ·
[Instagram](https://www.instagram.com/srhtskrgl) · [LinkedIn](https://tr.linkedin.com/in/serhat-%C5%9Fakiro%C4%9Flu-6b4aa2315)

Sorun bulursan GitHub'da **Issues** bölümüne yaz; tasarımlarını ve ölçülmüş motor verilerini Discord'da paylaş.
