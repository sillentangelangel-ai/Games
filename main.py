import asyncio
import base64
import io
import json
import math
import os
import random
import zipfile
import aiohttp
from aiohttp import web
import cairosvg
import discord
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont

TOKEN = os.getenv("DISCORD_TOKEN", "")
PREFIX = "-"
DATA_FILE = "games_data.json"
EMOJI_CACHE_FILE = "app_emojis.json"
LUCIDE_ZIP = os.getenv("LUCIDE_ZIP", "lucide_icons.zip")

GAMES_GROUP = [
    "روليت", "ريبلكا", "كراسي", "مافيا", "عجلة", "غميضة", "نرد",
    "سباق", "قنبلة", "لغم", "سلسلة", "الجاسوس", "شفرة", "زر"
]
SPEED_WORDS = ["زان", "كنافة", "بلاتين", "أغنية", "ديسكورد", "برمجة", "شهاب", "تايلور"]
PUZZLES = [
    ("لعبة تدور على لوح بحجارة بيضاء وسوداء", "الداما"),
    ("شيء يكتب ولا يقرأ", "القلم"),
    ("له أسنان ولا يعض", "المشط"),
]
INTERACTIVE_GAMES = ["ازرار", "متشابهات"]

ICON_MAP = {
    "group": "users",
    "speed": "sparkles",
    "interactive": "clipboard-list",
    "duo": "circle-question-mark",
    "points": "gem",
    "join": "corner-up-right",
    "leave": "corner-up-left",
    "rules": "book-open",
    "stats": "id-card",
    "shuffle": "shuffle",
    "trophy": "trophy",
    "crown": "crown",
    "clock": "hourglass",
    "dice": "dices",
    "check": "check",
}

app_emojis: dict[str, str] = {}
health_started = False
emojis_synced = False

