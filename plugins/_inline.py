# Ultroid - UserBot
# Copyright (C) 2021-2023 TeamUltroid

import re
import time
import asyncio
from os import remove
from datetime import datetime
from platform import python_version as pyver
from git import Repo
from telethon import Button, types
from telethon.tl.types import InputWebDocument, Message
from telethon.utils import resolve_bot_file_id
from telethon.errors import FloodWaitError, MessageDeleteForbiddenError
from pyrogram import __version__ as pver
from telegram import __version__ as lver
from telethon import __version__ as tver
from pytgcalls import __version__ as pytver
from asyncio import sleep
import resources
from assistant import *
from xteam.version import __version__, ultroid_version
from xteam.dB._core import HELP, LIST
from xteam.fns.helper import gen_chlog, time_formatter, updater
from xteam.fns.misc import split_list
from xteam._misc._assistant import callback, in_pattern
from . import (
    OWNER_ID, HNDLR, LOGS, OWNER_NAME, InlinePlugin, asst, get_string, 
    inline_pic, split_list, start_time, udB, ultroid_cmd, format_message_text,
    NOSPAM_CHAT as noU,
)
from ._help import _main_help_menu
from ._bot import *


def btn(text, data, color="primary", icon=5323714119189145160):
    style_map = {
        "success": {"bg_success": True},
        "danger": {"bg_danger": True},
        "primary": {"bg_primary": True}
    }
    selected_style = style_map.get(color.lower(), style_map["primary"])

    return types.KeyboardButtonCallback(
        text=text,
        data=data.encode() if isinstance(data, str) else data,
        style=types.KeyboardButtonStyle(**selected_style, icon=icon)
    )
  
udB.del_key("USPAM")
active_spam_tasks = {} 
helps = get_string("inline_1")
add_ons = udB.get_key("ADDONS")
PREFIX = udB.get_key("HNDLR")
zhelps = get_string("inline_3") if add_ons is False else get_string("inline_2")
PLUGINS = HELP.get("Official", [])
ADDONS = HELP.get("Addons", [])
upage = 0

SUP_BUTTONS = [[Button.url("• Repo •", url="https://github.com/xteam-cloner/xteam-urbot")]]

@in_pattern("repo", owner=False)
async def inline_repo(o):
    TLINK = inline_pic() or "https://telegra.ph/file/cad7038fe82e47f79c609.jpg"
    MSG = "**What are you looking for?**"
    WEB0 = InputWebDocument("https://telegra.ph/file/cad7038fe82e47f79c609.jpg", 0, "image/jpg", [])
    RES = [await o.builder.article(type="photo", text=MSG, include_media=True, buttons=SUP_BUTTONS, title="Userbot", description="Userbot", url=TLINK, thumb=WEB0, content=InputWebDocument(TLINK, 0, "image/jpg", []))]
    await o.answer(RES, private=True, cache_time=300, switch_pm="xteam-userbot", switch_pm_param="start")

@in_pattern("ultd", owner=True)
async def inline_ultd_help(event):
    z = []
    for x in LIST.values(): z.extend(x)
    text = get_string("inline_4").format(OWNER_NAME, PREFIX, len(HELP.get("Official", [])), len(HELP.get("Addons", [])), len(z))
    if inline_pic():
        result = await event.builder.photo(file=inline_pic(), link_preview=False, text=text, buttons=_main_help_menu)
    else:
        result = await event.builder.article(title="Ultroid Help Menu", text=text, buttons=_main_help_menu)
    await event.answer([result], private=True, cache_time=300, gallery=True)

@in_pattern("helper", owner=False)
async def inline_helper(ult):
    key = "Official"; count = 0
    text = get_string("inline_4", key).format(len(HELP.get("Official", [])), len(HELP.get("Addons", [])), len(key), PREFIX)
    result = await ult.builder.article(title="Menu Help", text=text, buttons=page_num(count, key))
    await ult.answer([result], cache_time=0)

