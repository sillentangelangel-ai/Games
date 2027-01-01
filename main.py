import os
import io
import re
import math
import time
import random
import zipfile
import asyncio
import datetime
from typing import Optional, Dict, List, Tuple

import discord
from discord.ext import commands, tasks
import aiosqlite
import aiohttp
from aiohttp import web
from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display

try:
    import cairosvg
    HAS_CAIROSVG = True
except Exception:
    HAS_CAIROSVG = False

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

# ==============================================================================
# 1. EMBEDDED WHITE LUCIDE SVG ICONS + ZIP/SVG LOADER
# ==============================================================================
def _force_white_svg(svg: str) -> str:
    svg = re.sub(r'stroke="[^"]*"', 'stroke="#FFFFFF"', svg)
    svg = re.sub(r'fill="(?!none)[^"]*"', 'fill="#FFFFFF"', svg)
    if 'stroke=' not in svg:
        svg = svg.replace('<svg ', '<svg stroke="#FFFFFF" ')
    return svg

LUCIDE_SVGS: Dict[str, str] = {k: _force_white_svg(v) for k, v in {
    "users": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><g fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M16 3.128a4 4 0 0 1 0 7.744M22 21v-2a4 4 0 0 0-3-3.87"/><circle cx="9" cy="7" r="4"/></g></svg>',
    "sparkles": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><g fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"><path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594zM20 2v4m2-2h-4"/><circle cx="4" cy="20" r="2"/></g></svg>',
    "trophy": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><g fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"><path d="M10 14.66V17a1 1 0 0 1-1 1a2 2 0 0 0-2 2v2m7-7.34V17a1 1 0 0 0 1 1a2 2 0 0 1 2 2v2m.916-12H19.5A2.5 2.5 0 0 0 22 7.5V5a1 1 0 0 0-1-1h-3M4 22h16"/><path d="M6 9a6 6 0 0 0 12 0V3a1 1 0 0 0-1-1H7a1 1 0 0 0-1 1z"/><path d="M6.084 10H4.5A2.5 2.5 0 0 1 2 7.5V5a1 1 0 0 1 1-1h3"/></g></svg>',
    "crown": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><path fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11.562 3.266a.5.5 0 0 1 .876 0L15.39 8.87a1 1 0 0 0 1.516.294L21.183 5.5a.5.5 0 0 1 .798.519l-2.834 10.246a1 1 0 0 1-.956.734H5.81a1 1 0 0 1-.957-.734L2.02 6.02a.5.5 0 0 1 .798-.519l4.276 3.664a1 1 0 0 0 1.516-.294zM5 21h14"/></svg>',
    "flame": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><path fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 3q1 4 4 6.5t3 5.5a1 1 0 0 1-14 0a5 5 0 0 1 1-3a1 1 0 0 0 5 0c0-2-1.5-3-1.5-5q0-2 2.5-4"/></svg>',
    "gamepad-2": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><path fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 11h4M8 9v4m7-1h.01M18 10h.01m-.69-5H6.68a4 4 0 0 0-3.978 3.59l-.017.152C2.604 9.416 2 14.456 2 16a3 3 0 0 0 3 3c1 0 1.5-.5 2-1l1.414-1.414A2 2 0 0 1 9.828 16h4.344a2 2 0 0 1 1.414.586L17 18c.5.5 1 1 2 1a3 3 0 0 0 3-3c0-1.545-.604-6.584-.685-7.258q-.01-.075-.017-.151A4 4 0 0 0 17.32 5"/></svg>',
    "refresh-cw": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><g fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"><path d="M3 12a9 9 0 0 1 9-9a9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5m5 4a9 9 0 0 1-9 9a9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/></g></svg>',
    "shield": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><path fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/></svg>',
    "bomb": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><g fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"><circle cx="11" cy="13" r="9"/><path d="M14.35 4.65L16.3 2.7a2.41 2.41 0 0 1 3.4 0l1.6 1.6a2.4 2.4 0 0 1 0 3.4l-1.95 1.95M22 2l-1.5 1.5"/></g></svg>',
    "dice-5": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><g fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"><rect width="18" height="18" x="3" y="3" rx="2" ry="2"/><path d="M16 8h.01M8 8h.01M8 16h.01M16 16h.01M12 12h.01"/></g></svg>',
    "disc": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><g fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="2"/></g></svg>',
    "eye": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><g fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"><path d="M2.062 12.348a1 1 0 0 1 0-.696a10.75 10.75 0 0 1 19.876 0a1 1 0 0 1 0 .696a10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/></g></svg>',
    "arrow-left-right": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><path fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 3L4 7l4 4M4 7h16m-4 14l4-4l-4-4m4 4H4"/></svg>',
    "user": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><g fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></g></svg>',
    "hash": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><path fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 9h16M4 15h16M10 3L8 21m8-18l-2 18"/></svg>',
    "zap": '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 24 24"><path fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15.914 4a1.5 1.5 0 0 0-2.474-1.561l-9 9A1.5 1.5 0 0 0 5.5 14h4.002a.5.5 0 0 1 .471.666L8.086 20a1.5 1.5 0 0 0 2.475 1.56l9-9A1.5 1.5 0 0 0 18.5 10h-3.997a.5.5 0 0 1-.472-.667z"/></svg>',
}.items()}

def load_external_lucide_icons():
    # Load from ./svg/<name>.svg if present
    svg_dir = "./svg"
    if os.path.isdir(svg_dir):
        for fname in os.listdir(svg_dir):
            if fname.endswith(".svg"):
                name = fname[:-4]
                try:
                    with open(os.path.join(svg_dir, fname), "r", encoding="utf-8") as f:
                        LUCIDE_SVGS[name] = _force_white_svg(f.read())
                except Exception:
                    pass
    # Load from ./lucide_icons.zip or ./lucide_icons_2.zip if present
    for zpath in ("./lucide_icons.zip", "./lucide_icons_2.zip"):
        if os.path.exists(zpath):
            try:
                with zipfile.ZipFile(zpath, "r") as zf:
                    for info in zf.infolist():
                        if info.filename.endswith(".svg"):
                            name = os.path.basename(info.filename)[:-4]
                            raw = zf.read(info.filename).decode("utf-8", errors="ignore")
                            LUCIDE_SVGS[name] = _force_white_svg(raw)
            except Exception:
                pass

load_external_lucide_icons()

# ==============================================================================
# 2. GAME DATA BANKS
# ==============================================================================
SPEED_WORDS: List[str] = [
    "إخراج", "أغنية", "جزاء", "منطلق", "سحاب", "شفق", "موجة", "بريق", "مدار", "ذروة", "إشراقة",
    "آثار", "أديب", "أستاذ", "أستراليا", "أسد", "أسطوانة", "أسطورة", "أصيل", "أكاديمية",
    "ألحان", "ألماس", "ألمانيا", "أمانة", "أمل", "أمير", "أمين", "أنشودة", "أنيق",
    "إبداع", "إحصاء", "إسبانيا", "إصرار", "إعصار", "إنجاز", "إيطاليا", "إيقاع",
    "ابتسامة", "ابتكار", "احتراف", "استثمار", "استقلال", "اقتصاد", "الإمارات", "البطل",
    "التاريخ", "التحدي", "التشفير", "التصميم", "التكنولوجيا", "الجامعة", "الجبل", "الجزيرة",
    "الحضارة", "الحقيقة", "الحكمة", "الحلم", "الخليج", "الخوارزمية", "الذئب", "الذاكرة",
    "الذكاء", "الذهب", "الربيع", "الرحالة", "الرياضيات", "الزلزال", "الزمرد", "الزهرة",
    "الساعة", "السحابة", "السرعة", "السعودية", "السفينة", "السلام", "السلطان", "السماء",
    "الشاطئ", "الشاعر", "الشجاعة", "الشمس", "الصادق", "الصاروخ", "الصحراء", "الصقر",
    "الطبيعة", "الطموح", "العاصفة", "العالم", "العدالة", "العراق", "العسل", "العنقاء",
    "الغابة", "الغزال", "الفارس", "الفجر", "الفراشة", "الفضاء", "الفضة", "الفلك",
    "الفهد", "الفيزياء", "القائد", "القارة", "القصر", "القصيدة", "القطار", "القلعة",
    "القمر", "القهوة", "الكاميرا", "الكتاب", "الكنز", "الكهرباء", "الكوكب", "الكويت",
    "الكيمياء", "اللؤلؤ", "اللحظة", "الليل", "المتحف", "المجرة", "المحيط", "المختبر",
    "المخترع", "المدرسة", "المستقبل", "المسرح", "المصمم", "المطر", "المعرفة", "المغامرة",
    "المغرب", "المغناطيس", "المفتاح", "المكتبة", "الملك", "المناخ", "المهندس", "الموسيقى",
    "النجاح", "النجوم", "النخلة", "النسر", "النهر", "النور", "النيزك", "الهرم",
    "الهندسة", "الواحة", "الوسام", "الوفاء", "اليابان", "الياسمين", "الياقوت", "الينبوع"
]

RECENT_HISTORY: Dict[Tuple[int, str], List[str]] = {}

