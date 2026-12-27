from xteam.vcbot import *
from . import ultroid_cmd, eor as edit_or_reply, eod as edit_delete
from telethon.errors.rpcerrorlist import UserAlreadyParticipantError
from telethon.tl.functions.channels import GetFullChannelRequest
from telethon.tl.functions.messages import GetFullChatRequest
from telethon.tl.types import Channel, Chat, InputGroupCall


async def _get_full_chat_info(event):
    """Ambil full chat baik untuk basic group (Chat) maupun megagroup/channel (Channel)."""
    entity = await event.get_chat()
    if entity is None:
        entity = await event.client.get_entity(event.chat_id)

    if isinstance(entity, Channel):
        input_channel = await event.client.get_input_entity(entity)
        return entity, await event.client(GetFullChannelRequest(channel=input_channel))
    if isinstance(entity, Chat):
        return entity, await event.client(GetFullChatRequest(chat_id=entity.id))

    raise ValueError(f"Tipe chat tidak didukung: {type(entity).__name__}")


@ultroid_cmd(pattern="joinvc", group_only=True)
async def join_voice_chat(event):
    try:
        entity, full_chat = await _get_full_chat_info(event)
        call = getattr(full_chat.full_chat, "call", None)

        if not call:
            return await edit_delete(event, "**Tidak ada Voice Chat yang aktif di grup ini.**", time=10)

        group_call = InputGroupCall(
            id=call.id,
            access_hash=call.access_hash,
        )

        input_peer = await event.client.get_input_entity(entity)
        await event.client.join_group_call(
            group_call,
            join_as=input_peer,
        )

        await edit_or_reply(event, "**Berhasil bergabung ke Voice Chat!**")

    except UserAlreadyParticipantError:
        await edit_delete(event, "**Akun sudah berada di Obrolan Suara.**", time=10)
    except Exception as e:
        try:
            await edit_delete(event, f"**Gagal bergabung ke VC :** `{e}`", time=20)
        except Exception:
            print(f"Error: {e}")


@ultroid_cmd(pattern="leavevc", group_only=True)
async def leave_voice_chat(event):
    try:
        _, full_chat = await _get_full_chat_info(event)
        call = getattr(full_chat.full_chat, "call", None)

        if call:
            group_call = InputGroupCall(
                id=call.id,
                access_hash=call.access_hash,
            )
            await event.client.leave_group_call(group_call)
            await edit_or_reply(event, "**Meninggalkan Voice Chat.**")
        else:
            await edit_delete(event, "**Tidak ada Voice Chat aktif.**", time=10)

    except Exception as e:
        await edit_delete(event, f"**Gagal Keluar:** `{e}`", time=10)
