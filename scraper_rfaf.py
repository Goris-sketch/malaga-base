import json
import os
import requests
from bs4 import BeautifulSoup

URL_BUSCADOR = "https://www.rfaf.es/pnfg/NPcd/NFG_CmpJornada?cod_primaria=1000120"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

os.makedirs("datos", exist_ok=True)

def inspeccionar():
    r = requests.get(URL_BUSCADOR, headers=HEADERS, timeout=20)
    r.encoding = "utf-8"
    soup = BeautifulSoup(r.text, "html.parser")

    lineas = [
        f"Status HTTP: {r.status_code}",
        f"Longitud HTML: {len(r.text)}",
        "--- DESPLEGABLES (<select>) ENCONTRADOS ---"
    ]

    for sel in soup.find_all("select"):
        nombre = sel.get("name") or sel.get("id") or "sin_nombre"
        opciones = sel.find_all("option")
        lineas.append(f"\nSelect: {nombre} ({len(opciones)} opciones)")
        for opt in opciones[:20]:  # Primeras 20 opciones de cada uno
            val = opt.get("value", "")
            txt = " ".join(opt.get_text().split())
            lineas.append(f"  - [{val}] {txt}")

    lineas.append("\n--- ENLACES CON 'Cmp' O 'grupo' ---")
    vistos = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if any(k in href.lower() for k in ["cmp", "grupo", "competicion", "delegacion"]):
            if href not in vistos:
                vistos.add(href)
                txt = " ".join(a.get_text().split())
                lineas.append(f"  - {txt}: {href}")

    with open("debug.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lineas))

if __name__ == "__main__":
    inspeccionar()