def load_json(path: str, default: dict) -> dict:
    if not os.path.exists(path):
        return json.loads(json.dumps(default))
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(path: str, data: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def ensure_user(data: dict, user_id: int) -> dict:
    uid = str(user_id)
    if uid not in data["users"]:
        data["users"][uid] = {
            "points": 0, "wins": 0, "losses": 0, "games": 0,
            "streak": 0, "best_streak": 0, "xp": 0
        }
    return data["users"][uid]

def get_font(size: int):
    candidates = [
        "assets/fonts/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "arial.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def _read_lucide_svg(icon_name: str) -> bytes | None:
    local_path = os.path.join("assets", "svg", f"{icon_name}.svg")
    if os.path.exists(local_path):
        with open(local_path, "rb") as f:
            return f.read()
    if os.path.exists(LUCIDE_ZIP):
        with zipfile.ZipFile(LUCIDE_ZIP, "r") as zf:
            names = set(zf.namelist())
            for cand in (
                f"svg/{icon_name}.svg",
                f"{icon_name}.svg",
                f"icons/{icon_name}.svg",
            ):
                if cand in names:
                    return zf.read(cand)
    return None

def svg_to_png_bytes(icon_name: str, color: str = "#FFFFFF", size: int = 128) -> bytes | None:
    raw = _read_lucide_svg(icon_name)
    if not raw:
        print(f"[Lucide] SVG not found: {icon_name}")
        return None
    svg_str = raw.decode("utf-8", errors="ignore").replace("currentColor", color)
    try:
        return cairosvg.svg2png(bytestring=svg_str.encode("utf-8"), output_width=size, output_height=size)
    except Exception as e:
        print(f"[Lucide] SVG->PNG failed for {icon_name}: {e}")
        return None

def get_lucide_pil(key_or_name: str, color: str = "#FFFFFF", size: int = 44) -> Image.Image | None:
    name = ICON_MAP.get(key_or_name, key_or_name)
    png = svg_to_png_bytes(name, color=color, size=size)
    if not png:
        return None
    return Image.open(io.BytesIO(png)).convert("RGBA")

def emoji_for(key: str, guild: discord.Guild | None = None) -> discord.PartialEmoji | None:
    raw = app_emojis.get(key)
    if raw and ":" in raw:
        name, eid = raw.split(":", 1)
        if eid.isdigit():
            return discord.PartialEmoji(name=name, id=int(eid))

    if guild:
        wanted = f"lg_{key.replace('-', '_')}"
        for ge in guild.emojis:
            if ge.name == wanted:
                return discord.PartialEmoji(name=ge.name, id=ge.id, animated=ge.animated)
    return None

async def sync_application_emojis(bot: commands.Bot) -> None:
    global app_emojis
    if not bot.application_id or not TOKEN:
        return

    cached = load_json(EMOJI_CACHE_FILE, {})
    headers = {"Authorization": f"Bot {TOKEN}"}
    base_url = f"https://discord.com/api/v10/applications/{bot.application_id}/emojis"

    async with aiohttp.ClientSession() as session:
        existing: dict[str, str] = {}
        try:
            async with session.get(base_url, headers=headers) as resp:
                txt = await resp.text()
                if resp.status == 200:
                    payload = json.loads(txt)
                    for item in payload.get("items", []):
                        existing[item["name"]] = str(item["id"])
                else:
                    print(f"[Lucide] GET app emojis {resp.status}: {txt[:200]}")
        except Exception as e:
            print(f"[Lucide] GET app emojis error: {e}")

        for key, svg_name in ICON_MAP.items():
            safe_name = f"lg_{key.replace('-', '_')}"[:32]
            if safe_name in existing:
                app_emojis[key] = f"{safe_name}:{existing[safe_name]}"
                continue
            if cached.get(key) and cached[key].split(":")[-1] in existing.values():
                app_emojis[key] = cached[key]
                continue

            png_bytes = svg_to_png_bytes(svg_name, color="#FFFFFF", size=128)
            if not png_bytes:
                continue

            b64 = base64.b64encode(png_bytes).decode("ascii")
            body = {"name": safe_name, "image": f"data:image/png;base64,{b64}"}
            try:
                async with session.post(base_url, headers=headers, json=body) as cr:
                    ct = await cr.text()
                    if cr.status in (200, 201):
                        created = json.loads(ct)
                        app_emojis[key] = f"{created['name']}:{created['id']}"
                        print(f"[Lucide] Uploaded {safe_name} -> {created['id']}")
                    else:
                        print(f"[Lucide] Upload failed {safe_name} ({cr.status}): {ct[:180]}")
            except Exception as e:
                print(f"[Lucide] Upload error {safe_name}: {e}")

    save_json(EMOJI_CACHE_FILE, app_emojis)

def make_round_card(title: str, main_text: str, subtitle: str, seconds: int, progress: float = 0.75, icon_key: str = "sparkles") -> io.BytesIO:
    w, h = 1000, 390
    img = Image.new("RGBA", (w, h), (249, 245, 238, 255))
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle([2, 2, w - 3, h - 3], radius=36, outline="#C8B9A6", width=2)
    panel_w = 275
    draw.rounded_rectangle([0, 0, panel_w, h], radius=36, fill="#6A0F22")
    draw.rectangle([panel_w - 36, 0, panel_w, h], fill="#6A0F22")

    cx, cy, r_outer, r_inner = 138, 195, 86, 66
    draw.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer], outline="#9D5C69", width=2)
    draw.arc(
        [cx - r_inner - 6, cy - r_inner - 6, cx + r_inner + 6, cy + r_inner + 6],
        start=-90,
        end=-90 + int(360 * max(0.05, min(1.0, progress))),
        fill="#D6B47C",
        width=8,
    )
    draw.text((cx, cy - 14), str(seconds), fill="#FFFFFF", font=get_font(56), anchor="mm")
    draw.text((cx, cy + 34), "ثانية", fill="#F2E4E7", font=get_font(24), anchor="mm")

    draw.line([(panel_w, 0), (panel_w, h)], fill="#C59B5F", width=3)

    mid_x = panel_w + (w - panel_w) // 2
    draw.text((mid_x, 66), title, fill="#6A0F22", font=get_font(36), anchor="mm")
    draw.line([(panel_w + 45, 72), (mid_x - 105, 72)], fill="#C59B5F", width=2)
    draw.polygon([(mid_x - 95, 72), (mid_x - 86, 63), (mid_x - 77, 72), (mid_x - 86, 81)], fill="#C59B5F")
    draw.line([(mid_x + 105, 72), (w - 45, 72)], fill="#C59B5F", width=2)
    draw.polygon([(mid_x + 77, 72), (mid_x + 86, 63), (mid_x + 95, 72), (mid_x + 86, 81)], fill="#C59B5F")

    f_main = get_font(86 if len(main_text) <= 8 else 42)
    draw.text((mid_x, 196), main_text, fill="#6A0F22", font=f_main, anchor="mm")

    draw.line([(mid_x - 170, 292), (mid_x + 170, 292)], fill="#C59B5F", width=2)
    draw.polygon([(mid_x, 282), (mid_x + 10, 292), (mid_x, 302), (mid_x - 10, 292)], fill="#C59B5F")
    draw.text((mid_x, 336), subtitle, fill="#7A655D", font=get_font(28), anchor="mm")

    icon = get_lucide_pil(icon_key, color="#C59B5F", size=34)
    if icon:
        img.paste(icon, (w - 78, 18), icon)

    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    out.seek(0)
    return out

