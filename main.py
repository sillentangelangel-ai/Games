import asyncio
import base64
import io
import json
import math
import os
import random
import time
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
EMOJI_PREFIX = "lgw_"

GAMES_GROUP = [
    "روليت", "ريبلكا", "كراسي", "مافيا", "عجلة", "غميضة", "نرد",
    "سباق", "قنبلة", "لغم", "سلسلة", "الجاسوس", "شفرة", "زر"
]

SPEED_WORDS_BASE = [
    "زان", "كنافة", "بلاتين", "أغنية", "ديسكورد", "برمجة", "شهاب", "تايلور",
    "سحابة", "مجرة", "بوصلة", "زمرد", "ياقوت", "عاصفة", "واحة", "منارة",
    "سراب", "أفق", "قافلة", "خزانة", "مخطوطة", "شراع", "مرفأ", "ذروة",
    "فجر", "غسق", "ندى", "صهيل", "رمال", "جبل", "وادي", "نهر", "محيط",
    "جزيرة", "قلعة", "برج", "سيف", "درع", "تاج", "مرآة", "فانوس", "قلم",
    "دفتر", "لوحة", "وتر", "ناي", "عود", "لحن", "قصيدة", "ديوان", "حكاية",
    "أسطورة", "بركان", "زلزال", "شفق", "شلال", "ينبوع", "غابة", "صحراء",
    "كوكب", "نيزك", "قمر", "شمس", "نجم", "رعد", "برق", "مطر", "ثلج", "صقيع",
    "عنبر", "مسك", "لؤلؤ", "مرجان", "صدفة", "موجة", "سفينة", "قارب", "شحن", "ولاء"
]

EMOJI_CHALLENGES = [
    ("🔥", "🔥"), ("⚡", "⚡"), ("🎯", "🎯"), ("💎", "💎"), ("👑", "👑"),
    ("🚀", "🚀"), ("🌙", "🌙"), ("❄️", "❄️"), ("🎲", "🎲"), ("🏆", "🏆"),
    ("🧩", "🧩"), ("🛡️", "🛡️"), ("🎭", "🎭"), ("🌊", "🌊"), ("🍀", "🍀"),
]

LOGOS_BANK = [
    ("بينتريست", "P", "#C8232C"),
    ("ديسكورد", "D", "#5865F2"),
    ("يوتيوب", "▶", "#FF0000"),
    ("سبوتيفاي", "S", "#1DB954"),
    ("نتفليكس", "N", "#E50914"),
    ("تيك توك", "♪", "#111111"),
    ("سناب شات", "👻", "#E6C200"),
    ("أبل", "", "#333333"),
]

MAPS_BANK = [
    ("كوبا", "cuba"),
    ("السعودية", "sa"),
    ("مصر", "eg"),
    ("اليابان", "jp"),
    ("إيطاليا", "it"),
    ("البرازيل", "br"),
]

FLAGS_BANK: list[tuple[str, dict]] = [
    ("السعودية", {"type": "solid_emblem", "bg": "g", "emblem": "sword"}),
    ("قطر", {"type": "nordic_like", "bg": "m", "side": "w"}),
    ("الكويت", {"type": "chevron", "colors": ["g", "w", "r"], "tip": "k"}),
    ("فلسطين", {"type": "chevron", "colors": ["k", "w", "g"], "tip": "r"}),
    ("الأردن", {"type": "chevron", "colors": ["k", "w", "g"], "tip": "r"}),
    ("الإمارات", {"type": "chevron", "colors": ["g", "w", "k"], "tip": "r"}),
    ("مصر", {"type": "h_stripes", "colors": ["r", "w", "k"], "emblem": "gold"}),
    ("العراق", {"type": "h_stripes", "colors": ["r", "w", "k"], "emblem": "g"}),
    ("سوريا", {"type": "h_stripes", "colors": ["r", "w", "k"], "emblem": "g"}),
    ("اليمن", {"type": "h_stripes", "colors": ["r", "w", "k"]}),
    ("ليبيا", {"type": "h_stripes", "colors": ["r", "k", "g"]}),
    ("لبنان", {"type": "h_stripes", "colors": ["r", "w", "r"], "emblem": "g"}),
    ("عمان", {"type": "h_stripes", "colors": ["w", "r", "g"], "tip": "r"}),
    ("البحرين", {"type": "serrated", "bg": "r"}),
    ("المغرب", {"type": "solid_emblem", "bg": "r", "emblem": "star_g"}),
    ("تونس", {"type": "solid_emblem", "bg": "r", "emblem": "crescent_w"}),
    ("الجزائر", {"type": "v_split_emblem", "left": "g", "right": "w", "emblem": "crescent_r"}),
    ("اليابان", {"type": "japan"}),
    ("فرنسا", {"type": "v_stripes", "colors": ["b", "w", "r"]}),
    ("إيطاليا", {"type": "v_stripes", "colors": ["g", "w", "r"]}),
    ("ألمانيا", {"type": "h_stripes", "colors": ["k", "r", "y"]}),
    ("إسبانيا", {"type": "h_stripes_ratio", "colors": ["r", "y", "r"], "ratios": [0.25, 0.5, 0.25]}),
    ("البرازيل", {"type": "brazil"}),
    ("تركيا", {"type": "solid_emblem", "bg": "r", "emblem": "crescent_w"}),
    ("السويد", {"type": "nordic", "bg": "b", "cross": "y"}),
    ("النرويج", {"type": "nordic", "bg": "r", "cross": "b"}),
    ("سويسرا", {"type": "swiss"}),
    ("كندا", {"type": "canada"}),
    ("الأرجنتين", {"type": "h_stripes", "colors": ["lb", "w", "lb"], "emblem": "y"}),
    ("هولندا", {"type": "h_stripes", "colors": ["r", "w", "b"]}),
    ("بلجيكا", {"type": "v_stripes", "colors": ["k", "y", "r"]}),
    ("أوكرانيا", {"type": "h_stripes_ratio", "colors": ["b", "y"], "ratios": [0.5, 0.5]}),
    ("روسيا", {"type": "h_stripes", "colors": ["w", "b", "r"]}),
    ("الهند", {"type": "h_stripes", "colors": ["o", "w", "g"], "emblem": "b"}),
    ("الصين", {"type": "solid_emblem", "bg": "r", "emblem": "star_y"}),
    ("كوريا الجنوبية", {"type": "solid_emblem", "bg": "w", "emblem": "korea"}),
    ("أستراليا", {"type": "solid_emblem", "bg": "b", "emblem": "star_w"}),
    ("البرتغال", {"type": "v_split_emblem", "left": "g", "right": "r", "emblem": "y"}),
    ("بولندا", {"type": "h_stripes_ratio", "colors": ["w", "r"], "ratios": [0.5, 0.5]}),
    ("المكسيك", {"type": "v_stripes", "colors": ["g", "w", "r"], "emblem": "m"}),
    ("إيرلندا", {"type": "v_stripes", "colors": ["g", "w", "o"]}),
]

ALL_FLAGS = FLAGS_BANK

ANIMALS_HINTS = [
    ("حيوان يحب أكل الجزر", "أرنب"),
    ("أنا حيوان أنام نهاراً وأطير ليلاً وأتعلق بسقف الكهف", "خفاش"),
    ("ملك الغابة", "أسد"),
    ("سفينة الصحراء", "جمل"),
    ("أسرع حيوان بري", "فهد"),
    ("أطول حيوان بري", "زرافة"),
    ("أضخم حيوان بحري", "حوت"),
    ("طائر جارح حاد البصر", "صقر"),
    ("حيوان بحري ذكي جداً", "دلفين"),
    ("حيوان يغير لونه للتمويه", "حرباء"),
    ("حيوان له ثمانية أذرع", "أخطبوط"),
    ("حيوان قطبي يسبح ببراعة ولا يطير", "بطريق"),
    ("حيوان يحمل صغاره في كيس", "كنغر"),
    ("حيوان يأكل الخيزران فقط", "باندا"),
    ("أبطأ حيوان ثديي", "كسلان"),
]

PUZZLES_BASE = [
    ("سبعة أيام", "أسبوع"),
    ("رياضة تضرب فيها الكرة فوق شبكة بالأيدي في فريقين", "كرة اليد"),
    ("لعبة تدور على لوح بحجارة بيضاء وسوداء", "الداما"),
    ("شيء يكتب ولا يقرأ", "القلم"),
    ("له أسنان ولا يعض", "المشط"),
    ("يسير بلا رجلين ويدخل الأذنين", "الصوت"),
    ("له رقبة وليس له رأس", "الزجاجة"),
    ("شيء كلما زاد نقص", "العمر"),
    ("بيت بلا أبواب ولا نوافذ", "بيت الشعر"),
    ("يرى كل شيء وليس له عيون", "المرآة"),
    ("له أوراق وما هو بنبات", "الكتاب"),
    ("ينبض بلا قلب", "الساعة"),
    ("يملأ الغرفة ولا يشغل حيزاً", "الضوء"),
]

CAPITALS_BASE = [
    ("السعودية", "الرياض"), ("الكويت", "الكويت"), ("الإمارات", "أبوظبي"),
    ("قطر", "الدوحة"), ("البحرين", "المنامة"), ("عمان", "مسقط"),
    ("مصر", "القاهرة"), ("الأردن", "عمان"), ("المغرب", "الرباط"),
    ("تونس", "تونس"), ("الجزائر", "الجزائر"), ("العراق", "بغداد"),
    ("لبنان", "بيروت"), ("اليابان", "طوكيو"), ("فرنسا", "باريس"),
    ("إيطاليا", "روما"), ("إسبانيا", "مدريد"), ("ألمانيا", "برلين"),
    ("بريطانيا", "لندن"), ("تركيا", "أنقرة"), ("البرازيل", "برازيليا"),
    ("كندا", "أوتاوا"), ("السنغال", "داكار"), ("كوبا", "هافانا"),
]

CLUBS_BASE = [
    ("نادي إيطالي من مدينة بيرغامو", "أتالانتا"),
    ("نادي إسباني يلقب بالنادي الملكي", "ريال مدريد"),
    ("نادي إنجليزي ملعبه أنفيلد", "ليفربول"),
    ("نادي ألماني بافاري", "بايرن ميونخ"),
    ("نادي إيطالي يلقب بالسيدة العجوز", "يوفنتوس"),
    ("نادي سعودي يلقب بالزعيم", "الهلال"),
    ("نادي سعودي يلقب بالعميد", "الاتحاد"),
]

PLAYERS_BASE = [
    ("لاعب أرجنتيني مهاجم، هدف الدقيقة 93 الذي منح الدوري", "أغويرو"),
    ("أسطورة برتغالية صاحب الرقم 7", "رونالدو"),
    ("نجم أرجنتيني بطل كأس العالم 2022", "ميسي"),
    ("جناح مصري في ليفربول", "محمد صلاح"),
    ("مهاجم فرنسي سريع انتقل لريال مدريد", "مبابي"),
]

RELIGION_BASE = [
    ("كم عدد آيات سورة الإخلاص؟", "4"),
    ("ما اسم السورة التي تعدل ثلث القرآن؟", "الإخلاص"),
    ("كم عدد ركعات صلاة الفجر؟", "2"),
    ("ما اسم أول صلاة فرضت على النبي؟", "الظهر"),
]

