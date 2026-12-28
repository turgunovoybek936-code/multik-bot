import os, requests
from google import genai

token = os.environ["TELEGRAM_TOKEN"]
api = f"https://api.telegram.org/bot{token}"

r = requests.get(f"{api}/getUpdates", timeout=30).json()
chats = [u["message"]["chat"]["id"] for u in r.get("result", []) if "message" in u]
if not chats:
    raise SystemExit("Avval botga /start yozing")

client = genai.Client()
res = client.interactions.create(
    model="gemini-4-hydrogen",
    input="Taksichi va yo'lovchi haqida o'zbekcha, odobli, kulgili 20 sekundlik dialog yoz.",
)

sent = requests.post(f"{api}/sendMessage",
    data={"chat_id": chats[-1], "text": res.output_text[:4000]}, timeout=30)
print(sent.json().get("ok"))