def make_dice_board_card(blue_sum: int, red_sum: int, round_num: int) -> io.BytesIO:
    w, h = 1000, 390
    img = Image.new("RGBA", (w, h), (249, 245, 238, 255))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([2, 2, w - 3, h - 3], radius=36, outline="#C8B9A6", width=2)

    panel_w = 275
    draw.rounded_rectangle([0, 0, panel_w, h], radius=36, fill="#6A0F22")
    draw.rectangle([panel_w - 36, 0, panel_w, h], fill="#6A0F22")
    dice_icon = get_lucide_pil("dice", color="#FFFFFF", size=110)
    if dice_icon:
        img.paste(dice_icon, (82, 140), dice_icon)

    mid_x = panel_w + (w - panel_w) // 2
    draw.text((mid_x, 62), f"نرد • الجولة {round_num}/3", fill="#6A0F22", font=get_font(34), anchor="mm")

    draw.rounded_rectangle([350, 120, 610, 275], radius=24, fill="#6A0F22")
    draw.text((480, 175), str(blue_sum), fill="#FFFFFF", font=get_font(62), anchor="mm")
    draw.text((480, 242), "الأزرق", fill="#F2E4E7", font=get_font(26), anchor="mm")

    draw.rounded_rectangle([655, 120, 915, 275], radius=24, fill="#C59B5F")
    draw.text((785, 175), str(red_sum), fill="#FFFFFF", font=get_font(62), anchor="mm")
    draw.text((785, 242), "الأحمر", fill="#FFF8EE", font=get_font(26), anchor="mm")

    draw.text((mid_x, 336), "مجموع الفريقين", fill="#7A655D", font=get_font(28), anchor="mm")
    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    out.seek(0)
    return out

def make_wheel_card(labels: list[str], center_avatar: Image.Image | None = None) -> io.BytesIO:
    size = 640
    img = Image.new("RGBA", (size, size), (24, 15, 18, 255))
    draw = ImageDraw.Draw(img)
    cx, cy, r = size // 2, size // 2, 275
    palette = ["#D8BE94", "#7C1429", "#C5A576", "#F3ECE2", "#A9875B", "#5A0D1C"]

    n = max(1, len(labels))
    step = 360.0 / n
    for i, lbl in enumerate(labels):
        start = -90 + i * step
        end = start + step
        draw.pieslice([cx - r, cy - r, cx + r, cy + r], start=start, end=end, fill=palette[i % len(palette)], outline="#E8D8BE", width=2)
        ang = math.radians(start + step / 2)
        tx = cx + math.cos(ang) * (r * 0.65)
        ty = cy + math.sin(ang) * (r * 0.65)
        draw.text((tx, ty), lbl[:14], fill="#1D0C10", font=get_font(20), anchor="mm")

    draw.polygon([(cx, cy - r - 18), (cx - 18, cy - r + 14), (cx + 18, cy - r + 14)], fill="#FFFFFF", outline="#6A0F22")
    draw.ellipse([cx - 60, cy - 60, cx + 60, cy + 60], fill="#2B181D", outline="#E8D8BE", width=4)

    if center_avatar:
        av = center_avatar.resize((104, 104))
        mask = Image.new("L", (104, 104), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, 104, 104], fill=255)
        img.paste(av, (cx - 52, cy - 52), mask)

    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    out.seek(0)
    return out

async def start_health_server():
    app = web.Application()
    async def health(_request):
        return web.Response(text="OK")
    app.router.add_get("/", health)
    app.router.add_get("/health", health)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", "10000"))
    await web.TCPSite(runner, "0.0.0.0", port).start()

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix=PREFIX, intents=intents)

