#!/usr/bin/env python3
import datetime
import json
import os
import re
import time
import urllib.error
import urllib.parse
import subprocess
import urllib.request

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
ALLOWED_ID = int(os.environ.get("ALLOWED_CHAT_ID", "0"))
TG_API = f"https://api.telegram.org/bot{TOKEN}"
LLAMA_URL = "http://127.0.0.1:8080/v1/chat/completions"
STATS_URL = "http://127.0.0.1:9100/"

MODELS = [
    "Qwen2.5-1.5B-Instruct",
    "Qwen3.5-4B-3D-Coder",
    "Qwen2.5-Coder-3B-Instruct",
    "Gemma-3-4B-it",
    "Qwen2.5-Coder-7B-Instruct",
]

chat_models = {}
chat_history = {}

def http_json(url, data=None, timeout=30):
    body = json.dumps(data).encode() if data is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())

def http_text(url, timeout=8):
    req = urllib.request.Request(url, headers={"User-Agent": "curl/8.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def tg(method, data=None, timeout=35):
    return http_json(f"{TG_API}/{method}", data=data, timeout=timeout)

def send_text(chat_id, text, reply_markup=None):
    chunks = [text[i:i+4000] for i in range(0, max(1, len(text)), 4000)]
    for idx, chunk in enumerate(chunks):
        payload = {"chat_id": chat_id, "text": chunk}
        if reply_markup and idx == len(chunks) - 1:
            payload["reply_markup"] = reply_markup
        tg("sendMessage", payload, timeout=15)

def model_keyboard(current):
    rows = []
    for m in MODELS:
        prefix = "✅ " if m == current else ""
        rows.append([{"text": f"{prefix}{m}", "callback_data": f"model:{m}"}])
    return {"inline_keyboard": rows}

def fetch_live_context(text):
    low = text.lower()
    extras = []

    if any(k in low for k in ["hava", "sıcaklık", "sicaklik", "yağmur", "yagmur", "weather", "derece"]):
        words = re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşü]+", text)
        stop = {"hava", "durumu", "nasıl", "nasil", "soyle", "söyle", "anlik", "anlık", "bugun", "bugün", "nedir", "kaç", "kac", "derece", "sıcaklık", "sicaklik", "yağmur", "yagmur", "var", "mı", "mi", "ve", "ile", "için", "icin", "de", "da"}
        city = next((w for w in words if w.lower() not in stop and len(w) > 2), "Mersin")
        for suffix in ["'da", "'de", "'ta", "'te", "da", "de"]:
            if city.lower().endswith(suffix) and len(city) > len(suffix) + 2:
                city = city[:-len(suffix)]
                break
        try:
            q = urllib.parse.quote(city)
            w = http_text(f"https://wttr.in/{q}?format=%l:+%C,+%t,+Hissedilen:+%f,+Nem:+%h,+Ruzgar:+%w&lang=tr", timeout=8).strip()
            if w and "Unknown location" not in w:
                extras.append(f"[CANLI HAVA DURUMU VERİSİ]: {w}")
        except Exception:
            pass

    if any(k in low for k in ["dolar", "euro", "usd", "eur", "kur", "sterlin", "gbp"]):
        try:
            usd = http_json("https://open.er-api.com/v6/latest/USD", timeout=6)["rates"].get("TRY")
            eur = http_json("https://open.er-api.com/v6/latest/EUR", timeout=6)["rates"].get("TRY")
            if usd and eur:
                extras.append(f"[CANLI DÖVİZ KURU]: 1 USD = {usd:.2f} TRY, 1 EUR = {eur:.2f} TRY")
        except Exception:
            pass

    return "\n".join(extras)

def handle_message(msg):
    chat_id = msg["chat"]["id"]
    if ALLOWED_ID and chat_id != ALLOWED_ID:
        return
    text = (msg.get("text") or "").strip()
    if not text:
        return

    current_model = chat_models.setdefault(chat_id, MODELS[0])

    if text.startswith("/start") or text.startswith("/help"):
        send_text(
            chat_id,
            f"Merhaba! Sunucudaki yerel AI aktif.\n"
            f"Aktif model: {current_model}\n\n"
            f"Komutlar:\n"
            f"/model — Model değiştir\n"
            f"/status — CPU, sıcaklık ve RAM durumu\n"
            f"/reset — Sohbet geçmişini sıfırla\n/mc_ac, /mc_kapat, /mc_durum — Minecraft aç/kapat",
            reply_markup=model_keyboard(current_model),
        )
        return

    if text.startswith("/model"):
        send_text(chat_id, f"Aktif model: {current_model}\nBir model seç:", reply_markup=model_keyboard(current_model))
        return

    if text.startswith("/mc_ac"):
        subprocess.run(["systemctl", "start", "minecraft", "playit"])
        send_text(chat_id, "Minecraft sunucusu ve Playit tüneli başlatıldı! (Açılması ~15-20 sn sürer)")
        return

    if text.startswith("/mc_kapat"):
        subprocess.run(["systemctl", "stop", "minecraft", "playit"])
        send_text(chat_id, "Minecraft sunucusu ve Playit tüneli kapatıldı.")
        return

    if text.startswith("/mc_durum"):
        mc = subprocess.run(["systemctl", "is-active", "minecraft"], capture_output=True, text=True).stdout.strip()
        pl = subprocess.run(["systemctl", "is-active", "playit"], capture_output=True, text=True).stdout.strip()
        send_text(chat_id, f"Minecraft: {mc}\nPlayit: {pl}")
        return

    if text.startswith("/id"):
        send_text(chat_id, f"Chat ID: {chat_id}")
        return

    if text.startswith("/reset"):
        chat_history[chat_id] = []
        send_text(chat_id, "Sohbet geçmişi sıfırlandı.")
        return

    if text.startswith("/status"):
        try:
            s = http_json(STATS_URL, timeout=5)
            send_text(
                chat_id,
                f"Sunucu Durumu (i5-3210M / 8 GB)\n"
                f"• CPU: {s['cpu_total']}% ({s['freq_mhz']/1000:.2f} GHz)\n"
                f"• Sıcaklık: {s['temp_c']}°C\n"
                f"• RAM: {s['mem_used_gb']} / {s['mem_total_gb']} GB ({s['mem_pct']}%)\n"
                f"• AI Model RAM: {s['llama_mem_gb']} GB\n"
                f"• Aktif Model: {current_model}"
            )
        except Exception as e:
            send_text(chat_id, f"Durum alınamadı: {e}")
        return

    try:
        tg("sendChatAction", {"chat_id": chat_id, "action": "typing"}, timeout=5)
    except Exception:
        pass

    now_tr = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)).strftime("%d.%m.%Y %H:%M")
    live_info = fetch_live_context(text)
    sys_prompt = (
        f"Sen Türkçe konuşan yardımcı bir yapay zeka asistanısın. Kısa, net ve öz cevap ver. Şu anki gerçek Türkiye saati: {now_tr}. "
        f"Asla eski veya sahte tarih/veri/link uydurma. Eğer sana canlı veri verilmişse yalnızca onu kullan; "
        f"verilmemiş güncel bir bilgi sorulursa internet erişimin olmadığını dürüstçe söyle."
    )
    if live_info:
        sys_prompt += f"\n\n{live_info}"

    hist = chat_history.setdefault(chat_id, [])
    hist.append({"role": "user", "content": text})
    if len(hist) > 12:
        hist[:] = hist[-12:]

    try:
        res = http_json(
            LLAMA_URL,
            data={
                "model": current_model,
                "messages": [{"role": "system", "content": sys_prompt}] + hist,
                "max_tokens": 400,
                "temperature": 0.7,
            },
            timeout=240,
        )
        reply = res["choices"][0]["message"].get("content", "").strip() or "(Boş yanıt)"
        hist.append({"role": "assistant", "content": reply})
        send_text(chat_id, reply)
    except Exception as e:
        send_text(chat_id, f"Hata oluştu: {e}")

def handle_callback(cb):
    cb_id = cb["id"]
    data = cb.get("data", "")
    chat_id = cb["message"]["chat"]["id"]
    if ALLOWED_ID and chat_id != ALLOWED_ID:
        return
    if data.startswith("model:"):
        m = data.split(":", 1)[1]
        if m in MODELS:
            chat_models[chat_id] = m
            chat_history[chat_id] = []
            tg("answerCallbackQuery", {"callback_query_id": cb_id, "text": f"Seçildi: {m}"})
            send_text(chat_id, f"Model değiştirildi: {m}\n(İlk mesajda RAM'\''e yüklenecektir.)")

def main():
    offset = 0
    while True:
        try:
            updates = tg("getUpdates", {"offset": offset, "timeout": 25}, timeout=35)
            for u in updates.get("result", []):
                offset = u["update_id"] + 1
                if "message" in u:
                    handle_message(u["message"])
                elif "callback_query" in u:
                    handle_callback(u["callback_query"])
        except Exception:
            time.sleep(3)

if __name__ == "__main__":
    main()