@in_pattern("help", owner=False)
async def inline_help(ult):
    key = "Official"; count = 0  
    total_modules = len(HELP.get("Official", [])) + len(HELP.get("Addons", []))
    p_display = PREFIX if PREFIX not in [None, "NO_HNDLR", ""] else "None"
    text = get_string("inline_4", key).format(p_display, total_modules) 
    result = await ult.builder.article(title="Menu Help", text=text, buttons=page_num(count, key))
    await ult.answer([result], cache_time=0)

@in_pattern("pasta", owner=True)
async def inline_pasta(event):
    ok = event.text.split("-")[1]
    link, raw = f"https://spaceb.in/{ok}", f"https://spaceb.in/api/v1/documents/{ok}/raw"
    result = await event.builder.article(title="Paste", text="Pasted to Spacebin 🌌", buttons=[[Button.url("SpaceBin", url=link), Button.url("Raw", url=raw)]])
    await event.answer([result])

@callback(data="open", owner=True)
async def opner(event):
    z = []
    for x in LIST.values():
        z.extend(x)
    await event.edit(
        get_string("inline_4").format(
            OWNER_NAME,
            len(HELP.get("Official", [])),
            len(HELP.get("Addons", [])),
            len(z),
        ),
        buttons=_main_help_menu,
        link_preview=False,
    )


@callback(data="close", owner=True)
async def on_plug_in_callback_query_handler(event):
    await event.edit(
        get_string("inline_5"),
        buttons=[[btn("🏡", "open", color="primary")]]
    )
    
  
   

@callback("ownr", owner=False)
async def callback_owner(event):
    z = []
    for x in LIST.values(): z.extend(x)
    await event.edit(get_string("inline_4").format(len(HELP.get("Official", [])), len(HELP.get("Addons", [])), len(z)), file=inline_pic(), link_preview=False, buttons=[[btn("🏡 Modules 🏡", "uh_Official_", color="primary")]])

_strings = {"Official": helps, "Addons": zhelps, "VCBot": get_string("inline_6")}

@callback(re.compile("uh_(.*)"), owner=False)
async def help_func(ult):
    key, count = ult.data_match.group(1).decode("utf-8").split("_")
    if key == "VCBot" and HELP.get("VCBot") is None: return await ult.answer(get_string("help_12"), alert=True)
    elif key == "Addons" and HELP.get("Addons") is None: return await ult.answer(get_string("help_13").format(HNDLR), alert=True)
    if "|" in count: _, count = count.split("|")
    count = int(count) if count else 0
    text = _strings.get(key, "").format(OWNER_NAME, len(HELP.get(key)))
    await ult.edit(text, buttons=page_num(count, key), link_preview=False)

@callback(re.compile("uplugin_(.*)"), owner=False)
async def uptd_plugin(ult):
    key, file = ult.data_match.group(1).decode("utf-8").split("_")
    index = None
    if "|" in file: file, index = file.split("|")
    key_ = HELP.get(key, [])
    help_text = ""
    try:
        for i in key_[file]: help_text += i
    except BaseException:
        if file in LIST:
            help_text = get_string("help_11").format(file)
            for d in LIST[file]: help_text += d + "\n"
    if not help_text: help_text = f"{file} has no Detailed Help!"
    help_text += "\n© @xteam_cloner"
    buttons = []
    if inline_pic():
        data = f"sndplug_{key}_{file}"
        if index is not None: data += f"|{index}"
        buttons.append([btn("« Sᴇɴᴅ Pʟᴜɢɪɴ »", data, color="success")])
    data = f"uh_{key}_"
    if index is not None: data += f"|{index}"
    buttons.append([btn("<< KEMBALI", data, color="danger")])
    try:
        await ult.edit(help_text, buttons=buttons)
    except Exception:
        await ult.edit(f"Do `{HNDLR}help {key}` to get list of commands.", buttons=buttons)

