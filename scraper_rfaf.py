import json
import os
import time
from datetime import datetime
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.rfaf.es"
# Portada de competiciones de la Delegación de Málaga en la RFAF
URL_COMPETICIONES_MALAGA = "https://www.rfaf.es/pnfg/NPcd/NFG_CmpCompeticiones?cod_primaria=1000120&cod_delegacion=5"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

os.makedirs("datos", exist_ok=True)

def obtener_ligas_malaga():
    """Descubre automáticamente las competiciones y grupos de Málaga."""
    ligas = []
    try:
        r = requests.get(URL_COMPETICIONES_MALAGA, headers=HEADERS, timeout=15)
        r.encoding = "utf-8"
        soup = BeautifulSoup(r.text, "html.parser")

        for a in soup.find_all("a", href=True):
            href = a["href"]
            texto = a.get_text(strip=True)
            if "NFG_CmpJornada" in href or "NFG_CmpClasificacion" in href:
                url_completa = href if href.startswith("http") else f"{BASE_URL}{href}"
                liga_id = f"liga_{len(ligas) + 1}"
                ligas.append({
                    "id": liga_id,
                    "nombre": texto or liga_id,
                    "url": url_completa
                })
    except Exception as e:
        print(f"Error descubriendo ligas: {e}")
    return ligas

def descargar_liga(liga):
    """Descarga los partidos/tabla de un grupo concreto."""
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
    except Exception as e:
        print(f"Error en {liga['nombre']}: {e}")

    datos = {
        "nombre": liga["nombre"],
        "ultima_actualizacion": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "partidos": partidos
    }
    with open(f"datos/{liga['id']}.json", "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)

def main():
    ligas = obtener_ligas_malaga()
    with open("ligas.json", "w", encoding="utf-8") as f:
        json.dump(ligas, f, ensure_ascii=False, indent=2)

    print(f"Encontradas {len(ligas)} ligas. Descargando...")
    # Pausa de 1.5s entre cada liga para evitar bloqueos de la RFAF
    for liga in ligas:
        descargar_liga(liga)
        time.sleep(1.5)

    print("¡Actualización completa!")

if __name__ == "__main__":
    main()
