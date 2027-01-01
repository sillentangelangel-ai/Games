import asyncio
import io
import math
import os
import random
import time
from typing import Dict, List, Optional, Set, Tuple

import aiohttp
import aiosqlite
import arabic_reshaper
import discord
from aiohttp import web
from bidi.algorithm import get_display
from discord.ext import commands, tasks
from PIL import Image, ImageDraw, ImageFont

# =========================================================
# الإعدادات الأساسية
# =========================================================
PREFIX = "-"
POINTS_PER_WIN = 1  # نقطة واحدة فقط لكل فوز
ROUND_TIMEOUT_SPEED = 12
ROUND_TIMEOUT_FLAGS = 15
DB_PATH = "games_bot.db"
TOP_CHANNEL_ID = int(os.getenv("TOP_CHANNEL_ID", "0"))

MAROON = (108, 17, 34)
MAROON_DARK = (58, 10, 20)
CREAM = (249, 245, 236)
GOLD = (197, 162, 113)
WHITE = (255, 255, 255)
BG_DARK = (24, 10, 14)
CARD_DARK = (46, 15, 22)

# أيقونات Lucide بيضاء مدمجة داخل الكود (بدون أوامر تثبيت إضافية)
LUCIDE_WHITE_SVGS: Dict[str, str] = {
    "sparkles": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
        'fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936'
        'A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937'
        'l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135'
        'a.5.5 0 0 1-.963 0z"/><path d="M20 3v4"/><path d="M22 5h-4"/></svg>'
    ),
    "trophy": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
        'fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/>'
        '<path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/>'
        '<path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/>'
        '<path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/></svg>'
    ),
    "zap": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
        'fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7'
        'a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/></svg>'
    ),
    "flag": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
        'fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/>'
        '<line x1="4" x2="4" y1="22" y2="15"/></svg>'
    ),
}

SPEED_WORDS: List[str] = [
    "جزاء", "منطلق", "سحاب", "محيط", "قلم", "مكتبة", "شراع", "بركان", "كوكب", "نجوم",
    "طريق", "ساعة", "مفتاح", "قمر", "شمس", "بحر", "جبل", "نهر", "زهرة", "حديقة",
    "كتاب", "ورقة", "حبر", "فجر", "مساء", "ربيع", "شتاء", "صيف", "خريف", "غيمة",
]

FLAGS_DATA: List[Tuple[str, List[str], str]] = [
    ("CA", ["كندا", "canada"], "ما اسم هذه الدولة؟"),
    ("SA", ["السعودية", "المملكة العربية السعودية", "saudi arabia"], "ما اسم هذه الدولة؟"),
    ("KW", ["الكويت", "kuwait"], "ما اسم هذه الدولة؟"),
    ("AE", ["الامارات", "الإمارات", "uae"], "ما اسم هذه الدولة؟"),
    ("QA", ["قطر", "qatar"], "ما اسم هذه الدولة؟"),
    ("BH", ["البحرين", "bahrain"], "ما اسم هذه الدولة؟"),
    ("OM", ["عمان", "عُمان", "oman"], "ما اسم هذه الدولة؟"),
    ("EG", ["مصر", "egypt"], "ما اسم هذه الدولة؟"),
    ("JP", ["اليابان", "japan"], "ما اسم هذه الدولة؟"),
    ("BR", ["البرازيل", "brazil"], "ما اسم هذه الدولة؟"),
]

# =========================================================
# معالجة النص العربي (منع الانعكاس المزدوج وفصل الحروف)
# =========================================================
RESHAPER = arabic_reshaper.ArabicReshaper(
    configuration={
        "delete_harakat": False,
        "support_ligatures": True,
    }
)


def ar(text: str) -> str:
    if not text:
        return ""
    try:
        reshaped = RESHAPER.reshape(text)
        return get_display(reshaped)
    except Exception:
        return text


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "assets/fonts/NotoNaskhArabic-Bold.ttf" if bold else "assets/fonts/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf" if bold else "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


# =========================================================
# قاعدة البيانات
# =========================================================
async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                points INTEGER NOT NULL DEFAULT 0,
                wins INTEGER NOT NULL DEFAULT 0,
                games INTEGER NOT NULL DEFAULT 0,
                streak INTEGER NOT NULL DEFAULT 0,
                best_streak INTEGER NOT NULL DEFAULT 0,
                speed_pts INTEGER NOT NULL DEFAULT 0,
                flags_pts INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        await db.commit()