active_events: dict[int, dict] = {}
active_lobbies: dict[int, dict] = {}

def build_menu_embed(category: str, guild: discord.Guild | None) -> discord.Embed:
    emb = discord.Embed(title="Games", color=0x6A0F22)
    if guild and guild.icon:
        emb.set_thumbnail(url=guild.icon.url)
    emb.set_footer(text="Miami • اختر قائمة")

    if category == "group":
        emb.add_field(name=f"الجماعية ({len(GAMES_GROUP)})", value="\n".join(f"-{g}" for g in GAMES_GROUP), inline=False)
    elif category == "speed":
        items = ["اسرع", "تكرار", "مقال", "شعبي", "نادي", "شعار", "فكك", "ادمج", "جمع", "مفرد", "ترجمة", "عواصم", "اعلام", "خريطة", "لغز"]
        emb.add_field(name=f"السرعة ({len(items)})", value="\n".join(f"-{x}" for x in items), inline=False)
    elif category == "interactive":
        emb.add_field(name=f"التفاعلية ({len(INTERACTIVE_GAMES)})", value="\n".join(f"-{x}" for x in INTERACTIVE_GAMES), inline=False)
    elif category == "duo":
        emb.add_field(name="الثنائية (1)", value="-ثنائية", inline=False)
    else:
        emb.add_field(name="النقاط (3)", value="-نقاطي\n-توب\n-تحويل @شخص عدد", inline=False)
    return emb

class MenuSelect(discord.ui.Select):
    def __init__(self, guild: discord.Guild | None = None):
        opts = [
            discord.SelectOption(label="الجماعية", value="group", emoji=emoji_for("group", guild)),
            discord.SelectOption(label="السرعة", value="speed", emoji=emoji_for("speed", guild)),
            discord.SelectOption(label="التفاعلية", value="interactive", emoji=emoji_for("interactive", guild)),
            discord.SelectOption(label="الثنائية", value="duo", emoji=emoji_for("duo", guild)),
            discord.SelectOption(label="النقاط", value="points", emoji=emoji_for("points", guild)),
        ]
        super().__init__(placeholder="اختر قائمة", options=opts)

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.edit_message(
            embed=build_menu_embed(self.values[0], interaction.guild),
            view=MenuView(interaction.guild),
        )

class MenuView(discord.ui.View):
    def __init__(self, guild: discord.Guild | None = None):
        super().__init__(timeout=180)
        self.add_item(MenuSelect(guild))

class LobbyView(discord.ui.View):
    def __init__(self, channel_id: int, game_name: str, guild: discord.Guild | None = None):
        super().__init__(timeout=300)
        self.channel_id = channel_id
        self.game_name = game_name
        self.join_btn.emoji = emoji_for("join", guild)
        self.leave_btn.emoji = emoji_for("leave", guild)
        self.rules_btn.emoji = emoji_for("rules", guild)
        self.stats_btn.emoji = emoji_for("stats", guild)

    @discord.ui.button(label="دخول", style=discord.ButtonStyle.success)
    async def join_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        lobby = active_lobbies.get(self.channel_id)
        if not lobby:
            return await interaction.response.send_message("انتهى اللوبي.", ephemeral=True)
        if interaction.user.id not in lobby["players"] and len(lobby["players"]) < 25:
            lobby["players"].append(interaction.user.id)
        await interaction.response.send_message(f"تم دخولك ({len(lobby['players'])}/25)", ephemeral=True)

    @discord.ui.button(label="انسحاب", style=discord.ButtonStyle.danger)
    async def leave_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        lobby = active_lobbies.get(self.channel_id)
        if lobby and interaction.user.id in lobby["players"]:
            lobby["players"].remove(interaction.user.id)
        await interaction.response.send_message("تم انسحابك.", ephemeral=True)

    @discord.ui.button(label="شرح", style=discord.ButtonStyle.secondary)
    async def rules_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(f"شرح {self.game_name}: اضغط دخول للانضمام قبل بدء الجولة.", ephemeral=True)

    @discord.ui.button(label="إحصائيات", style=discord.ButtonStyle.secondary)
    async def stats_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        u = ensure_user(load_json(DATA_FILE, {"users": {}}), interaction.user.id)
        await interaction.response.send_message(f"النقاط: {u['points']} | الفوز: {u['wins']} | الألعاب: {u['games']}", ephemeral=True)

