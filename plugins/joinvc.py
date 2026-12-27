import inspect
from xteam.vcbot import *
from . import ultroid_cmd, eor as edit_or_reply, eod as edit_delete


async def _call_vc_helper(names, event, *args, **kwargs):
    for name in names:
        fn = globals().get(name)
        if callable(fn):
            sig = inspect.signature(fn)
            params = list(sig.parameters.values())
            if len(params) == 0:
                res = fn()
            elif len(params) == 1:
                res = fn(event.chat_id)
            else:
                res = fn(event, *args, **kwargs)
            return await res if inspect.isawaitable(res) else res
    raise AttributeError(f"Tidak ditemukan helper VC di xteam.vcbot: {names}")


@ultroid_cmd(pattern="joinvc", group_only=True)
async def join_voice_chat(event):
    try:
        await _call_vc_helper(
            ["join_vc", "join_group_call", "vc_join", "start_vc"],
            event,
        )
        await edit_or_reply(event, "**Berhasil bergabung ke Voice Chat!**")
    except Exception as e:
        await edit_delete(event, f"**Gagal bergabung ke VC :** `{e}`", time=20)


@ultroid_cmd(pattern="leavevc", group_only=True)
async def leave_voice_chat(event):
    try:
        await _call_vc_helper(
            ["leave_vc", "leave_group_call", "vc_leave", "stop_vc"],
            event,
        )
        await edit_or_reply(event, "**Meninggalkan Voice Chat.**")
    except Exception as e:
        await edit_delete(event, f"**Gagal Keluar:** `{e}`", time=10)
