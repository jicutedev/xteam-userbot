import base64
import contextlib
import asyncio
import os
import time
import datetime
import requests
import re
from random import choice
from platform import python_version as pyver

from telethon import Button, events, __version__ as tver
from telethon.tl import functions, types
from telethon.errors import (
    ChannelInvalidError,
    ChannelPrivateError,
    ChannelPublicGroupNaError,
)
from telethon.tl.functions.channels import GetFullChannelRequest
from telethon.tl.functions.messages import GetFullChatRequest
from telethon.tl.functions.messages import ImportChatInviteRequest as Get
from telethon.tl.types import MessageEntityMentionName

from pyrogram import __version__ as pver
from telegram import __version__ as lver
from pytgcalls import __version__ as pytver
from ntgcalls import NTgCalls
from git import Repo

from xteam import udB, asst, ultroid_bot
from xteam._misc._assistant import asst_cmd, callback, in_pattern
from xteam._misc._decorators import ultroid_cmd
from xteam._misc._wrappers import eod, eor
from xteam.dB import DEVLIST as devs, ULTROID_IMAGES, ALIVE_TEXT, ALIVE_NAME, QUOTES, stickers
from xteam.fns.helper import *
from xteam.fns.misc import *
from xteam.fns.tools import *
from xteam.startup._database import _BaseDatabase as Database
from xteam.version import __version__, ultroid_version
from strings import get_help, get_string
from xteam._misc._supporter import CMD_HNDLR, Config

BOT_NAME = getattr(asst, 'full_name', 'Assistant')
BOT_USERNAME = getattr(asst, 'username', None) or (asst.me.username if hasattr(asst, 'me') and asst.me else None)

ntgcalls = NTgCalls()
udB: Database
Redis = udB.get_key
con = TgConverter


OWNER_NAME = getattr(ultroid_bot, 'full_name', 'Owner')
OWNER_ID = getattr(ultroid_bot, 'uid', 0)
OWNER_USERNAME = getattr(ultroid_bot, 'username', None) or (ultroid_bot.me.username if hasattr(ultroid_bot, 'me') and ultroid_bot.me else None)
LOG_CHANNEL = udB.get_key("LOG_CHANNEL")

# DEFINISI FUNGSI BARU DENGAN DUA PARAMETER

import base64
from aiohttp import ContentTypeError


class Quotly:
    _API = "https://quote.yuri.ly/generate"

    async def _format_quote(self, message, reply=None, sender=None):
        # Pakai implementasi _format_quote yang sudah ada di repo kamu
        ...

    async def create_quotly(
        self,
        event,
        url=_API,
        reply=None,
        bg=None,
        sender=None,
        file_name="quote.webp",
        _retried=False,
    ):
        if isinstance(event, list):
            events = [m for m in event if m is not None]
        else:
            events = [event] if event is not None else []

        if not events:
            raise ValueError("Tidak ada pesan untuk di-quote.")

        reply_msg = reply if reply else None

        messages = []
        for message in events:
            formatted = None
            try:
                formatted = await self._format_quote(
                    message, reply=reply_msg, sender=sender
                )
            except Exception as err:
                print(f"[quotly] _format_quote error: {err}")

            if formatted:
                messages.append(formatted)
                continue

            u = sender
            if u is None and hasattr(message, "get_sender"):
                try:
                    u = await message.get_sender()
                except Exception:
                    u = None

            first = getattr(u, "first_name", "") or ""
            last = getattr(u, "last_name", "") or ""
            name = (
                f"{first} {last}".strip()
                or getattr(u, "username", None)
                or "User"
            )
            text = (
                getattr(message, "raw_text", None)
                or getattr(message, "text", None)
                or ""
            )
            if not text and getattr(message, "media", None):
                text = "[media]"

            if text:
                messages.append(
                    {
                        "entities": [],
                        "chatId": getattr(u, "id", 0) or 0,
                        "avatar": True,
                        "from": {
                            "id": getattr(u, "id", 0) or 0,
                            "name": name,
                            "username": getattr(u, "username", "") or "",
                            "photo": {"url": ""},
                        },
                        "text": text,
                    }
                )

        if not messages:
            raise ValueError("Pesan yang di-reply kosong (tidak ada teks maupun media).")

        custom_api = udB.get_key("OQAPI")
        target_url = custom_api or url or self._API
        bg_color = bg or "#1b1429"

        content = {
            "type": "quote",
            "format": "webp",
            "backgroundColor": bg_color,
            "width": 512,
            "height": 768,
            "scale": 2,
            "messages": messages,
        }

        try:
            request = await async_searcher(
                target_url, post=True, json=content, re_json=True
            )
        except ContentTypeError as er:
            if not _retried and target_url != self._API:
                return await self.create_quotly(
                    events,
                    url=self._API,
                    reply=reply_msg,
                    bg=bg_color,
                    sender=sender,
                    file_name=file_name,
                    _retried=True,
                )
            raise er

        if isinstance(request, dict) and request.get("ok"):
            image_b64 = request.get("result", {}).get("image")
            if not image_b64:
                raise Exception(f"Respons tanpa image: {request}")
            with open(file_name, "wb") as file:
                file.write(base64.decodebytes(image_b64.encode("utf-8")))
            return file_name

        raise Exception(str(request))


