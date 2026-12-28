from pathlib import Path
from telethon.tl.types import Message
from pytgcalls.types import MediaStream
from . import ultroid_cmd, eor as edit_or_reply, eod as edit_delete
from . import (
    _MAIN_CURRENT,
    _MAIN_VC,
    get_chat_lock,
    get_main_vc,
    get_queue,
)

CACHE_DIR = Path("/home/taslimx19/xteam-userbot/cache")
SILENCE_FILE = Path("/home/taslimx19/xteam-userbot/silence.mp3")
VK_BOT = "@vkmusic_bot"


def _exact_cmd(event, expected: str) -> bool:
    text = (event.raw_text or "").lstrip()
    if not text:
        return False
    first = text.split(None, 1)[0]
    return first in (expected, f".{expected}")


def _parse_query_and_pick(raw: str) -> tuple[str, int]:
    raw = raw.strip()
    if "#" in raw:
        q, num = raw.rsplit("#", 1)
        if num.strip().isdigit():
            return q.strip(), max(1, min(8, int(num.strip())))
    return raw, 1


def _find_button_index(msg: Message, pick: int):
    if not msg.buttons:
        return None
    target = str(pick)
    for r_idx, row in enumerate(msg.buttons):
        for c_idx, btn in enumerate(row):
            if (btn.text or "").strip() == target:
                return (r_idx, c_idx)
    return None


async def _fetch_from_vkmusic(client, query: str, pick: int = 1) -> tuple[str, str]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    bot_entity = await client.get_entity(VK_BOT)

    async with client.conversation(bot_entity, timeout=25, exclusive=False) as conv:
        await conv.send_message(query)

        list_msg = None
        for _ in range(5):
            reply = await conv.get_response()
            if reply.buttons:
                list_msg = reply
                break
            if reply.audio or (
                reply.document
                and reply.document.mime_type
                and reply.document.mime_type.startswith("audio/")
            ):
                path = await client.download_media(reply, file=str(CACHE_DIR))
                title = (
                    reply.file.title if reply.file and reply.file.title else None
                ) or Path(path).stem
                return path, title

        if list_msg is None:
            raise RuntimeError("Tidak ada daftar hasil dari @vkmusic_bot.")

        coords = _find_button_index(list_msg, pick)
        if coords is None:
            raise RuntimeError(f"Tombol nomor {pick} tidak ditemukan.")

        await list_msg.click(*coords)

        audio_msg = None
        for _ in range(6):
            resp = await conv.get_response()
            if resp.audio or (
                resp.document
                and resp.document.mime_type
                and resp.document.mime_type.startswith("audio/")
            ):
                audio_msg = resp
                break

        if audio_msg is None:
            raise RuntimeError("@vkmusic_bot tidak mengirim file audio.")

        path = await client.download_media(audio_msg, file=str(CACHE_DIR))
        title = (
            (audio_msg.file.title if audio_msg.file and audio_msg.file.title else None)
            or (
                audio_msg.file.performer
                if audio_msg.file and audio_msg.file.performer
                else None
            )
            or Path(path).stem
        )
        return path, title


async def _play_track(client, chat_id: int, track: dict):
    vc = await get_main_vc(client)
    await vc.play(chat_id, MediaStream(track["path"]))
    _MAIN_CURRENT[chat_id] = track


@ultroid_cmd(pattern="mplay(?:\s+(.*))?$", group_only=True)
async def main_play(event):
    if not _exact_cmd(event, "mplay"):
        return

    raw = (event.pattern_match.group(1) or "").strip()
    reply = await event.get_reply_message() if not raw else None
    chat_id = event.chat_id

    if not raw and reply and reply.media:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path = await reply.download_media(file=str(CACHE_DIR))
        title = getattr(reply.file, "name", None) or Path(path).name
        track = {"path": path, "title": title}
        status_msg = event
    elif raw:
        query, pick = _parse_query_and_pick(raw)
        status_msg = await edit_or_reply(
            event, f"**Ambil dari {VK_BOT}:** `{query}` (#{pick})"
        )
        try:
            path, title = await _fetch_from_vkmusic(event.client, query, pick=pick)
        except Exception as e:
            return await edit_delete(
                status_msg, f"**Gagal ambil dari VK:** `{e}`", time=15
            )
        track = {"path": path, "title": title}
    else:
        return await edit_delete(
            event, "**Pakai:** `mplay <judul>#<1-8>` atau *reply* audio.", time=10
        )

    lock = get_chat_lock(chat_id)
    async with lock:
        queue = get_queue(chat_id)
        if chat_id in _MAIN_CURRENT:
            queue.append(track)
            return await edit_or_reply(
                status_msg, f"**Antrean akun utama:** `{track['title']}` (#{len(queue)})"
            )
        try:
            await _play_track(event.client, chat_id, track)
            await edit_or_reply(
                status_msg, f"**Memutar (akun utama):** `{track['title']}`"
            )
        except Exception as e:
            _MAIN_CURRENT.pop(chat_id, None)
            await edit_delete(status_msg, f"**Gagal memutar di VC:** `{e}`", time=15)


@ultroid_cmd(pattern="mskip$", group_only=True)
async def main_skip(event):
    if not _exact_cmd(event, "mskip"):
        return

    chat_id = event.chat_id
    lock = get_chat_lock(chat_id)
    async with lock:
        queue = get_queue(chat_id)
        if not queue:
            return await edit_delete(event, "**Antrean akun utama kosong.**", time=10)
        nxt = queue.popleft()
        try:
            await _play_track(event.client, chat_id, nxt)
            await edit_or_reply(event, f"**Skip ke:** `{nxt['title']}`")
        except Exception as e:
            await edit_delete(event, f"**Gagal skip:** `{e}`", time=15)


@ultroid_cmd(pattern="mstop$", group_only=True)
async def main_stop(event):
    if not _exact_cmd(event, "mstop"):
        return

    chat_id = event.chat_id
    vc = _MAIN_VC.get("vc")
    if vc is None:
        return await edit_delete(event, "**VC akun utama belum aktif.**", time=10)

    lock = get_chat_lock(chat_id)
    async with lock:
        get_queue(chat_id).clear()
        _MAIN_CURRENT.pop(chat_id, None)
        try:
            if SILENCE_FILE.exists():
                await vc.play(chat_id, MediaStream(str(SILENCE_FILE)))
            else:
                await vc.leave_call(chat_id)
            await edit_or_reply(event, "**Pemutaran akun utama dihentikan.**")
        except Exception as e:
            await edit_delete(event, f"**Gagal stop:** `{e}`", time=15)