class DiceRollView(discord.ui.View):
    def __init__(self, players: list[int], guild: discord.Guild | None = None):
        super().__init__(timeout=15)
        self.players = set(players)
        self.rolls: dict[int, int] = {}
        self.roll_btn.emoji = emoji_for("dice", guild)

    @discord.ui.button(label="ارم", style=discord.ButtonStyle.primary)
    async def roll_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id not in self.players:
            return await interaction.response.send_message("أنت لست ضمن اللاعبين.", ephemeral=True)
        if interaction.user.id in self.rolls:
            return await interaction.response.send_message("لقد رميت بالفعل في هذه الجولة.", ephemeral=True)
        val = random.randint(1, 6)
        self.rolls[interaction.user.id] = val
        await interaction.response.send_message(f"رميت: **{val}**", ephemeral=True)

class RouletteKickView(discord.ui.View):
    def __init__(self, selector_id: int, players: list[int], guild: discord.Guild | None):
        super().__init__(timeout=15)
        self.selector_id = selector_id
        self.players = players
        self.done = False

        for idx, pid in enumerate(players[:10], start=1):
            member = guild.get_member(pid) if guild else None
            lbl = f"{idx} {member.display_name[:12]}" if member else f"{idx}"
            btn = discord.ui.Button(label=lbl, style=discord.ButtonStyle.secondary)
            btn.callback = self._kick_cb(pid)
            self.add_item(btn)

        rand_btn = discord.ui.Button(label="عشوائي", style=discord.ButtonStyle.primary, emoji=emoji_for("shuffle", guild))
        rand_btn.callback = self._rand_cb
        self.add_item(rand_btn)

        leave_btn = discord.ui.Button(label="انسحاب", style=discord.ButtonStyle.danger, emoji=emoji_for("leave", guild))
        leave_btn.callback = self._leave_cb
        self.add_item(leave_btn)

    async def _eliminate(self, interaction: discord.Interaction, target_id: int):
        if self.done:
            return
        self.done = True
        if target_id in self.players:
            self.players.remove(target_id)
        await interaction.response.send_message(f"تم طرد <@{target_id}>، وستبدأ الجولة القادمة بعد لحظات.")
        self.stop()

    def _kick_cb(self, target_id: int):
        async def cb(interaction: discord.Interaction):
            if interaction.user.id != self.selector_id:
                return await interaction.response.send_message("ليس لك صلاحية الاختيار.", ephemeral=True)
            await self._eliminate(interaction, target_id)
        return cb

    async def _rand_cb(self, interaction: discord.Interaction):
        if interaction.user.id != self.selector_id:
            return await interaction.response.send_message("ليس لك صلاحية الاختيار.", ephemeral=True)
        if self.players:
            await self._eliminate(interaction, random.choice(self.players))

    async def _leave_cb(self, interaction: discord.Interaction):
        if interaction.user.id in self.players:
            self.players.remove(interaction.user.id)
        await interaction.response.send_message("تم انسحابك من الجولة.", ephemeral=True)

