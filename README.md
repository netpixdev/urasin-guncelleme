# URASiN — Güncelleme dağıtımı

Bu **public** depo, URASiN cihazlarının güncellemeyi indirdiği yerdir.

- Dosyalar `urasin_arac.py paket ...` ile **otomatik üretilir ve imzalanır**. Elle düzenleme.
- `manifest.json` + `manifest.sig` imzalıdır; cihaz imzayı doğrulamadan hiçbir şey kurmaz.
- Çekirdek yazılım burada **derlenmiş (.mpy)** olarak durur; kaynak kod ana (private) depodadır.
- Burada gizli bilgi yoktur (imza anahtarı asla buraya konmaz).
