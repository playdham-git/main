import os, sys, time, requests, concurrent.futures as cf
from io import BytesIO
from PIL import Image

H = {"Authorization": f"Bearer {os.environ['EMERGENT_LLM_KEY']}", "Content-Type": "application/json"}
B = os.environ.get("INTEGRATION_PROXY_URL", "https://integrations.emergentagent.com").rstrip("/") + "/api/v1/fal"
OUT = "/app/frontend/src/world/assets/india"
os.makedirs(OUT, exist_ok=True)
BASE = ("Ultra detailed 4K vertical fantasy game world map illustration, magical painterly style, rich vibrant colours, warm golden sunlight, lush greenery, "
        "a clear winding path that starts at the bottom centre and snakes up to a famous Indian landmark at the top, open space along the path for level markers, "
        "celebrating India's culture with marigold garlands, diyas, kites and colourful rangoli details, no text, no letters, no numbers, no logos, no flags, no people close-up. Scene: ")
SCENES = [
    "the Taj Mahal in Agra glowing white at sunrise at the top, Mughal gardens with long reflecting pools, fountains and cypress trees, the Yamuna river winding beside the path",
    "New Delhi with India Gate at the top under a festive evening sky, Rajpath lawns, the Red Fort walls and Qutub Minar in the distance, lantern-lit tree-lined avenues",
    "Mumbai seafront with the Gateway of India at the top, Marine Drive curve lit like a necklace of lights, sailing boats on the Arabian Sea, palm trees and colonial buildings",
    "the pink city of Jaipur with the Hawa Mahal and Amber Fort on the hills at the top, desert camels, colourful bazaars, peacocks and Rajasthani palaces",
    "Kerala backwaters with houseboats on emerald canals, coconut palms, Chinese fishing nets, tea plantation hills and a tall lighthouse at the top",
    "the holy ghats of Varanasi on the Ganges at dusk, floating diyas on the river, temple spires, wooden boats and a grand glowing temple at the top",
    "the Golden Temple of Amritsar shimmering on its sacred pool at the top, marble walkways, wheat fields of Punjab, mustard flowers and warm evening light",
    "the illuminated Mysore Palace at night at the top, royal elephants in procession, gardens with fountains, jasmine flowers and Karnataka hills",
    "the snowy Himalayas of Ladakh with a white Buddhist monastery on a cliff at the top, prayer wheels, turquoise Pangong lake, mountain passes and yaks",
    "grand finale: the Meenakshi temple gopurams of Madurai and the Konark sun temple chariot at the top, colourful fireworks over South Indian temples, a golden path of diyas",
]


def get(url, deadline):
    for i in range(5):
        try:
            return requests.get(url, headers=H, timeout=60)
        except requests.RequestException:
            time.sleep(2 ** i)
    raise RuntimeError("poll failed")


def gen(i):
    path = f"{OUT}/champ-{i + 1}.jpg"
    if os.path.exists(path):
        return path
    r = requests.post(f"{B}/proxy", headers={**H, "X-Fal-Target-Url": "https://queue.fal.run/fal-ai/nano-banana-pro"},
                      json={"prompt": BASE + SCENES[i], "resolution": "4K", "aspect_ratio": "2:3", "output_format": "png", "num_images": 1}, timeout=60)
    r.raise_for_status()
    sub = r.json(); deadline = time.time() + 900
    while time.time() < deadline:
        st = get(sub["status_url"], deadline).json().get("status", "").upper()
        if st in ("COMPLETED", "OK"):
            res = get(sub["response_url"], deadline).json()
            img = Image.open(BytesIO(requests.get(res["images"][0]["url"], timeout=120).content)).convert("RGB")
            img.save(path, "JPEG", quality=82, optimize=True, progressive=True)
            print(i + 1, img.size, os.path.getsize(path), flush=True)
            return path
        if st in ("FAILED", "ERROR", "CANCELLED"):
            raise RuntimeError(f"{i + 1} failed")
        time.sleep(4)
    raise RuntimeError("timeout")


with cf.ThreadPoolExecutor(5) as ex:
    for f in cf.as_completed([ex.submit(gen, i) for i in range(5, 10)]):
        try: f.result()
        except Exception as e: print("ERR", e, flush=True)
print("DONE")
