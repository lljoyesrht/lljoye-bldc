| Sınama | Sonuç | Ayrıntı |
|---|---|---|
| Hesap (T2, ısıl açık) | ✔ | 8.4 s, 3114 rpm |
| Analiz ayarı: 'Endüktans modeli' (2 seçenek, varsayılan çalışma noktası) | ✔ | Çalışma noktası (doymuş) – önerilen / Doymamış (doğrusal) / seçili: Çalışma noktası (doymuş) – önerilen / s[L_model] = çalışma noktası |
| Çalışma sıcaklığı yanında ısıl model notu | ✔ | Çalışma sıcaklığı / ● ısıl model açıkken direnç hesaplanan sıcaklıkta alınır (bu değer mıknatıs için) |
| Yayma katsayısı: 1,5 reddedilir (0-1) | ✔ | ✖ 0 ile 1 arasında olmalı (0 = ışınım yok).  (değer kabul edilmedi, eski değer duruyor) |
| YÜKSÜZ: diş / boyunduruk tepe (Bt_tepe, Bsy_tepe) + eşdeğer devre satırları | ✔ | diş tepe 1,513, eşdeğer 1,407; boyunduruk tepe 0,858 |
| KARARLI DURUM: Ls (µH, açıklama modele göre) + doymamış satırı + direnç sıcaklığı | ✔ | Ls 211,7 µH (Çalışma noktası (doymuş) değer…) / doymamış 259,1 / direnç: 184 C'de (ısıl modelin hesapladığı sargı sıcaklığı). |
| ISIL: direnç sıcaklığı, yineleme, taşınım ve ışınım katsayıları | ✔ | Direncin alındığı sargı sıcaklığı = 183,7 C; Sıcaklık - direnç yinelemesi = 4 adım; Taşınım katsayısı = 7,354 W/(m² K); Işınım katsayısı = 9,981 W/(m² K) |
| Föy / rapor: diş en dar kesit, endüktans modeli, direnç sıcaklığı | ✔ | diş 1,51; ['Faz başına seri tur', 'Faz direnci (184 C, ısıl modelden)', 'Faz endüktansı (benzetimde, çalışma noktası)', 'Faz endüktansı, doymamış (bilgi)'] |
| Yayma katsayısı 0 -> ışınım katsayısı 0 | ✔ | emis = 0.0, h_isinim = 0.0 |
| Endüktans modeli 'Doymamış' -> s[L_model] ve açıklama | ✔ | s[L_model] = doymamış, Ls = 259,1 µH, açıklama: Doymamış (doğrusal) değer: demir doymamı… |
| Dış rotor ısıl: sekme adı + '▲ Dış rotor: üst sınır, kötümser' (+ denge yoksa ▲) | ✔ | ISIL (yaklaşık; dış rotor: üst sınır) / ['▲ Dış rotor: üst sınır, kötümser'] / kaçak = True |
| Doğrulama: endüktans kartı 'program çalışma noktası endüktansını kullanır' | ✔ | ● Program çalışma noktası endüktansını kullanır (mıknatıslar yerinde, anma momentindeki akımda, doyma içinde); L sütunu bu değerdir. ▲ Endük |
