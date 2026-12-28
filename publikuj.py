import glob
import json
import os
import re
import shutil
import subprocess
import sys
import types
from datetime import datetime
from importlib.machinery import SourceFileLoader

BASE_URL = "https://www.meteoinfo.cz"
ARCHIV_CLANKU = "clanky"
WEB_DIR = "web"
CLANEK_FILE = "denni_clanek.txt"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
clanek_path = os.path.join(BASE_DIR, CLANEK_FILE)
archiv_path = os.path.join(BASE_DIR, ARCHIV_CLANKU)
web_path = os.path.join(BASE_DIR, WEB_DIR)

if not os.path.isfile(clanek_path):
    raise FileNotFoundError(f"Nenalezen soubor pro článek: {clanek_path}")

loader = SourceFileLoader("denni_clanek", clanek_path)
mod = types.ModuleType(loader.name)
loader.exec_module(mod)

subprocess.run([sys.executable, os.path.join(BASE_DIR, "generator.py")], check=True)

vystup_path = os.path.join(web_path, "vystup.json")
with open(vystup_path, "r", encoding="utf-8") as f:
    vystup = json.load(f)

data_pro_clanek = [
    {
        "name": x["n"],
        "slug": re.sub(r"[^a-z0-9-]+", "-", x["n"].lower()).strip("-"),
        "temp": x.get("t"),
        "wind": x.get("v"),
        "rain": x.get("s"),
    }
    for x in vystup
]

mod.build_daily_article(
    data_pro_clanek,
    out_dir=archiv_path,
    sitemap_path="",
    base_url=BASE_URL,
)

cil_clanky = os.path.join(web_path, "clanky")
if os.path.exists(cil_clanky):
    shutil.rmtree(cil_clanky)
shutil.copytree(archiv_path, cil_clanky)

sitemap_path = os.path.join(web_path, "sitemap.xml")
with open(sitemap_path, "r", encoding="utf-8") as f:
    xml_text = f.read()

dnes = datetime.now().strftime("%Y-%m-%d")
slozky = sorted(
    os.path.basename(p)
    for p in glob.glob(os.path.join(archiv_path, "*"))
    if os.path.isdir(p)
)

pridane = []
for slozka in slozky:
    loc = f"{BASE_URL}/clanky/{slozka}/"
    if f"<loc>{loc}</loc>" not in xml_text:
        pridane.append(
            f"  <url>\n    <loc>{loc}</loc>\n    <lastmod>{dnes}</lastmod>\n    <priority>0.70</priority>\n  </url>"
        )

if pridane and "</urlset>" in xml_text:
    xml_text = xml_text.replace("</urlset>", "\n".join(pridane) + "\n</urlset>")
    with open(sitemap_path, "w", encoding="utf-8") as f:
        f.write(xml_text)

print(f"HOTOVO: web/ připraven, článků v archivu: {len(slozky)}, nových v sitemapě: {len(pridane)}")