from pathlib import Path
import json
import re

MOJE_DOMENA = "https://www.meteoinfo.cz"

BASE_DIR = Path(__file__).resolve().parent
vystup_cesta = BASE_DIR / "web"


def najdi_sablonu() -> Path:
    kandidati = [
        BASE_DIR / "sablona.html",
        BASE_DIR.parent / "sablona.html",
        BASE_DIR / "web" / "sablona.html",
        Path.cwd() / "sablona.html",
        Path.cwd() / "web" / "sablona.html",
    ]
    for cesta in kandidati:
        if cesta.is_file():
            return cesta

    hledano = "\n".join(f" - {c}" for c in kandidati)
    raise FileNotFoundError(
        f"Soubor sablona.html se nenašel ani na jedné z cest:\n{hledano}"
    )


def vytvor_slug(text: str) -> str:
    text = text.lower()
    mapa = {
        "á": "a", "č": "c", "ď": "d", "é": "e", "ě": "e", "í": "i",
        "ň": "n", "ó": "o", "ř": "r", "š": "s", "ť": "t", "ú": "u",
        "ů": "u", "ý": "y", "ž": "z",
    }
    for znak, nahrada in mapa.items():
        text = text.replace(znak, nahrada)
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    return re.sub(r"[\s-]+", "-", text).strip("-")


def main() -> None:
    sablona_cesta = najdi_sablonu()
    print(f"Používám šablonu: {sablona_cesta}")

    puvodni_kod = sablona_cesta.read_text(encoding="utf-8")

    vzor = r'\{\s*"n"\s*:\s*"([^"]+)"\s*,\s*"la"\s*:\s*([0-9.]+)\s*,\s*"lo"\s*:\s*([0-9.]+)'
    nalezena_mesta = re.findall(vzor, puvodni_kod)

    sitemap_odkazy = [
        f"  <url>\n    <loc>{MOJE_DOMENA}/</loc>\n    <priority>1.00</priority>\n  </url>"
    ]
    mesta_pro_json = []

    for m_jmeno, m_lat, m_lon in nalezena_mesta:
        m_slug = vytvor_slug(m_jmeno)
        sitemap_odkazy.append(
            f"  <url>\n    <loc>{MOJE_DOMENA}/{m_slug}/</loc>\n    <priority>0.80</priority>\n  </url>"
        )

        mesto_slozky_cesta = vystup_cesta / m_slug
        mesto_slozky_cesta.mkdir(parents=True, exist_ok=True)

        upraveny_html = (
            puvodni_kod
            .replace("{{MESTO_TITUL}}", f" pro {m_jmeno}")
            .replace("{{MESTO}}", m_jmeno)
            .replace("{{MESTO_URL}}", m_slug)
        )

        (mesto_slozky_cesta / "index.html").write_text(upraveny_html, encoding="utf-8")

        mesta_pro_json.append({
            "n": m_jmeno,
            "la": float(m_lat),
            "lo": float(m_lon),
            "t": 20.0,
            "v": 10.0,
            "p": 1013,
            "s": 0.0,
            "sn": 0.0,
            "uv": 2,
        })

    vystup_cesta.mkdir(parents=True, exist_ok=True)

    (vystup_cesta / "mesta.json").write_text(
        json.dumps(mesta_pro_json, ensure_ascii=False),
        encoding="utf-8",
    )

    sitemap_vysledek = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(sitemap_odkazy)
        + "\n</urlset>"
    )
    (vystup_cesta / "sitemap.xml").write_text(sitemap_vysledek, encoding="utf-8")

    print("HOTOVO ULOŽENO!")


if __name__ == "__main__":
    main()