class EventSetupView(discord.ui.View):
    def __init__(self, host_id: int, channel_id: int):
        super().__init__(timeout=300)
        self.host_id = host_id
        self.channel_id = channel_id
        self.target_points = 10
        self.modes = ["أسرع"]

    def embed(self) -> discord.Embed:
        emb = discord.Embed(title="Event Settings", color=0x6A0F22)
        emb.description = (
            "اختر الألعاب وعدد النقاط ثم اضغط بدء\n"
            f"الألعاب: {', '.join(self.modes)}\n"
            f"نقاط الفوز: {self.target_points} نقطة\n"
            "يتوقف بعد: 3 جولات بدون فائز\n"
            "أقصى عدد للجولات: 30 جولة"
        )
        emb.set_footer(text="إيفنت • Miami")
        return emb

    @discord.ui.button(label="3 نقاط", style=discord.ButtonStyle.secondary)
    async def p3(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.target_points = 3
        await interaction.response.edit_message(embed=self.embed(), view=self)

    @discord.ui.button(label="5 نقاط", style=discord.ButtonStyle.secondary)
    async def p5(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.target_points = 5
        await interaction.response.edit_message(embed=self.embed(), view=self)

    @discord.ui.button(label="10 نقاط", style=discord.ButtonStyle.success)
    async def p10(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.target_points = 10
        await interaction.response.edit_message(embed=self.embed(), view=self)

    @discord.ui.button(label="كل الألعاب", style=discord.ButtonStyle.secondary)
    async def all_modes(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.modes = ["أسرع", "لغز"]
        await interaction.response.edit_message(embed=self.embed(), view=self)

    @discord.ui.button(label="بدء الإيفنت", style=discord.ButtonStyle.success)
    async def start_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.host_id:
            return await interaction.response.send_message("فقط منشئ الإيفنت يمكنه البدء.", ephemeral=True)
        await interaction.response.defer()
        await run_event(interaction.channel, self.target_points, self.modes)

    @discord.ui.button(label="إلغاء", style=discord.ButtonStyle.danger)
    async def cancel_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.host_id:
            return await interaction.response.send_message("فقط منشئ الإيفنت يمكنه الإلغاء.", ephemeral=True)
        await interaction.response.edit_message(content="تم إلغاء الإيفنت.", embed=None, view=None)

async def run_event(channel: discord.TextChannel, target_points: int, modes: list[str]):
    cid = channel.id
    if active_events.get(cid, {}).get("running"):
        return
    scores: dict[int, int] = {}
    active_events[cid] = {"running": True, "scores": scores}

    emb = discord.Embed(title="Event", color=0x6A0F22)
    emb.description = f"بدأ الإيفنت!\nالألعاب: {', '.join(modes)}\nنقاط الفوز: {target_points} نقطة"
    emb.set_footer(text="إيفنت • Miami")
    await channel.send(embed=emb)

    no_winner = 0
    for _ in range(30):
        if not active_events.get(cid, {}).get("running"):
            break
        if random.choice(modes) == "لغز":
            q, ans = random.choice(PUZZLES)
            card = make_round_card("لغز", q, "أسرع من يحل اللغز", 25, 0.85, "rules")
            timeout_s = 25.0
        else:
            ans = random.choice(SPEED_WORDS)
            card = make_round_card("أسرع", ans, "أسرع من يكتب", 12, 0.72, "speed")
            timeout_s = 12.0

        await channel.send(file=discord.File(card, filename="game.png"))
        try:
            msg = await bot.wait_for(
                "message",
                timeout=timeout_s,
                check=lambda m: m.channel.id == cid and not m.author.bot and m.content.strip() == ans,
            )
            no_winner = 0
            scores[msg.author.id] = scores.get(msg.author.id, 0) + 1
            data = load_json(DATA_FILE, {"users": {}})
            u = ensure_user(data, msg.author.id)
            u["points"] += 1
            u["xp"] += 3
            save_json(DATA_FILE, data)
            await channel.send(f"{msg.author.mention} قام بالإجابة أولا وحصل على نقطة ({scores[msg.author.id]}/{target_points})")
            if scores[msg.author.id] >= target_points:
                break
        except asyncio.TimeoutError:
            no_winner += 1
            await channel.send(f"لم يتمكن أحد من الفوز، والإجابة الصحيحة: {ans}")
            if no_winner >= 3:
                break
        await asyncio.sleep(1.5)

    active_events[cid] = {"running": False, "scores": scores}
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    winner = f"<@{ranked[0][0]}>" if ranked else "لا يوجد"
    lines = [f"{i}. <@{uid}> : {pts}" for i, (uid, pts) in enumerate(ranked[:10], start=1)]
    res = discord.Embed(title="Event", color=0x6A0F22)
    res.description = f"الفائز: {winner}\nالترتيب\n" + ("\n".join(lines) if lines else "لا توجد نقاط")
    res.set_footer(text="إيفنت • Miami")
    await channel.send(f"{winner} فاز بالإيفنت", embed=res)

@bot.event
async def on_ready():
    global health_started, emojis_synced
    if not health_started:
        health_started = True
        await start_health_server()
    if not emojis_synced:
        emojis_synced = True
        await sync_application_emojis(bot)
    print(f"Logged in as {bot.user}")

@bot.command(name="العاب")
async def cmd_games(ctx: commands.Context):
    await ctx.send(embed=build_menu_embed("group", ctx.guild), view=MenuView(ctx.guild))

@bot.command(name="نقاطي")
async def cmd_points(ctx: commands.Context):
    u = ensure_user(load_json(DATA_FILE, {"users": {}}), ctx.author.id)
    await ctx.reply(f"نقاطك: {u['points']} | الفوز: {u['wins']} | الألعاب: {u['games']}")

@bot.command(name="تحويل")
async def cmd_transfer(ctx: commands.Context, member: discord.Member, amount: int):
    if amount <= 0 or member.id == ctx.author.id or member.bot:
        return await ctx.reply("تحويل غير صالح.")
    data = load_json(DATA_FILE, {"users": {}})
    s = ensure_user(data, ctx.author.id)
    r = ensure_user(data, member.id)
    if s["points"] < amount:
        return await ctx.reply("نقاطك غير كافية.")
    s["points"] -= amount
    r["points"] += amount
    save_json(DATA_FILE, data)
    await ctx.reply(f"تم تحويل {amount} نقطة إلى {member.mention}.")

@bot.command(name="روليت")
async def cmd_roulette(ctx: commands.Context):
    cid = ctx.channel.id
    active_lobbies[cid] = {"players": [ctx.author.id]}
    card = make_round_card("روليت", "روليت", "اضغط على زر دخول للانضمام إلى اللعبة", 20, 0.65, "shuffle")
    await ctx.send("عدد اللاعبين 1/25\nستبدأ اللعبة خلال: 20 ثانية", file=discord.File(card, filename="roulette.png"), view=LobbyView(cid, "روليت", ctx.guild))
    await asyncio.sleep(15)
    players = active_lobbies.get(cid, {}).get("players", [ctx.author.id])
    if len(players) < 2:
        return await ctx.send("لم يكتمل العدد الكافي لبدء الروليت.")
    names = [(ctx.guild.get_member(pid).display_name if ctx.guild and ctx.guild.get_member(pid) else str(pid)) for pid in players]
    wheel = make_wheel_card(names)
    await ctx.send("انتهى تسجيل الأرقام، وستبدأ الجولة بعد لحظات.", file=discord.File(wheel, filename="wheel.png"))
    while len(players) > 1:
        selector = random.choice(players)
        view = RouletteKickView(selector, players, ctx.guild)
        await ctx.send(f"<@{selector}> لديك 15 ثانية لاختيار لاعب لطرده", view=view)
        await view.wait()
        if not view.done and len(players) > 1:
            kicked = random.choice(players)
            players.remove(kicked)
            await ctx.send(f"تم طرد <@{kicked}> لعدم الاختيار، وستبدأ الجولة القادمة بعد لحظات.")
        await asyncio.sleep(2)
    winner_id = players[0]
    data = load_json(DATA_FILE, {"users": {}})
    u = ensure_user(data, winner_id)
    u["wins"] += 1
    u["points"] += 5
    save_json(DATA_FILE, data)
    await ctx.send(f"الفائز في الروليت: <@{winner_id}> (+5 نقاط)")

@bot.command(name="نرد")
async def cmd_dice(ctx: commands.Context):
    cid = ctx.channel.id
    active_lobbies[cid] = {"players": [ctx.author.id]}
    card = make_round_card("نرد", "نرد", "اضغط على زر دخول للانضمام إلى اللعبة", 15, 0.7, "dice")
    await ctx.send("عدد اللاعبين 1/20\nستبدأ اللعبة خلال: 15 ثانية", file=discord.File(card, filename="dice_lobby.png"), view=LobbyView(cid, "نرد", ctx.guild))
    await asyncio.sleep(10)
    players = active_lobbies.get(cid, {}).get("players", [ctx.author.id])
    blue_total = 0
    red_total = 0
    for rnd in range(1, 4):
        view = DiceRollView(players, ctx.guild)
        msg = await ctx.send(f"الجولة {rnd}/3، اضغطوا على ارم خلال 15 ثانية", view=view)
        await view.wait()
        vals = list(view.rolls.values()) or [random.randint(1, 6)]
        blue_total += sum(vals[: max(1, len(vals) // 2)])
        red_total += sum(vals[max(1, len(vals) // 2) :]) or random.randint(1, 6)
        board = make_dice_board_card(blue_total, red_total, rnd)
        await ctx.send(file=discord.File(board, filename=f"dice_{rnd}.png"))
        await asyncio.sleep(2)
    winner_team = "الأزرق" if blue_total >= red_total else "الأحمر"
    await ctx.send(f"انتهت لعبة النرد — الفائز: **{winner_team}**")

@bot.command(name="ايفنت")
async def cmd_event(ctx: commands.Context):
    view = EventSetupView(ctx.author.id, ctx.channel.id)
    await ctx.reply(embed=view.embed(), view=view)

@bot.command(name="ايقاف")
async def cmd_stop(ctx: commands.Context):
    ev = active_events.get(ctx.channel.id)
    if ev and ev.get("running"):
        ev["running"] = False
        await ctx.reply("تم إيقاف الإيفنت.")
    else:
        await ctx.reply("لا يوجد إيفنت شغال حالياً.")

@bot.command(name="قنبلة")
async def cmd_bomb(ctx: commands.Context):
    bomb_wire = random.choice(["أحمر", "أزرق", "أخضر"])
    await ctx.send("قنبلة مفعّلة! اكتب لون السلك خلال 12 ثانية: `أحمر` / `أزرق` / `أخضر`")
    try:
        msg = await bot.wait_for("message", timeout=12.0, check=lambda m: m.channel.id == ctx.channel.id and not m.author.bot)
        if msg.content.strip() == bomb_wire:
            await ctx.reply(f"تم تفكيك القنبلة بواسطة {msg.author.mention}!")
        else:
            await ctx.reply(f"انفجرت القنبلة! السلك الصحيح كان **{bomb_wire}**.")
    except asyncio.TimeoutError:
        await ctx.send("انتهى الوقت وانفجرت القنبلة.")

@bot.command(name="لغم")
async def cmd_mine(ctx: commands.Context):
    mine_pos = random.randint(1, 5)
    await ctx.send("اختر رقماً من `1` إلى `5` لتجنب اللغم (10 ثوانٍ):")
    try:
        msg = await bot.wait_for("message", timeout=10.0, check=lambda m: m.channel.id == ctx.channel.id and not m.author.bot and m.content.strip().isdigit())
        pick = int(msg.content.strip())
        if pick == mine_pos:
            await ctx.reply(f"انفجر اللغم على {msg.author.mention}!")
        else:
            data = load_json(DATA_FILE, {"users": {}})
            u = ensure_user(data, msg.author.id)
            u["points"] += 2
            save_json(DATA_FILE, data)
            await ctx.reply(f"نجا {msg.author.mention} (+2 نقاط) — اللغم كان عند **{mine_pos}**.")
    except asyncio.TimeoutError:
        await ctx.send(f"انتهى الوقت — اللغم كان عند **{mine_pos}**.")

@bot.command(name="ريبلكا", aliases=["اسرع", "شفرة", "عكس", "فكك", "ادمج"])
async def cmd_fast(ctx: commands.Context):
    word = random.choice(SPEED_WORDS)
    card = make_round_card(ctx.invoked_with or "أسرع", word, "أسرع من يكتب", 12, 0.75, "speed")
    await ctx.send(file=discord.File(card, filename="fast.png"))
    try:
        msg = await bot.wait_for("message", timeout=12.0, check=lambda m: m.channel.id == ctx.channel.id and not m.author.bot and m.content.strip() == word)
        data = load_json(DATA_FILE, {"users": {}})
        u = ensure_user(data, msg.author.id)
        u["points"] += 2
        u["wins"] += 1
        save_json(DATA_FILE, data)
        await ctx.reply(f"فاز {msg.author.mention} (+2 نقاط)")
    except asyncio.TimeoutError:
        await ctx.send(f"انتهى الوقت — الكلمة كانت: **{word}**")

@bot.command(name="كراسي", aliases=["مافيا", "عجلة", "غميضة", "سباق", "سلسلة", "الجاسوس", "زر", "ثنائية", "ازرار", "متشابهات"])
async def cmd_group_generic(ctx: commands.Context):
    game = ctx.invoked_with or "جماعية"
    cid = ctx.channel.id
    active_lobbies[cid] = {"players": [ctx.author.id]}
    card = make_round_card(game, game, "اضغط دخول للانضمام", 15, 0.7, "group")
    await ctx.send(f"بدأت لعبة **{game}** — عدد اللاعبين 1/25", file=discord.File(card, filename="game_lobby.png"), view=LobbyView(cid, game, ctx.guild))

if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError("ضع DISCORD_TOKEN في متغيرات البيئة.")
    bot.run(TOKEN)
