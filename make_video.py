import asyncio, subprocess, math, random
import edge_tts, arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont, ImageFilter, features

W, H, FPS = 1280, 720, 20
VOICE = "ar-SA-HamedNeural"

# ================= إعدادات الصوت (عدّل الأرقام فقط) =================
PITCH_HZ = 0      # الطبقة: سالب = أغلظ، موجب = أرفع (من -20 إلى +20)
AGE = 0.95        # العمر: 0.95 أكبر سناً ... 1.15 أصغر سناً
SHARP = 8         # الحدة: لمعان ووضوح الحروف (من 0 إلى 8)
WARM = 6          # الدفء: عمق ونعومة (من 0 إلى 6)
STYLE = "lively"  # الأسلوب: lively حيوي / calm هادئ / dark مرعب
SPEED = 0         # السرعة العامة (من -10 إلى +10)
REVERB = 0.10     # الصدى (0 = بدون، حتى 0.3)
PAUSE = 0.6       # وقفة بين المشاهد بالثواني
# ====================================================================

# لكل نوع مشهد: (السرعة %، الطبقة Hz)
PRESETS = {
    "lively": {"normal": (10, 3), "calm": (5, 1), "tense": (-2, -1),
               "shock": (16, 7), "slow": (-4, -2)},
    "calm":   {"normal": (-2, -1), "calm": (-6, -2), "tense": (-10, -4),
               "shock": (6, 2), "slow": (-12, -5)},
    "dark":   {"normal": (-6, -3), "calm": (-8, -4), "tense": (-14, -6),
               "shock": (8, 3), "slow": (-16, -7)},
}
MOODS = PRESETS.get(STYLE, PRESETS["lively"])

# (النص، نوع المشهد)
SCENES = [
    ("الساعة ثلاثة الفجر، والبيت كله نايم. وأنا الوحيد اللي صاحي، جالس في غرفتي.", "normal"),
    ("وفجأة سمعت طقتين خفيفات على الباب. ثنتين بس، وبعدها سكوت.", "calm"),
    ("قلت أكيد أمي قامت تشرب موية، فناديتها. وما أحد رد علي.", "normal"),
    ("قمت بشويش وروحت عند الباب. وإذا الطق يرجع، بس هالمرة جاي من تحت السرير.", "tense"),
    ("قلبي وقف! لأني تذكرت إني ساكن لحالي في البيت من أسبوع، وأمي مسافرة.", "shock"),
    ("مسكت الجوال وشغلت الكشاف، ونزلت أطالع تحت السرير بهدوء.", "slow"),
    ("ما لقيت شي، إلا ورقة قديمة مكتوب فيها بخط يرجف: لا تفتح الباب.", "slow"),
    ("وفي نفس اللحظة، الباب اللي ورايا انفتح لحاله.", "tense"),
    ("التفتّ بسرعة، وما شفت أحد. بس على الأرض آثار أقدام مبلولة، داخلة الغرفة وما طلعت.", "shock"),
    ("ومن يومها، كل ما ضربت الساعة ثلاث، أسمع الطقتين. بس الحين عرفت إنهم مو جايين من برا.", "slow"),
]

font_path = subprocess.check_output(
    ["fc-match", "-f", "%{file}", "Noto Naskh Arabic:bold"]).decode()
font = ImageFont.truetype(font_path, 44)
RAQM = features.check("raqm")
targs = {"direction": "rtl", "language": "ar"} if RAQM else {}


def shape(t):
    return t if RAQM else get_display(arabic_reshaper.reshape(t))


_probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))


def wrap(text, maxw):
    lines, cur = [], ""
    for w in text.split():
        test = (cur + " " + w).strip()
        if _probe.textlength(shape(test), font=font, **targs) <= maxw:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def make_sub(text):
    lines = wrap(text, 1050)
    lh = 70
    box_h = lh * len(lines) + 30
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    top = H - 50 - box_h
    d.rounded_rectangle((100, top, W - 100, H - 50), 24, fill=(0, 0, 0, 160))
    for k, l in enumerate(lines):
        d.text((W // 2, top + 15 + lh * k + lh // 2), shape(l), font=font,
               fill=(255, 255, 255, 255), anchor="mm", **targs)
    return ov


# ---------- الخلفية ----------
random.seed(7)
base = Image.new("RGB", (W, H))
bd = ImageDraw.Draw(base)
for y in range(H):
    t = y / H
    bd.line((0, y, W, y), fill=(int(8 + 20 * t), int(10 + 14 * t), int(28 + 22 * t)))
for _ in range(120):
    x, y = random.randint(0, W), random.randint(0, int(H * 0.55))
    r = random.choice([1, 1, 2])
    bd.ellipse((x, y, x + r, y + r), fill=(200, 200, 220))
bd.ellipse((980, 70, 1100, 190), fill=(225, 225, 205))
bd.ellipse((1005, 92, 1030, 117), fill=(200, 200, 180))
bd.rectangle((0, 560, W, H), fill=(5, 6, 10))
bd.polygon([(380, 560), (380, 330), (520, 230), (660, 330), (660, 560)], fill=(4, 4, 8))
bd.rectangle((590, 240, 620, 300), fill=(4, 4, 8))
bd.line((200, 560, 205, 330), fill=(3, 3, 6), width=14)
for (x1, y1, x2, y2) in [(205, 400, 120, 330), (204, 370, 290, 300),
                         (203, 340, 150, 270), (205, 350, 250, 260),