async def add_win(user_id: int, mode: str, pts: int = POINTS_PER_WIN) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
        async with db.execute(
            "SELECT points, wins, games, streak, best_streak, speed_pts, flags_pts FROM users WHERE user_id = ?",
            (user_id,),
        ) as cur:
            row = await cur.fetchone()
        points, wins, games, streak, best_streak, speed_pts, flags_pts = row
        points += pts
        wins += 1
        games += 1
        streak += 1
        best_streak = max(best_streak, streak)
        if mode == "speed":
            speed_pts += pts
        else:
            flags_pts += pts
        await db.execute(
            """
            UPDATE users
            SET points=?, wins=?, games=?, streak=?, best_streak=?, speed_pts=?, flags_pts=?
            WHERE user_id=?
            """,
            (points, wins, games, streak, best_streak, speed_pts, flags_pts, user_id),
        )
        await db.commit()
        return points


async def get_user_stats(user_id: int) -> Tuple[int, int, int, int, int, int, int, int]:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
        async with db.execute(
            "SELECT points, wins, games, streak, best_streak, speed_pts, flags_pts FROM users WHERE user_id = ?",
            (user_id,),
        ) as cur:
            row = await cur.fetchone()
        async with db.execute("SELECT user_id FROM users ORDER BY points DESC, wins DESC") as cur:
            ranked = [r[0] for r in await cur.fetchall()]
    rank = ranked.index(user_id) + 1 if user_id in ranked else 1
    points, wins, games, streak, best_streak, speed_pts, flags_pts = row
    return points, wins, games, streak, best_streak, speed_pts, flags_pts, rank


async def get_top_users(limit: int = 10) -> List[Tuple[int, int, int, int]]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT user_id, points, wins, games FROM users ORDER BY points DESC, wins DESC LIMIT ?",
            (limit,),
        ) as cur:
            return await cur.fetchall()


# =========================================================
# رسم العملة النجمية والبطاقات
# =========================================================
def draw_star_coin(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, color=GOLD) -> None:
    pts = []
    for i in range(12):
        angle = math.radians(i * 30)
        rad = r if i % 2 == 0 else r * 0.52
        pts.append((cx + rad * math.cos(angle), cy + rad * math.sin(angle)))
    draw.polygon(pts, fill=color)


