"""Bölüm 01 səslərini Google Gemini TTS ilə hazırlayır.

Hər replika ayrıca WAV faylı olur (audio/NN_ad.wav), sonra hamısı
pauzalarla birləşdirilir (audio/dialoq.wav). timings.json-a hər replikanın
başlama və bitmə saniyəsi yazılır, alt yazılar bu vaxtlara oturdulur.

İstifadə: python3 tts.py            (bütün replikalar)
          python3 tts.py 3 5        (yalnız 3 və 5-ci replikaları yenidən hazırla)

API açarı: mühitdə GEMINI_API_KEY dəyişəni, ya da proxy-nin əlavə etdiyi
x-goog-api-key başlığı (Network secret).
"""
import base64, json, os, subprocess, sys, urllib.request, wave
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "audio"
MODEL = os.environ.get("TTS_MODEL", "gemini-2.5-pro-preview-tts")
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

VOICES = {"NƏRMİN": "Sulafat", "MURAD": "Charon"}
STYLE = {
    "NƏRMİN": "Azərbaycan dilində, isti, sakit, inamlı və tələsmədən danış:",
    "MURAD": "Azərbaycan dilində, alçaq, yorğun və bir az utancaq səslə danış:",
}

# (danışan, mətn, əvvəlki replikadan sonrakı pauza saniyə ilə)
LINES = [
    ("MURAD",  "Son dəfə. Bir dəfə də qoyum, hamısını qaytarım.", 0.4),
    ("NƏRMİN", "Bu cümləni neçənci dəfədir deyirsən, Murad?", 0.5),
    ("NƏRMİN", "Buna «itkini qovmaq» deyirlər. Beynin səni aldadır: «udmaq yaxındır» deyir. Yaxın deyil.", 0.6),
    ("MURAD",  "Bilirəm... amma o istək gələndə dayana bilmirəm.", 0.5),
    ("NƏRMİN", "İstək dalğa kimidir. Gəlir, böyüyür, keçir. Sadəcə iyirmi dəqiqə gözlə. Çıx, gəz, kimisə yığ.", 0.6),
    ("NƏRMİN", "Sonra yolları bağla. Tətbiqləri sil, saytları blokla, özünü qadağa siyahısına yazdır.", 0.5),
    ("MURAD",  "Bəs pul? Kart cibimdə olanda...", 0.4),
    ("NƏRMİN", "Kartı bir müddət etibar etdiyin adama ver. Nağd pulla gəz.", 0.6),
    ("MURAD",  "Utanıram. Kimə deyim bunu?", 0.4),
    ("NƏRMİN", "Qumar asılılığı xəstəlikdir, zəiflik deyil. Psixoloqlar bunu müalicə edir. Dəstək qrupları var.", 0.6),
    ("MURAD",  "Bəs yenə yıxılsam?", 0.4),
    ("NƏRMİN", "Qalxarsan. Təkrar düşmək son deyil. Saymağa yenidən başlayarsan.", 0.7),
    ("NƏRMİN", "Ən böyük uduş, dayandığın gündür.", 0.6),
    ("MURAD",  "Bu gün birinci gündür.", 0.0),
]
RATE = 24000


def synth(speaker, text):
    body = {
        "contents": [{"parts": [{"text": f"{STYLE[speaker]} {text}"}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICES[speaker]}}},
        },
    }
    headers = {"Content-Type": "application/json"}
    key = os.environ.get("GEMINI_API_KEY")
    if key:
        headers["x-goog-api-key"] = key
    req = urllib.request.Request(URL, json.dumps(body).encode(), headers)
    with urllib.request.urlopen(req, timeout=180) as r:
        data = json.load(r)
    return base64.b64decode(data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])


def write_wav(path, pcm):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(pcm)


def trim(path):
    """Replikanın əvvəlindəki və sonundakı sükutu kəsir."""
    tmp = path.with_suffix(".tmp.wav")
    f = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-af", f, tmp], check=True)
    tmp.replace(path)


def main():
    OUT.mkdir(exist_ok=True)
    only = {int(a) for a in sys.argv[1:]}
    files = []
    for i, (spk, text, _) in enumerate(LINES, 1):
        p = OUT / f"{i:02d}_{'nermin' if spk == 'NƏRMİN' else 'murad'}.wav"
        files.append(p)
        if p.exists() and (not only or i not in only):
            continue
        print(f"[{i:02d}] {spk}: {text}")
        write_wav(p, synth(spk, text))
        trim(p)

    # Birləşdir və vaxtları yaz
    t, timings, pcm = 0.25, [], bytearray(b"\0\0" * int(RATE * 0.25))
    for (spk, text, pause), p in zip(LINES, files):
        with wave.open(str(p)) as w:
            frames = w.readframes(w.getnframes())
        dur = len(frames) / 2 / RATE
        timings.append({"speaker": spk, "text": text, "start": round(t, 3), "end": round(t + dur, 3)})
        pcm += frames + b"\0\0" * int(RATE * pause)
        t += dur + pause
    write_wav(OUT / "dialoq.wav", bytes(pcm))
    (HERE / "timings.json").write_text(json.dumps(timings, ensure_ascii=False, indent=2))
    print(f"Ümumi müddət: {t:.1f} s")
    if t > 60:
        print("DİQQƏT: 60 saniyədən uzundur, pauzaları qısalt və ya tempi artır.")


if __name__ == "__main__":
    main()
