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
from discord.ext import commands, tasks
from PIL import Image, ImageDraw, ImageFont

TOKEN = os.getenv("DISCORD_TOKEN", "")
PREFIX = "-"
DATA_FILE = "games_data.json"
EMOJI_CACHE_FILE = "app_emojis.json"
TOP_BOARD_FILE = "top_board.json"
LUCIDE_ZIP = os.getenv("LUCIDE_ZIP", "lucide_icons.zip")
ENV_TOP_CHANNEL_ID = os.getenv("TOP_CHANNEL_ID", "").strip()

GAMES_GROUP = [
    "روليت", "ريبلكا", "كراسي", "مافيا", "عجلة", "غميضة", "نرد",
    "سباق", "قنبلة", "لغم", "سلسلة", "الجاسوس", "شفرة", "زر"
]
SPEED_BASE_WORDS = [
    "زان", "كنافة", "بلاتين", "أغنية", "ديسكورد", "برمجة", "شهاب", "تايلور",
    "قملة", "سحابة", "مجرة", "بوصلة", "زمرد", "ياقوت", "عاصفة", "واحة", "منارة",
    "سراب", "أفق", "قافلة", "خزانة", "مخطوطة", "بندقية", "شراع", "مرفأ", "ذروة",
    "فجر", "غسق", "ندى", "صهيل", "رمال", "جبل", "وادي", "نهر", "محيط", "جزيرة",
    "قلعة", "برج", "سيف", "درع", "تاج", "صولجان", "مرآة", "فانوس", "قلم", "دفتر",
    "لوحة", "وتر", "ناي", "عود", "ربابة", "لحن", "قصيدة", "ديوان", "حكاية", "أسطورة"
]
PUZZLE_BASE = [
    ("رياضة تضرب فيها الكرة فوق شبكة بالأيدي في فريقين", "كرة اليد"),
    ("لعبة تدور على لوح بحجارة بيضاء وسوداء", "الداما"),
    ("شيء يكتب ولا يقرأ", "القلم"),
    ("له أسنان ولا يعض", "المشط"),
    ("يسير بلا رجلين ويدخل الأذنين", "الصوت"),
    ("له رقبة وليس له رأس", "الزجاجة"),
    ("أخضر في الأرض وأسود في السوق وأحمر في البيت", "الشاي"),
    ("شيء كلما زاد نقص", "العمر"),
]
CAPITALS_BASE = [
    ("السعودية", "الرياض"), ("الكويت", "الكويت"), ("الإمارات", "أبوظبي"),
    ("قطر", "الدوحة"), ("البحرين", "المنامة"), ("عمان", "مسقط"), ("مصر", "القاهرة"),
    ("الأردن", "عمان"), ("المغرب", "الرباط"), ("تونس", "تونس"), ("الجزائر", "الجزائر"),
    ("العراق", "بغداد"), ("لبنان", "بيروت"), ("اليابان", "طوكيو"), ("فرنسا", "باريس"),
    ("إيطاليا", "روما"), ("إسبانيا", "مدريد"), ("ألمانيا", "برلين"), ("بريطانيا", "لندن"),
]
PAIRS_BASE = [
    ("كتاب", "كتب"), ("قلم", "أقلام"), ("مدينة", "مدن"), ("نجم", "نجوم"),
    ("بحر", "بحار"), ("جبل", "جبال"), ("شجرة", "أشجار"), ("بيت", "بيوت"),
    ("كبير", "صغير"), ("سريع", "بطيء"), ("ليل", "نهار"), ("حار", "بارد"),
    ("فرح", "حزن"), ("قوي", "ضعيف"), ("غني", "فقير"), ("طويل", "قصير"),
]
ANIMALS_BASE = [
    "أسد", "نمر", "فهد", "ذئب", "ثعلب", "غزال", "جمل", "حصان", "صقر", "نسر",
    "دلفين", "حوت", "قرش", "أخطبوط", "تمساح", "سلحفاة", "فيل", "زرافة", "كنغر", "باندا"
]
INTERACTIVE_GAMES = ["ازرار", "متشابهات"]