quotly = Quotly()


def format_message_text(uptime, branch_info):
    return f"<blockquote><b>✰ xᴛᴇᴀᴍ ᴜʀʙᴏᴛ ɪꜱ ᴀʟɪᴠᴇ ✰</b></blockquote>\n" \
                       f"✵ Owner : <a href='https://t.me/{OWNER_USERNAME}'>{OWNER_NAME}</a>\n" \
                       f"✵ Userbot : {ultroid_version}\n" \
                       f"✵ Telegram : {lver}\n" \
                       f"✵ Library : {__version__}\n" \
                       f"✵ Uptime : {uptime}\n" \
                       f"✵ Kurigram :  {pver}\n" \
                       f"✵ Python : {pyver()}\n" \
                       f"✵ Branch : {branch_info}\n" \
                       f"<blockquote>✵ <a href='https://t.me/xteam_cloner'>xᴛᴇᴀᴍ ᴄʟᴏɴᴇʀ</a> ✵</blockquote>\n"
    

def inline_pic():
    INLINE_PIC = udB.get_key("INLINE_PIC")
    if INLINE_PIC is None:
        INLINE_PIC = choice(ULTROID_IMAGES)
    elif INLINE_PIC == False:
        INLINE_PIC = None
    return INLINE_PIC

def ping_pic():
    PING_PIC = udB.get_key("PING_PIC")
    if PING_PIC is None:
        PING_PIC = choice(ULTROID_IMAGES)
    elif PING_PIC == False:
        PING_PIC = None
    return PING_PIC

def get_readable_time(seconds: int) -> str:
    count = 0
    readable_time = ""
    time_list = []
    time_suffix_list = ["s", "m", "h", "days"]

    while count < 4:
        count += 1
        remainder, result = divmod(seconds, 60) if count < 3 else divmod(seconds, 24)
        if seconds == 0 and remainder == 0:
            break
        time_list.append(int(result))
        seconds = int(remainder)

    for x in range(len(time_list)):
        time_list[x] = str(time_list[x]) + time_suffix_list[x]
    if len(time_list) == 4:
        readable_time += f"{time_list.pop()}, "

    time_list.reverse()
    readable_time += ":".join(time_list)

    return readable_time


Telegraph = telegraph_client()

List = []
Dict = {}
InlinePlugin = {}
N = 0
cmd = ultroid_cmd
STUFF = {}

# Chats, which needs to be ignore for some cases
# Considerably, there can be many
# Feel Free to Add Any other...