TRANSLATE_BASE = [
    ("new", "جديد"), ("book", "كتاب"), ("sun", "شمس"), ("moon", "قمر"),
    ("fire", "نار"), ("water", "ماء"), ("star", "نجم"), ("dream", "حلم"),
]

PLURALS_BASE = [
    ("حجر", "أحجار"), ("كتاب", "كتب"), ("قلم", "أقلام"), ("مدينة", "مدن"),
    ("نجم", "نجوم"), ("بحر", "بحار"), ("جبل", "جبال"), ("شجرة", "أشجار"),
]

SINGULARS_BASE = [
    ("حدائق", "حديقة"), ("مدارس", "مدرسة"), ("نجوم", "نجم"), ("أقلام", "قلم"),
    ("كتب", "كتاب"), ("بحار", "بحر"), ("جبال", "جبل"), ("أشجار", "شجرة"),
]

ANTONYMS_BASE = [
    ("كبير", "صغير"), ("سريع", "بطيء"), ("ليل", "نهار"), ("حار", "بارد"),
    ("فرح", "حزن"), ("قوي", "ضعيف"), ("غني", "فقير"), ("طويل", "قصير"),
]

PROVERBS_BASE = [
    ("الأقربون أولى ...", "بالمعروف"),
    ("من جد ...", "وجد"),
    ("العقل السليم في الجسم ...", "السليم"),
    ("خير الكلام ما قل ...", "ودل"),
]

REPLICA_CHALLENGES = [
    ("نبات", "ل", ["لوز", "ليمون", "لبلاب", "لفت"]),
    ("حيوان", "ف", ["فهد", "فيل", "فأر", "فقمة"]),
    ("مدينة", "د", ["دمشق", "دبي", "الدوحة", "دكار"]),
    ("جماد", "ق", ["قلم", "قفل", "قارب", "قفص"]),
    ("فاكهة", "ت", ["تفاح", "تين", "تمر", "توت"]),
]

INTERACTIVE_GAMES = ["ازرار", "متشابهات"]

ICON_MAP = {
    "interactive": "clipboard-list",
    "group": "users",
    "speed": "sparkles",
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
    "ban": "ban",
    "pause": "pause",
    "frown": "face-slightly-frowning",
}

INLINE_SVGS: dict[str, str] = {
    "clipboard-list": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="8" height="4" x="8" y="2" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11h4"/><path d="M12 16h4"/><path d="M8 11h.01"/><path d="M8 16h.01"/></svg>',
    "users": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 22v-1a3 3 0 0 0-3-3H5a3 3 0 0 0-3 3v1"/><path d="M22 16v-1a3 3 0 0 0-3-3h-4"/><circle cx="16" cy="5" r="3"/><circle cx="8" cy="11" r="3"/></svg>',
    "sparkles": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z"/><path d="M20 2v4"/><path d="M22 4h-4"/><circle cx="4" cy="20" r="2"/></svg>',
    "circle-question-mark": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M9 9.5a3 2.5 0 0 1 6 0c0 2-2 2-3 3.5"/><path d="M12 17h.01"/></svg>',
    "gem": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.5 3 8 9l4 13 4-13-2.5-6"/><path d="M17 3a2 2 0 0 1 1.6.8l3 4a2 2 0 0 1 .013 2.382l-7.99 10.986a2 2 0 0 1-3.247 0l-7.99-10.986A2 2 0 0 1 2.4 7.8l2.998-3.997A2 2 0 0 1 7 3z"/><path d="M2 9h20"/></svg>',
    "square-arrow-left-exit": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 12H3"/><path d="M3 17.67V19a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v1.33"/><path d="m7 8-4 4 4 4"/></svg>',
    "square-arrow-right-exit": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 12h10"/><path d="m17 16 4-4-4-4"/><path d="M21 6.33V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-1.33"/></svg>',
    "book-open-text": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v16"/><path d="M16 13h2"/><path d="M16 9h2"/><path d="M20.001 19A2 2 0 0 0 22 17V5a2 2 0 0 0-1.999-2L16 3.002A5 5 0 0 0 12 5a5 5 0 0 0-4-2H4a2 2 0 0 0-2 2v12a2 2 0 0 0 1.999 2H8a5 5 0 0 1 4 2 5 5 0 0 1 4-2z"/><path d="M6 13h2"/><path d="M6 9h2"/></svg>',
    "id-card": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 19a4 4 0 0 0-8 0"/><path d="M16 10h2"/><path d="M16 14h2"/><circle cx="9" cy="12" r="3"/><rect x="2" y="5" width="20" height="14" rx="2"/></svg>',
    "shuffle": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m18 14 4 4-4 4"/><path d="m18 2 4 4-4 4"/><path d="M2 18h1.973a4 4 0 0 0 3.3-1.7l5.454-8.6a4 4 0 0 1 3.3-1.7H22"/><path d="M2 6h1.972a4 4 0 0 1 3.6 2.2"/><path d="M22 18h-6.041a4 4 0 0 1-3.3-1.8l-.359-.45"/></svg>',
    "dices": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="12" height="12" x="2" y="10" rx="2" ry="2"/><path d="m17.92 14 3.5-3.5a2.24 2.24 0 0 0 0-3l-5-4.92a2.24 2.24 0 0 0-3 0L10 6"/><path d="M6 18h.01"/><path d="M10 14h.01"/><path d="M15 6h.01"/><path d="M18 9h.01"/></svg>',
    "party-popper": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 2.015a3 3 0 0 1 .836 3.216"/><path d="M14.53 8.849c0-.798.37-1.596 1.755-1.596 1.126 0 1.855-.515 1.855-1.684C18.153 2.948 20.6 2 22 2"/><path d="M15 2h.01"/><path d="M21 16h.01"/><path d="M22 11.764a3 3 0 0 0-4.246.247"/><path d="M22 7h.01"/><path d="M3.828 15.828 8.13 20.13"/><path d="m5.46 11.462 7.001 7"/><path d="M6 3h.01"/><path d="M6.591 8.465a1 1 0 0 1 1.585-.249l7.595 7.454a1 1 0 0 1-.341 1.646l-12.134 4.68A1 1 0 0 1 2 20.713L6.54 8.579z"/></svg>',
    "trophy": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 14.66V17a1 1 0 0 1-1 1 2 2 0 0 0-2 2v2"/><path d="M14 14.66V17a1 1 0 0 0 1 1 2 2 0 0 1 2 2v2"/><path d="M17.916 10H19.5A2.5 2.5 0 0 0 22 7.5V5a1 1 0 0 0-1-1h-3"/><path d="M4 22h16"/><path d="M6 9a6 6 0 0 0 12 0V3a1 1 0 0 0-1-1H7a1 1 0 0 0-1 1z"/><path d="M6.084 10H4.5A2.5 2.5 0 0 1 2 7.5V5a1 1 0 0 1 1-1h3"/></svg>',
    "swords": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m13 19 6-6"/><path d="M14.5 17.5 3.586 6.586A2 2 0 0 1 3 5.172V3h2.172a2 2 0 0 1 1.414.586L17.5 14.5"/><path d="m14.828 6.172 2.586-2.586A2 2 0 0 1 18.828 3H21v2.172a2 2 0 0 1-.586 1.414l-2.586 2.586"/><path d="m16 16 4 4"/><path d="m19 21 2-2"/><path d="m5 14 4 4"/><path d="m5 21-2-2"/><path d="M7.5 16.5 4 20"/></svg>',
    "flame": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3q1 4 4 6.5t3 5.5a1 1 0 0 1-14 0 5 5 0 0 1 1-3 1 1 0 0 0 5 0c0-2-1.5-3-1.5-5q0-2 2.5-4"/></svg>',
    "check": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>',
    "ban": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M4.929 4.929 19.07 19.071"/></svg>',
    "pause": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="14" y="3" width="5" height="18" rx="1"/><rect x="5" y="3" width="5" height="18" rx="1"/></svg>',
    "face-slightly-frowning": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F5F5F5" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 10V9"/><path d="M9 10V9"/><path d="M9 16a5 5 0 0 1 6 0"/><circle cx="12" cy="12" r="10"/></svg>',
}

COLOR_MAP = {
    "g": "#167C3E",
    "m": "#7A152B",
    "b": "#1D4ED8",
    "lb": "#60A5FA",
    "w": "#FFFFFF",
    "k": "#18181B",
    "r": "#C81E1E",
    "y": "#EAB308",
    "o": "#EA580C",
    "gold": "#C59B5F",
}

def sanitize_label(text: str) -> str:
    return (text or "").replace("miami", "").replace("Miami", "").replace("MIAMI", "").strip()

def build_banks() -> dict[str, list[tuple[str, str]]]:
    banks: dict[str, list[tuple[str, str]]] = {
        "speed": [(w, w) for w in SPEED_WORDS_BASE],
        "repeat": [(f"{w} {w} {w}", f"{w} {w} {w}") for w in SPEED_WORDS_BASE],
        "article": [
            ("يتدرب اللاعب بحماس نهاية الأسبوع", "يتدرب اللاعب بحماس نهاية الأسبوع"),
            ("تتألق النجوم في سماء الليل الصافية", "تتألق النجوم في سماء الليل الصافية"),
            ("العمل الجماعي يصنع الفارق الحقيقي", "العمل الجماعي يصنع الفارق الحقيقي"),
        ],
        "puzzle": list(PUZZLES_BASE),
        "capitals": list(CAPITALS_BASE),
        "clubs": list(CLUBS_BASE),
        "players": list(PLAYERS_BASE),
        "religion": list(RELIGION_BASE),
        "translate": list(TRANSLATE_BASE),
        "plural": list(PLURALS_BASE),
        "singular": list(SINGULARS_BASE),
        "antonym": list(ANTONYMS_BASE),
        "animals": list(ANIMALS_HINTS),
        "proverb": list(PROVERBS_BASE),
        "split": [(w, " ".join(list(w))) for w in SPEED_WORDS_BASE if len(w) <= 7],
        "merge": [(" ".join(list(w)), w) for w in SPEED_WORDS_BASE if len(w) <= 7],
        "reverse": [(w[::-1], w) for w in SPEED_WORDS_BASE],
        "math": [], "number": [], "letter": [], "count": [], "year": [], "order": [],
    }
    for a in range(5, 65):
        for b in range(2, 13):
            banks["math"].append((f"{a} + {b}", str(a + b)))
            if a > b:
                banks["math"].append((f"{a} - {b}", str(a - b)))
    for n in range(100, 620):
        banks["number"].append((str(n), str(n)))
    letters = list("أبتثجحخدذرزسشصضطظعغفقكلمنهوي")
    for ch in letters:
        banks["letter"].append((f"حرف يبدأ به: {ch}", ch))
        cnt = sum(1 for w in SPEED_WORDS_BASE if w.startswith(ch))
        banks["count"].append((f"كم كلمة تبدأ بحرف {ch} في القائمة؟", str(cnt)))
    for y in range(1950, 2027):
        banks["year"].append((f"سنة {y}", str(y)))
    for w in SPEED_WORDS_BASE:
        chars = list(w)
        shuffled = chars[:]
        random.Random(w).shuffle(shuffled)
        banks["order"].append((" - ".join(shuffled), w))
    return banks

