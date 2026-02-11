import re
import time
import asyncio
from telethon import events, Button
from xteam import call_py
from xteam.fns.helper import time_formatter
from assistant import asst
from telethon import TelegramClient, events, Button
from pytgcalls import PyTgCalls
from xteam.fns.helper import time_formatter
from . import (
    OWNER_ID,
    LOGS,
    udB,
    ultroid_cmd,
    start_time,
    get_string,
)
from xteam._misc._assistant import callback, in_pattern

# --- KONFIGURASI TOMBOL BERWARNA ---
def get_styled_buttons():
    # Menggunakan format dictionary agar parameter 'style' dan 'icon_custom_emoji_id' terbaca
    return [
        [
            {
                "text": "🔄 Refresh Status",
                "callback_data": "ping_btn",
                "style": "primary" # Biru
            }
        ],
        [
            {
                "text": " Run", 
                "callback_data": "run_proc",
                "style": "success", # Hijau
                "icon_custom_emoji_id": "5432109876543210" # Contoh ID Emoji kustom (Opsional)
            },
            {
                "text": " Del",
                "callback_data": "del_msg",
                "style": "danger" # Merah
            }
        ]
    ]

async def get_ping_message_and_buttons(client):
    start_time_ping = time.time()
    await client.get_me() 
    latency_ms = round((time.time() - start_time_ping) * 1000)
    
    try:
        tgcalls_ms = round(call_py.ping, 3) if call_py.ping else "0.0"
    except Exception:
        tgcalls_ms = "0.0"

    uptime = time_formatter((time.time() - start_time) * 1000)
    
    # Fitur API 9.4: Menggunakan Custom Emoji di dalam teks (jika owner Premium)
    # Ganti ID di bawah dengan ID emoji favoritmu
    ping_message = f"""
<b>📊 ᴘɪɴɢ sᴛᴀᴛɪsᴛɪᴄs</b>
<blockquote>
<emoji id="5328211025555138134">📡</emoji> <b>Telethon:</b> <code>{latency_ms}ms</code>
<emoji id="5472134567890123456">🎵</emoji> <b>PyTgCalls:</b> <code>{tgcalls_ms}ms</code>
<emoji id="5451234567890123456">⏰</emoji> <b>Uptime:</b> <code>{uptime}</code>
</blockquote>
"""
    return ping_message, get_styled_buttons()

@ultroid_cmd(pattern="Ping(?: |$)(.*)?")
async def ping_command_unified(event):
    # Mengirim pesan awal dengan tombol berwarna
    ping_text, buttons = await get_ping_message_and_buttons(event.client)
    await event.client.send_message(
        event.chat_id, 
        ping_text, 
        buttons=buttons, 
        parse_mode="html"
    )

@callback(re.compile("ping_btn"), owner=False) 
async def callback_ping_handler(ult):
    ping_message, buttons = await get_ping_message_and_buttons(ult.client)
    try:
        await ult.edit(ping_message, buttons=buttons, parse_mode="html")
        await ult.answer("Status diperbarui!", alert=False)
    except Exception:
        await ult.answer("Tidak ada perubahan.", alert=False)

@callback(re.compile("del_msg"), owner=True)
async def delete_ping_handler(ult):
    await ult.delete()
                                                               
