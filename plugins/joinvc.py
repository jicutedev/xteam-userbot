import os
from pytgcalls import PyTgCalls
from pytgcalls.types import MediaStream
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.tl.functions.channels import GetFullChannelRequest
from telethon.tl.functions.messages import GetFullChatRequest
from telethon.tl.types import Channel, Chat
from . import ultroid_cmd, eor as edit_or_reply, eod as edit_delete

_VC_STATE = {"tg": None, "vc": None}


def _get_session_credentials(event):
    session_str = (
        os.environ.get("SESSION")
        or os.environ.get("STRING_SESSION")
        or os.environ.get("ULTROID_SESSION")
        or ""
    ).strip()
    api_id = os.environ.get("API_ID") or getattr(getattr(event, "client", None), "api_id", None)
    api_hash = os.environ.get("API_HASH") or getattr(getattr(event, "client", None), "api_hash", None)

    if not session_str:
        src = getattr(event, "client", None)
        sess = getattr(src, "session", None)
        save_fn = getattr(sess, "save", None)
        if callable(save_fn):
            try:
                saved = save_fn()
                if isinstance(saved, str) and len(saved) > 50:
                    session_str = saved
            except Exception:
                pass

    return session_str, api_id, api_hash


async def _get_vc_client(event):
    if _VC_STATE["vc"] is not None:
        return _VC_STATE["vc"]

    session_str, api_id, api_hash = _get_session_credentials(event)
    if not session_str or not api_id or not api_hash:
        raise RuntimeError(
            "SESSION/API_ID/API_HASH tidak tersedia untuk membuat TelegramClient murni bagi PyTgCalls."
        )

    tg = TelegramClient(StringSession(session_str), int(api_id), str(api_hash))
    await tg.connect()

    vc = PyTgCalls(tg)
    await vc.start()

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
