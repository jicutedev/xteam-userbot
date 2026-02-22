import os
import requests
import asyncio
from datetime import datetime
from xteam.configs import Var
from . import ultroid_cmd, asst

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
                    f"📍 `{lokasi}`\n"
                    f"📅 {j['tanggal']}</blockquote>\n"
                    f"<blockquote>━━━━━━━━━━━━━━━━━━━\n"
                    f"✨ **IMSAK** : `{j['imsak']}`\n"
                    f"🌅 SUBUH    : `{j['subuh']}`\n"
                    f"🌞 DZUHUR   : `{j['dzuhur']}`\n"
                    f"🌥️ ASHAR    : `{j['ashar']}`\n"
                    f"🌆 **MAGHRIB** : `{j['maghrib']}` (Buka)\n"
                    f"🌃 ISYA     : `{j['isya']}`\n"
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
    pesan = get_jadwal_text(id_kota, lokasi, parse_mode="html")
    await e.edit(pesan)

async def scheduler_sholat():
    global LAST_NOTIF
    id_kota, lokasi = cari_id_kota(DEFAULT_CITY)
    if not id_kota: return
    while True:
        now = datetime.now()
        waktu_sekarang = now.strftime("%H:%M")
        try:
            url = f"https://api.myquran.com/v2/sholat/jadwal/{id_kota}/{now.year}/{now.month}/{now.day}"
            res = requests.get(url).json()
            if res['status']:
                j = res['data']['jadwal']
                jadwal = {
                    "Imsak": j['imsak'], "Subuh": j['subuh'], 
                    "Dzuhur": j['dzuhur'], "Ashar": j['ashar'], 
                    "Maghrib": j['maghrib'], "Isya": j['isya']
                }
                for nama, waktu in jadwal.items():
                    notif_key = f"{nama}_{waktu}_{now.day}"
                    if waktu_sekarang == waktu and LAST_NOTIF != notif_key:
                        notif_msg = f"🔔 **PENGINGAT:** Waktu **{nama}** tiba untuk `{lokasi}` ({waktu})."
                        if nama == "Maghrib": notif_msg += "\nSelamat berbuka puasa! 🌙"
                        elif nama == "Imsak": notif_msg += "\nSelamat bersahur! ✨"
                        await asst.send_message(LOG_CHANNEL, notif_msg)
                        LAST_NOTIF = notif_key
        except:
            pass
        await asyncio.sleep(30)

asyncio.create_task(scheduler_sholat())
