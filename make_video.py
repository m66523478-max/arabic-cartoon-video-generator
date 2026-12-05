import asyncio, subprocess, math, random, re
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

PRESETS = {
    "lively": {"normal": (10, 3), "calm": (5, 1), "tense": (-2, -1), "shock": (16, 7), "slow": (-4, -2)},
    "calm": {"normal": (-2, -1), "calm": (-6, -2), "tense": (-10, -4), "shock": (6, 2), "slow": (-12, -5)},
    "dark": {"normal": (-6, -3), "calm": (-8, -4), "tense": (-14, -6), "shock": (8, 3), "slow": (-16, -7)},
}
MOODS = PRESETS.get(STYLE, PRESETS["lively"])

# النص بالتشكيل (للصوت)، والترجمة تُعرض بدون تشكيل تلقائياً
SCENES = [
    ("السَّاعَةْ ثَلَاثْ الفَجْرْ، وَالبَيْتْ كُلُّهْ نَايِمْ. وَأَنَا الوَحِيدْ اللِّي صَاحِي، جَالِسْ فِي غُرْفَتِي.", "normal"),
    ("وَفَجْأَةْ سِمِعْتْ طَقَّتَيْنْ خَفِيفَاتْ عَلَى البَابْ. ثِنْتَيْنْ بَسْ، وَبَعْدَهَا سُكُوتْ.", "calm"),
    ("قُلْتْ أَكِيدْ أُمِّي قَامَتْ تِشْرَبْ مَوِيَّهْ، فَنَادَيْتْهَا. وَمَا أَحَدْ رَدّْ عَلِيّ.", "normal"),
    ("قُمْتْ بِشْوَيْشْ وَرُحْتْ عِنْدْ البَابْ. وَإِذَا الطَّقْ يِرْجَعْ، بَسْ هَالمَرَّةْ جَايْ مِنْ تَحْتْ السِّرِيرْ.", "tense"),
    ("قَلْبِي وِقِفْ! لِأَنِّي تَذَكَّرْتْ إِنِّي سَاكِنْ لِحَالِي فِي البَيْتْ مِنْ أُسْبُوعْ، وَأُمِّي مُسَافِرَةْ.", "shock"),
    ("مَسَكْتْ الجَوَّالْ وَشَغَّلْتْ الكَشَّافْ، وَنَزَلْتْ أَطَالِعْ تَحْتْ السِّرِيرْ بِهُدُوءْ.", "slow"),
    ("مَا لَقِيتْ شِي، إِلَّا وَرَقَةْ قَدِيمَةْ مَكْتُوبْ فِيهَا بِخَطّْ يِرْجِفْ: لَا تِفْتَحْ البَابْ.", "slow"),
    ("وَفِي نَفْسْ اللَّحْظَةْ، البَابْ اللِّي وَرَايْ انْفَتَحْ لَحَالُهْ.", "tense"),
    ("الْتَفَتُّ بِسُرْعَةْ، وَمَا شِفْتْ أَحَدْ. بَسْ عَلَى الأَرْضْ آثَارْ أَقْدَامْ مَبْلُولَةْ، دَاخْلَةْ الغُرْفَةْ وَمَا طَلَعَتْ.", "shock"),
    ("وَمِنْ يَوْمِهَا، كُلْ مَا ضَرَبَتْ السَّاعَةْ ثَلَاثْ، أَسْمَعْ الطَّقَّتَيْنْ. بَسْ الحِينْ عَرَفْتْ إِنَّهُمْ مُو جَايِينْ مِنْ بَرَّا.", "slow"),
]


def strip(t):
    return re.sub("[\u064B-\u0652]", "", t)