BANKS = build_banks()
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
        data["users"][uid] = {"points": 0, "wins": 0, "losses": 0, "games": 0, "xp": 0, "by_game": {}}
    data["users"][uid].setdefault("by_game", {})
    return data["users"][uid]

def award_win(user_id: int, points: int = 1, game_name: str = "أسرع") -> int:
    data = load_json(DATA_FILE, {"users": {}})
    u = ensure_user(data, user_id)
    u["points"] += points
    u["wins"] += 1
    u["games"] += 1
    u["xp"] += points * 10
    u["by_game"][game_name] = u["by_game"].get(game_name, 0) + points
    save_json(DATA_FILE, data)
    return u["points"]

def get_font(size: int):
    for p in (
        "assets/fonts/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "arial.ttf",
    ):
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

def svg_to_png_bytes(icon_name: str, color: str = "#F5F5F5", size: int = 128) -> bytes | None:
    raw = _read_lucide_svg(icon_name)
    if not raw:
        return None
    svg_str = (
        raw.decode("utf-8", errors="ignore")
        .replace("currentColor", color)
        .replace("#f0f0f0", color)
        .replace("#F0F0F0", color)
        .replace("#FFFFFF", color)
        .replace("#ffffff", color)
    )
    try:
        return cairosvg.svg2png(bytestring=svg_str.encode("utf-8"), output_width=size, output_height=size)
    except Exception:
        return None

def get_lucide_pil(key_or_name: str, color: str = "#F5F5F5", size: int = 44) -> Image.Image | None:
    png = svg_to_png_bytes(ICON_MAP.get(key_or_name, key_or_name), color=color, size=size)
    return Image.open(io.BytesIO(png)).convert("RGBA") if png else None

def emoji_for(key: str, guild: discord.Guild | None = None) -> discord.PartialEmoji | None:
    raw = app_emojis.get(key)
    if raw and ":" in raw:
        name, eid = raw.split(":", 1)
        if eid.isdigit():
            return discord.PartialEmoji(name=name, id=int(eid))
    if guild:
        wanted = f"{EMOJI_PREFIX}{key.replace('-', '_')}"
        for ge in guild.emojis:
            if ge.name == wanted:
                return discord.PartialEmoji(name=ge.name, id=ge.id, animated=ge.animated)
    return None

def emoji_str(key: str, fallback: str = "") -> str:
    raw = app_emojis.get(key)
    if raw and ":" in raw:
        name, eid = raw.split(":", 1)
        if eid.isdigit():
            return f"<:{name}:{eid}>"
    return fallback

async def sync_application_emojis(bot: commands.Bot) -> None:
    global app_emojis
    if not bot.application_id or not TOKEN:
        return
    headers = {"Authorization": f"Bot {TOKEN}"}
    base_url = f"https://discord.com/api/v10/applications/{bot.application_id}/emojis"
    async with aiohttp.ClientSession() as session:
        existing: dict[str, str] = {}
        try:
            async with session.get(base_url, headers=headers) as resp:
                if resp.status == 200:
                    payload = await resp.json()
                    existing = {item["name"]: str(item["id"]) for item in payload.get("items", [])}
        except Exception:
            pass
        for key, svg_name in ICON_MAP.items():
            safe_name = f"{EMOJI_PREFIX}{key.replace('-', '_')}"[:32]
            if safe_name in existing:
                app_emojis[key] = f"{safe_name}:{existing[safe_name]}"
                continue
            png_bytes = svg_to_png_bytes(svg_name, color="#F5F5F5", size=128)
            if not png_bytes:
                continue
            b64 = base64.b64encode(png_bytes).decode("ascii")
            try:
                async with session.post(base_url, headers=headers, json={"name": safe_name, "image": f"data:image/png;base64,{b64}"}) as cr:
                    if cr.status in (200, 201):
                        created = await cr.json()
                        app_emojis[key] = f"{created['name']}:{created['id']}"
            except Exception:
                pass
    save_json(EMOJI_CACHE_FILE, app_emojis)

def _draw_card_header_lines(draw: ImageDraw.Draw, mid_x: int, y: int, title: str):
    draw.text((mid_x, y), sanitize_label(title), fill="#6A0F22", font=get_font(38), anchor="mm")
    draw.line([(mid_x - 260, y), (mid_x - 95, y)], fill="#C59B5F", width=2)
    draw.ellipse([mid_x - 98, y - 6, mid_x - 86, y + 6], fill="#C59B5F")
    draw.line([(mid_x + 95, y), (mid_x + 260, y)], fill="#C59B5F", width=2)
    draw.ellipse([mid_x + 86, y - 6, mid_x + 98, y + 6], fill="#C59B5F")

def _draw_flag_artwork(draw: ImageDraw.Draw, x0: int, y0: int, fw: int, fh: int, spec: dict):
    x1, y1 = x0 + fw, y0 + fh
    ftype = spec.get("type", "h_stripes")
    draw.rounded_rectangle([x0, y0, x1, y1], radius=14, fill="#FFFFFF", outline="#C8B9A6", width=2)

    if ftype == "h_stripes":
        cols = spec.get("colors", ["r", "w", "k"])
        sh = fh / len(cols)
        for i, c in enumerate(cols):
            draw.rectangle([x0, y0 + int(i * sh), x1, y0 + int((i + 1) * sh)], fill=COLOR_MAP.get(c, "#6A0F22"))
        if spec.get("tip"):
            draw.polygon([(x0, y0), (x0 + int(fw * 0.28), (y0 + y1) // 2), (x0, y1)], fill=COLOR_MAP.get(spec["tip"], "#C81E1E"))
        emb = spec.get("emblem")
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        if emb == "gold":
            draw.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill="#C59B5F")
        elif emb == "g":
            draw.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill="#167C3E")
        elif emb == "y":
            draw.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill="#EAB308")
        elif emb == "b":
            draw.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], outline="#1D4ED8", width=4)
        elif emb == "m":
            draw.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill="#7A152B")

    elif ftype == "h_stripes_ratio":
        cols = spec.get("colors", ["w", "r"])
        ratios = spec.get("ratios", [0.5, 0.5])
        cur_y = y0
        for c, r in zip(cols, ratios):
            nh = int(fh * r)
            draw.rectangle([x0, cur_y, x1, cur_y + nh], fill=COLOR_MAP.get(c, "#6A0F22"))
            cur_y += nh

    elif ftype == "v_stripes":
        cols = spec.get("colors", ["g", "w", "r"])
        sw = fw / len(cols)
        for i, c in enumerate(cols):
            draw.rectangle([x0 + int(i * sw), y0, x0 + int((i + 1) * sw), y1], fill=COLOR_MAP.get(c, "#6A0F22"))
        if spec.get("emblem") == "m":
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            draw.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill="#7A152B")

    elif ftype == "v_split_emblem":
        mid = x0 + int(fw * 0.4)
        draw.rectangle([x0, y0, mid, y1], fill=COLOR_MAP.get(spec.get("left", "g"), "#167C3E"))
        draw.rectangle([mid, y0, x1, y1], fill=COLOR_MAP.get(spec.get("right", "r"), "#C81E1E"))
        cy = (y0 + y1) // 2
        emb = spec.get("emblem")
        if emb == "crescent_r":
            draw.ellipse([mid - 26, cy - 26, mid + 26, cy + 26], outline="#C81E1E", width=6)
        elif emb == "y":
            draw.ellipse([mid - 26, cy - 26, mid + 26, cy + 26], fill="#EAB308")

    elif ftype == "chevron":
        cols = spec.get("colors", ["k", "w", "g"])
        sh = fh / len(cols)
        for i, c in enumerate(cols):
            draw.rectangle([x0, y0 + int(i * sh), x1, y0 + int((i + 1) * sh)], fill=COLOR_MAP.get(c, "#FFFFFF"))
        draw.polygon([(x0, y0), (x0 + int(fw * 0.42), (y0 + y1) // 2), (x0, y1)], fill=COLOR_MAP.get(spec.get("tip", "r"), "#C81E1E"))

    elif ftype == "nordic":
        bg = COLOR_MAP.get(spec.get("bg", "b"), "#1D4ED8")
        cr = COLOR_MAP.get(spec.get("cross", "y"), "#EAB308")
        draw.rectangle([x0, y0, x1, y1], fill=bg)
        cx_bar = x0 + int(fw * 0.34)
        cy_bar = y0 + int(fh * 0.5)
        draw.rectangle([cx_bar - 16, y0, cx_bar + 16, y1], fill=cr)
        draw.rectangle([x0, cy_bar - 16, x1, cy_bar + 16], fill=cr)

    elif ftype == "nordic_like":
        draw.rectangle([x0, y0, x1, y1], fill=COLOR_MAP.get(spec.get("bg", "m"), "#7A152B"))
        draw.rectangle([x0, y0, x0 + int(fw * 0.28), y1], fill="#FFFFFF")

    elif ftype == "serrated":
        draw.rectangle([x0, y0, x1, y1], fill="#C81E1E")
        step = fh // 5
        for i in range(5):
            yy = y0 + i * step
            draw.polygon([(x0, yy), (x0 + 46, yy + step // 2), (x0, yy + step)], fill="#FFFFFF")

    elif ftype == "japan":
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        draw.ellipse([cx - 42, cy - 42, cx + 42, cy + 42], fill="#C81E1E")

    elif ftype == "swiss":
        draw.rectangle([x0, y0, x1, y1], fill="#C81E1E")
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        draw.rectangle([cx - 14, cy - 48, cx + 14, cy + 48], fill="#FFFFFF")
        draw.rectangle([cx - 48, cy - 14, cx + 48, cy + 14], fill="#FFFFFF")

    elif ftype == "canada":
        sw = fw // 4
        draw.rectangle([x0, y0, x0 + sw, y1], fill="#C81E1E")
        draw.rectangle([x1 - sw, y0, x1, y1], fill="#C81E1E")
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        draw.polygon([(cx, cy - 40), (cx + 34, cy + 12), (cx, cy + 36), (cx - 34, cy + 12)], fill="#C81E1E")

    elif ftype == "brazil":
        draw.rectangle([x0, y0, x1, y1], fill="#167C3E")
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        draw.polygon([(cx, y0 + 18), (x1 - 24, cy), (cx, y1 - 18), (x0 + 24, cy)], fill="#EAB308")
        draw.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], fill="#1D4ED8")

    elif ftype == "solid_emblem":
        bg = COLOR_MAP.get(spec.get("bg", "r"), "#C81E1E")
        draw.rectangle([x0, y0, x1, y1], fill=bg)
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        emb = spec.get("emblem")
        if emb == "sword":
            draw.line([(cx - 56, cy + 20), (cx + 56, cy + 20)], fill="#FFFFFF", width=8)
            draw.text((cx, cy - 12), "لا إله إلا الله", fill="#FFFFFF", font=get_font(22), anchor="mm")
        elif emb == "star_g":
            draw.polygon([(cx, cy - 36), (cx + 22, cy + 28), (cx - 36, cy - 12), (cx + 36, cy - 12), (cx - 22, cy + 28)], outline="#167C3E", width=5)
        elif emb == "crescent_w":
            draw.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], outline="#FFFFFF", width=8)
        elif emb == "star_y":
            draw.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill="#EAB308")
        elif emb == "korea":
            draw.pieslice([cx - 36, cy - 36, cx + 36, cy + 36], start=180, end=360, fill="#C81E1E")
            draw.pieslice([cx - 36, cy - 36, cx + 36, cy + 36], start=0, end=180, fill="#1D4ED8")
        elif emb == "star_w":
            draw.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill="#FFFFFF")

    draw.rounded_rectangle([x0, y0, x1, y1], radius=14, outline="#C8B9A6", width=2)