ICON_MAP = {
    "group": "users",
    "speed": "sparkles",
    "interactive": "clipboard-list",
    "duo": "circle-question-mark",
    "points": "gem",
    "join": "square-arrow-right-exit",
    "leave": "square-arrow-left-exit",
    "rules": "book-open-text",
    "stats": "id-card",
    "shuffle": "shuffle",
    "dice": "dices",
    "party": "party-popper",
    "trophy": "trophy",
    "swords": "swords",
    "flame": "flame",
    "check": "check",
}

INLINE_SVGS: dict[str, str] = {
    "users": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 22v-1a3 3 0 0 0-3-3H5a3 3 0 0 0-3 3v1"/><path d="M22 16v-1a3 3 0 0 0-3-3h-4"/><circle cx="16" cy="5" r="3"/><circle cx="8" cy="11" r="3"/></svg>',
    "sparkles": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z"/><path d="M20 2v4"/><path d="M22 4h-4"/><circle cx="4" cy="20" r="2"/></svg>',
    "clipboard-list": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="8" height="4" x="8" y="2" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11h4"/><path d="M12 16h4"/><path d="M8 11h.01"/><path d="M8 16h.01"/></svg>',
    "circle-question-mark": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M9 9.5a3 2.5 0 0 1 6 0c0 2-2 2-3 3.5"/><path d="M12 17h.01"/></svg>',
    "gem": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.5 3 8 9l4 13 4-13-2.5-6"/><path d="M17 3a2 2 0 0 1 1.6.8l3 4a2 2 0 0 1 .013 2.382l-7.99 10.986a2 2 0 0 1-3.247 0l-7.99-10.986A2 2 0 0 1 2.4 7.8l2.998-3.997A2 2 0 0 1 7 3z"/><path d="M2 9h20"/></svg>',
    "square-arrow-left-exit": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 12H3"/><path d="M3 17.67V19a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v1.33"/><path d="m7 8-4 4 4 4"/></svg>',
    "square-arrow-right-exit": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 12h10"/><path d="m17 16 4-4-4-4"/><path d="M21 6.33V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-1.33"/></svg>',
    "book-open-text": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v16"/><path d="M16 13h2"/><path d="M16 9h2"/><path d="M20.001 19A2 2 0 0 0 22 17V5a2 2 0 0 0-1.999-2L16 3.002A5 5 0 0 0 12 5a5 5 0 0 0-4-2H4a2 2 0 0 0-2 2v12a2 2 0 0 0 1.999 2H8a5 5 0 0 1 4 2 5 5 0 0 1 4-2z"/><path d="M6 13h2"/><path d="M6 9h2"/></svg>',
    "id-card": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 19a4 4 0 0 0-8 0"/><path d="M16 10h2"/><path d="M16 14h2"/><circle cx="9" cy="12" r="3"/><rect x="2" y="5" width="20" height="14" rx="2"/></svg>',
    "shuffle": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m18 14 4 4-4 4"/><path d="m18 2 4 4-4 4"/><path d="M2 18h1.973a4 4 0 0 0 3.3-1.7l5.454-8.6a4 4 0 0 1 3.3-1.7H22"/><path d="M2 6h1.972a4 4 0 0 1 3.6 2.2"/><path d="M22 18h-6.041a4 4 0 0 1-3.3-1.8l-.359-.45"/></svg>',
    "dices": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="12" height="12" x="2" y="10" rx="2" ry="2"/><path d="m17.92 14 3.5-3.5a2.24 2.24 0 0 0 0-3l-5-4.92a2.24 2.24 0 0 0-3 0L10 6"/><path d="M6 18h.01"/><path d="M10 14h.01"/><path d="M15 6h.01"/><path d="M18 9h.01"/></svg>',
    "party-popper": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 2.015a3 3 0 0 1 .836 3.216"/><path d="M14.53 8.849c0-.798.37-1.596 1.755-1.596 1.126 0 1.855-.515 1.855-1.684C18.153 2.948 20.6 2 22 2"/><path d="M15 2h.01"/><path d="M21 16h.01"/><path d="M22 11.764a3 3 0 0 0-4.246.247"/><path d="M22 7h.01"/><path d="M3.828 15.828 8.13 20.13"/><path d="m5.46 11.462 7.001 7"/><path d="M6 3h.01"/><path d="M6.591 8.465a1 1 0 0 1 1.585-.249l7.595 7.454a1 1 0 0 1-.341 1.646l-12.134 4.68A1 1 0 0 1 2 20.713L6.54 8.579z"/></svg>',
    "trophy": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 14.66V17a1 1 0 0 1-1 1 2 2 0 0 0-2 2v2"/><path d="M14 14.66V17a1 1 0 0 0 1 1 2 2 0 0 1 2 2v2"/><path d="M17.916 10H19.5A2.5 2.5 0 0 0 22 7.5V5a1 1 0 0 0-1-1h-3"/><path d="M4 22h16"/><path d="M6 9a6 6 0 0 0 12 0V3a1 1 0 0 0-1-1H7a1 1 0 0 0-1 1z"/><path d="M6.084 10H4.5A2.5 2.5 0 0 1 2 7.5V5a1 1 0 0 1 1-1h3"/></svg>',
    "swords": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m13 19 6-6"/><path d="M14.5 17.5 3.586 6.586A2 2 0 0 1 3 5.172V3h2.172a2 2 0 0 1 1.414.586L17.5 14.5"/><path d="m14.828 6.172 2.586-2.586A2 2 0 0 1 18.828 3H21v2.172a2 2 0 0 1-.586 1.414l-2.586 2.586"/><path d="m16 16 4 4"/><path d="m19 21 2-2"/><path d="m5 14 4 4"/><path d="m5 21-2-2"/><path d="M7.5 16.5 4 20"/></svg>',
    "flame": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3q1 4 4 6.5t3 5.5a1 1 0 0 1-14 0 5 5 0 0 1 1-3 1 1 0 0 0 5 0c0-2-1.5-3-1.5-5q0-2 2.5-4"/></svg>',
    "check": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>',
}