font_path = subprocess.check_output(["fc-match", "-f", "%{file}", "Noto Naskh Arabic:bold"]).decode()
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
        cy = top + 15 + lh * k + lh // 2
        d.text((W // 2, cy), shape(l), font=font, fill=(255, 255, 255, 255), anchor="mm", **targs)
    return ov


# ---------- الخلفية ----------
random.seed(7)
base = Image.new("RGB", (W, H))
bd = ImageDraw.Draw(base)
for y in range(H):
    t = y / H
    bd.line((0, y, W, y), fill=(int(8 + 20 * t), int(10 + 14 * t), int(28 + 22 * t)))
for _ in range(120):
    x = random.randint(0, W)
    y = random.randint(0, int(H * 0.55))
    r = random.choice([1, 1, 2])
    bd.ellipse((x, y, x + r, y + r), fill=(200, 200, 220))
bd.ellipse((980, 70, 1100, 190), fill=(225, 225, 205))
bd.ellipse((1005, 92, 1030, 117), fill=(200, 200, 180))
bd.rectangle((0, 560, W, H), fill=(5, 6, 10))
bd.polygon([(380, 560), (380, 330), (520, 230), (660, 330), (660, 560)], fill=(4, 4, 8))
bd.rectangle((590, 240, 620, 300), fill=(4, 4, 8))
bd.line((200, 560, 205, 330), fill=(3, 3, 6), width=14)

branches = "205,400,120,330;204,370,290,300;203,340,150,270;205,350,250,260;120,330,90,290;290,300,330,310"
for seg in branches.split(";"):
    x1, y1, x2, y2 = map(int, seg.split(","))
    bd.line((x1, y1, x2, y2), fill=(3, 3, 6), width=6)

fog = Image.new("RGBA", (2 * W, H), (0, 0, 0, 0))
fd = ImageDraw.Draw(fog)
for _ in range(14):
    x = random.randint(0, 2 * W)
    y = random.randint(470, 640)
    rx = random.randint(180, 360)
    ry = random.randint(30, 60)
    fd.ellipse((x - rx, y - ry, x + rx, y + ry), fill=(170, 175, 190, 60))
fog = fog.filter(ImageFilter.GaussianBlur(35))


def draw_dynamic(img, i, sc):
    d = ImageDraw.Draw(img)
    flick = 0.55 + 0.45 * math.sin(i / 5.0) * math.sin(i / 13.0)
    if random.random() < 0.04:
        flick = 0.1
    c = (int(230 * flick), int(170 * flick), int(60 * flick))
    d.rectangle((470, 400, 520, 460), fill=c)
    d.line((495, 400, 495, 460), fill=(4, 4, 8), width=3)
    d.line((470, 430, 520, 430), fill=(4, 4, 8), width=3)
    if sc >= 5:
        g = int(150 + 100 * math.sin(i / 9) ** 2)
        d.ellipse((315, 465, 327, 475), fill=(g, 0, 0))
        d.ellipse((342, 465, 354, 475), fill=(g, 0, 0))


# ---------- الصوت ----------
async def tts_all():
    for k, (t, mood) in enumerate(SCENES):
        rate, pitch = MOODS[mood]
        rate = max(-50, min(50, rate + SPEED))
        pitch = max(-50, min(50, pitch + PITCH_HZ))
        r_txt = f"{int(rate):+d}%"
        p_txt = f"{int(pitch):+d}Hz"
        await edge_tts.Communicate(t, VOICE, rate=r_txt, pitch=p_txt).save(f"s{k}.mp3")

asyncio.run(tts_all())


def duration(f):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", f])
    return float(out.decode().strip())


SR = int(24000 * AGE)
fx = []
fx.append(f"asetrate={SR}")
fx.append("aresample=24000")
fx.append(f"atempo={1.0 / AGE:.4f}")
fx.append(f"equalizer=f=160:width_type=q:width=1:g={WARM}")
fx.append(f"equalizer=f=6500:width_type=q:width=1:g={-WARM * 0.8:.1f}")
fx.append(f"equalizer=f=3500:width_type=q:width=1:g={SHARP}")
fx.append("acompressor=threshold=-20dB:ratio=3:attack=5:release=80")
if REVERB > 0:
    fx.append(f"aecho=0.8:0.85:45:{REVERB}")
fx.append("loudnorm=I=-16:TP=-1.5:LRA=11")
fx.append(f"apad=pad_dur={PAUSE}")
VOICE_FX = ",".join(fx)

durs = []
with open("list.txt", "w") as lst:
    for k in range(len(SCENES)):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"s{k}.mp3", "-af", VOICE_FX, "-ar", "24000", "-ac", "1", f"s{k}.wav"], check=True)
        durs.append(duration(f"s{k}.wav"))
        lst.write(f"file 's{k}.wav'\n")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "all.wav"], check=True)

ends, acc = [], 0.0
for d_ in durs:
    acc += d_
    ends.append(acc)
FRAMES = int((acc + 1.0) * FPS)
subs = [make_sub(strip(s[0])) for s in SCENES]

cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "all.wav", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", "video.mp4"]
ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)

black = Image.new("RGB", (W, H))
for i in range(FRAMES):
    t = i / FPS
    sc = next((k for k, e in enumerate(ends) if t < e), len(SCENES) - 1)
    frame = base.copy()
    draw_dynamic(frame, i, sc)
    off = int(640 + 640 * math.sin(i / 200))
    piece = fog.crop((off, 0, off + W, H))
    frame.paste(piece, (0, 0), piece)
    if t < acc:
        frame.paste(subs[sc], (0, 0), subs[sc])
    a = min(1.0, i / 20, (FRAMES - i) / 30)
    if a < 1.0:
        frame = Image.blend(black, frame, max(a, 0.0))
    ff.stdin.write(frame.tobytes())

ff.stdin.close()
ff.wait()