def make_round_card(
    title: str,
    main_text: str,
    subtitle: str,
    seconds: int,
    icon_key: str = "speed",
    kind: str = "text",
    payload: object = None,
) -> io.BytesIO:
    w, h = 1040, 420
    img = Image.new("RGBA", (w, h), (249, 245, 238, 255))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([2, 2, w - 3, h - 3], radius=36, outline="#C8B9A6", width=2)
    panel_w = 280
    draw.rounded_rectangle([0, 0, panel_w, h], radius=36, fill="#6A0F22")
    draw.rectangle([panel_w - 36, 0, panel_w, h], fill="#6A0F22")

    cx, cy = 140, 210
    if kind == "lobby_roulette":
        draw.ellipse([cx - 88, cy - 88, cx + 88, cy + 88], fill="#861B33", outline="#C59B5F", width=3)
        for i in range(8):
            st = -90 + i * 45
            draw.pieslice([cx - 64, cy - 64, cx + 64, cy + 64], start=st, end=st + 45, fill="#D8BE94" if i % 2 == 0 else "#F5EFE6")
        draw.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill="#6A0F22")
        draw.polygon([(cx, cy - 86), (cx - 14, cy - 58), (cx + 14, cy - 58)], fill="#FFFFFF")
    elif kind == "lobby_replica":
        draw.rounded_rectangle([cx - 72, cy - 72, cx + 72, cy + 72], radius=24, fill="#861B33")
        draw.rounded_rectangle([cx - 48, cy - 48, cx + 48, cy - 18], radius=8, fill="#C59B5F")
        for r in range(2):
            for c in range(3):
                draw.rounded_rectangle([cx - 48 + c * 34, cy - 8 + r * 30, cx - 20 + c * 34, cy + 18 + r * 30], radius=5, fill="#F5EFE6")
    else:
        draw.ellipse([cx - 88, cy - 88, cx + 88, cy + 88], outline="#9D5C69", width=2)
        draw.arc([cx - 74, cy - 74, cx + 74, cy + 74], start=-90, end=205, fill="#D6B47C", width=9)
        draw.text((cx, cy - 16), str(seconds), fill="#FFFFFF", font=get_font(58), anchor="mm")
        draw.text((cx, cy + 36), "ثانية", fill="#F2E4E7", font=get_font(24), anchor="mm")

    draw.line([(panel_w, 0), (panel_w, h)], fill="#C59B5F", width=3)
    mid_x = panel_w + (w - panel_w) // 2
    _draw_card_header_lines(draw, mid_x, 62, title)

    if kind == "logo" and isinstance(payload, tuple):
        sym, col = payload
        draw.ellipse([mid_x - 62, 128, mid_x + 62, 252], fill=col)
        draw.text((mid_x, 190), sym, fill="#FFFFFF", font=get_font(62), anchor="mm")
    elif kind == "flag" and isinstance(payload, dict):
        _draw_flag_artwork(draw, mid_x - 135, 120, 270, 158, payload)
    elif kind == "map":
        draw.text((mid_x, 140), "ما اسم هذه الدولة؟", fill="#6A0F22", font=get_font(38), anchor="mm")
        draw.polygon([(mid_x - 160, 225), (mid_x - 60, 195), (mid_x + 40, 215), (mid_x + 150, 250), (mid_x + 90, 275), (mid_x - 20, 240)], fill="#6A0F22")
    elif kind == "replica_letter" and isinstance(payload, tuple):
        cat, letter = payload
        draw.text((mid_x, 132), cat, fill="#6A0F22", font=get_font(54), anchor="mm")
        draw.text((mid_x, 196), "يبدأ بحرف", fill="#5E4D47", font=get_font(30), anchor="mm")
        draw.rounded_rectangle([mid_x - 42, 224, mid_x + 42, 294], radius=18, fill="#C59B5F")
        draw.text((mid_x, 259), letter, fill="#FFFFFF", font=get_font(46), anchor="mm")
    else:
        clean_main = sanitize_label(main_text)
        if clean_main:
            f_main = get_font(86 if len(clean_main) <= 8 else (50 if len(clean_main) <= 26 else 36))
            lines = []
            words = clean_main.split()
            cur = ""
            for wrd in words:
                test = f"{cur} {wrd}".strip()
                if len(test) <= 28:
                    cur = test
                else:
                    lines.append(cur)
                    cur = wrd
            if cur:
                lines.append(cur)
            start_y = 212 - (len(lines) - 1) * 26
            for i, ln in enumerate(lines[:3]):
                draw.text((mid_x, start_y + i * 52), ln, fill="#6A0F22", font=f_main, anchor="mm")

    draw.line([(mid_x - 140, 326), (mid_x + 140, 326)], fill="#C59B5F", width=2)
    draw.ellipse([mid_x - 6, 320, mid_x + 6, 332], fill="#C59B5F")
    draw.text((mid_x, 366), sanitize_label(subtitle), fill="#7A655D", font=get_font(30), anchor="mm")

    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    out.seek(0)
    return out

def make_winner_card(avatar_img: Image.Image | None, display_name: str, game_name: str) -> io.BytesIO:
    w, h = 900, 620
    img = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)
    cx, cy = w // 2, 265
    for ang in range(0, 360, 12):
        r1 = math.radians(ang)
        r2 = math.radians(ang + 6)
        pts = [(cx, cy), (cx + math.cos(r1) * 460, cy + math.sin(r1) * 460), (cx + math.cos(r2) * 460, cy + math.sin(r2) * 460)]
        draw.polygon(pts, fill="#FBF3E4" if (ang // 12) % 2 == 0 else "#F5E5C7")
    rng = random.Random(display_name + game_name)
    for _ in range(42):
        px = rng.randint(40, w - 40)
        py = rng.randint(40, h - 40)
        col = rng.choice(["#C59B5F", "#7A152B", "#E6C992", "#D4A359"])
        draw.ellipse([px - 4, py - 4, px + 4, py + 4], fill=col)

    r_av = 148
    draw.ellipse([cx - r_av - 16, cy - r_av - 16, cx + r_av + 16, cy + r_av + 16], outline="#D4B079", width=8)
    draw.ellipse([cx - r_av - 4, cy - r_av - 4, cx + r_av + 4, cy + r_av + 4], outline="#C59B5F", width=4)
    if avatar_img:
        av = avatar_img.resize((r_av * 2, r_av * 2))
        mask = Image.new("L", (r_av * 2, r_av * 2), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, r_av * 2, r_av * 2], fill=255)
        img.paste(av, (cx - r_av, cy - r_av), mask)

    draw.text((cx, 456), display_name[:20], fill="#1A1A1A", font=get_font(44), anchor="mm")
    draw.rounded_rectangle([cx - 210, 504, cx + 210, 574], radius=35, fill="#7A152B")
    draw.text((cx, 539), f"الفائز في {game_name}", fill="#FFFFFF", font=get_font(34), anchor="mm")

    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    out.seek(0)
    return out

def make_wheel_card(labels: list[str], center_avatar: Image.Image | None = None) -> io.BytesIO:
    size = 760
    img = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)
    cx, cy, r = size // 2, size // 2, 330
    draw.ellipse([cx - r - 24, cy - r - 24, cx + r + 24, cy + r + 24], fill="#7A152B", outline="#C59B5F", width=6)
    palette = ["#D8BE94", "#7A152B", "#F6F1E8"]
    n = max(1, len(labels))
    step = 360.0 / n
    for i, lbl in enumerate(labels):
        start = -90 + i * step
        col = palette[i % len(palette)]
        draw.pieslice([cx - r, cy - r, cx + r, cy + r], start=start, end=start + step, fill=col, outline="#7A152B", width=3)
        ang = math.radians(start + step / 2)
        txt_col = "#FFFFFF" if col == "#7A152B" else "#1D0C10"
        draw.text((cx + math.cos(ang) * (r * 0.64), cy + math.sin(ang) * (r * 0.64)), lbl[:12], fill=txt_col, font=get_font(26), anchor="mm")
    draw.polygon([(cx, cy - r - 48), (cx - 32, cy - r + 14), (cx + 32, cy - r + 14)], fill="#FFFFFF", outline="#7A152B", width=4)
    cr = 78
    draw.ellipse([cx - cr - 6, cy - cr - 6, cx + cr + 6, cy + cr + 6], fill="#FFFFFF", outline="#7A152B", width=5)
    if center_avatar:
        av = center_avatar.resize((cr * 2, cr * 2))
        mask = Image.new("L", (cr * 2, cr * 2), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, cr * 2, cr * 2], fill=255)
        img.paste(av, (cx - cr, cy - cr), mask)
    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    out.seek(0)
    return out

