import os
import json
import re
import time
import urllib.error
import urllib.request


def vytvor_slug(text):
    text = text.lower()
    mapa = {
        'á': 'a', 'č': 'c', 'ď': 'd', 'é': 'e', 'ě': 'e',
        'í': 'i', 'ň': 'n', 'ó': 'o', 'ř': 'r', 'š': 's',
        'ť': 't', 'ú': 'u', 'ů': 'u', 'ý': 'y', 'ž': 'z'
    }
    for znak, nahrada in mapa.items():
        text = text.replace(znak, nahrada)
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    return re.sub(r'[\s-]+', '-', text).strip('-')


def format_teplota(t):
    val = round(t)
    return f"+{val}°C" if val > 0 else f"{val}°C"


with open('mesta.js', 'r', encoding='utf-8') as f:
    obsah = f.read()

mesta = json.loads(obsah[obsah.find('['):obsah.rfind(']') + 1])

existujici_obce = []
for m in mesta:
    slug = vytvor_slug(m["n"])
    cesta = os.path.join(slug, "index.html")
    if os.path.exists(cesta):
        existujici_obce.append((m["n"], m["la"], m["lo"], cesta))

print(f"Nalezeno {len(existujici_obce)} obcí. Stahuji aktuální teploty po 100...", flush=True)

davka = 100
aktualizovano = 0

for i in range(0, len(existujici_obce), davka):
    cast = existujici_obce[i:i + davka]
    lats = ",".join(str(x[1]) for x in cast)
    lons = ",".join(str(x[2]) for x in cast)
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={lats}&longitude={lons}"
        f"&current=temperature_2m,apparent_temperature"
    )

    odpoved = None
    for pokus in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "meteoinfo-updater/1.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                odpoved = json.loads(resp.read().decode('utf-8'))
            break
        except urllib.error.HTTPError as e:
            if e.code == 429:
                cekani = 5 * (pokus + 1)
                print(f"Limit 429 u dávky {i}, čekám {cekani}s...", flush=True)
                time.sleep(cekani)
            else:
                print(f"HTTP chyba u dávky {i}: {e}", flush=True)
                break
        except Exception as e:
            print(f"Chyba u dávky {i}: {e}", flush=True)
            break

    if odpoved is None:
        continue

    if isinstance(odpoved, dict):
        odpoved = [odpoved]

    for idx, zaznam in enumerate(odpoved):
        cur = zaznam.get("current", {})
        t_real = cur.get("temperature_2m")
        t_pocit = cur.get("apparent_temperature")
        if t_real is None or t_pocit is None:
            continue

        nazev, _, _, cesta = cast[idx]
        with open(cesta, 'r', encoding='utf-8') as f:
            html = f.read()

        html = re.sub(r'(<h2 id="mesto-hlavni-nazev"[^>]*>).*?(</h2>)', rf'\g<1>{nazev}\g<2>', html)
        html = re.sub(r'(<div id="teplota-aktualni"[^>]*>).*?(</div>)', rf'\g<1>{format_teplota(t_real)}\g<2>', html)
        html = re.sub(r'(<div id="teplota-pocitova"[^>]*>).*?(</div>)', rf'\g<1>Pocitová teplota: {format_teplota(t_pocit)}\g<2>', html)

        with open(cesta, 'w', encoding='utf-8') as f:
            f.write(html)
        aktualizovano += 1

    if i % 500 == 0:
        print(f"Průběh: zpracováno {i}/{len(existujici_obce)} obcí (zatím aktualizováno {aktualizovano})...", flush=True)

    time.sleep(0.8)

print(f"Hotovo! Aktualizováno {aktualizovano} stránek.", flush=True)