@callback(data="doupdate", owner=True)
async def callback_update_check(event):
    if not await updater(): return await event.answer(get_string("inline_9"), cache_time=0, alert=True)
    repo = Repo.init()
    changelog, tl_chnglog = await gen_chlog(repo, f"HEAD..upstream/{repo.active_branch}")
    changelog_str = changelog + "\n\n" + get_string("inline_8")
    upd_buttons = [[btn("Update Now", "updatenow", "success")], [btn("<<", "ownr", "danger")]]
    if len(changelog_str) > 1024:
        await event.edit(get_string("upd_4"))
        with open("ultroid_updates.txt", "w+") as f: f.write(tl_chnglog)
        await event.edit(get_string("upd_5"), file="ultroid_updates.txt", buttons=upd_buttons)
        remove("ultroid_updates.txt")
    else:
        await event.edit(changelog_str, buttons=upd_buttons, parse_mode="html")

@callback(data="closeit", owner=True)
async def callback_close(event):
    await asyncio.sleep(1)
    try: await event.delete()
    except: pass
      
""""
def page_num(index, key):
    rows, cols = udB.get_key("HELP_ROWS") or 5, udB.get_key("HELP_COLUMNS") or 2
    loaded = HELP.get(key, [])
    emoji = udB.get_key("EMOJI_IN_HELP") or ""
    List = [btn(f"{emoji} {x} {emoji}", f"uplugin_{key}_{x}|{index}", color="primary") for x in sorted(loaded)]
    all_ = split_list(List, cols); fl_ = split_list(all_, rows)
    try: new_ = fl_[index]
    except IndexError: new_, index = fl_[0] if fl_ else [], 0
    nav = []
    if len(fl_) > 1: nav.append(btn("<", f"uh_{key}_{index-1}", "success"))
    nav.append(btn("🏡", "close", "danger"))
    if len(fl_) > 1: nav.append(btn(">", f"uh_{key}_{index+1}", "success"))
    if nav: new_.append(nav)
    return new_
  """

  def page_num(index, key):
    rows = udB.get_key("HELP_ROWS") or 4
    cols = udB.get_key("HELP_COLUMNS") or 2
    loaded = HELP.get(key, [])
    emoji = udB.get_key("EMOJI_IN_HELP") or ""
    
    modules_list = sorted(loaded)
    total_mod = len(modules_list)
    per_page = rows * cols
    
    start = index * per_page
    end = start + per_page
    current_page_modules = modules_list[start:end]
    
    formatted_buttons = []
    for i, x in enumerate(current_page_modules):
        row_num = (i // cols) + 1
        
        if row_num == 1:
            color_type = "success"
        elif row_num in [2, 3, 4]:
            color_type = "primary"
        else:
            color_type = "primary"
            
        formatted_buttons.append(btn(f"{emoji} {x} {emoji}", f"uplugin_{key}_{x}|{index}", color=color_type))

    all_rows = split_list(formatted_buttons, cols)

    nav_buttons = []
    if index > 0:
        nav_buttons.append(btn("<", f"uh_{key}_{index-1}", color="danger"))
    
    nav_buttons.append(btn("🏡", "open", color="danger"))
    
    if end < total_mod:
        nav_buttons.append(btn(">", f"uh_{key}_{index+1}", color="danger"))

    all_rows.append(nav_buttons)
    return all_rows
    

@callback("closeit")
async def closet(lol):
    try: await lol.delete()
    except MessageDeleteForbiddenError: await lol.answer("MESSAGE_TOO_OLD", alert=True)

STUFF = {}

@in_pattern("stf(.*)", owner=True)
async def ibuild(e):
    n = e.pattern_match.group(1).strip()
    builder = e.builder
    if not (n and n.isdigit()): return
    ok = STUFF.get(int(n))
    txt, pic, btn_ = ok.get("msg"), ok.get("media"), ok.get("button")
    if not (pic or txt): txt = "Hey!"
    result = [await builder.article("Ultroid Op", text=txt, link_preview=False, buttons=btn_)]
    await e.answer(result)

async def something(e, msg, media, button, reply=True, chat=None):
    if e.client._bot: return await e.reply(msg, file=media, buttons=button)
    num = len(STUFF) + 1
    STUFF.update({num: {"msg": msg, "media": media, "button": button}})
    try:
        res = await e.client.inline_query(asst.me.username, f"stf{num}")
        return await res[0].click(chat or e.chat_id, reply_to=bool(isinstance(e, Message) and reply), hide_via=True, silent=True)
    except Exception as er: LOGS.exception(er)
    