def build_large_banks() -> dict[str, list[tuple[str, str]]]:
    banks: dict[str, list[tuple[str, str]]] = {
        "speed": [], "puzzle": [], "capitals": [], "math": [],
        "reverse": [], "split": [], "merge": [], "pair": [], "animals": []
    }
    for i in range(600):
        w = SPEED_BASE_WORDS[i % len(SPEED_BASE_WORDS)]
        banks["speed"].append((w if i < len(SPEED_BASE_WORDS) else f"{w} {i}", w if i < len(SPEED_BASE_WORDS) else f"{w} {i}"))

        q, a = PUZZLE_BASE[i % len(PUZZLE_BASE)]
        banks["puzzle"].append((q if i < len(PUZZLE_BASE) else f"{q} (رقم {i})", a))

        c, cap = CAPITALS_BASE[i % len(CAPITALS_BASE)]
        banks["capitals"].append((f"عاصمة {c}" if i < len(CAPITALS_BASE) else f"عاصمة {c} #{i}", cap))

        x = (i % 45) + 5
        y = ((i * 3) % 39) + 2
        op = i % 3
        if op == 0:
            banks["math"].append((f"{x} + {y}", str(x + y)))
        elif op == 1:
            banks["math"].append((f"{x + y} - {y}", str(x)))
        else:
            banks["math"].append((f"{(i % 12) + 2} × {(i % 11) + 2}", str(((i % 12) + 2) * ((i % 11) + 2))))

        rev = w[::-1]
        banks["reverse"].append((rev if i < len(SPEED_BASE_WORDS) else f"{rev}-{i}", w))
        banks["split"].append((" ".join(list(w)), w))
        banks["merge"].append((" ".join(list(w)), w))

        src, dst = PAIRS_BASE[i % len(PAIRS_BASE)]
        banks["pair"].append((src if i < len(PAIRS_BASE) else f"{src} ({i})", dst))

        an = ANIMALS_BASE[i % len(ANIMALS_BASE)]
        banks["animals"].append((an if i < len(ANIMALS_BASE) else f"{an} #{i}", an))
    return banks

