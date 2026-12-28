import os, json, time, subprocess, urllib.parse, re
import requests
from google import genai
from gtts import gTTS

tok = os.environ["TELEGRAM_TOKEN"]
api_url = "https://api.telegram.org/bot" + tok
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

def send(chat, text):
    requests.post(api_url + "/sendMessage", data={"chat_id": chat, "text": text}, timeout=30)

def rasm_yasa(tavsif, fayl):
    try:
        r = client.models.generate_content(model="gemini-2.5-flash-image", contents=tavsif + ", 2D cartoon style, colorful, vertical portrait")
        for part in r.candidates[0].content.parts:
            if getattr(part, "inline_data", None) and part.inline_data.data:
                open(fayl, "wb").write(part.inline_data.data)
                return True
    except Exception as e:
        print("gemini rasm xato:", e, flush=True)
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(tavsif + ", 2D cartoon") + "?width=720&height=1280&model=flux"
    img = requests.get(url, timeout=120)
    if img.status_code == 200 and len(img.content) > 5000:
        open(fayl, "wb").write(img.content)
        return True
    return False

def make_multik(chat, scenario):
    send(chat, "Multik tayyorlanyapti, 3-4 daqiqa kut...")
    prompt = "Ssenariy: " + scenario + """
Buni 10 ta sahnaga bo'l, voqeani kengaytirib yoz. Faqat JSON qaytar, boshqa hech narsa yozma:
[{"rasm":"2D cartoon, inglizcha rasm tavsifi","matn":"o'zbekcha 2-3 ta uzun gap"}]
Har sahna matni 2-3 ta gap bo'lsin, jami matn 1 daqiqadan uzun o'qilsin. Qahramon hamma sahnada bir xil ko'rinishda bo'lsin."""
    r = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
    m = re.search(r"\[.*\]", r.text, re.S)
    scenes = json.loads(m.group(0))[:10]

    narration = " ".join(s["matn"] for s in scenes)
    try:
        gTTS(narration, lang="uz").save("ovoz.mp3")
    except:
        gTTS(narration, lang="tr").save("ovoz.mp3")

    for i, s in enumerate(scenes):
        if not rasm_yasa(s["rasm"], str(i) + ".jpg"):
            raise Exception("Rasm kelmadi, qayta yoz")
        time.sleep(2)

    dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0","ovoz.mp3"]))
    each = max(dur / len(scenes), 2)
    frames = int(each * 25)

    inputs, filt = [], ""
    for i in range(len(scenes)):
        inputs += ["-i", str(i) + ".jpg"]
        filt += "[" + str(i) + ":v]scale=1440:2560:force_original_aspect_ratio=increase,crop=1440:2560,zoompan=z='min(zoom+0.0015,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=" + str(frames) + ":s=720x1280:fps=25,setsar=1[v" + str(i) + "];"
    filt += "".join("[v" + str(i) + "]" for i in range(len(scenes))) + "concat=n=" + str(len(scenes)) + ":v=1:a=0[out]"

    subprocess.run(["ffmpeg","-y"] + inputs + ["-i","ovoz.mp3","-filter_complex",filt,"-map","[out]","-map",str(len(scenes)) + ":a","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest","multik.mp4"], check=True)

    with open("multik.mp4","rb") as f:
        requests.post(api_url + "/sendVideo", data={"chat_id": chat, "caption": "Tayyor!"}, files={"video": f}, timeout=300)

offset = 0
print("Bot ishga tushdi", flush=True)
while True:
    try:
        data = requests.get(api_url + "/getUpdates", params={"offset": offset, "timeout": 30}, timeout=40).json()
        for u in data.get("result", []):
            offset = u["update_id"] + 1
            msg = u.get("message", {})
            if msg.get("text"):
                chat = msg["chat"]["id"]
                if msg["text"] == "/start":
                    send(chat, "Salom! Ssenariyni yoz, multik qilib beraman")
                else:
                    try:
                        make_multik(chat, msg["text"])
                    except Exception as e:
                        send(chat, "Xato bo'ldi, qayta yozib ko'r: " + str(e))
    except Exception as e:
        print(e, flush=True)
        time.sleep(5)
