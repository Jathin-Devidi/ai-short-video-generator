import os
import requests
from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
reply = client.models.generate_content(
    model=os.getenv("GEMINI_MODEL"), contents="Reply with OK"
)
print("Gemini:", reply.text)

r = requests.get(
    "https://gen.pollinations.ai/image/a%20red%20fox",
    params={"model": "flux"},
    headers={"Authorization": f"Bearer {os.getenv('POLLINATIONS_API_KEY')}"},
    timeout=90,
)
r.raise_for_status()
with open("temp/visuals/test.jpg", "wb") as f:
    f.write(r.content)
print("Pollinations: image saved")