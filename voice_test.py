import asyncio, os
import edge_tts

TEXT = os.environ["TEXT"]
RATE = int(os.environ.get("RATE", "0") or 0)
PITCH = int(os.environ.get("PITCH", "0") or 0)
VOICES = [v.strip() for v in os.environ.get("VOICES", "").split(",") if v.strip()]


async def main():
    allv = await edge_tts.list_voices()
    arabic = sorted(v["ShortName"] for v in allv if v["Locale"].startswith("ar-"))
    print("الاصوات العربية المتاحة:")
    for name in arabic:
        print("  ", name)

    for v in VOICES:
        if v not in arabic:
            print("تخطي (غير موجود):", v)
            continue
        out = "test_" + v.replace("Neural", "") + ".mp3"
        await edge_tts.Communicate(
            TEXT, v, rate=f"{RATE:+d}%", pitch=f"{PITCH:+d}Hz"
        ).save(out)
        print("تم:", out)

asyncio.run(main())
