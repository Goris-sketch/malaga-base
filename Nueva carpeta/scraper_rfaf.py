import json
from datetime import datetime
import requests
from bs4 import BeautifulSoup

# Pega aquí el enlace exacto de la jornada o clasificación de tu grupo en la RFAF
URL_RFAF = "https://www.rfaf.es/pnfg/NPcd/NFG_CmpJornada?..."

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

def actualizar_datos():
    try:
        resp = requests.get(URL_RFAF, headers=headers, timeout=15)
        resp.encoding = 'utf-8'
        soup = BeautifulSoup(resp.text, 'html.parser')

        partidos = []
        # NOTA: Los selectores HTML de la RFAF pueden variar ligeramente según la pestaña.
        # Aquí buscamos las filas de las tablas de partidos.
        for fila in soup.select('table tr'):
            columnas = [td.get_text(strip=True) for td in fila.find_all('td')]
            # Filtramos filas que tengan estructura de partido (Local, Resultado/Hora, Visitante)
            if len(columnas) >= 3:
                partidos.append({
                    "local": columnas[0],
                    "resultado": columnas[1] if columnas[1] else "vs",
                    "visitante": columnas[2],
                    "estado": "Finalizado" if "-" in columnas[1] else "Programado"
                })

        datos = {
            "ultima_actualizacion": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "categoria": "Alevín - Málaga",
            "partidos": partidos
        }

        with open("datos.json", "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
        print("¡Datos actualizados en datos.json!")

    except Exception as e:
        print(f"Error al actualizar: {e}")

if __name__ == "__main__":
    actualizar_datos()