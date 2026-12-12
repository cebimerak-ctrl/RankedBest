# shorts-factory

Her çalıştırmada 5-6 maddelik bir ranking Short'u üretir, sıralamayı karıştırır
(ör. 3-2-1-4-5) ve YouTube, Instagram, TikTok'a yükler.

## Kurulum

1. Bu dosyaları yeni bir GitHub reposuna yükle.
2. Settings → Secrets and variables → Actions altında şunları ekle:
   - `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`
   - `IG_ACCESS_TOKEN`, `IG_USER_ID` (Instagram Business + Graph API)
   - `TT_ACCESS_TOKEN` (onaylı TikTok geliştirici uygulaması)
3. Actions → `make-and-publish-short` → Run workflow ile ilk testi yap.
4. YouTube sorunsuz çalışırsa `.github/workflows/publish.yml` içinde
   `ENABLE_INSTAGRAM` ve `ENABLE_TIKTOK` değerlerini `1` yap.

## Notlar

- Instagram için video, her çalıştırmada GitHub Release olarak yüklenir ve
  oluşan URL Instagram'a verilir. Repo özelse Instagram bu URL'ye erişemeyebilir;
  o durumda repoyu herkese açık yapmak veya videoyu başka bir herkese açık yere
  koymak gerekir.
- Telif riski için yalnızca metin, üretilen kartlar ve TTS sesi kullanılır.
  Film, dizi, maç veya kedi görüntüsü eklemeden önce lisansı netleştir.
- Konular `config/topics.yaml` dosyasında tutulur.