BANKS = build_large_banks()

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

def award_win(user_id: int, points: int = 1) -> int:
    data = load_json(DATA_FILE, {"users": {}})
    u = ensure_user(data, user_id)
    u["points"] += points
    u["wins"] += 1
    u["games"] += 1
    u["xp"] += points * 3
    save_json(DATA_FILE, data)
    return u["points"]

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
    if icon_name in INLINE_SVGS:
        return INLINE_SVGS[icon_name].encode("utf-8")
    local_path = os.path.join("assets", "svg", f"{icon_name}.svg")
    if os.path.exists(local_path):
        with open(local_path, "rb") as f:
            return f.read()
    if os.path.exists(LUCIDE_ZIP):
        with zipfile.ZipFile(LUCIDE_ZIP, "r") as zf:
            names = set(zf.namelist())
            for cand in (f"svg/{icon_name}.svg", f"{icon_name}.svg", f"icons/{icon_name}.svg"):
                if cand in names:
                    return zf.read(cand)
    return None

def svg_to_png_bytes(icon_name: str, color: str = "#FFFFFF", size: int = 128) -> bytes | None:
    raw = _read_lucide_svg(icon_name)
    if not raw:
        return None
    svg_str = raw.decode("utf-8", errors="ignore")
    svg_str = svg_str.replace("currentColor", color).replace("#f0f0f0", color).replace("#F0F0F0", color)
    try:
        return cairosvg.svg2png(bytestring=svg_str.encode("utf-8"), output_width=size, output_height=size)
    except Exception:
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

def emoji_str(key: str) -> str:
    raw = app_emojis.get(key)
    if raw and ":" in raw:
        name, eid = raw.split(":", 1)
        if eid.isdigit():
            return f"<:{name}:{eid}>"
    return ""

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
                if resp.status == 200:
                    payload = await resp.json()
                    for item in payload.get("items", []):
                        existing[item["name"]] = str(item["id"])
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
                    if cr.status in (200, 201):
                        created = await cr.json()
                        app_emojis[key] = f"{created['name']}:{created['id']}"
            except Exception as e:
                print(f"[Lucide] Upload error {safe_name}: {e}")

    save_json(EMOJI_CACHE_FILE, app_emojis)

def make_round_card(title: str, main_text: str, subtitle: str, seconds: int, progress: float = 0.75, icon_key: str = "speed") -> io.BytesIO:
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

    f_main = get_font(78 if len(main_text) <= 8 else (52 if len(main_text) <= 22 else 36))
    draw.text((mid_x, 196), main_text, fill="#6A0F22", font=f_main, anchor="mm")
    draw.text((mid_x, 336), subtitle, fill="#7A655D", font=get_font(28), anchor="mm")

    icon = get_lucide_pil(icon_key, color="#C59B5F", size=34)
    if icon:
        img.paste(icon, (w - 78, 18), icon)

    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    out.seek(0)
    return out

def make_wheel_card(labels: list[str]) -> io.BytesIO:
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
    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    out.seek(0)
    return out

