import os
from pytgcalls import PyTgCalls
from pytgcalls.types import MediaStream
from telethon.tl.functions.channels import GetFullChannelRequest
from telethon.tl.functions.messages import GetFullChatRequest
from telethon.tl.types import Channel, Chat
from . import ultroid_cmd, eor as edit_or_reply, eod as edit_delete

_MAIN_VC = {}


async def _has_active_call(event):
    entity = await event.get_chat()
    if entity is None:
        entity = await event.client.get_entity(event.chat_id)

    if isinstance(entity, Channel):
        peer = await event.client.get_input_entity(entity)
        full = await event.client(GetFullChannelRequest(channel=peer))
    elif isinstance(entity, Chat):
        full = await event.client(GetFullChatRequest(chat_id=entity.id))
    else:
        return False

    return getattr(full.full_chat, "call", None) is not None


async def _get_main_vc(client):
    key = id(client)
    if key in _MAIN_VC:
        return _MAIN_VC[key]

    vc = PyTgCalls(client)
    await vc.start()
    _MAIN_VC[key] = vc
    return vc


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

        vc = await _get_main_vc(event.client)
        await vc.play(event.chat_id, MediaStream(media))
        await edit_or_reply(event, "**Berhasil bergabung ke Voice Chat (akun utama)!**")
    except Exception as e:
        await edit_delete(event, f"**Gagal bergabung ke VC :** `{e}`", time=20)


@ultroid_cmd(pattern="leavevc", group_only=True)
async def leave_voice_chat(event):
    vc = _MAIN_VC.get(id(event.client))
    if vc is None:
        return await edit_delete(event, "**VC akun utama belum aktif.**", time=10)

    try:
        await vc.leave_call(event.chat_id)
        await edit_or_reply(event, "**Meninggalkan Voice Chat.**")
    except Exception as e:
        await edit_delete(event, f"**Gagal Keluar:** `{e}`", time=10)
