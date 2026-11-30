# cemilcomert.com

Statik site. Netlify, `main` dalındaki her değişikliği otomatik yayına alır (build komutu yok).

## Makale ekleme

1. `icerik/makaleler/` altına `YYYY-MM-DD-baslik.md` ve isteğe bağlı görseli koy.
2. `pip install markdown && python3 scripts/makale_olustur.py` çalıştır.
3. Betik `makaleler/` sayfalarını ve `sitemap.xml` kayıtlarını yeniden üretir. Metinde `[doğrula]` kalırsa durur.
