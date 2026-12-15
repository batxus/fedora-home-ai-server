# Fedora Home AI & Services Server

A lightweight home server setup running on **Fedora Linux 45** with **8 GB RAM** and an **Intel Core i5-3210M** (Ivy Bridge, AVX / no-AVX2). Includes a local multi-model LLM server, live hardware monitoring web panel, Telegram bot with live data tools, network-wide DNS ad blocking, service monitoring, and an on-demand Minecraft PaperMC server.

## Services Included

- **`llama-server` (`llama.cpp` router mode):**
  - Compiled specifically for Ivy Bridge CPUs without AVX2/BMI2 (`-DGGML_AVX=ON -DGGML_F16C=ON -DGGML_BMI2=OFF -DGGML_AVX2=OFF -DGGML_FMA=OFF`).
  - Uses `--models-max 1` to keep only one model in RAM at a time and automatically swaps models on demand:
    - `Qwen2.5-1.5B-Instruct` (`Q4_K_M`)
    - `Qwen2.5-Coder-3B-Instruct` (`Q4_K_M`)
    - `Gemma-3-4B-it` (`Q4_K_M`)
    - `Qwen3.5-4B-3D-Coder` (`Q4_K_M` + `mmproj`)
    - `Qwen2.5-Coder-7B-Instruct` (`Q4_K_M`)
- **AI Web Panel (`http://ai.local/panel`):**
  - `nginx` reverse proxy + `scripts/sys-stats-server.py` displaying real-time CPU %, per-core usage, clock speed, CPU temperature (°C), RAM, and `llama-server` resource usage above the AI chat UI.
- **Telegram Bot (`scripts/ai-telegram-bot.py`):**
  - `/model` inline keyboard to switch between models, `/status` for live CPU/temp/RAM metrics, `/reset` to clear chat history, `/id` to print your Chat ID.
  - Real-time clock injection plus live weather (`wttr.in`) and currency rates (`open.er-api.com`) context.
  - `/mc_ac`, `/mc_kapat`, `/mc_durum` to start/stop/check the Minecraft server & Playit.gg tunnel remotely.
  - Single-user lock via `ALLOWED_CHAT_ID`.
- **AdGuard Home:** Network-wide DNS ad blocker on port `53` (`192.168.1.xx`).
- **Uptime Kuma:** Service uptime monitoring & Telegram alerts on port `3001`.
- **Minecraft PaperMC (`1.21.11`) + Playit.gg:** Disabled by default; started/stopped on demand via Telegram or `systemctl`.

## Quick Setup Overview

1. Build `llama-server` for non-AVX2/BMI2 CPUs:
   ```bash
   cmake -S llama.cpp -B llama.cpp/build -DCMAKE_BUILD_TYPE=Release \
     -DGGML_NATIVE=OFF -DGGML_AVX=ON -DGGML_F16C=ON \
     -DGGML_BMI2=OFF -DGGML_AVX2=OFF -DGGML_FMA=OFF -DGGML_AVX512=OFF \
     -DBUILD_SHARED_LIBS=OFF
   cmake --build llama.cpp/build --target llama-server -j4
   ```
2. Copy `.env.example` to `/etc/ai-telegram-bot.env` and fill in your Telegram Bot Token and Chat ID.
3. Place `config/models.ini`, `panel/index.html`, `nginx/ai.conf`, `scripts/*`, and `systemd/*.service` into their respective paths and enable the systemd services.
