import os
import asyncio
import aiohttp
import pytz
import requests
from datetime import datetime
from xteam.configs import Var
from . import ultroid_cmd, asst, ultroid_bot

BASE_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if not os.path.exists(os.path.join(BASE_PATH, 'plugins')):
    pass

LOG_CHANNEL = Var.LOG_CHANNEL
DEFAULT_CITY = getattr(Var, "DEFAULT_CITY", "jakarta")
TIMEZONE = pytz.timezone("Asia/Jakarta")
LAST_NOTIF = ""

def cari_id_kota(city_name):
    url = f"https://api.myquran.com/v2/sholat/kota/cari/{city_name}"
    try:
        res = requests.get(url).json()
        if res['status'] and len(res['data']) > 0:
            return res['data'][0]['id'], res['data'][0]['lokasi']
    except:
        pass
    return None, None

def get_jadwal_text(id_kota, location):
    now = datetime.now(TIMEZONE)
    url = f"https://api.myquran.com/v2/sholat/jadwal/{id_kota}/{now.year}/{now.month}/{now.day}"
    try:
        res = requests.get(url).json()
        if res['status']:
            j = res['data']['jadwal']
            return (f"<blockquote>🕋 PRAYER SCHEDULE & IMSAKIYAH\n"
                    f"📍 {location}\n"
                    f"📅 {j['tanggal']}</blockquote>\n"
                    f"<blockquote>━━━━━━━━━━━━━━━━━━━\n"
                    f"✨ IMSAK : {j['imsak']}\n"
                    f"🌅 SUBUH    : {j['subuh']}\n"
                    f"🌞 DZUHUR   : {j['dzuhur']}\n"
                    f"🌥️ ASHAR    : {j['ashar']}\n"
                    f"🌆 MAGHRIB : {j['maghrib']} (Iftar)\n"
                    f"🌃 ISYA     : {j['isya']}\n"
                    f"━━━━━━━━━━━━━━━━━━━</blockquote>")
    except:
        return "❌ Failed to fetch schedule data."

@ultroid_cmd(pattern="(Sholat|Imsak)( (.*)|$)")
async def sholat_manual(e):
    input_str = e.pattern_match.group(3) or DEFAULT_CITY
    await e.edit(f"🔍 Searching schedule for `{input_str}`...")
    id_kota, location = cari_id_kota(input_str)
    if not id_kota:
        return await e.edit(f"❌ City `{input_str}` not found.")
    message = get_jadwal_text(id_kota, location)
    await e.edit(message, parse_mode="html")

async def broadcast_sholat(message):
    count = 0
    async for dialog in ultroid_bot.iter_dialogs():
        if dialog.is_group:
            try:
                await ultroid_bot.send_message(dialog.id, message)
                count += 1
                await asyncio.sleep(1.5)
            except Exception:
                continue
    
    if LOG_CHANNEL:
        try:
            await ultroid_bot.send_message(LOG_CHANNEL, f"✅ **Prayer Broadcast Finished**\nSent to: `{count}` groups.")
        except:
            pass

async def scheduler_sholat():
    global LAST_NOTIF
    
    async with aiohttp.ClientSession() as session:
        while True:
            now = datetime.now(TIMEZONE)
            current_time = now.strftime("%H:%M")
            today = now.day
            
            id_kota, location = cari_id_kota(DEFAULT_CITY)
            if not id_kota:
                await asyncio.sleep(300)
                continue

            try:
                url = f"https://api.myquran.com/v2/sholat/jadwal/{id_kota}/{now.year}/{now.month}/{today}"
                async with session.get(url) as response:
                    res = await response.json()
                
                if res.get('status'):
                    j = res['data']['jadwal']
                    schedule = {
                        "Imsak": j['imsak'], "Subuh": j['subuh'], 
                        "Dzuhur": j['dzuhur'], "Ashar": j['ashar'], 
                        "Maghrib": j['maghrib'], "Isya": j['isya']
                    }

                    for name, time in schedule.items():
                        notif_key = f"{name}_{time}_{today}"
                        
                        if current_time == time and LAST_NOTIF != notif_key:
                            notif_msg = f"🕌 {time} It's the time of {name} prayer for Special capital Region of {location}\nBest wishes for your {name} prayer."
                            
                            if name == "Maghrib":
                                notif_msg += "\nHappy Iftar! 🌙"
                            elif name == "Imsak":
                                notif_msg += "\nImsak time! ✨"
                            
                            LAST_NOTIF = notif_key
                            await broadcast_sholat(notif_msg)
                            
            except Exception as e:
                print(f"[Scheduler Error]: {e}")
            
            await asyncio.sleep(30)

#ultroid_bot.loop.create_task(scheduler_sholat())
