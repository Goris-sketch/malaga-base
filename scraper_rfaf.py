import json
import os
import time
from datetime import datetime
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.rfaf.es"
URL_PORTADA = "https://www.rfaf.es/pnfg/NPcd/NFG_CmpJornada?cod_primaria=1000120"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

os.makedirs("datos", exist_ok=True)

def obtener_ligas():
    ligas = []
    urls_vistas = set()
    try:
        r = requests.get(URL_PORTADA, headers=HEADERS, timeout=20)
        r.encoding = "utf-8"
        soup = BeautifulSoup(r.text, "html.parser")

        for a in soup.find_all("a", href=True):
            href = a["href"]
            texto = " ".join(a.get_text().split())
            if any(k in href for k in ["NFG_CmpJornada", "NFG_CmpClasificacion", "NFG_CmpCompeticiones", "cod_grupo", "cod_competicion"]):
                url_completa = href if href.startswith("http") else f"{BASE_URL}{href if href.startswith('/') else '/pnfg/' + href}"
                if url_completa not in urls_vistas:
                    urls_vistas.add(url_completa)
                    ligas.append({
                        "id": f"liga_{len(ligas) + 1}",
                        "nombre": texto or f"Competición {len(ligas) + 1}",
                        "url": url_completa
                    })

        # Guardamos un resumen por si necesitamos depurar
        with open("debug.txt", "w", encoding="utf-8") as f:
            f.write(f"Status HTTP: {r.status_code}\n")
            f.write(f"Longitud HTML: {len(r.text)}\n")
            f.write(f"Total enlaces <a> en portada: {len(soup.find_all('a', href=True))}\n")
            f.write(f"Ligas detectadas: {len(ligas)}\n")
    except Exception as e:
        with open("debug.txt", "w", encoding="utf-8") as f:
            f.write(f"Error: {e}\n")
    return ligas

def descargar_liga(liga):
    partidos = []
    try:
        r = requests.get(liga["url"], headers=HEADERS, timeout=15)
        r.encoding = "utf-8"
        soup = BeautifulSoup(r.text, "html.parser")
        for fila in soup.select("table tr"):
            cols = [td.get_text(strip=True) for td in fila.find_all("td")]
            if len(cols) >= 3 and cols[0] and cols[2]:
                partidos.append({
                    "local": cols[0],
                    "resultado": cols[1] if cols[1] else "vs",
                    "visitante": cols[2],
                    "estado": "Finalizado" if "-" in cols[1] else "Programado"
                })
    except Exception:
        pass

    datos = {
        "nombre": liga["nombre"],
        "ultima_actualizacion": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "partidos": partidos
    }
    with open(f"datos/{liga['id']}.json", "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)

def main():
    ligas = obtener_ligas()
    with open("ligas.json", "w", encoding="utf-8") as f:
        json.dump(ligas, f, ensure_ascii=False, indent=2)

    for liga in ligas[:30]:  # Límite inicial para no saturar en la primera prueba
        descargar_liga(liga)
        time.sleep(1)

if __name__ == "__main__":
    main()