def make_profile_card(user_name: str, avatar_img: Image.Image | None, stats: dict) -> io.BytesIO:
    w, h = 1040, 960
    img = Image.new("RGBA", (w, h), (22, 10, 13, 255))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([14, 14, w - 14, h - 14], radius=34, fill=(36, 14, 20, 255), outline="#8C5A3C", width=3)
    draw.text((54, 48), "◆  GAMES", fill="#E7C288", font=get_font(24), anchor="lm")
    draw.text((w - 54, 48), "GAMES PROFILE  ◆", fill="#E7C288", font=get_font(24), anchor="rm")

    ax, ay, ar = 175, 225, 86
    draw.polygon([(ax, ay - ar - 12), (ax + ar + 12, ay - 44), (ax + ar + 12, ay + 44), (ax, ay + ar + 12), (ax - ar - 12, ay + 44), (ax - ar - 12, ay - 44)], fill="#C59B5F")
    if avatar_img:
        av = avatar_img.resize((ar * 2, ar * 2))
        mask = Image.new("L", (ar * 2, ar * 2), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, ar * 2, ar * 2], fill=255)
        img.paste(av, (ax - ar, ay - ar), mask)
    draw.text((ax, ay + ar + 36), user_name[:16], fill="#FFFFFF", font=get_font(34), anchor="mm")

    pts = stats.get("points", 0)
    wins = stats.get("wins", 0)
    losses = stats.get("losses", 0)
    games_cnt = stats.get("games", 0)
    xp = stats.get("xp", 0)

    draw.rounded_rectangle([320, 105, w - 54, 265], radius=22, fill=(56, 20, 29, 255), outline="#7C4B38", width=2)
    draw.text((354, 140), "POINTS", fill="#C9A87C", font=get_font(22), anchor="lm")
    draw.text((354, 212), str(pts), fill="#E7C288", font=get_font(68), anchor="lm")

    draw.rounded_rectangle([320, 282, w - 54, 395], radius=22, fill=(56, 20, 29, 255), outline="#7C4B38", width=2)
    draw.text((460, 314), "WIN STREAK", fill="#C9A87C", font=get_font(20), anchor="mm")
    draw.text((460, 358), "1", fill="#FFFFFF", font=get_font(36), anchor="mm")
    draw.line([(650, 302), (650, 376)], fill="#7C4B38", width=2)
    draw.text((810, 358), str(max(1, wins)), fill="#FFFFFF", font=get_font(36), anchor="mm")

    boxes = [("WINS", wins), ("LOSSES", losses), ("GAMES", games_cnt), ("ACHIEVEMENTS", f"{min(9, wins)}/9")]
    bw = (w - 108 - 54) // 4
    for i, (lbl, val) in enumerate(boxes):
        bx = 54 + i * (bw + 18)
        draw.rounded_rectangle([bx, 420, bx + bw, 540], radius=18, fill=(56, 20, 29, 255), outline="#7C4B38", width=2)
        draw.text((bx + bw // 2, 452), lbl, fill="#C9A87C", font=get_font(18), anchor="mm")
        draw.text((bx + bw // 2, 504), str(val), fill="#FFFFFF", font=get_font(36), anchor="mm")

    draw.rounded_rectangle([54, 565, w - 54, 795], radius=22, fill=(48, 17, 25, 255), outline="#7C4B38", width=2)
    draw.text((84, 598), "TOP GAMES", fill="#C9A87C", font=get_font(22), anchor="lm")
    by_game = stats.get("by_game", {})
    top_games = sorted(by_game.items(), key=lambda x: x[1], reverse=True)[:3]
    while len(top_games) < 3:
        top_games.append(("—", 0))
    max_g = max(1, top_games[0][1])
    for i, (gname, gpts) in enumerate(top_games):
        gy = 646 + i * 48
        draw.text((92, gy + 12), f"{i+1}  {gname}", fill="#FFFFFF", font=get_font(24), anchor="lm")
        bar_x0, bar_x1 = 270, w - 190
        draw.rounded_rectangle([bar_x0, gy + 4, bar_x1, gy + 22], radius=9, fill=(28, 11, 15, 255))
        fill_w = max(18, int((bar_x1 - bar_x0) * (gpts / max_g))) if gpts > 0 else 18
        draw.rounded_rectangle([bar_x0, gy + 4, bar_x0 + fill_w, gy + 22], radius=9, fill="#D4B079")
        draw.text((w - 84, gy + 12), f"{gpts} pts", fill="#E7C288", font=get_font(24), anchor="rm")

    draw.rounded_rectangle([54, 818, w - 54, 922], radius=22, fill=(48, 17, 25, 255), outline="#7C4B38", width=2)
    lvl = max(1, xp // 500 + 1)
    prog = (xp % 500) / 500.0
    draw.text((84, 850), f"LEVEL {lvl}", fill="#C9A87C", font=get_font(20), anchor="lm")
    draw.text((w // 2, 850), f"{xp} / 500 XP", fill="#FFFFFF", font=get_font(20), anchor="mm")
    draw.rounded_rectangle([84, 882, w - 84, 900], radius=9, fill=(28, 11, 15, 255))
    draw.rounded_rectangle([84, 882, 84 + max(20, int((w - 168) * prog)), 900], radius=9, fill="#D4B079")

    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    out.seek(0)
    return out

def _hex_polygon(cx: float, cy: float, radius: float) -> list[tuple[float, float]]:
    return [
        (cx + radius * math.cos(math.radians(-90 + i * 60)), cy + radius * math.sin(math.radians(-90 + i * 60)))
        for i in range(6)
    ]

def _paste_hex_avatar(
    base: Image.Image,
    avatar_img: Image.Image | None,
    cx: int,
    cy: int,
    radius: int,
    rank_label: str | None = None,
) -> None:
    draw = ImageDraw.Draw(base)
    outer = _hex_polygon(cx, cy, radius + 10)
    inner = _hex_polygon(cx, cy, radius + 2)
    draw.polygon(outer, fill="#5A1A26", outline="#C59B5F")
    draw.polygon(inner, fill="#2A0E15", outline="#E0BE86")

    if avatar_img:
        sz = radius * 2
        av = avatar_img.resize((sz, sz))
        mask = Image.new("L", (sz, sz), 0)
        m_draw = ImageDraw.Draw(mask)
        hex_pts = [(x - (cx - radius), y - (cy - radius)) for x, y in _hex_polygon(cx, cy, radius)]
        m_draw.polygon(hex_pts, fill=255)
        base.paste(av, (cx - radius, cy - radius), mask)

    if rank_label:
        bx, by = cx + int(radius * 0.72), cy - int(radius * 0.62)
        badge = _hex_polygon(bx, by, 22)
        draw.polygon(badge, fill="#4E1622", outline="#E0BE86")
        draw.text((bx, by), rank_label, fill="#FFFFFF", font=get_font(20), anchor="mm")

def make_top_games_card(rows: list[tuple[str, int, int, int, Image.Image | None]]) -> io.BytesIO:
    w, h = 920, 1080
    img = Image.new("RGBA", (w, h), (27, 10, 14, 255))
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle([12, 12, w - 12, h - 12], radius=34, fill=(38, 12, 18, 255), outline="#5E2934", width=2)
    for k in range(8):
        offset = k * 55
        draw.arc([-220 + offset, 120, 620 + offset, 980], start=290, end=75, fill=(56, 18, 27, 255), width=2)

    draw.ellipse([48, 52, 64, 68], fill="#D6B47C")
    draw.text((76, 60), "GAMES", fill="#EFE6D8", font=get_font(20), anchor="lm")
    draw.text((w - 76, 60), "LEADERBOARD", fill="#EFE6D8", font=get_font(20), anchor="rm")
    draw.ellipse([w - 64, 52, w - 48, 68], fill="#D6B47C")

    draw.text((w // 2, 126), "TOP GAMES", fill="#FFFFFF", font=get_font(58), anchor="mm")
    draw.line([(w // 2 - 135, 178), (w // 2 - 24, 178)], fill="#C59B5F", width=2)
    draw.polygon(_hex_polygon(w // 2, 178, 9), fill="#D6B47C")
    draw.line([(w // 2 + 24, 178), (w // 2 + 135, 178)], fill="#C59B5F", width=2)

    podium_specs = [
        (2, 64, 386, 224, 240, 218, 286, 56),
        (1, 326, 336, 268, 290, 460, 232, 66),
        (3, 632, 404, 224, 222, 744, 304, 56),
    ]
    for rank, px, py, pw, ph, hx, hy, hr in podium_specs:
        name, pts, wins, games_cnt, av = rows[rank - 1] if len(rows) >= rank else ("—", 0, 0, 0, None)
        draw.polygon(
            [(px, py + 24), (px + pw // 2, py), (px + pw, py + 24), (px + pw, py + ph), (px, py + ph)],
            fill="#6E1528",
            outline="#C59B5F",
        )
        draw.polygon(
            [(px + 14, py + 34), (px + pw // 2, py + 15), (px + pw - 14, py + 34), (px + pw - 14, py + ph - 12), (px + 14, py + ph - 12)],
            outline="#9D4A58",
        )
        _paste_hex_avatar(img, av, hx, hy, hr, rank_label=str(rank))

        name_y = py + (92 if rank == 1 else 74)
        pts_y = name_y + (58 if rank == 1 else 46)
        stat_y = py + ph - 26

        draw.text((px + pw // 2, name_y), sanitize_label(name)[:18], fill="#FFFFFF", font=get_font(28 if rank == 1 else 23), anchor="mm")
        pts_txt = f"{pts:,}"
        draw.text((px + pw // 2 - 14, pts_y), pts_txt, fill="#FFFFFF", font=get_font(44 if rank == 1 else 34), anchor="mm")
        pts_bbox = draw.textbbox((px + pw // 2 - 14, pts_y), pts_txt, font=get_font(44 if rank == 1 else 34), anchor="mm")
        draw.text((pts_bbox[2] + 6, pts_y + 8), "pts", fill="#D6B47C", font=get_font(18), anchor="lm")
        draw.text((px + pw // 2, stat_y), f"{wins} WINS  •  {games_cnt} GAMES", fill="#E7D4D8", font=get_font(16), anchor="mm")

    for idx in range(3, 10):
        ry = 656 + (idx - 3) * 52
        draw.rounded_rectangle([54, ry, w - 54, ry + 44], radius=22, fill=(58, 17, 26, 255), outline="#873D4A", width=1)

        rank_hex = _hex_polygon(80, ry + 22, 15)
        draw.polygon(rank_hex, fill="#74162A", outline="#D6B47C")
        draw.text((80, ry + 22), str(idx + 1), fill="#FFFFFF", font=get_font(16), anchor="mm")

        if idx < len(rows):
            name, pts, wins, games_cnt, av = rows[idx]
            if av:
                avr = av.resize((34, 34))
                mask = Image.new("L", (34, 34), 0)
                ImageDraw.Draw(mask).ellipse([0, 0, 34, 34], fill=255)
                img.paste(avr, (106, ry + 5), mask)
            draw.text((152, ry + 15), sanitize_label(name)[:24], fill="#FFFFFF", font=get_font(20), anchor="lm")
            draw.text((152, ry + 34), f"{wins} WINS  •  {games_cnt} GAMES", fill="#C8AEB4", font=get_font(13), anchor="lm")

            pts_str = f"{pts:,}"
            draw.text((w - 102, ry + 22), pts_str, fill="#FFFFFF", font=get_font(26), anchor="rm")
            draw.text((w - 72, ry + 26), "pts", fill="#D6B47C", font=get_font(15), anchor="mm")
        else:
            draw.text((152, ry + 22), "—", fill="#9A727B", font=get_font(20), anchor="lm")

    upd_str = time.strftime("UPDATED %d %b %Y • %H:%M", time.gmtime())
    draw.text((w - 54, h - 34), upd_str.upper(), fill="#A88A90", font=get_font(16), anchor="rm")

    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    out.seek(0)
    return out

async def start_health_server():
    app = web.Application()
    app.router.add_get("/", lambda _r: web.Response(text="OK"))
    app.router.add_get("/health", lambda _r: web.Response(text="OK"))
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", "10000"))).start()

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix=PREFIX, intents=intents)

active_rooms: dict[int, dict] = {}

def claim_room(channel_id: int, host_id: int, game: str) -> bool:
    if channel_id in active_rooms:
        return False
    active_rooms[channel_id] = {"host_id": host_id, "game": game, "players": [], "cancelled": False}
    return True

def release_room(channel_id: int) -> None:
    active_rooms.pop(channel_id, None)

def build_menu_embed(category: str, guild: discord.Guild | None) -> discord.Embed:
    emb = discord.Embed(title="Games", color=0x6A0F22)
    if guild and guild.icon:
        emb.set_thumbnail(url=guild.icon.url)
    if category == "interactive":
        emb.add_field(name=f"التفاعلية ({len(INTERACTIVE_GAMES)})", value="\n".join(f"-{x}" for x in INTERACTIVE_GAMES), inline=False)
    elif category == "group":
        emb.add_field(name=f"الجماعية ({len(GAMES_GROUP)})", value="\n".join(f"-{g}" for g in GAMES_GROUP), inline=False)
    elif category == "speed":
        items = [
            "اسرع", "تكرار", "مقال", "شعبي", "نادي", "شعار", "فكك", "ادمج", "جمع", "مفرد",
            "ترجمة", "عواصم", "اعلام", "خريطة", "حساب", "رقم", "عكس", "الوان", "اكشف", "ايموجي",
            "دين", "سنة", "رتب", "حرف", "عدد", "مضاد", "لغز", "سؤال", "حيوانات", "لاعب"
        ]
        emb.add_field(name=f"السرعة ({len(items)})", value="\n".join(f"-{x}" for x in items), inline=False)
    elif category == "duo":
        emb.add_field(name="الثنائية (2)", value="-اكس @شخص\n-حجرة @شخص", inline=False)
    else:
        emb.add_field(name="النقاط (3)", value="-نقاطي\n-توب\n-تحويل @شخص عدد", inline=False)
    return emb

class MenuSelect(discord.ui.Select):
    def __init__(self, guild: discord.Guild | None = None):
        opts = [
            discord.SelectOption(label="التفاعلية", value="interactive", emoji=emoji_for("interactive", guild)),
            discord.SelectOption(label="الجماعية", value="group", emoji=emoji_for("group", guild)),
            discord.SelectOption(label="السرعة", value="speed", emoji=emoji_for("speed", guild)),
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

class DuoInviteView(discord.ui.View):
    def __init__(self, challenger_id: int, opponent_id: int, game_name: str, guild: discord.Guild | None = None):
        super().__init__(timeout=30)
        self.challenger_id = challenger_id
        self.opponent_id = opponent_id
        self.game_name = game_name
        self.accepted: bool | None = None
        self.accept_btn.emoji = emoji_for("check", guild)
        self.decline_btn.emoji = emoji_for("leave", guild)

    @discord.ui.button(label="قبول", style=discord.ButtonStyle.success)
    async def accept_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.opponent_id:
            return await interaction.response.send_message("هذه الدعوة موجهة للمنافس فقط.", ephemeral=True)
        self.accepted = True
        for ch in self.children:
            ch.disabled = True
        await interaction.response.edit_message(content=f"{emoji_str('check', '✓')} قبل {interaction.user.mention} تحدي **{self.game_name}**! جاري بدء المباراة...", view=self)
        self.stop()

    @discord.ui.button(label="رفض", style=discord.ButtonStyle.danger)
    async def decline_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.opponent_id:
            return await interaction.response.send_message("هذه الدعوة موجهة للمنافس فقط.", ephemeral=True)
        self.accepted = False
        for ch in self.children:
            ch.disabled = True
        await interaction.response.edit_message(content=f"رفض {interaction.user.mention} تحدي **{self.game_name}** وتم إلغاؤه.", view=self)
        self.stop()

class LobbyView(discord.ui.View):
    def __init__(self, channel_id: int, game_name: str, guild: discord.Guild | None = None):
        super().__init__(timeout=120)
        self.channel_id, self.game_name = channel_id, game_name
        self.join_btn.emoji = emoji_for("join", guild)
        self.leave_btn.emoji = emoji_for("leave", guild)
        self.rules_btn.emoji = emoji_for("rules", guild)
        self.stats_btn.emoji = emoji_for("stats", guild)

    @discord.ui.button(label="دخول", style=discord.ButtonStyle.success)
    async def join_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        room = active_rooms.get(self.channel_id)
        if not room:
            return await interaction.response.send_message("انتهى اللوبي.", ephemeral=True)
        if interaction.user.id not in room["players"] and len(room["players"]) < 25:
            room["players"].append(interaction.user.id)
        await interaction.response.send_message(f"تم دخولك ({len(room['players'])}/25)", ephemeral=True)

    @discord.ui.button(label="انسحاب", style=discord.ButtonStyle.danger)
    async def leave_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        room = active_rooms.get(self.channel_id)
        if room and interaction.user.id in room["players"]:
            room["players"].remove(interaction.user.id)
        await interaction.response.send_message("تم انسحابك.", ephemeral=True)

    @discord.ui.button(label="شرح", style=discord.ButtonStyle.secondary)
    async def rules_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(f"شرح {self.game_name}: اضغط دخول للانضمام قبل انتهاء الدقيقة (الحد الأدنى 3 لاعبين).", ephemeral=True)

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
        self.action_type: str | None = None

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

    async def _eliminate(self, interaction: discord.Interaction, target_id: int, is_random: bool = False):
        if self.done:
            return
        if not is_random and target_id == interaction.user.id:
            return await interaction.response.send_message("ما تقدر تطرد نفسك!", ephemeral=True)
        self.done = True
        self.action_type = "random_kick" if is_random else "kick"
        if target_id in self.players:
            self.players.remove(target_id)
        await interaction.response.send_message(f"تم إقصاء <@{target_id}>.")
        self.stop()

    def _kick_cb(self, target_id: int):
        async def cb(interaction: discord.Interaction):
            if interaction.user.id != self.selector_id:
                return await interaction.response.send_message("ليس لك صلاحية الاختيار.", ephemeral=True)
            if target_id == interaction.user.id:
                return await interaction.response.send_message("ما تقدر تطرد نفسك!", ephemeral=True)
            await self._eliminate(interaction, target_id, is_random=False)
        return cb

    async def _rand_cb(self, interaction: discord.Interaction):
        if interaction.user.id != self.selector_id:
            return await interaction.response.send_message("ليس لك صلاحية الاختيار.", ephemeral=True)
        candidates = [p for p in self.players if p != self.selector_id] or list(self.players)
        if candidates:
            await self._eliminate(interaction, random.choice(candidates), is_random=True)

    async def _leave_cb(self, interaction: discord.Interaction):
        if interaction.user.id not in self.players:
            return await interaction.response.send_message("أنت لست ضمن اللاعبين الحاليين.", ephemeral=True)
        if interaction.user.id == self.selector_id:
            self.done = True
            self.action_type = "leave"
        self.players.remove(interaction.user.id)
        await interaction.response.send_message(f"انسحب {interaction.user.mention} من اللعبة.")
        if interaction.user.id == self.selector_id:
            self.stop()

class TicTacToeView(discord.ui.View):
    def __init__(self, p1: int, p2: int):
        super().__init__(timeout=30)
        self.p1, self.p2 = p1, p2
        self.turn = p1
        self.board = [" "] * 9
        self.winner: int | None = None
        self.forfeited_by: int | None = None
        self.draw = False
        self.message: discord.Message | None = None
        for i in range(9):
            btn = discord.ui.Button(label="\u200b", style=discord.ButtonStyle.secondary, row=i // 3)
            btn.callback = self._make_cb(i)
            self.add_item(btn)

    def _check_end(self):
        wins = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
        for a, b, c in wins:
            if self.board[a] != " " and self.board[a] == self.board[b] == self.board[c]:
                self.winner = self.p1 if self.board[a] == "X" else self.p2
                return True
        if " " not in self.board:
            self.draw = True
            return True
        return False

    async def on_timeout(self):
        if self.winner is not None or self.draw:
            return
        self.forfeited_by = self.turn
        self.winner = self.p2 if self.turn == self.p1 else self.p1
        for ch in self.children:
            ch.disabled = True
        if self.message:
            try:
                await self.message.edit(content=f"تم طرد <@{self.forfeited_by}> لعدم اللعب خلال 30 ثانية.", view=self)
            except Exception:
                pass

    def _make_cb(self, idx: int):
        async def cb(interaction: discord.Interaction):
            if interaction.user.id != self.turn:
                return await interaction.response.send_message("ليس دورك.", ephemeral=True)
            if self.board[idx] != " ":
                return await interaction.response.send_message("المربع محجوز.", ephemeral=True)
            mark = "X" if self.turn == self.p1 else "O"
            self.board[idx] = mark
            btn = self.children[idx]
            btn.label = mark
            btn.style = discord.ButtonStyle.primary if mark == "X" else discord.ButtonStyle.danger
            btn.disabled = True
            if self._check_end():
                for ch in self.children:
                    ch.disabled = True
                self.stop()
                await interaction.response.edit_message(content="انتهت المباراة!", view=self)
                return
            self.turn = self.p2 if self.turn == self.p1 else self.p1
            self.timeout = 30
            await interaction.response.edit_message(content=f"الدور على <@{self.turn}> ({'X' if self.turn == self.p1 else 'O'}) — لديك 30 ثانية", view=self)
        return cb

class RPSView(discord.ui.View):
    def __init__(self, p1: int, p2: int):
        super().__init__(timeout=30)
        self.p1, self.p2 = p1, p2
        self.picks: dict[int, str] = {}
        self.timed_out = False
        self.message: discord.Message | None = None

    async def on_timeout(self):
        if len(self.picks) < 2:
            self.timed_out = True
            for ch in self.children:
                ch.disabled = True
            if self.message:
                try:
                    await self.message.edit(view=self)
                except Exception:
                    pass

    async def _pick(self, interaction: discord.Interaction, choice: str):
        if interaction.user.id not in (self.p1, self.p2):
            return await interaction.response.send_message("هذه المباراة ليست لك.", ephemeral=True)
        self.picks[interaction.user.id] = choice
        await interaction.response.send_message(f"تم اختيارك: {choice}", ephemeral=True)
        if len(self.picks) == 2:
            for ch in self.children:
                ch.disabled = True
            if self.message:
                try:
                    await self.message.edit(view=self)
                except Exception:
                    pass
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

async def fetch_avatar_pil(user: discord.abc.User | None) -> Image.Image | None:
    if not user:
        return None
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(user.display_avatar.with_size(256).url) as resp:
                if resp.status == 200:
                    return Image.open(io.BytesIO(await resp.read())).convert("RGBA")
    except Exception:
        return None
    return None

async def build_top_board_payload() -> io.BytesIO:
    data = load_json(DATA_FILE, {"users": {}})
    ranked = sorted(data["users"].items(), key=lambda x: x[1].get("points", 0), reverse=True)[:10]
    rows = []
    for uid, st in ranked:
        user = bot.get_user(int(uid)) or await bot.fetch_user(int(uid))
        name = user.display_name if user else uid
        av_img = await fetch_avatar_pil(user)
        rows.append((name, st.get("points", 0), st.get("wins", 0), st.get("games", 0), av_img))
    return make_top_games_card(rows)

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
    next_ts = int(time.time()) + 300
    content = f"> سيتم التحديث خلال <t:{next_ts}:R>"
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

@bot.command(name="اوامر")
async def cmd_commands(ctx: commands.Context):
    emb = discord.Embed(title="أوامر الألعاب", color=0x6A0F22)
    emb.add_field(
        name="اللاعبين",
        value="-العاب\n-ايفنت\n-توقيف\n-اكس @شخص\n-حجرة @شخص\n-نقاطي\n-توب\n-تحويل @شخص عدد",
        inline=False,
    )
    await ctx.send(embed=emb)

@bot.command(name="توقيف")
async def cmd_stop(ctx: commands.Context):
    room = active_rooms.get(ctx.channel.id)
    if not room:
        return await ctx.reply(f"{emoji_str('pause', '⏸')} لا توجد لعبة شغالة في هذا الروم.")
    is_mod = ctx.author.guild_permissions.manage_guild if ctx.guild else False
    if ctx.author.id != room["host_id"] and not is_mod:
        return await ctx.reply("فقط منشئ اللعبة أو المشرف يمكنه إيقافها.")
    room["cancelled"] = True
    release_room(ctx.channel.id)
    await ctx.send(f"{emoji_str('pause', '⏸')} تم إيقاف لعبة **{room['game']}**.")

@bot.command(name="تعيين_توب")
@commands.has_permissions(manage_guild=True)
async def cmd_set_top(ctx: commands.Context, channel: discord.TextChannel | None = None):
    target = channel or ctx.channel
    cfg = load_json(TOP_BOARD_FILE, {})
    cfg["channel_id"] = target.id
    cfg.pop("message_id", None)
    save_json(TOP_BOARD_FILE, cfg)
    await refresh_top_channel()
    await ctx.reply(f"{emoji_str('check', '✓')} تم ربط لوحة التوب في {target.mention} وتتحدث كل 5 دقائق.")

@bot.command(name="توب")
async def cmd_top(ctx: commands.Context):
    card = await build_top_board_payload()
    await ctx.reply(file=discord.File(card, filename="top_games.png"))

@bot.command(name="العاب")
async def cmd_games(ctx: commands.Context):
    await ctx.send(embed=build_menu_embed("interactive", ctx.guild), view=MenuView(ctx.guild))

@bot.command(name="نقاطي")
async def cmd_points(ctx: commands.Context):
    data = load_json(DATA_FILE, {"users": {}})
    u = ensure_user(data, ctx.author.id)
    av = await fetch_avatar_pil(ctx.author)
    card = make_profile_card(ctx.author.display_name, av, u)
    await ctx.reply(file=discord.File(card, filename="profile.png"))

@bot.command(name="تحويل")
async def cmd_transfer(ctx: commands.Context, member: discord.Member, amount: int):
    if amount <= 0 or member.id == ctx.author.id or member.bot:
        return await ctx.reply("تحويل غير صالح.")
    data = load_json(DATA_FILE, {"users": {}})
    s, r = ensure_user(data, ctx.author.id), ensure_user(data, member.id)
    if s["points"] < amount:
        return await ctx.reply("نقاطك غير كافية.")
    s["points"] -= amount
    r["points"] += amount
    save_json(DATA_FILE, data)
    await ctx.reply(f"تم تحويل {amount} نقطة إلى {member.mention}.")

async def run_text_round(
    ctx: commands.Context,
    title: str,
    prompt: str,
    answer: str,
    subtitle: str,
    seconds: int,
    icon_key: str,
    kind: str = "text",
    payload: object = None,
):
    if not claim_room(ctx.channel.id, ctx.author.id, title):
        return await ctx.reply(f"{emoji_str('ban', '⛔')} | {ctx.author.mention} توجد لعبة شغالة في هذه الروم، انتظر حتى تنتهي")
    try:
        card = make_round_card(title, prompt, subtitle, seconds, icon_key, kind=kind, payload=payload)
        board_msg = await ctx.send(file=discord.File(card, filename="round.png"))
        try:
            msg = await bot.wait_for(
                "message",
                timeout=float(seconds),
                check=lambda m: (
                    m.channel.id == ctx.channel.id
                    and not m.author.bot
                    and ctx.channel.id in active_rooms
                    and m.content.strip() == answer
                ),
            )
            pts = award_win(msg.author.id, 1, game_name=title)
            pe = emoji_for("party", ctx.guild)
            if pe:
                try:
                    await msg.add_reaction(pe)
                except Exception:
                    pass
            await board_msg.reply(f"{emoji_str('party', '🎉')} | {msg.author.mention} قام بالإجابة قبل انتهاء الوقت (+1 نقطة • المجموع: {pts})")
        except asyncio.TimeoutError:
            if ctx.channel.id in active_rooms:
                await ctx.send(f"{emoji_str('frown', '🙁')} | لم يتمكن أحد من الفوز، والإجابة الصحيحة: **{answer}**")
    finally:
        release_room(ctx.channel.id)

@bot.command(name="ايفنت")
async def cmd_event(ctx: commands.Context):
    pool = [
        ("speed", "أسرع", "أسرع من يكتب", 15),
        ("puzzle", "لغز", "أسرع من يحل اللغز", 25),
        ("capitals", "عواصم", "أسرع إجابة", 15),
        ("math", "حساب", "أسرع ناتج", 15),
        ("animals", "حيوانات", "أسرع من يعرف الحيوان", 25),
    ]
    bank_key, title, sub, secs = random.choice(pool)
    q, a = random.choice(BANKS[bank_key])
    await run_text_round(ctx, title, q, a, sub, secs, "speed")

@bot.command(name="اسرع")
async def cmd_speed(ctx: commands.Context):
    q, a = random.choice(BANKS["speed"])
    await run_text_round(ctx, "أسرع", q, a, "أسرع من يكتب", 15, "speed")

@bot.command(name="شعار")
async def cmd_logo(ctx: commands.Context):
    name, sym, col = random.choice(LOGOS_BANK)
    await run_text_round(ctx, "شعار", name, name, "أسرع من يعرف الماركة", 20, "speed", kind="logo", payload=(sym, col))

@bot.command(name="ايموجي")
async def cmd_emoji_game(ctx: commands.Context):
    em, ans = random.choice(EMOJI_CHALLENGES)
    await run_text_round(ctx, "ايموجي", em, ans, "أسرع من يرسل الإيموجي", 15, "speed")

@bot.command(name="اعلام")
async def cmd_flags(ctx: commands.Context):
    country, spec = random.choice(ALL_FLAGS)
    await run_text_round(ctx, "اعلام", "", country, "أسرع من يعرف الدولة", 20, "speed", kind="flag", payload=spec)

@bot.command(name="خريطة")
async def cmd_map(ctx: commands.Context):
    country, _ = random.choice(MAPS_BANK)
    await run_text_round(ctx, "خريطة", country, country, "أسرع من يعرف الدولة", 20, "speed", kind="map")

@bot.command(name="تكرار")
async def cmd_repeat(ctx: commands.Context):
    q, a = random.choice(BANKS["repeat"])
    await run_text_round(ctx, "تكرار", q, a, "أسرع من يكتب", 15, "speed")

@bot.command(name="مقال")
async def cmd_article(ctx: commands.Context):
    q, a = random.choice(BANKS["article"])
    await run_text_round(ctx, "مقال", q, a, "أسرع من يكتب المقال", 25, "speed")

@bot.command(name="شعبي")
async def cmd_proverb(ctx: commands.Context):
    q, a = random.choice(BANKS["proverb"])
    await run_text_round(ctx, "شعبي", q, a, "أسرع من يكمل المثل", 20, "speed")

@bot.command(name="نادي")
async def cmd_club(ctx: commands.Context):
    q, a = random.choice(BANKS["clubs"])
    await run_text_round(ctx, "نادي", q, a, "أسرع من يعرف النادي", 25, "speed")

@bot.command(name="لاعب")
async def cmd_player(ctx: commands.Context):
    q, a = random.choice(BANKS["players"])
    await run_text_round(ctx, "لاعب", q, a, "أسرع من يعرف اللاعب", 25, "speed")

@bot.command(name="دين")
async def cmd_religion(ctx: commands.Context):
    q, a = random.choice(BANKS["religion"])
    await run_text_round(ctx, "دين", q, a, "أسرع من يجاوب السؤال الديني", 20, "rules")

@bot.command(name="لغز", aliases=["سؤال", "اكشف"])
async def cmd_puzzle(ctx: commands.Context):
    title = ctx.invoked_with or "لغز"
    q, a = random.choice(BANKS["puzzle"])
    await run_text_round(ctx, title, q, a, "أسرع من يحل اللغز", 25, "rules")

@bot.command(name="عواصم")
async def cmd_capitals(ctx: commands.Context):
    q, a = random.choice(BANKS["capitals"])
    await run_text_round(ctx, "عواصم", q, a, "أسرع إجابة", 15, "speed")

@bot.command(name="ترجمة")
async def cmd_translate(ctx: commands.Context):
    q, a = random.choice(BANKS["translate"])
    await run_text_round(ctx, "ترجمة", q, a, "أسرع من يترجم", 15, "speed")

@bot.command(name="فكك")
async def cmd_split(ctx: commands.Context):
    q, a = random.choice(BANKS["split"])
    await run_text_round(ctx, "فكك", q, a, "أسرع من يفككها", 15, "speed")

@bot.command(name="ادمج")
async def cmd_merge(ctx: commands.Context):
    q, a = random.choice(BANKS["merge"])
    await run_text_round(ctx, "ادمج", q, a, "أسرع من يدمجها", 15, "speed")

@bot.command(name="جمع", aliases=["مضاد", "الوان"])
async def cmd_plural(ctx: commands.Context):
    title = ctx.invoked_with or "جمع"
    bank = BANKS["antonym"] if title == "مضاد" else BANKS["plural"]
    q, a = random.choice(bank)
    await run_text_round(ctx, title, q, a, "أسرع إجابة", 15, "speed")

@bot.command(name="مفرد")
async def cmd_singular(ctx: commands.Context):
    q, a = random.choice(BANKS["singular"])
    await run_text_round(ctx, "مفرد", q, a, "أسرع من يفردها", 15, "speed")

@bot.command(name="حساب")
async def cmd_math(ctx: commands.Context):
    q, a = random.choice(BANKS["math"])
    await run_text_round(ctx, "حساب", q, a, "أسرع ناتج", 15, "speed")

@bot.command(name="رقم")
async def cmd_number(ctx: commands.Context):
    q, a = random.choice(BANKS["number"])
    await run_text_round(ctx, "رقم", q, a, "أسرع من يكتب الرقم", 15, "speed")

@bot.command(name="عكس")
async def cmd_reverse(ctx: commands.Context):
    q, a = random.choice(BANKS["reverse"])
    await run_text_round(ctx, "عكس", q, a, "أسرع من يعكس الرقم", 12, "shuffle")

@bot.command(name="سنة")
async def cmd_year(ctx: commands.Context):
    q, a = random.choice(BANKS["year"])
    await run_text_round(ctx, "سنة", q, a, "أسرع إجابة", 15, "speed")

@bot.command(name="رتب")
async def cmd_order(ctx: commands.Context):
    q, a = random.choice(BANKS["order"])
    await run_text_round(ctx, "رتب", q, a, "رتب الحروف", 18, "shuffle")

@bot.command(name="حرف")
async def cmd_letter(ctx: commands.Context):
    q, a = random.choice(BANKS["letter"])
    await run_text_round(ctx, "حرف", q, a, "أسرع إجابة", 15, "speed")

@bot.command(name="عدد")
async def cmd_count(ctx: commands.Context):
    q, a = random.choice(BANKS["count"])
    await run_text_round(ctx, "عدد", q, a, "أسرع إجابة", 18, "speed")

@bot.command(name="حيوانات")
async def cmd_animals(ctx: commands.Context):
    q, a = random.choice(BANKS["animals"])
    await run_text_round(ctx, "حيوانات", q, a, "أسرع من يعرف الحيوان", 25, "speed")

@bot.command(name="اكس")
async def cmd_ttt(ctx: commands.Context, opponent: discord.Member):
    if opponent.bot or opponent.id == ctx.author.id:
        return await ctx.reply("اختر لاعباً صحيحاً.")
    if not claim_room(ctx.channel.id, ctx.author.id, "اكس"):
        return await ctx.reply(f"{emoji_str('ban', '⛔')} | {ctx.author.mention} توجد لعبة شغالة في هذه الروم، انتظر حتى تنتهي")
    try:
        invite = DuoInviteView(ctx.author.id, opponent.id, "إكس أو", ctx.guild)
        inv_msg = await ctx.send(f"{opponent.mention} لديك دعوة من {ctx.author.mention} للعب **إكس أو** (30 ثانية للقبول).", view=invite)
        await invite.wait()
        if ctx.channel.id not in active_rooms:
            return
        if invite.accepted is not True:
            for ch in invite.children:
                ch.disabled = True
            await inv_msg.edit(content="تم إلغاء تحدي **إكس أو** لعدم القبول أو انتهاء الوقت.", view=invite)
            return

        view = TicTacToeView(ctx.author.id, opponent.id)
        game_msg = await ctx.send(f"{ctx.author.mention} (X) ضد {opponent.mention} (O) — الدور على {ctx.author.mention} — لديك 30 ثانية", view=view)
        view.message = game_msg
        await view.wait()
        if ctx.channel.id not in active_rooms:
            return
        if view.winner:
            pts = award_win(view.winner, 2, game_name="اكس")
            if view.forfeited_by:
                await ctx.send(f"{emoji_str('party', '🎉')} | فاز <@{view.winner}> بعد طرد <@{view.forfeited_by}> لعدم اللعب (+2 نقاط • المجموع: {pts})")
            else:
                await ctx.send(f"{emoji_str('party', '🎉')} | فاز <@{view.winner}> في إكس أو (+2 نقاط • المجموع: {pts})")
        elif view.draw:
            await ctx.send("تعادل في إكس أو!")
    finally:
        release_room(ctx.channel.id)

@bot.command(name="حجرة")
async def cmd_rps(ctx: commands.Context, opponent: discord.Member):
    if opponent.bot or opponent.id == ctx.author.id:
        return await ctx.reply("اختر لاعباً صحيحاً.")
    if not claim_room(ctx.channel.id, ctx.author.id, "حجرة"):
        return await ctx.reply(f"{emoji_str('ban', '⛔')} | {ctx.author.mention} توجد لعبة شغالة في هذه الروم، انتظر حتى تنتهي")
    try:
        invite = DuoInviteView(ctx.author.id, opponent.id, "حجرة ورقة مقص", ctx.guild)
        inv_msg = await ctx.send(f"{opponent.mention} لديك دعوة من {ctx.author.mention} للعب **حجرة ورقة مقص** (30 ثانية للقبول).", view=invite)
        await invite.wait()
        if ctx.channel.id not in active_rooms:
            return
        if invite.accepted is not True:
            for ch in invite.children:
                ch.disabled = True
            await inv_msg.edit(content="تم إلغاء تحدي **حجرة ورقة مقص** لعدم القبول أو انتهاء الوقت.", view=invite)
            return

        view = RPSView(ctx.author.id, opponent.id)
        card = make_round_card("حجرة ورقة مقص", "VS", f"{ctx.author.display_name} ضد {opponent.display_name}", 30, "swords")
        game_msg = await ctx.send(f"{ctx.author.mention} ضد {opponent.mention} — اختر خلال 30 ثانية", file=discord.File(card, filename="duo.png"), view=view)
        view.message = game_msg
        await view.wait()
        if ctx.channel.id not in active_rooms:
            return
        if len(view.picks) < 2:
            if len(view.picks) == 1:
                winner_id = next(iter(view.picks.keys()))
                loser_id = opponent.id if winner_id == ctx.author.id else ctx.author.id
                pts = award_win(winner_id, 2, game_name="حجرة")
                return await ctx.send(f"{emoji_str('party', '🎉')} | تم طرد <@{loser_id}> لعدم الاختيار خلال 30 ثانية، وفاز <@{winner_id}> (+2 نقاط • المجموع: {pts})")
            return await ctx.send("تم إلغاء المباراة لعدم اختيار أي لاعب خلال 30 ثانية.")
        p1c, p2c = view.picks[ctx.author.id], view.picks[opponent.id]
        beats = {"حجرة": "مقص", "مقص": "ورقة", "ورقة": "حجرة"}
        if p1c == p2c:
            await ctx.send(f"تعادل! كلاهما اختار **{p1c}**.")
        elif beats[p1c] == p2c:
            pts = award_win(ctx.author.id, 2, game_name="حجرة")
            await ctx.send(f"{emoji_str('party', '🎉')} | فاز {ctx.author.mention} ({p1c} ضد {p2c}) (+2 نقاط • المجموع: {pts})")
        else:
            pts = award_win(opponent.id, 2, game_name="حجرة")
            await ctx.send(f"{emoji_str('party', '🎉')} | فاز {opponent.mention} ({p2c} ضد {p1c}) (+2 نقاط • المجموع: {pts})")
    finally:
        release_room(ctx.channel.id)

@bot.command(name="روليت", aliases=["ريبلكا", "كراسي", "مافيا", "عجلة", "غميضة", "نرد", "سباق", "قنبلة", "لغم", "سلسلة", "الجاسوس", "شفرة", "زر"])
async def cmd_group(ctx: commands.Context):
    game = ctx.invoked_with or "روليت"
    cid = ctx.channel.id
    if not claim_room(cid, ctx.author.id, game):
        return await ctx.reply(f"{emoji_str('ban', '⛔')} | {ctx.author.mention} توجد لعبة شغالة في هذه الروم، انتظر حتى تنتهي")
    try:
        lobby_kind = "lobby_replica" if game == "ريبلكا" else "lobby_roulette"
        icon_k = "flame" if game in ("لغم", "قنبلة") else ("dice" if game == "نرد" else "shuffle")
        card = make_round_card(game, game, "اضغط على زر دخول للانضمام إلى اللعبة", 60, icon_k, kind=lobby_kind)
        users_em = emoji_str("group", "👥")
        lobby_msg = await ctx.send(
            f"{users_em} عدد اللاعبين ** 0/25 **\nستبدأ اللعبة خلال **60 ثانية**",
            file=discord.File(card, filename="group.png"),
            view=LobbyView(cid, game, ctx.guild),
        )
        last_cnt = 0
        for rem in range(55, -1, -5):
            room = active_rooms.get(cid)
            if not room or room.get("cancelled"):
                return
            await asyncio.sleep(5)
            room = active_rooms.get(cid)
            if not room or room.get("cancelled"):
                return
            cnt = len(room["players"])
            if cnt != last_cnt or rem in (30, 15, 5, 0):
                last_cnt = cnt
                try:
                    await lobby_msg.edit(
                        content=f"{users_em} عدد اللاعبين ** {cnt}/25 **\nستبدأ اللعبة خلال **{max(0, rem)} ثانية**"
                    )
                except Exception:
                    pass

        room = active_rooms.get(cid)
        if not room or room.get("cancelled"):
            return
        players = list(room.get("players", []))
        if len(players) < 3:
            await ctx.send(f"{emoji_str('frown', '🙁')} | العدد غير كافي لبدء **{game}** (المطلوب 3 لاعبين على الأقل).")
            return

        if game == "ريبلكا":
            while len(players) > 1 and active_rooms.get(cid) and not active_rooms[cid].get("cancelled"):
                cat, letter, valid_words = random.choice(REPLICA_CHALLENGES)
                rcard = make_round_card("ريبلكا", "", "اكتب إجابتك في المحادثة", 15, "rules", kind="replica_letter", payload=(cat, letter))
                await ctx.send(file=discord.File(rcard, filename="replica.png"))
                for pid in list(players):
                    if not active_rooms.get(cid) or active_rooms[cid].get("cancelled"):
                        return
                    if pid not in players:
                        continue
                    await ctx.send(f"<@{pid}> دورك! لديك 15 ثانية")
                    try:
                        await bot.wait_for(
                            "message",
                            timeout=15.0,
                            check=lambda msg: (
                                msg.channel.id == cid
                                and not msg.author.bot
                                and msg.author.id == pid
                                and msg.content.strip().startswith(letter)
                                and len(msg.content.strip()) >= 2
                            ),
                        )
                    except asyncio.TimeoutError:
                        if pid in players:
                            players.remove(pid)
                        await ctx.send(f"{emoji_str('frown', '🙁')} | تم طرد <@{pid}> لعدم الإجابة")
                        if len(players) <= 1:
                            break
                    await asyncio.sleep(5)
        else:
            names = [(ctx.guild.get_member(pid).display_name if ctx.guild and ctx.guild.get_member(pid) else str(pid)) for pid in players]
            center_av = await fetch_avatar_pil(ctx.author)
            wheel = make_wheel_card(names, center_avatar=center_av)
            await ctx.send(file=discord.File(wheel, filename="wheel.png"))
            while len(players) > 1 and active_rooms.get(cid) and not active_rooms[cid].get("cancelled"):
                selector = random.choice(players)
                view = RouletteKickView(selector, players, ctx.guild)
                await ctx.send(f"<@{selector}> لديك 15 ثانية لاختيار لاعب لإقصائه في **{game}**", view=view)
                await view.wait()
                if len(players) <= 1:
                    break
                if not view.done and len(players) > 1:
                    candidates = [p for p in players if p != selector] or list(players)
                    kicked = random.choice(candidates)
                    players.remove(kicked)
                    await ctx.send(f"{emoji_str('frown', '🙁')} | تم إقصاء <@{kicked}> لعدم الاختيار.")
                if len(players) > 1:
                    await asyncio.sleep(5)

        if active_rooms.get(cid) and not active_rooms[cid].get("cancelled") and players:
            winner_id = players[0]
            winner_user = bot.get_user(winner_id) or await bot.fetch_user(winner_id)
            winner_name = winner_user.display_name if winner_user else str(winner_id)
            winner_av = await fetch_avatar_pil(winner_user)
            win_card = make_winner_card(winner_av, winner_name, game)
            pts = award_win(winner_id, 4, game_name=game)
            await ctx.send(
                f"{emoji_str('trophy', '🏆')} | <@{winner_id}> (+4 نقاط • المجموع: {pts})",
                file=discord.File(win_card, filename="winner.png"),
            )
    finally:
        release_room(cid)

if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError("ضع DISCORD_TOKEN في متغيرات البيئة.")
    bot.run(TOKEN)
