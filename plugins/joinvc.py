import os
from pytgcalls import PyTgCalls
from pytgcalls.types import MediaStream
from telethon.tl.functions.channels import GetFullChannelRequest
from telethon.tl.functions.messages import GetFullChatRequest
from telethon.tl.types import Channel, Chat
from . import ultroid_cmd, eor as edit_or_reply, eod as edit_delete

_MAIN_VC = {}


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


def _pick_main_client(event):
    if getattr(event, "client", None) is not None:
        return event.client
    try:
        import multi_client as mc
        for attr in ("ultroid_bot", "client", "main_client", "bot"):
            obj = getattr(mc, attr, None)
            if obj is not None:
                return obj
        clients = getattr(mc, "clients", None)
        if isinstance(clients, (list, tuple)) and clients:
            return clients[0]
    except Exception:
        pass
    return None


async def _has_active_call(client, event):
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


async def _get_main_vc(raw_client):
    key = id(raw_client)
    if key in _MAIN_VC:
        return _MAIN_VC[key]

    pkg = str(getattr(raw_client.__class__, "__module__", "")).split(".")[0]
    adapted = raw_client if pkg in ("telethon", "pyrogram", "hydrogram") else _TelethonModuleClient(raw_client)

    vc = PyTgCalls(adapted)
    await vc.start()
    _MAIN_VC[key] = vc
    return vc


@ultroid_cmd(pattern="joinvc", group_only=True)
async def join_voice_chat(event):
    try:
        raw_client = _pick_main_client(event)
        if raw_client is None:
            return await edit_delete(event, "**Client akun utama tidak ditemukan.**", time=15)

        if not await _has_active_call(raw_client, event):
            return await edit_delete(
                event, "**Tidak ada Voice Chat yang aktif di grup ini.**", time=10
            )

        media = os.path.join(os.getcwd(), "silence.mp3")
        if not os.path.exists(media):
            return await edit_delete(
                event, "**File `silence.mp3` belum ada di folder kerja.**", time=15
            )

        vc = await _get_main_vc(raw_client)
        await vc.play(event.chat_id, MediaStream(media))
        await edit_or_reply(event, "**Berhasil bergabung ke Voice Chat (akun utama)!**")
    except Exception as e:
        await edit_delete(event, f"**Gagal bergabung ke VC :** `{e}`", time=20)


@ultroid_cmd(pattern="leavevc", group_only=True)
async def leave_voice_chat(event):
    raw_client = _pick_main_client(event)
    vc = _MAIN_VC.get(id(raw_client)) if raw_client is not None else None
    if vc is None:
        return await edit_delete(event, "**VC akun utama belum aktif.**", time=10)

    try:
        await vc.leave_call(event.chat_id)
        await edit_or_reply(event, "**Meninggalkan Voice Chat.**")
    except Exception as e:
        await edit_delete(event, f"**Gagal Keluar:** `{e}`", time=10)