NOSPAM_CHAT = [
    -1001361294038,  # UltroidSupportChat
    -1001387666944,  # PyrogramChat
    -1001109500936,  # TelethonChat
    -1001050982793,  # Python
    -1001256902287,  # DurovsChat
    -1001473548283,  # SharingUserbot
    -1001599474353,
    -1001692751821,
    -1001473548283,
    -1001459812644,
    -1001433238829,
    -1001476936696,
    -1001327032795,
    -1001294181499,
    -1001419516987,
    -1001209432070,
    -1001296934585,
    -1001481357570,
    -1001459701099,
    -1001109837870,
    -1001485393652,
    -1001354786862,
    -1001109500936,
    -1001387666944,
    -1001390552926,
    -1001752592753,
    -1001777428244,
    -1001771438298,
    -1001287188817,
    -1001812143750,
    -1001883961446,
    -1001753840975,
    -1001896051491,
    -1001578091827,
    -1001284445583,
    -1001927904459,
    -1001675396283,
    -1001825363971,
    -1001537280879,
    -1001302879778,
    -1001797285258,
    -1001864253073,
    -1001876092598,
    -1001608847572,
    -1001451642443,
    -1001538826310,
    -1001608701614,
    -1001861414061,
    -1001406767793,
    -1001306409796,
    -1002136866494,
    -1002234906165,
    -1001557462351,
    -1001185324811,
    -1002341392113,
    -1002385138723,
    -1001967927814,
    -1002385138723,
    -1001412793637,
    -1001642830120,
    -1002021708108,
    -1001959795445,
    -1002527076716,
    -1002423575637,
    -1002145187257,
    -1001565185455,
    -1002499477370,
    -1001361294038,
    -1002660045875,
    -1001648363067,
    5833984187,
    1064619217,
    -1002211540481,
    -1002479806260,
    -1001127623478,
    -1001608847572,
    -1002519094633,
    -1002230988371,
    -1001266867995,
    -1001515039426,
    -1002071984353,
    -1001473548283,
    -1001756554066,
    -1001311820878,
    -1001341570295,
    -1001396570230,
    -1001518177837,
    -1002623388730,
    -1001913016880,
    -1002384331014,
    -1002785759023,
    -1001904750758,
    -1001705737689,
    -1002564660639,
    -1001999755950,
]

KANGING_STR = [
    "Using Witchery to kang this sticker...",
    "Plagiarising hehe...",
    "Inviting this sticker over to my pack...",
    "Kanging this sticker...",
    "Hey that's a nice sticker!\nMind if I kang?!..",
    "Hehe me stel ur stiker...",
    "Ay look over there (☉｡☉)!→\nWhile I kang this...",
    "Roses are red violets are blue, kanging this sticker so my pack looks cool",
    "Imprisoning this sticker...",
    "Mr.Steal-Your-Sticker is stealing this sticker... ",
]

ATRA_COL = [
    "DarkCyan",
    "DeepSkyBlue",
    "DarkTurquoise",
    "Cyan",
    "LightSkyBlue",
    "Turquoise",
    "MediumVioletRed",
    "Aquamarine",
    "Lightcyan",
    "Azure",
    "Moccasin",
    "PowderBlue",
]


import asyncio
from collections import deque
from pytgcalls import PyTgCalls


class _TelethonModuleClient:
    __module__ = "telethon"

    def __init__(self, inner):
        self._inner = inner

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def __setattr__(self, name, value):
        if name == "_inner":
            super().__setattr__(name, value)
        else:
            setattr(self._inner, name, value)


_MAIN_VC = {"client_id": None, "vc": None}
_MAIN_LOCKS = {}
_MAIN_QUEUES = {}
_MAIN_CURRENT = {}


def _adapt_client(raw_client):
    pkg = str(getattr(raw_client.__class__, "__module__", "")).split(".")[0]
    if pkg in ("telethon", "pyrogram", "hydrogram"):
        return raw_client
    return _TelethonModuleClient(raw_client)


async def get_main_vc(raw_client):
    cid = id(raw_client)
    if _MAIN_VC["vc"] is not None and _MAIN_VC["client_id"] == cid:
        return _MAIN_VC["vc"]

    vc = PyTgCalls(_adapt_client(raw_client))
    await vc.start()
    _MAIN_VC["client_id"] = cid
    _MAIN_VC["vc"] = vc
    return vc


def get_chat_lock(chat_id: int) -> asyncio.Lock:
    lock = _MAIN_LOCKS.get(chat_id)
    if lock is None:
        lock = asyncio.Lock()
        _MAIN_LOCKS[chat_id] = lock
    return lock


def get_queue(chat_id: int) -> deque:
    q = _MAIN_QUEUES.get(chat_id)
    if q is None:
        q = deque()
        _MAIN_QUEUES[chat_id] = q
    return q