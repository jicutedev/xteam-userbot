import os
import shutil
import psutil
from datetime import datetime
from . import ultroid_cmd, get_string

def get_size(bytes, suffix="B"):
    factor = 1024
    for unit in ["", "K", "M", "G", "T"]:
        if bytes < factor:
            return f"{bytes:.2f}{unit}{suffix}"
        bytes /= factor

@ultroid_cmd(pattern="clean$")
async def clean_vps(event):
    if not event.out:
        return await event.edit("`Admin privileges required!`")

    msg = await event.edit("🧹 **Starting VPS Cleanup...**")
    
    # Direct folder paths as requested
    target_folders = ["downloads", "cache", "pdf"]
    summary = []

    # 1. Clear contents of specific folders (downloads, cache, pdf)
    for folder in target_folders:
        if os.path.exists(folder):
            try:
                items_deleted = 0
                for filename in os.listdir(folder):
                    file_path = os.path.join(folder, filename)
                    if os.path.isfile(file_path) or os.path.islink(file_path):
                        os.unlink(file_path)
                        items_deleted += 1
                    elif os.path.isdir(file_path):
                        shutil.rmtree(file_path)
                        items_deleted += 1
                summary.append(f"✅ **`{folder}/`**: {items_deleted} items deleted")
            except Exception as e:
                summary.append(f"❌ **`{folder}/`**: Failed ({str(e)})")
        else:
            summary.append(f"ℹ️ **`{folder}/`**: Folder not found")

    # 2. Recursive __pycache__ removal
    try:
        pycache_count = 0
        for root, dirs, files in os.walk("."):
            for d in dirs:
                if d == "__pycache__":
                    shutil.rmtree(os.path.join(root, d))
                    pycache_count += 1
        summary.append(f"✅ **PyCache:** {pycache_count} folders removed")
    except Exception as e:
        summary.append(f"❌ **PyCache:** Failed ({str(e)})")

    # 3. System Cleanup (RAM, Pip, & APT)
    try:
        os.system("pip cache purge")
        os.system("sync && echo 3 > /proc/sys/vm/drop_caches")
        os.system("sudo apt-get autoclean -y && sudo apt-get autoremove -y")
        summary.append("✅ **System:** RAM, Pip, & APT cleaned")
    except Exception as e:
        summary.append("❌ **System:** Root command failed")

    # Final Report
    await msg.edit(
        "🧹 **Cleanup Report**\n\n" + 
        "\n".join(summary) + 
        "\n\n*Note: Node.js and system binaries remain intact.*"
        )
        
@ultroid_cmd(pattern="sysinfo$")
async def sys_info(event):
    ram = psutil.virtual_memory()
    disk = shutil.disk_usage("/")
    
    with open('/proc/uptime', 'r') as f:
        uptime_seconds = float(f.readline().split()[0])
        uptime_hours = int(uptime_seconds // 3600)
    
    def make_bar(perc):
        dashes = int(perc / 10)
        return f"[{'●' * dashes}{'○' * (10 - dashes)}]"

    info = (
        "🖥 **VPS Server Status**\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"📊 **RAM:** {make_bar(ram.percent)} `{ram.percent}%` \n"
        f"   (Used: {get_size(ram.used)} / {get_size(ram.total)})\n\n"
        f"💽 **Disk:** {make_bar((disk.used/disk.total)*100)} \n"
        f"   (Used: {get_size(disk.used)} / {get_size(disk.total)})\n\n"
        f"⏳ **Uptime:** `{uptime_hours} Hours`\n"
        f"🕒 **Time:** `{datetime.now().strftime('%H:%M:%S')}`"
    )
    await event.edit(info)
    