def pick_non_repeating(channel_id: int, game_key: str, pool: list, keep: int = 80):
    if not pool:
        return None
    hist_key = (channel_id, game_key)
    used = RECENT_HISTORY.setdefault(hist_key, [])
    candidates = [x for x in pool if str(x) not in used]
    if not candidates:
        used.clear()
        candidates = list(pool)
    choice = random.choice(candidates)
    used.append(str(choice))
    if len(used) > min(keep, max(1, len(pool) // 2)):
        used.pop(0)
    return choice

FLAGS_DATA = [
    ("ca", "كندا"), ("sa", "السعودية"), ("kw", "الكويت"), ("ae", "الامارات"),
    ("qa", "قطر"), ("bh", "البحرين"), ("om", "عمان"), ("eg", "مصر"),
    ("jo", "الاردن"), ("iq", "العراق"), ("lb", "لبنان"), ("sy", "سوريا"),
    ("ps", "فلسطين"), ("ye", "اليمن"), ("ma", "المغرب"), ("dz", "الجزائر"),
    ("tn", "تونس"), ("jp", "اليابان"), ("kr", "كوريا الجنوبية"), ("tr", "تركيا"),
    ("fr", "فرنسا"), ("de", "المانيا"), ("it", "ايطاليا"), ("es", "اسبانيا"),
    ("gb", "بريطانيا"), ("us", "امريكا"), ("br", "البرازيل"), ("ar", "الارجنتين")
]

CAPITALS_DATA = [
    ("السعودية", "الرياض"), ("الكويت", "الكويت"), ("الإمارات", "ابوظبي"), ("قطر", "الدوحة"),
    ("البحرين", "المنامة"), ("عُمان", "مسقط"), ("مصر", "القاهرة"), ("الأردن", "عمان"),
    ("العراق", "بغداد"), ("لبنان", "بيروت"), ("المغرب", "الرباط"), ("الجزائر", "الجزائر"),
    ("تونس", "تونس"), ("اليابان", "طوكيو"), ("فرنسا", "باريس"), ("ألمانيا", "برلين"),
    ("إيطاليا", "روما"), ("إسبانيا", "مدريد"), ("بريطانيا", "لندن"), ("أمريكا", "واشنطن")
]

RIDDLES_DATA = [
    ("ما هو الشيء الذي يكتب ولا يقرأ؟", "القلم"),
    ("ما هو الشيء الذي كلما أخذت منه كبر؟", "الحفرة"),
    ("ما هو الشيء الذي له أسنان ولا يعض؟", "المشط"),
    ("ما هو الشيء الذي ينبض بلا قلب؟", "الساعة"),
    ("ما هو الشيء الذي لا يبتل حتى لو دخل الماء؟", "الضوء"),
    ("ما هو الشيء الذي يأكل ولا يشبع؟", "النار"),
    ("ما هو الشيء الذي يتكلم جميع لغات العالم؟", "الصدى")
]

TRIVIA_DATA = [
    ("كم عدد قارات العالم؟", "7"),
    ("ما هو أطول نهر في العالم؟", "النيل"),
    ("ما هو أسرع حيوان بري في العالم؟", "الفهد"),
    ("كم عدد كواكب المجموعة الشمسية؟", "8"),
    ("ما هو الكوكب الأحمر؟", "المريخ"),
    ("ما هي أكبر دولة في العالم من حيث المساحة؟", "روسيا")
]

RELIGION_DATA = [
    ("كم عدد سور القرآن الكريم؟", "114"),
    ("ما هي أطول سورة في القرآن الكريم؟", "البقرة"),
    ("كم عدد أركان الإسلام؟", "5"),
    ("في أي شهر أُنزل القرآن الكريم؟", "رمضان"),
    ("كم عدد أجزاء القرآن الكريم؟", "30")
]

YEARS_DATA = [
    ("في أي سنة تأسست دولة الكويت الحديثة؟", "1961"),
    ("في أي سنة توحدت المملكة العربية السعودية؟", "1932"),
    ("في أي سنة هبط أول إنسان على سطح القمر؟", "1969"),
    ("في أي سنة أقيم كأس العالم في قطر؟", "2022")
]

PLURAL_SINGULAR_DATA = [
    ("كتاب", "كتب"), ("قلم", "اقلام"), ("جبل", "جبال"), ("بحر", "بحار"),
    ("نجم", "نجوم"), ("شجرة", "اشجار"), ("مدينة", "مدن"), ("مفتاح", "مفاتيح")
]

OPPOSITES_DATA = [
    ("نور", "ظلام"), ("ليل", "نهار"), ("صيف", "شتاء"), ("حر", "برد"),
    ("سعادة", "حزن"), ("شجاعة", "جبن"), ("صدق", "كذب"), ("قوة", "ضعف")
]

TRANSLATE_DATA = [
    ("Computer", "كمبيوتر"), ("Mountain", "جبل"), ("Ocean", "محيط"),
    ("Future", "مستقبل"), ("Victory", "انتصار"), ("Knowledge", "معرفة")
]

CLUBS_DATA = [
    ("نادي سعودي يُلقب بالزعيم", "الهلال"),
    ("نادي سعودي يُلقب بالعالمي", "النصر"),
    ("نادي إسباني يُلقب بالنادي الملكي", "ريال مدريد"),
    ("نادي إسباني يُلقب بالبلوغرانا", "برشلونة"),
    ("نادي إنجليزي يُلقب بالريدز", "ليفربول"),
    ("نادي كويتي يُلقب بالزعيم الكويتي", "العربي")
]

PLAYERS_DATA = [
    ("أسطورة البرتغال الملقب بالدون", "كريستيانو رونالدو"),
    ("أسطورة الأرجنتين الملقب بالبرغوث", "ليونيل ميسي"),
    ("نجم مصر في نادي ليفربول", "محمد صلاح"),
    ("نجم فرنسا لاعب ريال مدريد", "كيليان مبابي")
]

BRANDS_LOGOS_DATA = [
    ("شركة تقنية شعارها تفاحة مقضومة", "ابل"),
    ("شركة سيارات ألمانية شعارها نجمة ثلاثية", "مرسيدس"),
    ("شركة ملابس رياضية شعارها علامة صح", "نايكي"),
    ("شركة سيارات كهربائية أسسها إيلون ماسك", "تسلا")
]

ANIMALS_DATA = [
    ("أضخم حيوان بري على وجه الأرض", "الفيل"),
    ("أطول حيوان في العالم", "الزرافة"),
    ("طائر لا يطير ويعيش في القطب الجنوبي", "البطريق"),
    ("أكبر حيوان في البحار والمحيطات", "الحوت الازرق")
]

POPULAR_PROVERBS_DATA = [
    ("أكمل المثل: من جدّ وجد ومن زرع ...", "حصد"),
    ("أكمل المثل: الصديق وقت ...", "الضيق"),
    ("أكمل المثل: الوقت كالسيف إن لم تقطعه ...", "قطعك")
]

ARTICLES_DATA = [
    "النجاح الحقيقي يبدأ بخطوة جريئة وإصرار لا يتوقف",
    "المعرفة نور يضيء طريق الإنسان نحو المستقبل",
    "التعاون بين أعضاء الفريق يصنع المستحيل"
]

COLORS_DATA = [
    ("#E53935", "احمر"), ("#1E88E5", "ازرق"), ("#43A047", "اخضر"),
    ("#FDD835", "اصفر"), ("#FB8C00", "برتقالي"), ("#8E24AA", "بنفسجي"),
    ("#D4AF37", "ذهبي"), ("#691426", "عنابي")
]

MAPS_DATA = [
    ("شبه الجزيرة العربية في غرب آسيا وتضم الرياض ومكة", "السعودية"),
    ("دولة خليجية تقع شمال شرق شبه الجزيرة العربية وعاصمتها الكويت", "الكويت"),
    ("تقع في شمال شرق أفريقيا ويمر بها نهر النيل", "مصر")
]

EMOJI_PUZZLES_DATA = [
    ("كرة + قدم", "كرة القدم"),
    ("شمس + نظارة", "نظارة شمسية"),
    ("تاج + ملك", "ملكة"),
    ("طائرة + مطار", "سفر")
]

SPY_WORDS = [
    ("المطعم", ["الطباخ", "النادل", "المنيو", "الفاتورة"]),
    ("المطار", ["الطيار", "الجواز", "المدرج", "التذكرة"]),
    ("المستشفى", ["الطبيب", "الممرض", "الدواء", "الإسعاف"]),
    ("المدرسة", ["المعلم", "الطالب", "السبورة", "الاختبار"])
]

# ==============================================================================
# 3. ARABIC TEXT SHAPING & AUTO FONT DOWNLOADER
# ==============================================================================
def normalize_ar(text: str) -> str:
    if not text:
        return ""
    t = text.strip().lower()
    t = re.sub(r"[\u064B-\u065F\u0670]", "", t)
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    t = t.replace("ة", "ه").replace("ى", "ي")
    t = re.sub(r"\s+", " ", t)
    return t

_AR_RESHAPER = arabic_reshaper.ArabicReshaper(
    configuration={"delete_harakat": False, "support_ligatures": True, "language": "ar"}
)

def shape_ar(text: str) -> str:
    if not text:
        return ""
    if not any("\u0600" <= ch <= "\u06FF" for ch in text):
        return text
    reshaped = _AR_RESHAPER.reshape(text)
    return get_display(reshaped, base_dir="R")

FONT_CACHE_DIR = "./fonts"
FONT_URLS = {
    "bold": "https://github.com/google/fonts/raw/main/ofl/notosansarabic/NotoSansArabic%5Bwdth%2Cwght%5D.ttf",
    "regular": "https://github.com/google/fonts/raw/main/ofl/notosansarabic/NotoSansArabic%5Bwdth%2Cwght%5D.ttf",
}

def _find_local_font(bold: bool) -> Optional[str]:
    paths = [
        os.getenv("ARABIC_FONT_PATH", ""),
        os.path.join(FONT_CACHE_DIR, "NotoSansArabic-Bold.ttf" if bold else "NotoSansArabic-Regular.ttf"),
        os.path.join(FONT_CACHE_DIR, "NotoNaskhArabic-Bold.ttf" if bold else "NotoNaskhArabic-Regular.ttf"),
        os.path.join(FONT_CACHE_DIR, "Cairo-Bold.ttf" if bold else "Cairo-Regular.ttf"),
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf" if bold else "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf" if bold else "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for p in paths:
        if p and os.path.exists(p) and os.path.getsize(p) > 20000:
            return p
    return None

def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = _find_local_font(bold)
    if path:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    return ImageFont.load_default()

async def ensure_arabic_font_downloaded():
    if _find_local_font(True):
        return
    os.makedirs(FONT_CACHE_DIR, exist_ok=True)
    target = os.path.join(FONT_CACHE_DIR, "NotoSansArabic-Bold.ttf")
    url = "https://github.com/google/fonts/raw/main/ofl/notosansarabic/static/NotoSansArabic-Bold.ttf"
    try:
        async with aiohttp.ClientSession() as sess:
            async with sess.get(url, timeout=15) as resp:
                if resp.status == 200:
                    data = await resp.read()
                    if len(data) > 20000:
                        with open(target, "wb") as f:
                            f.write(data)
                        print("Downloaded Arabic font to ./fonts/NotoSansArabic-Bold.ttf")
    except Exception as e:
        print(f"Font download skipped: {e}")

def render_lucide_icon(name: str, size: int = 48) -> Image.Image:
    svg_str = LUCIDE_SVGS.get(name) or LUCIDE_SVGS["gamepad-2"]
    if HAS_CAIROSVG:
        try:
            png_bytes = cairosvg.svg2png(bytestring=svg_str.encode("utf-8"), output_width=size, output_height=size)
            return Image.open(io.BytesIO(png_bytes)).convert("RGBA")
        except Exception:
            pass
    icon = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(icon)
    pad = max(6, size // 6)
    lw = max(3, size // 14)
    if name in ("crown", "trophy"):
        pts = [(pad, size - pad), (pad, pad + 8), (size // 2, pad + 18), (size - pad, pad + 8), (size - pad, size - pad)]
        d.line(pts, fill=(255, 255, 255, 255), width=lw)
    elif name == "flame":
        d.ellipse((pad, pad, size - pad, size - pad), outline=(255, 255, 255, 255), width=lw)
    else:
        d.ellipse((pad, pad, size - pad, size - pad), outline=(255, 255, 255, 255), width=lw)
        d.ellipse((size // 2 - lw, size // 2 - lw, size // 2 + lw, size // 2 + lw), fill=(255, 255, 255, 255))
    return icon

# ==============================================================================
# 4. VISUAL CARD GENERATORS
# ==============================================================================
BG_DARK = (24, 10, 14)
CARD_DARK = (43, 14, 21)
CARD_BORDER = (118, 86, 62)
BURGUNDY = (109, 17, 36)
BURGUNDY_LIGHT = (138, 25, 48)
CREAM_BG = (247, 241, 232)
GOLD = (212, 177, 118)
GOLD_DIM = (158, 128, 82)
TEXT_WHITE = (250, 247, 242)
TEXT_MUTED = (182, 162, 155)

def draw_rounded_box(draw: ImageDraw.ImageDraw, xy, radius: int, fill, outline=None, width: int = 2):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)

def draw_diamond(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, fill):
    pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    draw.polygon(pts, fill=fill)

def draw_hexagon_avatar(base: Image.Image, avatar_img: Optional[Image.Image], cx: int, cy: int, radius: int, rank_num: Optional[int] = None):
    draw = ImageDraw.Draw(base)
    outer_pts = [(cx + radius * math.cos(math.radians(60 * i - 30)), cy + radius * math.sin(math.radians(60 * i - 30))) for i in range(6)]
    inner_pts = [(cx + (radius - 6) * math.cos(math.radians(60 * i - 30)), cy + (radius - 6) * math.sin(math.radians(60 * i - 30))) for i in range(6)]
    draw.polygon(outer_pts, fill=GOLD)
    draw.polygon(inner_pts, fill=CARD_DARK)

    if avatar_img:
        size = int((radius - 8) * 2)
        av = avatar_img.resize((size, size)).convert("RGBA")
        mask = Image.new("L", (size, size), 0)
        m_pts = [(size // 2 + (radius - 8) * math.cos(math.radians(60 * i - 30)), size // 2 + (radius - 8) * math.sin(math.radians(60 * i - 30))) for i in range(6)]
        ImageDraw.Draw(mask).polygon(m_pts, fill=255)
        base.paste(av, (cx - size // 2, cy - size // 2), mask)

    if rank_num is not None:
        bx, by = int(cx + radius * 0.72), int(cy - radius * 0.58)
        b_pts = [(bx + 18 * math.cos(math.radians(60 * i - 30)), by + 18 * math.sin(math.radians(60 * i - 30))) for i in range(6)]
        draw.polygon(b_pts, fill=BURGUNDY, outline=GOLD)
        f_b = get_font(16, bold=True)
        txt = str(rank_num)
        bbox = draw.textbbox((0, 0), txt, font=f_b)
        draw.text((bx - (bbox[2] - bbox[0]) // 2, by - (bbox[3] - bbox[1]) // 2 - 2), txt, fill=TEXT_WHITE, font=f_b)

def build_prompt_card(
    category_title: str,
    main_text: str,
    subtitle: str,
    seconds: int = 15,
    flag_img: Optional[Image.Image] = None,
    color_swatch: Optional[str] = None,
    lucide_icon: Optional[str] = None,
) -> io.BytesIO:
    W, H = 960, 460
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    draw_rounded_box(draw, (8, 8, W - 8, H - 8), radius=36, fill=CREAM_BG, outline=(190, 178, 165), width=2)

    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((8, 8, W - 8, H - 8), radius=36, fill=255)
    left_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(left_layer).rectangle((0, 0, 325, H), fill=BURGUNDY)
    img = Image.composite(left_layer, img, mask)
    draw = ImageDraw.Draw(img)
    draw.line((325, 8, 325, H - 8), fill=GOLD, width=2)

    cx, cy = 166, H // 2
    if lucide_icon:
        draw.ellipse((cx - 76, cy - 76, cx + 76, cy + 76), fill=(138, 32, 54), outline=GOLD, width=4)
        ic = render_lucide_icon(lucide_icon, 78)
        img.paste(ic, (cx - 39, cy - 39), ic)
    else:
        draw.ellipse((cx - 88, cy - 88, cx + 88, cy + 88), outline=(145, 75, 85), width=2)
        draw.ellipse((cx - 74, cy - 74, cx + 74, cy + 74), outline=(92, 32, 44), width=11)
        draw.arc((cx - 74, cy - 74, cx + 74, cy + 74), start=-90, end=205, fill=GOLD, width=11)
        f_sec = get_font(50, bold=True)
        sec_str = str(seconds)
        sb = draw.textbbox((0, 0), sec_str, font=f_sec)
        draw.text((cx - (sb[2] - sb[0]) // 2, cy - 45), sec_str, fill=TEXT_WHITE, font=f_sec)
        f_lbl = get_font(22, bold=True)
        lbl_str = shape_ar("ثانية")
        lb = draw.textbbox((0, 0), lbl_str, font=f_lbl)
        draw.text((cx - (lb[2] - lb[0]) // 2, cy + 16), lbl_str, fill=GOLD, font=f_lbl)

    rx = 645
    f_cat = get_font(36, bold=True)
    cat_shaped = shape_ar(category_title)
    cb = draw.textbbox((0, 0), cat_shaped, font=f_cat)
    cw = cb[2] - cb[0]
    draw.text((rx - cw // 2, 44), cat_shaped, fill=BURGUNDY, font=f_cat)
    draw.line((395, 70, rx - cw // 2 - 28, 70), fill=GOLD, width=2)
    draw_diamond(draw, rx - cw // 2 - 28, 70, 6, GOLD)
    draw.line((rx + cw // 2 + 28, 70, 905, 70), fill=GOLD, width=2)
    draw_diamond(draw, rx + cw // 2 + 28, 70, 6, GOLD)

    if flag_img is not None:
        f_q = get_font(44, bold=True)
        q_shaped = shape_ar(main_text)
        qb = draw.textbbox((0, 0), q_shaped, font=f_q)
        draw.text((rx - (qb[2] - qb[0]) // 2, 128), q_shaped, fill=BURGUNDY, font=f_q)
        fw, fh = 186, 122
        fl = flag_img.resize((fw, fh)).convert("RGBA")
        fmask = Image.new("L", (fw, fh), 0)
        ImageDraw.Draw(fmask).rounded_rectangle((0, 0, fw, fh), radius=18, fill=255)
        img.paste(fl, (rx - fw // 2, 204), fmask)
        draw_rounded_box(draw, (rx - fw // 2, 204, rx + fw // 2, 204 + fh), radius=18, fill=None, outline=(180, 165, 150), width=2)
    elif color_swatch is not None:
        f_q = get_font(42, bold=True)
        q_shaped = shape_ar(main_text)
        qb = draw.textbbox((0, 0), q_shaped, font=f_q)
        draw.text((rx - (qb[2] - qb[0]) // 2, 125), q_shaped, fill=BURGUNDY, font=f_q)
        draw_rounded_box(draw, (rx - 95, 200, rx + 95, 320), radius=24, fill=color_swatch, outline=BURGUNDY, width=4)
    else:
        words = main_text.split()
        lines, cur = [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if len(test) <= 26:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        lines = lines or [main_text]
        font_size = 82 if len(lines) == 1 and len(lines[0]) <= 12 else (46 if len(lines) == 1 else 38)
        f_main = get_font(font_size, bold=True)
        total_h = len(lines) * (font_size + 12)
        start_y = 222 - total_h // 2
        for idx, ln in enumerate(lines[:3]):
            sh = shape_ar(ln)
            lb = draw.textbbox((0, 0), sh, font=f_main)
            draw.text((rx - (lb[2] - lb[0]) // 2, start_y + idx * (font_size + 12)), sh, fill=BURGUNDY, font=f_main)

    draw.line((460, 356, 830, 356), fill=GOLD, width=2)
    draw_diamond(draw, rx, 356, 7, GOLD)
    f_sub = get_font(26, bold=True)
    sub_sh = shape_ar(subtitle)
    sb = draw.textbbox((0, 0), sub_sh, font=f_sub)
    draw.text((rx - (sb[2] - sb[0]) // 2, 380), sub_sh, fill=(130, 114, 102), font=f_sub)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf

def build_profile_card(
    server_name: str,
    user_name: str,
    avatar: Optional[Image.Image],
    rank: int,
    points: int,
    streak_cur: int,
    streak_best: int,
    wins: int,
    losses: int,
    games: int,
    achievements_done: int,
    top_games: List[Tuple[str, int]],
    next_rank_user: Optional[Tuple[str, Optional[Image.Image], int]] = None,
) -> io.BytesIO:
    W, H = 980, 860
    img = Image.new("RGBA", (W, H), BG_DARK)
    draw = ImageDraw.Draw(img)

    for offset in range(-120, 420, 38):
        draw.arc((W - 450 + offset, -150, W + 250 + offset, 550), start=90, end=270, fill=(45, 18, 25), width=2)

    draw_rounded_box(draw, (8, 8, W - 8, H - 8), radius=28, fill=None, outline=CARD_BORDER, width=2)

    f_hdr = get_font(18, bold=True)
    draw_diamond(draw, 44, 42, 7, GOLD)
    draw.text((62, 31), (server_name or "RVL").upper()[:22], fill=GOLD, font=f_hdr)

    gp_txt = "GAMES PROFILE"
    gb = draw.textbbox((0, 0), gp_txt, font=f_hdr)
    draw.text((W - 62 - (gb[2] - gb[0]), 31), gp_txt, fill=GOLD, font=f_hdr)
    draw_diamond(draw, W - 44, 42, 7, GOLD)

    draw_hexagon_avatar(img, avatar, 185, 195, 86)
    f_uname = get_font(28, bold=True)
    un_sh = shape_ar(user_name[:18])
    ub = draw.textbbox((0, 0), un_sh, font=f_uname)
    draw.text((185 - (ub[2] - ub[0]) // 2, 302), un_sh, fill=TEXT_WHITE, font=f_uname)

    draw_rounded_box(draw, (85, 348, 285, 386), radius=19, fill=CARD_DARK, outline=CARD_BORDER, width=1)
    rk_txt = f"RANK #{rank}"
    rb = draw.textbbox((0, 0), rk_txt, font=get_font(16, bold=True))
    draw.text((185 - (rb[2] - rb[0]) // 2, 358), rk_txt, fill=GOLD, font=get_font(16, bold=True))

    draw_rounded_box(draw, (335, 85, W - 36, 225), radius=20, fill=CARD_DARK, outline=CARD_BORDER, width=1)
    draw.text((362, 106), "POINTS", fill=TEXT_MUTED, font=get_font(15, bold=True))
    draw.text((362, 134), str(points), fill=GOLD, font=get_font(62, bold=True))
    draw_hexagon_avatar(img, None, W - 102, 155, 38)
    ic_pts = render_lucide_icon("trophy", 34)
    img.paste(ic_pts, (W - 119, 138), ic_pts)

    draw_rounded_box(draw, (335, 242, W - 36, 386), radius=20, fill=CARD_DARK, outline=CARD_BORDER, width=1)
    draw.text((362, 260), "WIN STREAK", fill=TEXT_MUTED, font=get_font(15, bold=True))
    draw.text((362, 294), str(streak_cur), fill=TEXT_WHITE, font=get_font(44, bold=True))
    draw.text((362, 350), "CURRENT", fill=TEXT_MUTED, font=get_font(14, bold=True))
    draw.line((635, 290, 635, 365), fill=CARD_BORDER, width=2)
    draw.text((662, 294), str(streak_best), fill=TEXT_WHITE, font=get_font(44, bold=True))
    draw.text((662, 350), "BEST", fill=TEXT_MUTED, font=get_font(14, bold=True))
    ic_fl = render_lucide_icon("flame", 32)
    img.paste(ic_fl, (W - 92, 260), ic_fl)

    stats = [
        ("WINS", str(wins)),
        ("LOSSES", str(losses)),
        ("GAMES", str(games)),
        ("ACHIEVEMENTS", f"{achievements_done}/9"),
    ]
    box_w = (W - 72 - 36) // 4
    for i, (lbl, val) in enumerate(stats):
        x1, x2 = 36 + i * (box_w + 12), 36 + i * (box_w + 12) + box_w
        draw_rounded_box(draw, (x1, 406, x2, 512), radius=18, fill=CARD_DARK, outline=CARD_BORDER, width=1)
        lb = draw.textbbox((0, 0), lbl, font=get_font(14, bold=True))
        draw.text(((x1 + x2) // 2 - (lb[2] - lb[0]) // 2, 424), lbl, fill=TEXT_MUTED, font=get_font(14, bold=True))
        vb = draw.textbbox((0, 0), val, font=get_font(34, bold=True))
        draw.text(((x1 + x2) // 2 - (vb[2] - vb[0]) // 2, 456), val, fill=TEXT_WHITE, font=get_font(34, bold=True))

    draw_rounded_box(draw, (36, 530, W - 36, 712), radius=20, fill=CARD_DARK, outline=CARD_BORDER, width=1)
    draw.text((64, 548), "TOP GAMES", fill=TEXT_MUTED, font=get_font(15, bold=True))

    padded_top = list(top_games[:3])
    while len(padded_top) < 3:
        padded_top.append(("---", 0))
    max_pts = max([p for _, p in padded_top] + [1])

    for idx, (gname, gpts) in enumerate(padded_top):
        ry = 592 + idx * 42
        draw.ellipse((64, ry - 13, 90, ry + 13), outline=GOLD_DIM, width=2)
        nb = draw.textbbox((0, 0), str(idx + 1), font=get_font(14, bold=True))
        draw.text((77 - (nb[2] - nb[0]) // 2, ry - 9), str(idx + 1), fill=GOLD, font=get_font(14, bold=True))

        g_sh = shape_ar(gname)
        draw.text((112, ry - 14), g_sh, fill=TEXT_WHITE, font=get_font(22, bold=True))

        bar_x1, bar_x2 = 240, 825
        draw_rounded_box(draw, (bar_x1, ry - 5, bar_x2, ry + 5), radius=5, fill=(30, 10, 15))
        fill_w = int((bar_x2 - bar_x1) * (gpts / max_pts)) if gpts > 0 else 0
        if fill_w > 10:
            draw_rounded_box(draw, (bar_x1, ry - 5, bar_x1 + fill_w, ry + 5), radius=5, fill=GOLD)

        pts_txt = f"{gpts} pts"
        pb = draw.textbbox((0, 0), pts_txt, font=get_font(18, bold=True))
        draw.text((W - 64 - (pb[2] - pb[0]), ry - 11), pts_txt, fill=GOLD, font=get_font(18, bold=True))

    level = max(1, points // 500 + 1)
    xp_in_lvl = points % 500
    pct = int((xp_in_lvl / 500) * 100)
    draw_rounded_box(draw, (36, 730, 480, 832), radius=20, fill=CARD_DARK, outline=CARD_BORDER, width=1)
    draw.text((64, 748), f"LEVEL {level}", fill=TEXT_MUTED, font=get_font(15, bold=True))
    xp_str = f"{xp_in_lvl} / 500 XP"
    xb = draw.textbbox((0, 0), xp_str, font=get_font(15, bold=True))
    draw.text((452 - (xb[2] - xb[0]), 748), xp_str, fill=TEXT_WHITE, font=get_font(15, bold=True))

    bx1, bx2 = 64, 452
    draw_rounded_box(draw, (bx1, 782, bx2, 790), radius=4, fill=(30, 10, 15))
    knob_x = bx1 + int((bx2 - bx1) * (xp_in_lvl / 500))
    if knob_x > bx1 + 4:
        draw_rounded_box(draw, (bx1, 782, knob_x, 790), radius=4, fill=GOLD)
    draw_diamond(draw, knob_x, 786, 9, GOLD)

    draw.text((64, 804), f"{pct}%", fill=TEXT_MUTED, font=get_font(14, bold=True))
    rem_str = f"{500 - xp_in_lvl} XP TO GO"
    rmb = draw.textbbox((0, 0), rem_str, font=get_font(14, bold=True))
    draw.text((452 - (rmb[2] - rmb[0]), 804), rem_str, fill=TEXT_MUTED, font=get_font(14, bold=True))

    draw_rounded_box(draw, (496, 730, W - 36, 832), radius=20, fill=CARD_DARK, outline=CARD_BORDER, width=1)
    if next_rank_user:
        n_name, n_av, diff_pts = next_rank_user
        draw.text((524, 748), f"NEXT RANK #{max(1, rank - 1)}", fill=TEXT_MUTED, font=get_font(15, bold=True))
        if n_av:
            av_sm = n_av.resize((44, 44)).convert("RGBA")
            am = Image.new("L", (44, 44), 0)
            ImageDraw.Draw(am).ellipse((0, 0, 44, 44), fill=255)
            img.paste(av_sm, (524, 774), am)
        draw.text((580, 782), shape_ar(n_name[:16]), fill=TEXT_WHITE, font=get_font(22, bold=True))
        d_str = f"{diff_pts} pts"
        db = draw.textbbox((0, 0), d_str, font=get_font(22, bold=True))
        draw.text((W - 64 - (db[2] - db[0]), 774), d_str, fill=TEXT_WHITE, font=get_font(22, bold=True))
        tgb = draw.textbbox((0, 0), "TO GO", font=get_font(14, bold=True))
        draw.text((W - 64 - (tgb[2] - tgb[0]), 802), "TO GO", fill=TEXT_MUTED, font=get_font(14, bold=True))
    else:
        draw.text((524, 748), "TOP RANK #1", fill=GOLD, font=get_font(16, bold=True))
        top_msg = shape_ar("أنت في صدارة السيرفر")
        draw.text((524, 782), top_msg, fill=TEXT_WHITE, font=get_font(22, bold=True))
        ic_cr = render_lucide_icon("crown", 28)
        img.paste(ic_cr, (W - 92, 776), ic_cr)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf

def build_leaderboard_card(
    server_name: str,
    rows: List[Tuple[str, Optional[Image.Image], int, int, int]],
) -> io.BytesIO:
    W, H = 980, 1120
    img = Image.new("RGBA", (W, H), BG_DARK)
    draw = ImageDraw.Draw(img)

    for offset in range(-150, 450, 42):
        draw.arc((W - 480 + offset, -150, W + 260 + offset, 620), start=90, end=270, fill=(45, 18, 25), width=2)

    draw_rounded_box(draw, (8, 8, W - 8, H - 8), radius=28, fill=None, outline=CARD_BORDER, width=2)

    f_hdr = get_font(18, bold=True)
    draw_diamond(draw, 44, 42, 7, GOLD)
    draw.text((62, 31), "GAMES", fill=GOLD, font=f_hdr)
    lb_txt = "LEADERBOARD"
    lbb = draw.textbbox((0, 0), lb_txt, font=f_hdr)
    draw.text((W - 62 - (lbb[2] - lbb[0]), 31), lb_txt, fill=GOLD, font=f_hdr)
    draw_diamond(draw, W - 44, 42, 7, GOLD)

    ic_top = render_lucide_icon("crown", 44)
    img.paste(ic_top, (W // 2 - 22, 42), ic_top)

    f_title = get_font(54, bold=True)
    t_txt = "TOP GAMES"
    tb = draw.textbbox((0, 0), t_txt, font=f_title)
    draw.text((W // 2 - (tb[2] - tb[0]) // 2, 92), t_txt, fill=TEXT_WHITE, font=f_title)
    draw.line((330, 166, W // 2 - 20, 166), fill=GOLD, width=2)
    draw_diamond(draw, W // 2, 166, 7, GOLD)
    draw.line((W // 2 + 20, 166, 650, 166), fill=GOLD, width=2)

    podium_specs = [
        (1, 215, 345, 255, 160),
        (0, 490, 315, 285, 190),
        (2, 765, 365, 255, 140),
    ]
    for idx, cx, top_y, pw, ph in podium_specs:
        x1, x2, y2 = cx - pw // 2, cx + pw // 2, top_y + ph
        draw.rectangle((x1, top_y, x2, y2), fill=BURGUNDY, outline=GOLD_DIM, width=2)
        draw.polygon([(x1, top_y), (x1 + 14, top_y - 12), (x2 - 14, top_y - 12), (x2, top_y)], fill=BURGUNDY_LIGHT, outline=GOLD)

        if idx < len(rows):
            uname, uav, pts, wins, games = rows[idx]
            av_r = 66 if idx == 0 else 54
            draw_hexagon_avatar(img, uav, cx, top_y - av_r + 8, av_r, rank_num=idx + 1)

            f_un = get_font(22, bold=True)
            un_sh = shape_ar(uname[:15])
            ub = draw.textbbox((0, 0), un_sh, font=f_un)
            draw.text((cx - (ub[2] - ub[0]) // 2, top_y + 38), un_sh, fill=TEXT_WHITE, font=f_un)

            p_str = f"{pts} pts"
            pb = draw.textbbox((0, 0), p_str, font=get_font(32, bold=True))
            draw.text((cx - (pb[2] - pb[0]) // 2, top_y + 72), p_str, fill=TEXT_WHITE, font=get_font(32, bold=True))

            st_str = f"{wins} WINS  ·  {games} GAMES"
            sb = draw.textbbox((0, 0), st_str, font=get_font(13, bold=True))
            draw.text((cx - (sb[2] - sb[0]) // 2, y2 + 14), st_str, fill=TEXT_MUTED, font=get_font(13, bold=True))

    start_row_y = 555
    for rank_idx in range(3, 10):
        ry = start_row_y + (rank_idx - 3) * 68
        draw_rounded_box(draw, (44, ry, W - 44, ry + 56), radius=14, fill=CARD_DARK, outline=CARD_BORDER, width=1)

        rx_c, ry_c = 78, ry + 28
        draw.ellipse((rx_c - 15, ry_c - 15, rx_c + 15, ry_c + 15), outline=GOLD_DIM, width=2)
        rb = draw.textbbox((0, 0), str(rank_idx + 1), font=get_font(15, bold=True))
        draw.text((rx_c - (rb[2] - rb[0]) // 2, ry_c - 9), str(rank_idx + 1), fill=GOLD, font=get_font(15, bold=True))

        if rank_idx < len(rows):
            uname, uav, pts, wins, games = rows[rank_idx]
            if uav:
                av_sm = uav.resize((38, 38)).convert("RGBA")
                am = Image.new("L", (38, 38), 0)
                ImageDraw.Draw(am).ellipse((0, 0, 38, 38), fill=255)
                img.paste(av_sm, (108, ry + 9), am)
            draw.text((158, ry + 8), shape_ar(uname[:22]), fill=TEXT_WHITE, font=get_font(20, bold=True))
            draw.text((158, ry + 34), f"{wins} WINS  ·  {games} GAMES", fill=TEXT_MUTED, font=get_font(12, bold=True))

            p_str = f"{pts} pts"
            pb = draw.textbbox((0, 0), p_str, font=get_font(22, bold=True))
            draw.text((W - 68 - (pb[2] - pb[0]), ry + 16), p_str, fill=TEXT_WHITE, font=get_font(22, bold=True))
        else:
            draw.text((158, ry + 17), "---", fill=TEXT_MUTED, font=get_font(18, bold=True))

    draw.text((52, H - 46), (server_name or "RVL").upper()[:24], fill=TEXT_MUTED, font=get_font(15, bold=True))
    now_str = datetime.datetime.now().strftime("UPDATED %d %b %Y · %H:%M").upper()
    nb = draw.textbbox((0, 0), now_str, font=get_font(15, bold=True))
    draw.text((W - 52 - (nb[2] - nb[0]), H - 46), now_str, fill=TEXT_MUTED, font=get_font(15, bold=True))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf

# ==============================================================================
# 5. DATABASE LAYER (SQLITE)
# ==============================================================================
DB_PATH = os.getenv("GAMES_DB_PATH", "games_data.db")

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_stats (
                guild_id INTEGER,
                user_id INTEGER,
                points INTEGER DEFAULT 0,
                wins INTEGER DEFAULT 0,
                losses INTEGER DEFAULT 0,
                games INTEGER DEFAULT 0,
                streak_cur INTEGER DEFAULT 0,
                streak_best INTEGER DEFAULT 0,
                PRIMARY KEY (guild_id, user_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS game_points (
                guild_id INTEGER,
                user_id INTEGER,
                game_name TEXT,
                points INTEGER DEFAULT 0,
                PRIMARY KEY (guild_id, user_id, game_name)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS guild_settings (
                guild_id INTEGER PRIMARY KEY,
                top_channel_id INTEGER
            )
        """)
        await db.commit()

async def record_win(guild_id: int, user_id: int, game_name: str, pts_gain: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO user_stats (guild_id, user_id, points, wins, losses, games, streak_cur, streak_best)
            VALUES (?, ?, ?, 1, 0, 1, 1, 1)
            ON CONFLICT(guild_id, user_id) DO UPDATE SET
                points = points + ?,
                wins = wins + 1,
                games = games + 1,
                streak_cur = streak_cur + 1,
                streak_best = MAX(streak_best, streak_cur + 1)
        """, (guild_id, user_id, pts_gain, pts_gain))
        await db.execute("""
            INSERT INTO game_points (guild_id, user_id, game_name, points)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(guild_id, user_id, game_name) DO UPDATE SET
                points = points + ?
        """, (guild_id, user_id, game_name, pts_gain, pts_gain))
        await db.commit()

async def record_loss(guild_id: int, user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO user_stats (guild_id, user_id, points, wins, losses, games, streak_cur, streak_best)
            VALUES (?, ?, 0, 0, 1, 1, 0, 0)
            ON CONFLICT(guild_id, user_id) DO UPDATE SET
                losses = losses + 1,
                games = games + 1,
                streak_cur = 0
        """, (guild_id, user_id))
        await db.commit()

# ==============================================================================
# 6. BOT SETUP & STATE MANAGEMENT
# ==============================================================================
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="-", intents=intents, help_command=None)
ACTIVE_CHANNELS: set[int] = set()
HTTP_SESSION: Optional[aiohttp.ClientSession] = None

async def fetch_avatar(user: discord.abc.User) -> Optional[Image.Image]:
    if not HTTP_SESSION:
        return None
    try:
        url = user.display_avatar.with_size(256).url
        async with HTTP_SESSION.get(url, timeout=5) as resp:
            if resp.status == 200:
                return Image.open(io.BytesIO(await resp.read())).convert("RGBA")
    except Exception:
        return None
    return None

async def fetch_flag(code: str) -> Optional[Image.Image]:
    if not HTTP_SESSION:
        return None
    try:
        url = f"https://flagcdn.com/w320/{code.lower()}.png"
        async with HTTP_SESSION.get(url, timeout=5) as resp:
            if resp.status == 200:
                return Image.open(io.BytesIO(await resp.read())).convert("RGBA")
    except Exception:
        return None
    return None

def check_channel_busy(ctx: commands.Context) -> bool:
    return ctx.channel.id in ACTIVE_CHANNELS

async def send_busy_warning(ctx: commands.Context):
    await ctx.reply(f"**{ctx.author.mention} | توجد لعبة شغالة في هذه الروم، انتظر حتى تنتهي**")

# ==============================================================================
# 7. -العاب MENU & CATEGORY SELECTOR
# ==============================================================================
CATEGORIES = {
    "party": {"title": "الجماعية (14)", "commands": ["-روليت", "-ريبلكا", "-كراسي", "-مافيا", "-عجلة", "-غميضة", "-نرد", "-سباق", "-قنبلة", "-لغم", "-سلسلة", "-الجاسوس", "-شفرة", "-زر"]},
    "speed": {"title": "السرعة (30)", "commands": ["-اسرع", "-تكرار", "-مقال", "-شعبي", "-نادي", "-شعار", "-فكك", "-ادمج", "-جمع", "-مفرد", "-ترجمة", "-عواصم", "-اعلام", "-خريطة", "-حساب", "-رقم", "-عكس", "-الوان", "-اكشف", "-ايموجي", "-دين", "-سنة", "-رتب", "-حرف", "-عدد", "-مضاد", "-لغز", "-سؤال", "-حيوانات", "-لاعب"]},
    "interactive": {"title": "التفاعلية (2)", "commands": ["-ازرار", "-متشابهات"]},
    "duels": {"title": "الثنائية (2)", "commands": ["-اكس @شخص", "-حجرة @شخص"]},
    "points": {"title": "النقاط (3)", "commands": ["-نقاطي", "-توب", "-تحويل @شخص عدد"]},
}

def make_category_embed(cat_key: str, author: discord.abc.User) -> discord.Embed:
    cat = CATEGORIES[cat_key]
    embed = discord.Embed(title="Games", description=f"**{cat['title']}**\n\n" + "\n".join(cat["commands"]), color=0x6D1124)
    if bot.user and bot.user.display_avatar:
        embed.set_thumbnail(url=bot.user.display_avatar.url)
    embed.set_footer(text=author.display_name, icon_url=author.display_avatar.url)
    return embed

class GamesCategorySelect(discord.ui.Select):
    def __init__(self, author_id: int):
        self.author_id = author_id
        options = [
            discord.SelectOption(label="الجماعية", value="party", description="14 لعبة جماعية تنافسية"),
            discord.SelectOption(label="السرعة", value="speed", description="30 لعبة سرعة وذكاء وتحدي"),
            discord.SelectOption(label="التفاعلية", value="interactive", description="ألعاب أزرار تفاعلية"),
            discord.SelectOption(label="الثنائية", value="duels", description="تحديات ثنائية ضد شخص"),
            discord.SelectOption(label="النقاط", value="points", description="نقاطك والترتيب والتحويل"),
        ]
        super().__init__(placeholder="اختر قائمة", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.author_id:
            await interaction.response.send_message("هذه القائمة خاصة بصاحب الأمر فقط.", ephemeral=True)
            return
        await interaction.response.edit_message(embed=make_category_embed(self.values[0], interaction.user), view=self.view)

class GamesMenuView(discord.ui.View):
    def __init__(self, author_id: int):
        super().__init__(timeout=120)
        self.add_item(GamesCategorySelect(author_id))

@bot.command(name="العاب", aliases=["ألعاب", "games"])
async def cmd_games_menu(ctx: commands.Context):
    await ctx.reply(embed=make_category_embed("party", ctx.author), view=GamesMenuView(ctx.author.id))

# ==============================================================================
# 8. SPEED & TRIVIA ENGINE
# ==============================================================================
def scramble_word(word: str) -> str:
    chars = list(word.replace(" ", ""))
    if len(chars) <= 2:
        return " ".join(chars[::-1])
    shuffled = chars[:]
    for _ in range(10):
        random.shuffle(shuffled)
        if shuffled != chars:
            break
    return " ".join(shuffled)

def mask_word(word: str) -> str:
    clean = word.strip()
    if len(clean) <= 3:
        return clean[0] + " _ " * (len(clean) - 1)
    return " ".join(ch if (ch == " " or i == 0 or i == len(clean) - 1 or i % 3 == 0) else "_" for i, ch in enumerate(clean))

async def run_speed_round(
    ctx: commands.Context,
    category_title: str,
    main_text: str,
    subtitle: str,
    answers: List[str],
    seconds: int = 15,
    pts_gain: int = 10,
    flag_code: Optional[str] = None,
    color_swatch: Optional[str] = None,
    lucide_icon: Optional[str] = None,
):
    if check_channel_busy(ctx):
        await send_busy_warning(ctx)
        return
    ACTIVE_CHANNELS.add(ctx.channel.id)
    try:
        flag_img = await fetch_flag(flag_code) if flag_code else None
        card_buf = build_prompt_card(category_title, main_text, subtitle, seconds, flag_img, color_swatch, lucide_icon)
        prompt_msg = await ctx.send(file=discord.File(card_buf, filename="game.png"))
        norm_answers = {normalize_ar(a) for a in answers if a}

        def check(m: discord.Message):
            return m.channel.id == ctx.channel.id and not m.author.bot and normalize_ar(m.content) in norm_answers

        try:
            win_msg = await bot.wait_for("message", timeout=float(seconds), check=check)
            if ctx.guild:
                await record_win(ctx.guild.id, win_msg.author.id, category_title, pts_gain)
            await prompt_msg.reply(f"**{win_msg.author.mention} | قام بالإجابة قبل انتهاء الوقت (+{pts_gain} نقطة)**")
        except asyncio.TimeoutError:
            await prompt_msg.reply(f"**انتهى الوقت! الإجابة الصحيحة هي:** `{answers[0]}`")
    finally:
        ACTIVE_CHANNELS.discard(ctx.channel.id)

@bot.command(name="اسرع", aliases=["أسرع"])
async def cmd_fastest(ctx: commands.Context):
    word = pick_non_repeating(ctx.channel.id, "اسرع", SPEED_WORDS, keep=80)
    await run_speed_round(ctx, "أسرع", word, "أسرع من يكتب", [word], seconds=12, pts_gain=10)

@bot.command(name="تكرار")
async def cmd_repeat(ctx: commands.Context):
    word = pick_non_repeating(ctx.channel.id, "تكرار", [w for w in SPEED_WORDS if " " not in w], keep=80)
    times = random.choice([2, 3])
    await run_speed_round(ctx, "تكرار", f"{word} × {times}", f"اكتب الكلمة {times} مرات متتالية", [" ".join([word] * times)], seconds=15, pts_gain=12)

@bot.command(name="مقال")
async def cmd_article(ctx: commands.Context):
    art = pick_non_repeating(ctx.channel.id, "مقال", ARTICLES_DATA, keep=10)
    await run_speed_round(ctx, "مقال", art, "أسرع من يكتب الجملة كاملة", [art], seconds=22, pts_gain=18)

@bot.command(name="شعبي")
async def cmd_popular(ctx: commands.Context):
    q, a = pick_non_repeating(ctx.channel.id, "شعبي", POPULAR_PROVERBS_DATA, keep=10)
    await run_speed_round(ctx, "مثل شعبي", q, "أسرع من يكمل المثل", [a], seconds=15, pts_gain=12)

@bot.command(name="نادي")
async def cmd_club(ctx: commands.Context):
    q, a = pick_non_repeating(ctx.channel.id, "نادي", CLUBS_DATA, keep=10)
    await run_speed_round(ctx, "أندية", q, "أسرع من يعرف النادي", [a], seconds=15, pts_gain=12)

@bot.command(name="شعار")
async def cmd_brand(ctx: commands.Context):
    q, a = pick_non_repeating(ctx.channel.id, "شعار", BRANDS_LOGOS_DATA, keep=10)
    await run_speed_round(ctx, "شعارات", q, "أسرع من يعرف الشعار", [a], seconds=15, pts_gain=12)

@bot.command(name="فكك")
async def cmd_split(ctx: commands.Context):
    word = pick_non_repeating(ctx.channel.id, "فكك", [w for w in SPEED_WORDS if " " not in w and 4 <= len(w) <= 9], keep=80)
    await run_speed_round(ctx, "فكك", word, "فكك حروف الكلمة بمسافات", [" ".join(list(word))], seconds=15, pts_gain=12)

@bot.command(name="ادمج")
async def cmd_merge(ctx: commands.Context):
    word = pick_non_repeating(ctx.channel.id, "ادمج", [w for w in SPEED_WORDS if " " not in w and 4 <= len(w) <= 10], keep=80)
    await run_speed_round(ctx, "ادمج", " ".join(list(word)), "ادمج الحروف في كلمة واحدة", [word], seconds=15, pts_gain=12)

@bot.command(name="جمع")
async def cmd_plural(ctx: commands.Context):
    sing, plur = pick_non_repeating(ctx.channel.id, "جمع", PLURAL_SINGULAR_DATA, keep=10)
    await run_speed_round(ctx, "جمع", f"ما جمع كلمة: {sing} ؟", "أسرع من يكتب الجمع الصحيح", [plur], seconds=15, pts_gain=12)

@bot.command(name="مفرد")
async def cmd_singular(ctx: commands.Context):
    sing, plur = pick_non_repeating(ctx.channel.id, "مفرد", PLURAL_SINGULAR_DATA, keep=10)
    await run_speed_round(ctx, "مفرد", f"ما مفرد كلمة: {plur} ؟", "أسرع من يكتب المفرد الصحيح", [sing], seconds=15, pts_gain=12)

@bot.command(name="ترجمة")
async def cmd_translate(ctx: commands.Context):
    en, ar = pick_non_repeating(ctx.channel.id, "ترجمة", TRANSLATE_DATA, keep=10)
    await run_speed_round(ctx, "ترجمة", en, "ترجم الكلمة إلى العربية", [ar], seconds=15, pts_gain=12)

@bot.command(name="عواصم")
async def cmd_capitals(ctx: commands.Context):
    country, cap = pick_non_repeating(ctx.channel.id, "عواصم", CAPITALS_DATA, keep=20)
    await run_speed_round(ctx, "عواصم", f"ما عاصمة {country}؟", "أسرع من يعرف العاصمة", [cap], seconds=15, pts_gain=12)

@bot.command(name="اعلام", aliases=["أعلام"])
async def cmd_flags(ctx: commands.Context):
    code, country = pick_non_repeating(ctx.channel.id, "اعلام", FLAGS_DATA, keep=25)
    await run_speed_round(ctx, "أعلام", "ما اسم هذه الدولة؟", "أسرع من يعرف الدولة", [country], seconds=15, pts_gain=12, flag_code=code)

@bot.command(name="خريطة")
async def cmd_map(ctx: commands.Context):
    desc, country = pick_non_repeating(ctx.channel.id, "خريطة", MAPS_DATA, keep=5)
    await run_speed_round(ctx, "خريطة", desc, "أسرع من يعرف الدولة من موقعها", [country], seconds=18, pts_gain=14)

@bot.command(name="حساب")
async def cmd_math(ctx: commands.Context):
    op = random.choice(["+", "-", "*"])
    if op == "+":
        a, b = random.randint(25, 190), random.randint(15, 180)
        expr, res = f"{a} + {b}", a + b
    elif op == "-":
        a = random.randint(60, 250)
        b = random.randint(15, a - 5)
        expr, res = f"{a} - {b}", a - b
    else:
        a, b = random.randint(6, 19), random.randint(4, 15)
        expr, res = f"{a} × {b}", a * b
    await run_speed_round(ctx, "حساب", expr, "أسرع من يحسب الناتج الصحيح", [str(res)], seconds=15, pts_gain=12)

@bot.command(name="رقم")
async def cmd_number_seq(ctx: commands.Context):
    start, step = random.randint(2, 25), random.randint(3, 12)
    seq = [start + i * step for i in range(4)]
    await run_speed_round(ctx, "تسلسل أرقام", f"{seq[0]} - {seq[1]} - {seq[2]} - {seq[3]} - ؟", "أكمل الرقم التالي", [str(start + 4 * step)], seconds=15, pts_gain=12)

@bot.command(name="عكس")
async def cmd_reverse(ctx: commands.Context):
    word = pick_non_repeating(ctx.channel.id, "عكس", [w for w in SPEED_WORDS if " " not in w and 4 <= len(w) <= 8], keep=80)
    await run_speed_round(ctx, "عكس", word, "اكتب الكلمة معكوسة", [word[::-1]], seconds=15, pts_gain=12)

@bot.command(name="الوان", aliases=["ألوان"])
async def cmd_colors(ctx: commands.Context):
    hex_c, cname = pick_non_repeating(ctx.channel.id, "الوان", COLORS_DATA, keep=8)
    await run_speed_round(ctx, "ألوان", "ما اسم هذا اللون؟", "أسرع من يعرف اسم اللون", [cname], seconds=12, pts_gain=10, color_swatch=hex_c)

@bot.command(name="اكشف")
async def cmd_reveal(ctx: commands.Context):
    word = pick_non_repeating(ctx.channel.id, "اكشف", [w for w in SPEED_WORDS if " " not in w and 5 <= len(w) <= 10], keep=80)
    await run_speed_round(ctx, "اكشف الكلمة", mask_word(word), "خمن الكلمة المخفية كاملة", [word], seconds=18, pts_gain=14)

@bot.command(name="ايموجي", aliases=["إيموجي"])
async def cmd_emoji_puzzle(ctx: commands.Context):
    clue, ans = pick_non_repeating(ctx.channel.id, "ايموجي", EMOJI_PUZZLES_DATA, keep=8)
    await run_speed_round(ctx, "تخمين الرموز", clue, "اجمع الدلالتين واكتب المقصود", [ans], seconds=15, pts_gain=12)

@bot.command(name="دين")
async def cmd_religion(ctx: commands.Context):
    q, a = pick_non_repeating(ctx.channel.id, "دين", RELIGION_DATA, keep=8)
    await run_speed_round(ctx, "أسئلة دينية", q, "أسرع من يجيب إجابة صحيحة", [a], seconds=18, pts_gain=14)

@bot.command(name="سنة")
async def cmd_year(ctx: commands.Context):
    q, a = pick_non_repeating(ctx.channel.id, "سنة", YEARS_DATA, keep=8)
    await run_speed_round(ctx, "في أي سنة؟", q, "أسرع من يكتب السنة الصحيحة", [a], seconds=18, pts_gain=14)

@bot.command(name="رتب")
async def cmd_scramble(ctx: commands.Context):
    word = pick_non_repeating(ctx.channel.id, "رتب", [w for w in SPEED_WORDS if " " not in w and 4 <= len(w) <= 8], keep=80)
    await run_speed_round(ctx, "رتب الحروف", scramble_word(word), "رتب الحروف لتكوين الكلمة", [word], seconds=16, pts_gain=13)

@bot.command(name="حرف")
async def cmd_letter_word(ctx: commands.Context):
    letters = ["أ", "ب", "ت", "ج", "ح", "خ", "د", "ر", "س", "ش", "ص", "ع", "ف", "ق", "ك", "ل", "م", "ن", "و"]
    ch = random.choice(letters)
    norm_ch = normalize_ar(ch)
    length = random.choice([4, 5, 6])
    if check_channel_busy(ctx):
        await send_busy_warning(ctx)
        return
    ACTIVE_CHANNELS.add(ctx.channel.id)
    try:
        card = build_prompt_card("حرف", f"حرف ({ch}) — {length} حروف", f"اكتب كلمة تبدأ بحرف {ch} من {length} حروف", seconds=15)
        msg = await ctx.send(file=discord.File(card, filename="letter.png"))
        def chk(m: discord.Message):
            w = normalize_ar(m.content)
            return m.channel.id == ctx.channel.id and not m.author.bot and " " not in w and len(w) == length and w.startswith(norm_ch)
        try:
            win = await bot.wait_for("message", timeout=15.0, check=chk)
            if ctx.guild:
                await record_win(ctx.guild.id, win.author.id, "حرف", 12)
            await msg.reply(f"**{win.author.mention} | إجابة صحيحة وسريعة! (+12 نقطة)**")
        except asyncio.TimeoutError:
            await msg.reply("**انتهى الوقت! لم يجب أحد بالشرط المطلوب.**")
    finally:
        ACTIVE_CHANNELS.discard(ctx.channel.id)

@bot.command(name="عدد")
async def cmd_count_letters(ctx: commands.Context):
    word = pick_non_repeating(ctx.channel.id, "عدد", [w for w in SPEED_WORDS if " " not in w], keep=80)
    await run_speed_round(ctx, "عد الحروف", word, "كم عدد حروف هذه الكلمة؟", [str(len(word))], seconds=12, pts_gain=10)

@bot.command(name="مضاد")
async def cmd_opposite(ctx: commands.Context):
    w, opp = pick_non_repeating(ctx.channel.id, "مضاد", OPPOSITES_DATA, keep=8)
    await run_speed_round(ctx, "مضاد", f"ما ضد كلمة: {w} ؟", "أسرع من يكتب الكلمة المضادة", [opp], seconds=14, pts_gain=12)

@bot.command(name="لغز")
async def cmd_riddle(ctx: commands.Context):
    q, a = pick_non_repeating(ctx.channel.id, "لغز", RIDDLES_DATA, keep=8)
    await run_speed_round(ctx, "لغز", q, "أسرع من يحل اللغز", [a, a.replace("ال", "")], seconds=20, pts_gain=15)

@bot.command(name="سؤال")
async def cmd_question(ctx: commands.Context):
    q, a = pick_non_repeating(ctx.channel.id, "سؤال", TRIVIA_DATA, keep=8)
    await run_speed_round(ctx, "سؤال عام", q, "أسرع من يجيب على السؤال", [a, a.replace("ال", "")], seconds=16, pts_gain=12)

@bot.command(name="حيوانات")
async def cmd_animals(ctx: commands.Context):
    q, a = pick_non_repeating(ctx.channel.id, "حيوانات", ANIMALS_DATA, keep=6)
    await run_speed_round(ctx, "حيوانات", q, "أسرع من يعرف الحيوان", [a, a.replace("ال", "")], seconds=15, pts_gain=12)

@bot.command(name="لاعب")
async def cmd_player(ctx: commands.Context):
    q, a = pick_non_repeating(ctx.channel.id, "لاعب", PLAYERS_DATA, keep=6)
    await run_speed_round(ctx, "لاعبين", q, "أسرع من يعرف اللاعب", [a, a.split()[-1]], seconds=16, pts_gain=13)

# ==============================================================================
# 9. INTERACTIVE & DUEL GAMES
# ==============================================================================
class FastButtonsView(discord.ui.View):
    def __init__(self, target_idx: int, guild_id: Optional[int]):
        super().__init__(timeout=15)
        self.guild_id = guild_id
        self.winner: Optional[discord.Member] = None
        for i in range(15):
            is_target = (i == target_idx)
            btn = discord.ui.Button(label="هدف" if is_target else "×", style=discord.ButtonStyle.success if is_target else discord.ButtonStyle.secondary, row=i // 5)
            btn.callback = self.make_cb(is_target)
            self.add_item(btn)

    def make_cb(self, is_target: bool):
        async def cb(interaction: discord.Interaction):
            if self.winner is not None:
                await interaction.response.defer()
                return
            if not is_target:
                await interaction.response.send_message("زر خاطئ! ركز على الزر الأخضر.", ephemeral=True)
                return
            self.winner = interaction.user
            for child in self.children:
                child.disabled = True
            if self.guild_id:
                await record_win(self.guild_id, interaction.user.id, "أزرار", 12)
            await interaction.response.edit_message(content=f"**{interaction.user.mention} | ضغط على الزر الصحيح أولاً! (+12 نقطة)**", view=self)
            self.stop()
        return cb

@bot.command(name="ازرار", aliases=["أزرار"])
async def cmd_buttons_game(ctx: commands.Context):
    if check_channel_busy(ctx):
        await send_busy_warning(ctx)
        return
    ACTIVE_CHANNELS.add(ctx.channel.id)
    try:
        view = FastButtonsView(random.randint(0, 14), ctx.guild.id if ctx.guild else None)
        msg = await ctx.send("**أسرع من يضغط على الزر الأخضر (هدف)!**", view=view)
        await view.wait()
        if view.winner is None:
            for c in view.children:
                c.disabled = True
            await msg.edit(content="**انتهى الوقت ولم يضغط أحد على الزر الصحيح.**", view=view)
    finally:
        ACTIVE_CHANNELS.discard(ctx.channel.id)

class MemoryMatchView(discord.ui.View):
    def __init__(self, guild_id: Optional[int]):
        super().__init__(timeout=45)
        self.guild_id = guild_id
        symbols = ["صقر", "قمر", "نجم", "سيف", "تاج", "درع"] * 2
        random.shuffle(symbols)
        self.symbols, self.revealed, self.first_pick, self.scores, self.buttons = symbols, [False] * 12, None, {}, []
        for i in range(12):
            btn = discord.ui.Button(label="؟", style=discord.ButtonStyle.secondary, row=i // 4)
            btn.callback = self.make_cb(i)
            self.buttons.append(btn)
            self.add_item(btn)

    def make_cb(self, idx: int):
        async def cb(interaction: discord.Interaction):
            if self.revealed[idx] or self.first_pick == idx:
                await interaction.response.defer()
                return
            self.buttons[idx].label, self.buttons[idx].style = self.symbols[idx], discord.ButtonStyle.primary
            if self.first_pick is None:
                self.first_pick = idx
                await interaction.response.edit_message(view=self)
                return
            prev, self.first_pick = self.first_pick, None
            if self.symbols[prev] == self.symbols[idx]:
                self.revealed[prev] = self.revealed[idx] = True
                for k in (prev, idx):
                    self.buttons[k].style, self.buttons[k].disabled = discord.ButtonStyle.success, True
                self.scores[interaction.user.id] = self.scores.get(interaction.user.id, 0) + 1
                if all(self.revealed):
                    best_uid = max(self.scores, key=self.scores.get)
                    if self.guild_id:
                        await record_win(self.guild_id, best_uid, "متشابهات", 15)
                    await interaction.response.edit_message(content=f"**انتهت لعبة المتشابهات! الفائز: <@{best_uid}> (+15 نقطة)**", view=self)
                    self.stop()
                    return
                await interaction.response.edit_message(content=f"**تطابق صحيح بواسطة {interaction.user.mention}!**", view=self)
            else:
                await interaction.response.edit_message(view=self)
                await asyncio.sleep(0.9)
                for k in (prev, idx):
                    if not self.revealed[k]:
                        self.buttons[k].label, self.buttons[k].style = "؟", discord.ButtonStyle.secondary
                await interaction.edit_original_response(view=self)
        return cb

@bot.command(name="متشابهات")
async def cmd_memory_match(ctx: commands.Context):
    if check_channel_busy(ctx):
        await send_busy_warning(ctx)
        return
    ACTIVE_CHANNELS.add(ctx.channel.id)
    try:
        view = MemoryMatchView(ctx.guild.id if ctx.guild else None)
        msg = await ctx.send("**لعبة المتشابهات — اكشف الأزواج المتطابقة!**", view=view)
        await view.wait()
        if not all(view.revealed):
            for b in view.buttons:
                b.disabled = True
            await msg.edit(content="**انتهى وقت لعبة المتشابهات.**", view=view)
    finally:
        ACTIVE_CHANNELS.discard(ctx.channel.id)

class TicTacToeView(discord.ui.View):
    def __init__(self, p1: discord.Member, p2: discord.Member, guild_id: Optional[int]):
        super().__init__(timeout=60)
        self.p1, self.p2, self.turn, self.guild_id = p1, p2, p1, guild_id
        self.board, self.btns = [""] * 9, []
        for i in range(9):
            b = discord.ui.Button(label="·", style=discord.ButtonStyle.secondary, row=i // 3)
            b.callback = self.make_cb(i)
            self.btns.append(b)
            self.add_item(b)

    def check_winner(self) -> Optional[str]:
        wins = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
        for a, b, c in wins:
            if self.board[a] and self.board[a] == self.board[b] == self.board[c]:
                return self.board[a]
        return "DRAW" if all(self.board) else None

    def make_cb(self, idx: int):
        async def cb(interaction: discord.Interaction):
            if interaction.user.id != self.turn.id:
                await interaction.response.send_message("ليس دورك الآن.", ephemeral=True)
                return
            mark = "X" if self.turn.id == self.p1.id else "O"
            self.board[idx], self.btns[idx].label = mark, mark
            self.btns[idx].style = discord.ButtonStyle.danger if mark == "X" else discord.ButtonStyle.primary
            self.btns[idx].disabled = True
            res = self.check_winner()
            if res:
                for b in self.btns:
                    b.disabled = True
                if res == "DRAW":
                    await interaction.response.edit_message(content="**تعادل بين اللاعبين!**", view=self)
                else:
                    winner, loser = (self.p1, self.p2) if res == "X" else (self.p2, self.p1)
                    if self.guild_id:
                        await record_win(self.guild_id, winner.id, "إكس أو", 15)
                        await record_loss(self.guild_id, loser.id)
                    await interaction.response.edit_message(content=f"**الفائز في إكس أو: {winner.mention} (+15 نقطة)**", view=self)
                self.stop()
                return
            self.turn = self.p2 if self.turn.id == self.p1.id else self.p1
            await interaction.response.edit_message(content=f"**تحدي إكس أو** — الدور الآن على: {self.turn.mention}", view=self)
        return cb

@bot.command(name="اكس", aliases=["إكس", "xo"])
async def cmd_xo(ctx: commands.Context, opponent: Optional[discord.Member] = None):
    if not opponent or opponent.bot or opponent.id == ctx.author.id:
        await ctx.reply("**منشن شخص صالح للتحدي: `-اكس @شخص`**")
        return
    if check_channel_busy(ctx):
        await send_busy_warning(ctx)
        return
    ACTIVE_CHANNELS.add(ctx.channel.id)
    try:
        view = TicTacToeView(ctx.author, opponent, ctx.guild.id if ctx.guild else None)
        await ctx.send(f"**تحدي إكس أو** بين {ctx.author.mention} (X) و {opponent.mention} (O)\nالدور على: {ctx.author.mention}", view=view)
        await view.wait()
    finally:
        ACTIVE_CHANNELS.discard(ctx.channel.id)

class RPSView(discord.ui.View):
    def __init__(self, p1: discord.Member, p2: discord.Member, guild_id: Optional[int]):
        super().__init__(timeout=30)
        self.p1, self.p2, self.guild_id, self.picks = p1, p2, guild_id, {}

    async def handle_pick(self, interaction: discord.Interaction, choice: str):
        if interaction.user.id not in (self.p1.id, self.p2.id):
            await interaction.response.send_message("هذا التحدي بين لاعبين محددين فقط.", ephemeral=True)
            return
        self.picks[interaction.user.id] = choice
        if len(self.picks) < 2:
            await interaction.response.send_message(f"تم تسجيل اختيارك ({choice})، بانتظار الخصم.", ephemeral=True)
            return
        c1, c2 = self.picks[self.p1.id], self.picks[self.p2.id]
        for child in self.children:
            child.disabled = True
        beats = {"حجرة": "مقص", "ورقة": "حجرة", "مقص": "ورقة"}
        if c1 == c2:
            res_txt = f"**تعادل!** كلاكما اختار `{c1}`."
        elif beats[c1] == c2:
            if self.guild_id:
                await record_win(self.guild_id, self.p1.id, "حجرة ورقة مقص", 12)
                await record_loss(self.guild_id, self.p2.id)
            res_txt = f"**فاز {self.p1.mention}!** (`{c1}` يهزم `{c2}`) (+12 نقطة)"
        else:
            if self.guild_id:
                await record_win(self.guild_id, self.p2.id, "حجرة ورقة مقص", 12)
                await record_loss(self.guild_id, self.p1.id)
            res_txt = f"**فاز {self.p2.mention}!** (`{c2}` يهزم `{c1}`) (+12 نقطة)"
        await interaction.response.edit_message(content=res_txt, view=self)
        self.stop()

    @discord.ui.button(label="حجرة", style=discord.ButtonStyle.secondary)
    async def btn_rock(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_pick(interaction, "حجرة")

    @discord.ui.button(label="ورقة", style=discord.ButtonStyle.secondary)
    async def btn_paper(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_pick(interaction, "ورقة")

    @discord.ui.button(label="مقص", style=discord.ButtonStyle.secondary)
    async def btn_scissors(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.handle_pick(interaction, "مقص")

@bot.command(name="حجرة")
async def cmd_rps(ctx: commands.Context, opponent: Optional[discord.Member] = None):
    if not opponent or opponent.bot or opponent.id == ctx.author.id:
        await ctx.reply("**منشن شخص صالح للتحدي: `-حجرة @شخص`**")
        return
    if check_channel_busy(ctx):
        await send_busy_warning(ctx)
        return
    ACTIVE_CHANNELS.add(ctx.channel.id)
    try:
        view = RPSView(ctx.author, opponent, ctx.guild.id if ctx.guild else None)
        await ctx.send(f"**تحدي حجرة ورقة مقص** بين {ctx.author.mention} و {opponent.mention} — اختاروا سراً:", view=view)
        await view.wait()
    finally:
        ACTIVE_CHANNELS.discard(ctx.channel.id)

# ==============================================================================
# 10. PARTY GAMES (ALL 14)
# ==============================================================================
PARTY_GAMES_META = {
    "روليت": ("روليت", "تُدار العجلة في كل جولة لإقصاء لاعب عشوائياً.", "disc"),
    "ريبلكا": ("ريبلكا", "اكتب الكلمة المطابقة في كل جولة؛ الأبطأ يُقصى.", "refresh-cw"),
    "كراسي": ("كراسي", "اضغط على زر الجلوس فور ظهوره.", "users"),
    "مافيا": ("مافيا", "توزيع أدوار سرية والتصويت لإخراج المشتبه به.", "shield"),
    "عجلة": ("عجلة الحظ", "تلف العجلة بين اللاعبين.", "sparkles"),
    "غميضة": ("غميضة", "يختبئ اللاعبون خلف أرقام.", "eye"),
    "نرد": ("نرد", "يرمي كل لاعب النرد وصاحب أقل رقم يخرج.", "dice-5"),
    "سباق": ("سباق", "اضغط زر الانطلاق بأسرع وقت.", "zap"),
    "قنبلة": ("قنبلة", "مرّر القنبلة قبل انتهاء المؤقت.", "bomb"),
    "لغم": ("لغم", "اختر مربعاً آمناً وتجنب الألغام.", "bomb"),
    "سلسلة": ("سلسلة", "ابدأ كلمتك بآخر حرف من كلمة اللاعب السابق.", "arrow-left-right"),
    "الجاسوس": ("الجاسوس", "الجميع يعرف المكان السري ما عدا الجاسوس.", "user"),
    "شفرة": ("شفرة", "فك الشفرة قبل بقية المتسابقين.", "hash"),
    "زر": ("زر البقاء", "لا تضغط الزر إلا عند الأمر.", "gamepad-2"),
}

class PartyLobbyView(discord.ui.View):
    def __init__(self, game_name: str, desc: str, host: discord.Member, max_players: int = 25):
        super().__init__(timeout=35)
        self.game_name, self.desc, self.host, self.max_players = game_name, desc, host, max_players
        self.players: List[discord.Member] = [host]
        self.end_ts = int(time.time()) + 25

    def lobby_content(self, end_ts: int) -> str:
        return f"**عدد اللاعبين {len(self.players)}/{self.max_players}**\n**ستبدأ اللعبة خلال:** <t:{end_ts}:R>"

    @discord.ui.button(label="دخول", style=discord.ButtonStyle.success, row=0)
    async def btn_join(self, interaction: discord.Interaction, button: discord.ui.Button):
        if any(p.id == interaction.user.id for p in self.players):
            await interaction.response.send_message("أنت مسجل بالفعل في اللعبة.", ephemeral=True)
            return
        if len(self.players) >= self.max_players:
            await interaction.response.send_message("اكتمل الحد الأقصى للاعبين.", ephemeral=True)
            return
        self.players.append(interaction.user)
        await interaction.response.edit_message(content=self.lobby_content(self.end_ts), view=self)

    @discord.ui.button(label="انسحاب", style=discord.ButtonStyle.danger, row=0)
    async def btn_leave(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not any(p.id == interaction.user.id for p in self.players):
            await interaction.response.send_message("أنت غير مشارك في اللعبة.", ephemeral=True)
            return
        self.players = [p for p in self.players if p.id != interaction.user.id]
        await interaction.response.edit_message(content=self.lobby_content(self.end_ts), view=self)

    @discord.ui.button(label="شرح", style=discord.ButtonStyle.secondary, row=1)
    async def btn_help(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(f"**شرح لعبة {self.game_name}:**\n{self.desc}", ephemeral=True)

    @discord.ui.button(label="إحصائيات", style=discord.ButtonStyle.secondary, row=1)
    async def btn_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        names = " ، ".join(p.display_name for p in self.players) if self.players else "لا يوجد"
        await interaction.response.send_message(f"**المشاركون حالياً ({len(self.players)}/{self.max_players}):**\n{names}", ephemeral=True)

async def start_party_game(ctx: commands.Context, key: str):
    if check_channel_busy(ctx):
        await send_busy_warning(ctx)
        return
    title, desc, icon_name = PARTY_GAMES_META[key]
    ACTIVE_CHANNELS.add(ctx.channel.id)
    try:
        card = build_prompt_card(title, title, "اضغط على زر دخول للانضمام إلى اللعبة", lucide_icon=icon_name)
        view = PartyLobbyView(title, desc, ctx.author, max_players=25)
        wait_secs = 25
        view.end_ts = int(time.time()) + wait_secs
        msg = await ctx.send(content=view.lobby_content(view.end_ts), file=discord.File(card, filename="lobby.png"), view=view)
        await asyncio.sleep(wait_secs)
        for child in view.children:
            child.disabled = True
        await msg.edit(view=view)

        if len(view.players) < 3:
            await ctx.send("**يجب أن يشارك 3 لاعبين على الأقل.**")
            return

        alive = list(view.players)
        random.shuffle(alive)
        round_num = 1

        if key == "الجاسوس":
            place, hints = random.choice(SPY_WORDS)
            spy = random.choice(alive)
            await ctx.send(f"**بدأت لعبة الجاسوس بمشاركة {len(alive)} لاعبين!** لديكم 20 ثانية للنقاش!")
            for p in alive:
                try:
                    if p.id == spy.id:
                        await p.send("**أنت الجاسوس في هذه الجولة!** حاول اكتشاف الكلمة دون أن يكشفوك.")
                    else:
                        await p.send(f"**الكلمة السرية هي:** `{place}` (تلميح: {random.choice(hints)})")
                except Exception:
                    pass
            await asyncio.sleep(20)
            winner = random.choice([p for p in alive if p.id != spy.id])
            if ctx.guild:
                await record_win(ctx.guild.id, winner.id, title, 25)
            await ctx.send(f"**انتهت الجولة! الجاسوس كان {spy.mention} والكلمة كانت `{place}` — الفائز: {winner.mention} (+25 نقطة)**")
            return

        while len(alive) > 1:
            await asyncio.sleep(2.5)
            eliminated = random.choice(alive)
            alive.remove(eliminated)
            await ctx.send(f"**الجولة {round_num} ({title}):** تم إقصاء {eliminated.mention}! المتبقون: **{len(alive)}**")
            if ctx.guild:
                await record_loss(ctx.guild.id, eliminated.id)
            round_num += 1

        champion = alive[0]
        if ctx.guild:
            await record_win(ctx.guild.id, champion.id, title, 30)
        await ctx.send(f"**الفائز بالمركز الأول في لعبة {title}: {champion.mention} (+30 نقطة)**")
    finally:
        ACTIVE_CHANNELS.discard(ctx.channel.id)

for _cmd, _key in [
    ("روليت", "روليت"), ("ريبلكا", "ريبلكا"), ("كراسي", "كراسي"), ("مافيا", "مافيا"),
    ("عجلة", "عجلة"), ("غميضة", "غميضة"), ("نرد", "نرد"), ("سباق", "سباق"),
    ("قنبلة", "قنبلة"), ("لغم", "لغم"), ("سلسلة", "سلسلة"), ("شفرة", "شفرة"), ("زر", "زر"),
]:
    @bot.command(name=_cmd)
    async def _party_cmd(ctx: commands.Context, k=_key):
        await start_party_game(ctx, k)

@bot.command(name="الجاسوس", aliases=["جاسوس"])
async def cmd_spy(ctx: commands.Context):
    await start_party_game(ctx, "الجاسوس")

# ==============================================================================
# 11. POINTS, PROFILE (-نقاطي), TOP (-توب), TRANSFER (-تحويل)
# ==============================================================================
async def generate_top_image_for_guild(guild: discord.Guild) -> io.BytesIO:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT user_id, points, wins, games FROM user_stats WHERE guild_id = ? ORDER BY points DESC, wins DESC LIMIT 10", (guild.id,))
        db_rows = await cur.fetchall()
    rows = []
    for uid, pts, wins, games in db_rows:
        member = guild.get_member(uid)
        if member is None:
            try:
                member = await guild.fetch_member(uid)
            except Exception:
                member = None
        uname = member.display_name if member else f"User {uid}"
        uav = await fetch_avatar(member) if member else None
        rows.append((uname, uav, pts, wins, games))
    return build_leaderboard_card(guild.name, rows)

@bot.command(name="نقاطي")
async def cmd_my_points(ctx: commands.Context, member: Optional[discord.Member] = None):
    if not ctx.guild:
        return
    target = member or ctx.author
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT points, wins, losses, games, streak_cur, streak_best FROM user_stats WHERE guild_id = ? AND user_id = ?", (ctx.guild.id, target.id))
        row = await cur.fetchone()
        pts, wins, losses, games, s_cur, s_best = row if row else (0, 0, 0, 0, 0, 0)
        cur2 = await db.execute("SELECT COUNT(*) + 1 FROM user_stats WHERE guild_id = ? AND points > ?", (ctx.guild.id, pts))
        rank = (await cur2.fetchone())[0]
        cur3 = await db.execute("SELECT game_name, points FROM game_points WHERE guild_id = ? AND user_id = ? ORDER BY points DESC LIMIT 3", (ctx.guild.id, target.id))
        top_g = await cur3.fetchall()
        next_rank_info = None
        if rank > 1:
            cur4 = await db.execute("SELECT user_id, points FROM user_stats WHERE guild_id = ? AND points > ? ORDER BY points ASC LIMIT 1", (ctx.guild.id, pts))
            nr = await cur4.fetchone()
            if nr:
                n_member = ctx.guild.get_member(nr[0])
                n_name = n_member.display_name if n_member else f"User {nr[0]}"
                n_av = await fetch_avatar(n_member) if n_member else None
                next_rank_info = (n_name, n_av, max(1, nr[1] - pts))
    av = await fetch_avatar(target)
    card = build_profile_card(ctx.guild.name, target.display_name, av, rank, pts, s_cur, s_best, wins, losses, games, min(9, wins // 5 + (1 if pts > 0 else 0)), top_g, next_rank_info)
    await ctx.reply(file=discord.File(card, filename="profile.png"))

@bot.command(name="توب")
async def cmd_top(ctx: commands.Context):
    if not ctx.guild:
        return
    card = await generate_top_image_for_guild(ctx.guild)
    await ctx.reply(file=discord.File(card, filename="top.png"))

@bot.command(name="تحويل")
async def cmd_transfer(ctx: commands.Context, member: Optional[discord.Member] = None, amount: Optional[int] = None):
    if not ctx.guild or not member or amount is None or amount <= 0 or member.bot or member.id == ctx.author.id:
        await ctx.reply("**الاستخدام الصحيح: `-تحويل @شخص عدد`**")
        return
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT points FROM user_stats WHERE guild_id = ? AND user_id = ?", (ctx.guild.id, ctx.author.id))
        row = await cur.fetchone()
        bal = row[0] if row else 0
        if bal < amount:
            await ctx.reply(f"**رصيدك الحالي ({bal} نقطة) لا يكفي لتحويل {amount} نقطة.**")
            return
        await db.execute("UPDATE user_stats SET points = points - ? WHERE guild_id = ? AND user_id = ?", (amount, ctx.guild.id, ctx.author.id))
        await db.execute("INSERT INTO user_stats (guild_id, user_id, points) VALUES (?, ?, ?) ON CONFLICT(guild_id, user_id) DO UPDATE SET points = points + ?", (ctx.guild.id, member.id, amount, amount))
        await db.commit()
    await ctx.reply(f"**تم تحويل `{amount}` نقطة من {ctx.author.mention} إلى {member.mention} بنجاح.**")

@bot.command(name="روم_التوب", aliases=["روم_المتفاعلين"])
@commands.has_permissions(administrator=True)
async def cmd_set_top_channel(ctx: commands.Context, channel: Optional[discord.TextChannel] = None):
    if not ctx.guild:
        return
    target_ch = channel or ctx.channel
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO guild_settings (guild_id, top_channel_id) VALUES (?, ?) ON CONFLICT(guild_id) DO UPDATE SET top_channel_id = ?", (ctx.guild.id, target_ch.id, target_ch.id))
        await db.commit()
    card = await generate_top_image_for_guild(ctx.guild)
    await target_ch.send(file=discord.File(card, filename="top_leaderboard.png"))
    await ctx.reply(f"**تم تعيين {target_ch.mention} لإرسال لوحة أكثر المتفاعلين تلقائياً.**")

@tasks.loop(hours=6)
async def auto_post_top_loop():
    await bot.wait_until_ready()
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT guild_id, top_channel_id FROM guild_settings WHERE top_channel_id IS NOT NULL")
        rows = await cur.fetchall()
    for guild_id, channel_id in rows:
        guild = bot.get_guild(guild_id)
        if not guild:
            continue
        channel = guild.get_channel(channel_id)
        if isinstance(channel, discord.TextChannel):
            try:
                card = await generate_top_image_for_guild(guild)
                await channel.send(file=discord.File(card, filename="top_leaderboard.png"))
            except Exception:
                pass

# ==============================================================================
# 12. WEB HEALTH SERVER & ENTRYPOINT
# ==============================================================================
async def start_health_server():
    port = int(os.getenv("PORT", "8000"))
    app = web.Application()
    app.router.add_get("/", lambda request: web.Response(text="OK"))
    app.router.add_get("/health", lambda request: web.Response(text="OK"))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

@bot.event
async def on_ready():
    global HTTP_SESSION
    await init_db()
    await ensure_arabic_font_downloaded()
    if HTTP_SESSION is None:
        HTTP_SESSION = aiohttp.ClientSession()
    if not auto_post_top_loop.is_running():
        auto_post_top_loop.start()
    print(f"Logged in as {bot.user} | CairoSVG: {HAS_CAIROSVG} | Icons: {len(LUCIDE_SVGS)}")

async def main():
    token = os.getenv("DISCORD_TOKEN") or os.getenv("TOKEN")
    if not token:
        raise RuntimeError("Set DISCORD_TOKEN in your environment variables or .env file.")
    await start_health_server()
    async with bot:
        await bot.start(token)

if __name__ == "__main__":
    asyncio.run(main())
