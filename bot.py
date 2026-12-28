import os, requests
from google import genai

token = os.environ["TELEGRAM_TOKEN"].strip()
api = f"https://api.telegram.org/bot{token}"

me = requests.get(f"{api}/getMe", timeout=30).json()
print("Bot:", me.get("result", {}).get("username"), me.get("description"))

r = requests.get(f"{api}/getUpdates", timeout=30).json()
print("Xabarlar:", len(r.get("result", [])), r.get("description"))
chats = [u["message"]["chat"]["id"] for u in r.get("result", []) if "message" in u]
if not chats:
    raise SystemExit("Botga salom yozib, qayta ishga tushiring")

client = genai.Client()
res = client.interactions.create(
    model="gemini-4-hydrogen",
    input="Taksichi va yo'lovchi haqida o'zbekcha, odobli, kulgili 20 sekundlik dialog yoz.",
)

sent = requests.post(f"{api}/sendMessage",
    data={"chat_id": chats[-1], "text": res.output_text[:4000]}, timeout=30)
print(sent.json().get("ok"))
