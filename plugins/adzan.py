import os
import requests
import asyncio
from datetime import datetime
from xteam.configs import Var
from . import ultroid_cmd, asst, ultroid_bot

BASE_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LOG_CHANNEL = Var.LOG_CHANNEL
DEFAULT_CITY = getattr(Var, "DEFAULT_CITY", "jakarta")
LAST_NOTIF = ""

def cari_id_kota(nama_kota):
    url = f"https://api.myquran.com/v2/sholat/kota/cari/{nama_kota}"
    try:
        res = requests.get(url).json()
        if res['status'] and len(res['data']) > 0:
            return res['data'][0]['id'], res['data'][0]['lokasi']
    except:
        pass
    return None, None

def get_jadwal_text(id_kota, lokasi):
    now = datetime.now()
    url = f"https://api.myquran.com/v2/sholat/jadwal/{id_kota}/{now.year}/{now.month}/{now.day}"
    try:
        res = requests.get(url).json()
        if res['status']:
            j = res['data']['jadwal']
            return (f"<blockquote>🕋 **JADWAL SHOLAT & IMSAKIYAH**\n"
                    f"📍 {lokasi}\n"
                    f"📅 {j['tanggal']}</blockquote>\n"
                    f"<blockquote>━━━━━━━━━━━━━━━━━━━\n"
                    f"✨ IMSAK : {j['imsak']}\n"
                    f"🌅 SUBUH    : {j['subuh']}\n"
                    f"🌞 DZUHUR   : {j['dzuhur']}\n"
                    f"🌥️ ASHAR    : {j['ashar']}\n"
                    f"🌆 MAGHRIB : {j['maghrib']} (Buka)\n"
                    f"🌃 ISYA     : {j['isya']}\n"
                    f"━━━━━━━━━━━━━━━━━━━</blockquote>")
    except:
        return "❌ Gagal mengambil data jadwal."

@ultroid_cmd(pattern="(Sholat|imsak)( (.*)|$)")
async def sholat_manual(e):
    input_str = e.pattern_match.group(3) or DEFAULT_CITY
    await e.edit(f"🔍 Mencari jadwal untuk `{input_str}`...")
    id_kota, lokasi = cari_id_kota(input_str)
    if not id_kota:
        return await e.edit(f"❌ Kota `{input_str}` tidak ditemukan.")
    pesan = get_jadwal_text(id_kota, lokasi)
    await e.edit(pesan, parse_mode="html")

import asyncio
import aiohttp
import pytz
from datetime import datetime

# --- KONFIGURASI ---
DEFAULT_CITY = "Jakarta"  # Sesuaikan kota Anda
LOG_CHANNEL = -100xxxxxxx  # ID log pribadi Anda (Ganti dengan ID asli)
TIMEZONE = pytz.timezone("Asia/Jakarta") # Sesuaikan WIB/WITA/WIT

LAST_NOTIF = None

async def broadcast_sholat(pesan):
    """Mengirim pesan ke semua grup yang diikuti dengan jeda aman"""
    count = 0
    # Menggunakan iter_dialogs untuk Ultroid/Telethon
    async for dialog in ultroid_bot.iter_dialogs():
        if dialog.is_group:
            try:
                await ultroid_bot.send_message(dialog.id, pesan)
                count += 1
                # Jeda 1.5 detik per grup agar akun aman dari ban/flood
                await asyncio.sleep(1.5) 
            except Exception as e:
                print(f"Gagal kirim ke {dialog.id}: {e}")
    
    # Kirim laporan ke log channel
    await ultroid_bot.send_message(LOG_CHANNEL, f"✅ Broadcast sholat selesai ke {count} grup.")

async def scheduler_sholat():
    global LAST_NOTIF
    
    async with aiohttp.ClientSession() as session:
        while True:
            now = datetime.now(TIMEZONE)
            waktu_sekarang = now.strftime("%H:%M")
            
            # Pastikan fungsi cari_id_kota sudah didefinisikan sebelumnya
            id_kota, lokasi = cari_id_kota(DEFAULT_CITY)
            if not id_kota:
                await asyncio.sleep(60)
                continue

            try:
                # Ambil jadwal dari API MyQuran
                url = f"https://api.myquran.com/v2/sholat/jadwal/{id_kota}/{now.year}/{now.month}/{now.day}"
                async with session.get(url) as response:
                    res = await response.json()
                
                if res.get('status'):
                    j = res['data']['jadwal']
                    jadwal = {
                        "Imsak": j['imsak'], "Subuh": j['subuh'], 
                        "Dzuhur": j['dzuhur'], "Ashar": j['ashar'], 
                        "Maghrib": j['maghrib'], "Isya": j['isya']
                    }

                    for nama, waktu in jadwal.items():
                        # Identifier unik agar tidak duplikat kirim
                        notif_key = f"{nama}_{waktu}_{now.day}"
                        
                        if waktu_sekarang == waktu and LAST_NOTIF != notif_key:
                            notif_msg = f"🕌 {time} It's the time of {nama} prayer for Special capital Region of {lokasi}\nBest wishes for your {nama} prayer."
                            
                            if nama == "Maghrib":
                                notif_msg += "\nSelamat berbuka puasa! 🌙"
                            elif nama == "Imsak":
                                notif_msg += "\nImsak! ✨"
                            
                            # Jalankan fungsi broadcast
                            await broadcast_sholat(notif_msg)
                            LAST_NOTIF = notif_key
                            
            except Exception as e:
                print(f"[Error Scheduler]: {e}")
            
            # Cek ulang setiap 30 detik
            await asyncio.sleep(30)

# Menjalankan task di background
ultroid_bot.loop.create_task(scheduler_sholat())