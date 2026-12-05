import asyncio, subprocess, math
import edge_tts, arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont, features

TEXT = "مرحباً! هذا أول فيديو كرتوني"
W, H, FPS = 1280, 720, 24

font_path = subprocess.check_output(
    ["fc-match", "-f", "%{file}", "Noto Naskh Arabic:bold"]).decode()
font = ImageFont.truetype(font_path, 70)

if features.check("raqm"):
    shown = TEXT
    text_args = {"direction": "rtl", "language": "ar"}
else:
    shown = get_display(arabic_reshaper.reshape(TEXT))
    text_args = {}

asyncio.run(edge_tts.Communicate(TEXT, "ar-SA-HamedNeural").save("voice.mp3"))

dur = float(subprocess.check_output([
    "ffprobe", "-v", "error", "-show_entries", "format=duration",
    "-of", "default=noprint_wrappers=1:nokey=1", "voice.mp3"]).decode().strip())
FRAMES = int((dur + 0.5) * FPS)

ff = subprocess.Popen([
    "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
    "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
    "-i", "voice.mp3", "-c:v", "libx264", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "video.mp4"], stdin=subprocess.PIPE)

for i in range(FRAMES):
    img = Image.new("RGB", (W, H), (135, 206, 235))
    d = ImageDraw.Draw(img)
    y = 400 - abs(math.sin(i / 6)) * 120
    d.ellipse((540, y - 100, 740, y + 100), fill=(255, 200, 0))
    d.ellipse((590, y - 40, 615, y - 10), fill="black")
    d.ellipse((665, y - 40, 690, y - 10), fill="black")
    d.arc((595, y - 20, 685, y + 60), 20, 160, fill="black", width=6)
    d.text((W // 2, 130), shown, font=font, fill="white", anchor="mm", **text_args)
    ff.stdin.write(img.tobytes())

ff.stdin.close()
ff.wait()