def draw_round_card(
    width: int,
    height: int,
    header: str,
    subtitle: str,
    center_text: str,
    seconds: int,
    flag_img: Optional[Image.Image] = None,
) -> bytes:
    img = Image.new("RGBA", (width, height), CREAM)
    draw = ImageDraw.Draw(img)

    panel_w = int(width * 0.27)
    draw.rectangle([0, 0, panel_w, height], fill=MAROON)
    draw.line([(panel_w, 0), (panel_w, height)], fill=GOLD, width=3)

    cx, cy = panel_w // 2, height // 2
    r_outer = min(panel_w, height) // 3
    draw.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer], outline=GOLD, width=4)
    draw.ellipse(
        [cx - r_outer + 10, cy - r_outer + 10, cx + r_outer - 10, cy + r_outer - 10],
        outline=MAROON_DARK,
        width=6,
    )

    f_num = load_font(54, bold=True)
    f_sec = load_font(22, bold=True)
    num_str = str(seconds)
    bbox_n = draw.textbbox((0, 0), num_str, font=f_num)
    draw.text((cx - (bbox_n[2] - bbox_n[0]) / 2, cy - 42), num_str, font=f_num, fill=WHITE)
    sec_txt = ar("ثانية")
    bbox_s = draw.textbbox((0, 0), sec_txt, font=f_sec)
    draw.text((cx - (bbox_s[2] - bbox_s[0]) / 2, cy + 18), sec_txt, font=f_sec, fill=CREAM)

    area_x = panel_w
    area_w = width - panel_w
    area_cx = area_x + area_w // 2

    f_head = load_font(36, bold=True)
    h_txt = ar(header)
    bbox_h = draw.textbbox((0, 0), h_txt, font=f_head)
    draw.text((area_cx - (bbox_h[2] - bbox_h[0]) / 2, 30), h_txt, font=f_head, fill=MAROON)

    draw.line([(area_x + 55, 58), (area_cx - 110, 58)], fill=GOLD, width=2)
    draw_star_coin(draw, area_cx - 95, 58, 7, GOLD)
    draw.line([(area_cx + 110, 58), (width - 55, 58)], fill=GOLD, width=2)
    draw_star_coin(draw, area_cx + 95, 58, 7, GOLD)

    if flag_img is not None:
        q_txt = ar(center_text)
        f_q = load_font(44, bold=True)
        bbox_q = draw.textbbox((0, 0), q_txt, font=f_q)
        draw.text((area_cx - (bbox_q[2] - bbox_q[0]) / 2, 118), q_txt, font=f_q, fill=MAROON)

        fw, fh = 220, 130
        resized = flag_img.convert("RGBA").resize((fw, fh), Image.Resampling.LANCZOS)
        img.paste(resized, (int(area_cx - fw // 2), 185), resized)
    else:
        w_txt = ar(center_text)
        f_word = load_font(86, bold=True)
        bbox_w = draw.textbbox((0, 0), w_txt, font=f_word)
        draw.text((area_cx - (bbox_w[2] - bbox_w[0]) / 2, height // 2 - 68), w_txt, font=f_word, fill=MAROON)

    sub_y = height - 68
    draw.line([(area_cx - 140, sub_y - 18), (area_cx + 140, sub_y - 18)], fill=GOLD, width=2)
    draw_star_coin(draw, area_cx, sub_y - 18, 7, GOLD)
    sub_txt = ar(subtitle)
    f_sub = load_font(26, bold=False)
    bbox_sub = draw.textbbox((0, 0), sub_txt, font=f_sub)
    draw.text((area_cx - (bbox_sub[2] - bbox_sub[0]) / 2, sub_y - 6), sub_txt, font=f_sub, fill=(110, 88, 65))

    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def build_profile_card(
    username: str,
    avatar_bytes: Optional[bytes],
    stats: Tuple[int, int, int, int, int, int, int, int],
) -> bytes:
    points, wins, games, streak, best_streak, speed_pts, flags_pts, rank = stats
    losses = max(0, games - wins)

    w, h = 1000, 900
    img = Image.new("RGBA", (w, h), BG_DARK)
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle([24, 24, w - 24, h - 24], radius=32, fill=(36, 12, 18), outline=GOLD, width=3)

    f_top = load_font(22, bold=True)
    draw.text((64, 54), "GAMES", font=f_top, fill=GOLD)
    draw.text((w - 250, 54), "GAMES PROFILE", font=f_top, fill=GOLD)
    draw_star_coin(draw, w - 68, 66, 10, GOLD)

    draw.rounded_rectangle([340, 110, w - 64, 260], radius=22, fill=CARD_DARK, outline=(95, 55, 45), width=2)
    draw.text((375, 130), "POINTS", font=load_font(20, bold=True), fill=GOLD)
    draw.text((375, 168), str(points), font=load_font(66, bold=True), fill=CREAM)
    draw.ellipse([w - 180, 142, w - 96, 226], outline=GOLD, width=3)
    draw_star_coin(draw, w - 138, 184, 24, CREAM)

    if avatar_bytes:
        av = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA").resize((140, 140), Image.Resampling.LANCZOS)
        mask = Image.new("L", (140, 140), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, 140, 140], fill=255)
        img.paste(av, (115, 125), mask)
    name_txt = ar(username)
    nb = draw.textbbox((0, 0), name_txt, font=load_font(34, bold=True))
    draw.text((185 - (nb[2] - nb[0]) / 2, 280), name_txt, font=load_font(34, bold=True), fill=WHITE)
    draw.rounded_rectangle([115, 330, 255, 372], radius=18, fill=CARD_DARK, outline=GOLD, width=2)
    draw.text((140, 338), f"RANK #{rank}", font=load_font(20, bold=True), fill=GOLD)

    boxes = [("WINS", wins), ("LOSSES", losses), ("GAMES", games), ("STREAK", streak)]
    bx = 64
    bw = (w - 128 - 45) // 4
    for label, val in boxes:
        draw.rounded_rectangle([bx, 480, bx + bw, 600], radius=18, fill=CARD_DARK, outline=(95, 55, 45), width=2)
        draw.text((bx + 20, 496), label, font=load_font(18, bold=True), fill=GOLD)
        draw.text((bx + 20, 530), str(val), font=load_font(44, bold=True), fill=WHITE)
        bx += bw + 15

    draw.rounded_rectangle([64, 630, w - 64, 830], radius=22, fill=CARD_DARK, outline=(95, 55, 45), width=2)
    rows = [("أسرع", speed_pts), ("أعلام", flags_pts)]
    ry = 675
    max_p = max(1, max(speed_pts, flags_pts))
    for gname, gpts in rows:
        draw.text((w - 210, ry), ar(gname), font=load_font(28, bold=True), fill=WHITE)
        bar_w = int(420 * (gpts / max_p))
        draw.rounded_rectangle([240, ry + 10, 660, ry + 26], radius=8, fill=(28, 12, 16))
        if bar_w > 0:
            draw.rounded_rectangle([240, ry + 10, 240 + bar_w, ry + 26], radius=8, fill=GOLD)
        draw.text((95, ry + 2), f"{gpts} pts", font=load_font(24, bold=True), fill=GOLD)
        ry += 70

    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def build_leaderboard_card(entries: List[Tuple[str, int, int, int]]) -> bytes:
    w, h = 1000, 920
    img = Image.new("RGBA", (w, h), BG_DARK)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([24, 24, w - 24, h - 24], radius=32, fill=(36, 12, 18), outline=GOLD, width=3)

    title = "TOP GAMES"
    tb = draw.textbbox((0, 0), title, font=load_font(56, bold=True))
    draw.text(((w - (tb[2] - tb[0])) / 2, 65), title, font=load_font(56, bold=True), fill=WHITE)

    y = 180
    for idx, (uname, pts, _wins, _games) in enumerate(entries[:10], start=1):
        draw.rounded_rectangle([64, y, w - 64, y + 62], radius=16, fill=CARD_DARK, outline=(95, 55, 45), width=2)
        draw.ellipse([80, y + 12, 128, y + 50], fill=MAROON, outline=GOLD, width=2)
        draw.text((96, y + 17), str(idx), font=load_font(22, bold=True), fill=WHITE)
        draw.text((150, y + 15), ar(uname), font=load_font(28, bold=True), fill=WHITE)
        draw.text((w - 220, y + 17), f"{pts} pts", font=load_font(28, bold=True), fill=GOLD)
        y += 70

    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


# =========================================================
# بوت Discord + Health Server لـ Render
# =========================================================
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)

ACTIVE_ROUNDS: Dict[int, Dict[str, object]] = {}
ROUND_TASKS: Dict[int, asyncio.Task] = {}
HTTP_SESSION: Optional[aiohttp.ClientSession] = None
WEB_RUNNER: Optional[web.AppRunner] = None


async def _round_timer(channel: discord.abc.Messageable, cid: int, timeout: int, answers: Set[str]) -> None:
    try:
        await asyncio.sleep(timeout)
        current = ACTIVE_ROUNDS.get(cid)
        if current and float(current.get("expires", 0)) <= time.monotonic():
            ACTIVE_ROUNDS.pop(cid, None)
            sample = next(iter(answers), "")
            await channel.send(f"انتهى الوقت! الإجابة كانت: **{sample}**")
    except asyncio.CancelledError:
        return
    finally:
        ROUND_TASKS.pop(cid, None)


async def start_round(channel: discord.abc.Messageable, mode: str) -> None:
    cid = channel.id
    if cid in ACTIVE_ROUNDS:
        await channel.send("يوجد جولة جارية حالياً في هذه القناة.")
        return

    if mode == "speed":
        answer = random.choice(SPEED_WORDS)
        card = draw_round_card(900, 360, "أسرع", "أسرع من يكتب", answer, ROUND_TIMEOUT_SPEED)
        answers = {answer.strip().lower()}
        timeout = ROUND_TIMEOUT_SPEED
    else:
        code, names, prompt = random.choice(FLAGS_DATA)
        flag_img = None
        if HTTP_SESSION:
            try:
                async with HTTP_SESSION.get(f"https://flagcdn.com/w320/{code.lower()}.png", timeout=8) as resp:
                    if resp.status == 200:
                        flag_img = Image.open(io.BytesIO(await resp.read()))
            except Exception:
                flag_img = None
        card = draw_round_card(900, 360, "أعلام", "أسرع من يعرف الدولة", prompt, ROUND_TIMEOUT_FLAGS, flag_img=flag_img)
        answers = {n.strip().lower() for n in names}
        timeout = ROUND_TIMEOUT_FLAGS

    ACTIVE_ROUNDS[cid] = {"mode": mode, "answers": answers, "expires": time.monotonic() + timeout}
    await channel.send(file=discord.File(io.BytesIO(card), filename=f"{mode}.png"))
    ROUND_TASKS[cid] = asyncio.create_task(_round_timer(channel, cid, timeout, answers))


@bot.event
async def on_message(message: discord.Message) -> None:
    if message.author.bot:
        return

    content = message.content.strip()
    lower = content.lower()

    rnd = ACTIVE_ROUNDS.get(message.channel.id)
    if rnd and not content.startswith(PREFIX):
        answers: Set[str] = rnd["answers"]  # type: ignore[assignment]
        if lower in answers:
            ACTIVE_ROUNDS.pop(message.channel.id, None)
            task = ROUND_TASKS.pop(message.channel.id, None)
            if task:
                task.cancel()
            pts = await add_win(message.author.id, str(rnd["mode"]), POINTS_PER_WIN)
            await message.reply(f"{message.author.mention} | قام بالإجابة قبل انتهاء الوقت (+{POINTS_PER_WIN} ✦) — المجموع: {pts}")
            return

    cmd = lower[len(PREFIX):] if lower.startswith(PREFIX) else lower
    if cmd in ("اسرع", "أسرع", "speed"):
        await start_round(message.channel, "speed")
        return
    if cmd in ("اعلام", "أعلام", "flags"):
        await start_round(message.channel, "flags")
        return
    if cmd in ("نقاطي", "points"):
        stats = await get_user_stats(message.author.id)
        av_bytes = None
        if HTTP_SESSION:
            try:
                async with HTTP_SESSION.get(message.author.display_avatar.with_size(256).url, timeout=8) as resp:
                    if resp.status == 200:
                        av_bytes = await resp.read()
            except Exception:
                av_bytes = None
        card = build_profile_card(message.author.display_name, av_bytes, stats)
        await message.reply(file=discord.File(io.BytesIO(card), filename="profile.png"))
        return
    if cmd in ("توب", "top"):
        rows = await get_top_users(10)
        entries = []
        for uid, pts, wins, games in rows:
            user = bot.get_user(uid)
            name = user.display_name if user else str(uid)
            entries.append((name, pts, wins, games))
        card = build_leaderboard_card(entries)
        await message.reply(file=discord.File(io.BytesIO(card), filename="top.png"))
        return

    await bot.process_commands(message)


@tasks.loop(minutes=30)
async def auto_post_top_loop() -> None:
    if not TOP_CHANNEL_ID:
        return
    channel = bot.get_channel(TOP_CHANNEL_ID)
    if not isinstance(channel, discord.TextChannel):
        return
    rows = await get_top_users(10)
    entries = []
    for uid, pts, wins, games in rows:
        user = bot.get_user(uid)
        name = user.display_name if user else str(uid)
        entries.append((name, pts, wins, games))
    card = build_leaderboard_card(entries)
    await channel.send(file=discord.File(io.BytesIO(card), filename="top.png"))


async def start_health_server() -> None:
    global WEB_RUNNER
    if WEB_RUNNER is not None:
        return
    app = web.Application()

    async def health(_request: web.Request) -> web.Response:
        return web.Response(text="OK")

    app.router.add_get("/", health)
    app.router.add_get("/health", health)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    WEB_RUNNER = runner
    print(f"Health server listening on 0.0.0.0:{port}")


@bot.event
async def on_ready() -> None:
    global HTTP_SESSION
    await init_db()
    if HTTP_SESSION is None:
        HTTP_SESSION = aiohttp.ClientSession()
    if not auto_post_top_loop.is_running():
        auto_post_top_loop.start()
    print(f"Logged in as {bot.user} | Lucide White SVGs: {len(LUCIDE_WHITE_SVGS)}")


async def runner_main() -> None:
    token = os.getenv("DISCORD_TOKEN") or os.getenv("TOKEN")
    if not token:
        raise RuntimeError("Set DISCORD_TOKEN in your environment variables or .env file.")
    await start_health_server()
    async with bot:
        await bot.start(token)


if __name__ == "__main__":
    asyncio.run(runner_main())