def make_top_games_card(rows: list[tuple[str, int, int, int, Image.Image | None]]) -> io.BytesIO:
    w, h = 920, 1080
    img = Image.new("RGBA", (w, h), (38, 13, 19, 255))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([18, 18, w - 18, h - 18], radius=32, fill=(54, 17, 25, 255), outline="#8E4E5D", width=2)

    draw.text((w // 2, 76), "TOP GAMES", fill="#F7EFE4", font=get_font(54), anchor="mm")
    trophy = get_lucide_pil("trophy", color="#D6B47C", size=34)
    if trophy:
        img.paste(trophy, (w // 2 - 17, 108), trophy)

    podium = [
        (1, 355, 240, 210, 310),
        (2, 115, 300, 185, 250),
        (3, 620, 310, 185, 240),
    ]
    for rank, x, y, pw, ph in podium:
        entry = rows[rank - 1] if len(rows) >= rank else ("—", 0, 0, 0, None)
        name, pts, wins, games_cnt, av = entry
        draw.rounded_rectangle([x, y, x + pw, y + ph], radius=16, fill="#74162A", outline="#C59B5F", width=2)
        draw.text((x + pw // 2, y + 115), name[:12], fill="#FFFFFF", font=get_font(24), anchor="mm")
        draw.text((x + pw // 2, y + 158), f"{pts} pts", fill="#E7C288", font=get_font(34), anchor="mm")
        draw.text((x + pw // 2, y + 195), f"{wins}W • {games_cnt}G", fill="#DFCBD0", font=get_font(18), anchor="mm")

        av_sz = 104
        ax = x + pw // 2 - av_sz // 2
        ay = y - av_sz - 12
        draw.ellipse([ax - 4, ay - 4, ax + av_sz + 4, ay + av_sz + 4], fill="#D6B47C")
        if av:
            avr = av.resize((av_sz, av_sz))
            mask = Image.new("L", (av_sz, av_sz), 0)
            ImageDraw.Draw(mask).ellipse([0, 0, av_sz, av_sz], fill=255)
            img.paste(avr, (ax, ay), mask)

    start_y = 605
    for idx in range(3, 10):
        ry = start_y + (idx - 3) * 58
        draw.rounded_rectangle([56, ry, w - 56, ry + 48], radius=12, fill="#47131E", outline="#7E3D4B", width=1)
        if idx < len(rows):
            name, pts, wins, games_cnt, av = rows[idx]
            draw.text((88, ry + 24), str(idx + 1), fill="#D6B47C", font=get_font(22), anchor="mm")
            if av:
                avr = av.resize((34, 34))
                mask = Image.new("L", (34, 34), 0)
                ImageDraw.Draw(mask).ellipse([0, 0, 34, 34], fill=255)
                img.paste(avr, (112, ry + 7), mask)
            draw.text((160, ry + 24), name[:22], fill="#FFFFFF", font=get_font(22), anchor="lm")
            draw.text((w - 82, ry + 24), f"{pts} pts", fill="#E7C288", font=get_font(24), anchor="rm")
        else:
            draw.text((88, ry + 24), str(idx + 1), fill="#9A727B", font=get_font(22), anchor="mm")
            draw.text((160, ry + 24), "—", fill="#9A727B", font=get_font(22), anchor="lm")

    draw.text((64, h - 46), "MIAMI • TOP GAMES", fill="#C8A9A2", font=get_font(20), anchor="lm")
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

active_lobbies: dict[int, dict] = {}
active_events: dict[int, dict] = {}

def build_menu_embed(category: str, guild: discord.Guild | None) -> discord.Embed:
    emb = discord.Embed(title="Games", color=0x6A0F22)
    if guild and guild.icon:
        emb.set_thumbnail(url=guild.icon.url)
    emb.set_footer(text="Miami • اختر قائمة")
    if category == "group":
        emb.add_field(name=f"الجماعية ({len(GAMES_GROUP)})", value="\n".join(f"-{g}" for g in GAMES_GROUP), inline=False)
    elif category == "speed":
        items = [
            "اسرع", "تكرار", "مقال", "شعبي", "نادي", "شعار", "فكك", "ادمج", "جمع", "مفرد",
            "ترجمة", "عواصم", "اعلام", "خريطة", "حساب", "رقم", "عكس", "الوان", "اكشف", "ايموجي",
            "دين", "سنة", "رتب", "حرف", "عدد", "مضاد", "لغز", "سؤال", "حيوانات", "لاعب"
        ]
        emb.add_field(name=f"السرعة ({len(items)})", value="\n".join(f"-{x}" for x in items), inline=False)
    elif category == "interactive":
        emb.add_field(name=f"التفاعلية ({len(INTERACTIVE_GAMES)})", value="\n".join(f"-{x}" for x in INTERACTIVE_GAMES), inline=False)
    elif category == "duo":
        emb.add_field(name="الثنائية (2)", value="-اكس @شخص\n-حجرة @شخص", inline=False)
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
        await interaction.response.edit_message(embed=build_menu_embed(self.values[0], interaction.guild), view=MenuView(interaction.guild))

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

class RPSView(discord.ui.View):
    def __init__(self, p1: int, p2: int):
        super().__init__(timeout=20)
        self.p1, self.p2 = p1, p2
        self.picks: dict[int, str] = {}

    async def _pick(self, interaction: discord.Interaction, choice: str):
        if interaction.user.id not in (self.p1, self.p2):
            return await interaction.response.send_message("هذه المباراة ليست لك.", ephemeral=True)
        self.picks[interaction.user.id] = choice
        await interaction.response.send_message(f"تم اختيارك: {choice}", ephemeral=True)
        if len(self.picks) == 2:
            self.stop()

    @discord.ui.button(label="حجرة", style=discord.ButtonStyle.secondary)
    async def rock(self, i: discord.Interaction, b: discord.ui.Button):
        await self._pick(i, "حجرة")

    @discord.ui.button(label="ورقة", style=discord.ButtonStyle.secondary)
    async def paper(self, i: discord.Interaction, b: discord.ui.Button):
        await self._pick(i, "ورقة")

    @discord.ui.button(label="مقص", style=discord.ButtonStyle.secondary)
    async def scissors(self, i: discord.Interaction, b: discord.ui.Button):
        await self._pick(i, "مقص")

async def build_top_board_payload():
    data = load_json(DATA_FILE, {"users": {}})
    ranked = sorted(data["users"].items(), key=lambda x: x[1].get("points", 0), reverse=True)[:10]
    rows = []
    async with aiohttp.ClientSession() as session:
        for uid, st in ranked:
            user = bot.get_user(int(uid)) or await bot.fetch_user(int(uid))
            name = user.display_name if user else uid
            av_img = None
            if user:
                try:
                    async with session.get(user.display_avatar.with_size(128).url) as resp:
                        if resp.status == 200:
                            av_img = Image.open(io.BytesIO(await resp.read())).convert("RGBA")
                except Exception:
                    av_img = None
            rows.append((name, st.get("points", 0), st.get("wins", 0), st.get("games", 0), av_img))
    card = make_top_games_card(rows)
    return card

async def refresh_top_channel():
    cfg = load_json(TOP_BOARD_FILE, {})
    ch_id = cfg.get("channel_id") or (int(ENV_TOP_CHANNEL_ID) if ENV_TOP_CHANNEL_ID.isdigit() else None)
    if not ch_id:
        return
    channel = bot.get_channel(int(ch_id))
    if not isinstance(channel, discord.TextChannel):
        return
    card = await build_top_board_payload()
    file = discord.File(card, filename="top_games.png")
    content = "سيتم التحديث خلال **5 minutes**"
    msg_id = cfg.get("message_id")
    if msg_id:
        try:
            msg = await channel.fetch_message(int(msg_id))
            await msg.edit(content=content, attachments=[file])
            return
        except Exception:
            pass
    sent = await channel.send(content=content, file=file)
    cfg["channel_id"] = int(ch_id)
    cfg["message_id"] = sent.id
    save_json(TOP_BOARD_FILE, cfg)

@tasks.loop(minutes=5)
async def top_board_loop():
    await refresh_top_channel()

@bot.event
async def on_ready():
    global health_started, emojis_synced
    if not health_started:
        health_started = True
        await start_health_server()
    if not emojis_synced:
        emojis_synced = True
        await sync_application_emojis(bot)
        if not top_board_loop.is_running():
            top_board_loop.start()
        await refresh_top_channel()
    print(f"Logged in as {bot.user}")

@bot.command(name="تعيين_توب")
@commands.has_permissions(manage_guild=True)
async def cmd_set_top(ctx: commands.Context, channel: discord.TextChannel | None = None):
    target = channel or ctx.channel
    cfg = load_json(TOP_BOARD_FILE, {})
    cfg["channel_id"] = target.id
    cfg.pop("message_id", None)
    save_json(TOP_BOARD_FILE, cfg)
    await refresh_top_channel()
    await ctx.reply(f"{emoji_str('check')} تم ربط لوحة التوب في {target.mention} وتتحدث كل 5 دقائق.")

@bot.command(name="توب")
async def cmd_top(ctx: commands.Context):
    card = await build_top_board_payload()
    await ctx.reply(file=discord.File(card, filename="top_games.png"))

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

async def run_text_round(ctx: commands.Context, title: str, prompt: str, answer: str, subtitle: str, seconds: int, icon_key: str):
    card = make_round_card(title, prompt, subtitle, seconds, 0.78, icon_key)
    board_msg = await ctx.send(file=discord.File(card, filename="round.png"))
    try:
        msg = await bot.wait_for(
            "message",
            timeout=float(seconds),
            check=lambda m: m.channel.id == ctx.channel.id and not m.author.bot and m.content.strip() == answer,
        )
        pts = award_win(msg.author.id, 1)
        party = emoji_str("party")
        try:
            pe = emoji_for("party", ctx.guild)
            if pe:
                await msg.add_reaction(pe)
        except Exception:
            pass
        await board_msg.reply(f"{party} | {msg.author.mention} قام بالإجابة قبل انتهاء الوقت (+1 نقطة • المجموع: {pts})")
    except asyncio.TimeoutError:
        await ctx.send(f"انتهى الوقت — الإجابة الصحيحة: **{answer}**")

@bot.command(name="اسرع", aliases=["تكرار", "مقال", "شعبي", "نادي", "شعار", "ايموجي", "دين", "سنة", "رتب", "حرف", "عدد", "لاعب"])
async def cmd_speed_bank(ctx: commands.Context):
    q, a = random.choice(BANKS["speed"])
    await run_text_round(ctx, ctx.invoked_with or "أسرع", q, a, "أسرع من يكتب", 12, "speed")

@bot.command(name="لغز", aliases=["سؤال", "اكشف"])
async def cmd_puzzle_bank(ctx: commands.Context):
    q, a = random.choice(BANKS["puzzle"])
    await run_text_round(ctx, "لغز", q, a, "أسرع من يحل اللغز", 25, "rules")

@bot.command(name="عواصم", aliases=["اعلام", "خريطة", "ترجمة"])
async def cmd_capitals_bank(ctx: commands.Context):
    q, a = random.choice(BANKS["capitals"])
    await run_text_round(ctx, ctx.invoked_with or "عواصم", q, a, "أسرع إجابة", 15, "speed")

@bot.command(name="حساب")
async def cmd_math_bank(ctx: commands.Context):
    q, a = random.choice(BANKS["math"])
    await run_text_round(ctx, "حساب", q, a, "أسرع ناتج", 15, "speed")

@bot.command(name="عكس")
async def cmd_reverse_bank(ctx: commands.Context):
    q, a = random.choice(BANKS["reverse"])
    await run_text_round(ctx, "عكس", q, a, "اعكس الكلمة", 15, "shuffle")

@bot.command(name="فكك")
async def cmd_split_bank(ctx: commands.Context):
    q, a = random.choice(BANKS["split"])
    await run_text_round(ctx, "فكك", q, a, "ادمج الحروف", 15, "speed")

@bot.command(name="ادمج")
async def cmd_merge_bank(ctx: commands.Context):
    q, a = random.choice(BANKS["merge"])
    await run_text_round(ctx, "ادمج", q, a, "اكتب الكلمة كاملة", 15, "speed")

@bot.command(name="جمع", aliases=["مفرد", "مضاد", "الوان"])
async def cmd_pair_bank(ctx: commands.Context):
    q, a = random.choice(BANKS["pair"])
    await run_text_round(ctx, ctx.invoked_with or "جمع", q, a, "أسرع إجابة", 15, "speed")

@bot.command(name="حيوانات")
async def cmd_animals_bank(ctx: commands.Context):
    q, a = random.choice(BANKS["animals"])
    await run_text_round(ctx, "حيوانات", q, a, "أسرع من يكتب", 12, "speed")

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
            await ctx.send(f"تم طرد <@{kicked}> لعدم الاختيار.")
        await asyncio.sleep(2)
    winner_id = players[0]
    pts = award_win(winner_id, 5)
    await ctx.send(f"{emoji_str('party')} | الفائز في الروليت: <@{winner_id}> (+5 نقاط • المجموع: {pts})")

@bot.command(name="ريبلكا", aliases=["كراسي", "مافيا", "عجلة", "غميضة", "نرد", "سباق", "قنبلة", "لغم", "سلسلة", "الجاسوس", "شفرة", "زر"])
async def cmd_group_lobby(ctx: commands.Context):
    game = ctx.invoked_with or "جماعية"
    cid = ctx.channel.id
    active_lobbies[cid] = {"players": [ctx.author.id]}
    icon_k = "flame" if game in ("لغم", "قنبلة") else ("dice" if game == "نرد" else "group")
    card = make_round_card(game, game, "اضغط على زر دخول للانضمام إلى اللعبة", 15, 0.72, icon_k)
    await ctx.send(f"عدد اللاعبين 1/25\nستبدأ اللعبة خلال: 15 ثانية", file=discord.File(card, filename="group.png"), view=LobbyView(cid, game, ctx.guild))
    await asyncio.sleep(12)
    players = active_lobbies.get(cid, {}).get("players", [ctx.author.id])
    if len(players) < 2:
        return await ctx.send(f"لم يكتمل العدد الكافي لبدء {game}.")
    winner_id = random.choice(players)
    pts = award_win(winner_id, 3)
    await ctx.send(f"{emoji_str('party')} | الفائز في **{game}**: <@{winner_id}> (+3 نقاط • المجموع: {pts})")

@bot.command(name="حجرة", aliases=["اكس"])
async def cmd_duo(ctx: commands.Context, opponent: discord.Member):
    if opponent.bot or opponent.id == ctx.author.id:
        return await ctx.reply("اختر لاعباً صحيحاً.")
    view = RPSView(ctx.author.id, opponent.id)
    card = make_round_card(ctx.invoked_with or "ثنائية", "VS", f"{ctx.author.display_name} ضد {opponent.display_name}", 20, 0.8, "swords")
    await ctx.send(f"{ctx.author.mention} ضد {opponent.mention} — اختر خلال 20 ثانية", file=discord.File(card, filename="duo.png"), view=view)
    await view.wait()
    if len(view.picks) < 2:
        return await ctx.send("انتهى الوقت ولم يكتمل الاختيار.")
    p1c, p2c = view.picks[ctx.author.id], view.picks[opponent.id]
    beats = {"حجرة": "مقص", "مقص": "ورقة", "ورقة": "حجرة"}
    if p1c == p2c:
        await ctx.send(f"تعادل! كلاهما اختار **{p1c}**.")
    elif beats[p1c] == p2c:
        pts = award_win(ctx.author.id, 2)
        await ctx.send(f"{emoji_str('party')} | فاز {ctx.author.mention} ({p1c} ضد {p2c}) (+2 نقاط • المجموع: {pts})")
    else:
        pts = award_win(opponent.id, 2)
        await ctx.send(f"{emoji_str('party')} | فاز {opponent.mention} ({p2c} ضد {p1c}) (+2 نقاط • المجموع: {pts})")

if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError("ضع DISCORD_TOKEN في متغيرات البيئة.")
    bot.run(TOKEN)
