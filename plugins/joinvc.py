from xteam.vcbot import *
from . import ultroid_cmd, eor as edit_or_reply, eod as edit_delete
from telethon.errors.rpcerrorlist import UserAlreadyParticipantError
from telethon.tl.functions.channels import GetFullChannelRequest
from telethon.tl.functions.messages import GetFullChatRequest
from telethon.tl.functions.phone import JoinGroupCallRequest, LeaveGroupCallRequest
from telethon.tl.types import Channel, Chat, DataJSON, InputGroupCall


async def _get_group_call(event):
    """Ambil entity, InputPeer, dan InputGroupCall untuk Chat maupun Channel."""
    entity = await event.get_chat()
    if entity is None:
        entity = await event.client.get_entity(event.chat_id)

    if isinstance(entity, Channel):
        input_peer = await event.client.get_input_entity(entity)
        full = await event.client(GetFullChannelRequest(channel=input_peer))
    elif isinstance(entity, Chat):
        input_peer = await event.client.get_input_entity(entity)
        full = await event.client(GetFullChatRequest(chat_id=entity.id))
    else:
        raise ValueError(f"Tipe chat tidak didukung: {type(entity).__name__}")

    call = getattr(full.full_chat, "call", None)
    if not call:
        return input_peer, None

    group_call = InputGroupCall(
        id=call.id,
        access_hash=call.access_hash,
    )
    return input_peer, group_call


@ultroid_cmd(pattern="joinvc", group_only=True)
async def join_voice_chat(event):
    try:
        input_peer, group_call = await _get_group_call(event)
        if not group_call:
            return await edit_delete(
                event, "**Tidak ada Voice Chat yang aktif di grup ini.**", time=10
            )

        # params wajib DataJSON; SDP dummy sering ditolak server TG jika tanpa engine WebRTC/tgcalls
        params = DataJSON(data='{"ufrag":"","pwd":"","fingerprints":[],"ssrc":0}')

        await event.client(
            JoinGroupCallRequest(
                call=group_call,
                join_as=input_peer,
                params=params,
                muted=True,
                video_stopped=True,
            )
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
        _, group_call = await _get_group_call(event)
        if not group_call:
            return await edit_delete(
                event, "**Tidak ada Voice Chat aktif.**", time=10
            )

        await event.client(
            LeaveGroupCallRequest(
                call=group_call,
                source=0,
            )
        )
        await edit_or_reply(event, "**Meninggalkan Voice Chat.**")

    except Exception as e:
        await edit_delete(event, f"**Gagal Keluar:** `{e}`", time=10)
