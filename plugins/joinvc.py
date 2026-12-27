import os
from pathlib import Path
from pytgcalls import PyTgCalls
from pytgcalls.types import MediaStream
from telethon import TelegramClient
from telethon.sessions import SQLiteSession, StringSession
from telethon.tl.functions.channels import GetFullChannelRequest
from telethon.tl.functions.messages import GetFullChatRequest
from telethon.tl.types import Channel, Chat
from . import ultroid_cmd, eor as edit_or_reply, eod as edit_delete

_VC_STATE = {"tg": None, "vc": None}


def _is_valid_string_session(val) -> bool:
    if not isinstance(val, str):
        return False
    s = val.strip()
    if len(s) < 100 or any(ch.isspace() for ch in s):
        return False
    try:
        StringSession(s)
        return True
    except Exception:
        return False


def _build_session_source(event):
    for key in ("VC_SESSION", "STRING_SESSION", "SESSION", "ULTROID_SESSION"):
        val = os.environ.get(key, "").strip()
        if _is_valid_string_session(val):
            return StringSession(val)

    base = Path.cwd()
    for name in ("ultroid.session", "xteam.session", "main.session", "userbot.session"):
        p = base / name
        if p.exists() and p.is_file():
            return SQLiteSession(str(p))

    sess = getattr(getattr(event, "client", None), "session", None)
    filename = getattr(sess, "filename", None)
    if isinstance(filename, str) and filename and os.path.exists(filename):
        return SQLiteSession(filename)

    return None


async def _get_vc_client(event):
    if _VC_STATE["vc"] is not None:
        return _VC_STATE["vc"]

    session_src = _build_session_source(event)
    if session_src is None:
        raise RuntimeError(
            "Tidak ada StringSession valid maupun file .session yang bisa dipakai untuk PyTgCalls."
        )

    api_id = os.environ.get("API_ID") or getattr(getattr(event, "client", None), "api_id", None)
    api_hash = os.environ.get("API_HASH") or getattr(getattr(event, "client", None), "api_hash", None)
    if not api_id or not api_hash:
        raise RuntimeError("API_ID atau API_HASH tidak ditemukan.")

    tg = TelegramClient(session_src, int(api_id), str(api_hash))
    await tg.connect()

    try:
        vc = PyTgCalls(tg)
        await vc.start()
    except Exception:
        await tg.disconnect()
        raise

    _VC_STATE["tg"] = tg
    _VC_STATE["vc"] = vc
    return vc


async def _has_active_call(event):
    client = event.client
    entity = await event.get_chat()
    if entity is None:
        entity = await client.get_entity(event.chat_id)

    if isinstance(entity, Channel):
        peer = await client.get_input_entity(entity)
        full = await client(GetFullChannelRequest(channel=peer))
    elif isinstance(entity, Chat):
        full = await client(GetFullChatRequest(chat_id=entity.id))
    else:
        return False

    return getattr(full.full_chat, "call", None) is not None


@ultroid_cmd(pattern="joinvc", group_only=True)
async def join_voice_chat(event):
    try:
        if not await _has_active_call(event):
            return await edit_delete(
                event, "**Tidak ada Voice Chat yang aktif di grup ini.**", time=10
            )

        media = os.path.join(os.getcwd(), "silence.mp3")
        if not os.path.exists(media):
            return await edit_delete(
                event, "**File `silence.mp3` belum ada di folder kerja.**", time=15
            )

        vc = await _get_vc_client(event)
        await vc.play(event.chat_id, MediaStream(media))
        await edit_or_reply(event, "**Berhasil bergabung ke Voice Chat (akun utama)!**")
    except Exception as e:
        await edit_delete(event, f"**Gagal bergabung ke VC :** `{e}`", time=20)


@ultroid_cmd(pattern="leavevc", group_only=True)
async def leave_voice_chat(event):
    vc = _VC_STATE.get("vc")
    if vc is None:
        return await edit_delete(event, "**VC akun utama belum aktif.**", time=10)

    try:
        await vc.leave_call(event.chat_id)
        await edit_or_reply(event, "**Meninggalkan Voice Chat.**")
    except Exception as e:
        await edit_delete(event, f"**Gagal Keluar:** `{e}`", time=10)
