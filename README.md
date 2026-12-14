# Fedora Home AI & Services Server

8 GB RAM + Intel Core i5-3210M (Ivy Bridge, AVX / no-AVX2) donanımlı Fedora Linux 45 sunucusu üzerinde çalışan yerel yapay zeka, canlı sistem monitörü, Telegram botu, ağ reklam engelleyicisi, Uptime Kuma ve isteğe bağlı Minecraft PaperMC kurulumu.

## Kurulu Servisler

- **`llama-server` (`llama.cpp` router modu):**
  - i5-3210M için `-DGGML_AVX=ON -DGGML_F16C=ON -DGGML_BMI2=OFF -DGGML_AVX2=OFF -DGGML_FMA=OFF` ile derlenmiştir.
  - `--models-max 1` ile 8 GB RAM'de tek seferde 1 model tutar, istek üzerine modelleri otomatik değiştirir:
    - `Qwen2.5-1.5B-Instruct` (`Q4_K_M`)
    - `Qwen2.5-Coder-3B-Instruct` (`Q4_K_M`)
    - `Gemma-3-4B-it` (`Q4_K_M`)
    - `Qwen3.5-4B-3D-Coder` (`Q4_K_M` + `mmproj`)
    - `Qwen2.5-Coder-7B-Instruct` (`Q4_K_M`)
- **AI Web Paneli (`http://ai.local/panel`):**
  - `nginx` reverse proxy + `sys-stats-server.py` ile üst çubukta canlı CPU %, çekirdek kullanımı, frekans, sıcaklık (°C), RAM ve `llama-server` bellek/CPU takibi.
- **Telegram Botu (`scripts/ai-telegram-bot.py`):**
  - `/model` ile butonlu model seçimi, `/status` ile canlı sistem durumu, `/reset` ile geçmiş sıfırlama, `/id` ile Chat ID öğrenme.
  - Canlı saat/tarih, hava durumu (`wttr.in`) ve döviz kuru (`open.er-api.com`) desteği.
  - `/mc_ac`, `/mc_kapat`, `/mc_durum` ile Minecraft + Playit.gg tünelini uzaktan açıp kapatma.
  - `ALLOWED_CHAT_ID` ile tek kullanıcıya kısıtlama desteği.
- **AdGuard Home:** Port `53` üzerinden ev ağı seviyesinde DNS reklam engelleme (`192.168.1.xx`).
- **Uptime Kuma:** Port `3001` üzerinden servis izleme ve Telegram bildirimleri.
- **Minecraft PaperMC (`1.21.11`) + Playit.gg:** Varsayılan olarak kapalıdır, ihtiyaç duyulduğunda Telegram'dan veya `systemctl` ile başlatılır.

## Hızlı Kurulum Özeti

1. `llama.cpp` derlemesi (AVX2/BMI2 olmayan CPU'lar için):
   ```bash
   cmake -S llama.cpp -B llama.cpp/build -DCMAKE_BUILD_TYPE=Release \
     -DGGML_NATIVE=OFF -DGGML_AVX=ON -DGGML_F16C=ON \
     -DGGML_BMI2=OFF -DGGML_AVX2=OFF -DGGML_FMA=OFF -DGGML_AVX512=OFF \
     -DBUILD_SHARED_LIBS=OFF
   cmake --build llama.cpp/build --target llama-server -j4
   ```
2. `.env.example` dosyasını `/etc/ai-telegram-bot.env` olarak kopyalayıp kendi Telegram Bot Token ve Chat ID bilgini gir.
3. `config/models.ini`, `panel/index.html`, `nginx/ai.conf`, `scripts/*` ve `systemd/*.service` dosyalarını ilgili dizinlere yerleştirip servisleri etkinleştir.
