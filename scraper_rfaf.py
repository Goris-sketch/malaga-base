import json
import os
import time
from datetime import datetime
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.rfaf.es/pnfg/NPcd/NFG_CmpJornada"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

TEMPORADA_ACTUAL = "22"   # 2026-2027
DELEGACION_MALAGA = "8"   # Málaga

os.makedirs("datos", exist_ok=True)

def pedir_pagina(params):
    r = requests.get(BASE_URL, params=params, headers=HEADERS, timeout=20)
    r.encoding = "iso-8859-1"  # Corrige las tildes de la RFAF
    return BeautifulSoup(r.text, "html.parser")

def obtener_competiciones_malaga():
    soup = pedir_pagina({
        "cod_primaria": "1000120",
        "temporada": TEMPORADA_ACTUAL,
        "Sch_Codigo_Delegacion": DELEGACION_MALAGA,
    })
    competiciones = []
    sel = soup.find("select", {"name": "competicion"})
    if sel:
        for opt in sel.find_all("option"):
            val = opt.get("value", "").strip()
            txt = " ".join(opt.get_text().split())
            if val and val != "0":
                competiciones.append((val, txt))
    return competiciones

def obtener_grupos(cod_competicion):
    soup = pedir_pagina({
        "cod_primaria": "1000120",
        "temporada": TEMPORADA_ACTUAL,
        "Sch_Codigo_Delegacion": DELEGACION_MALAGA,
        "competicion": cod_competicion,
    })
    grupos = []
    sel = soup.find("select", {"name": "grupo"})
    if sel:
        for opt in sel.find_all("option"):
            val = opt.get("value", "").strip()
            txt = " ".join(opt.get_text().split())
            if val and val != "0":
                grupos.append((val, txt))
    return grupos

def descargar_partidos(cod_competicion, cod_grupo, nombre_completo):
    soup = pedir_pagina({
        "cod_primaria": "1000120",
        "temporada": TEMPORADA_ACTUAL,
        "Sch_Codigo_Delegacion": DELEGACION_MALAGA,
        "competicion": cod_competicion,
        "grupo": cod_grupo,
    })
    partidos = []
    for fila in soup.select("table tr"):
        cols = [" ".join(td.get_text().split()) for td in fila.find_all("td")]
        if len(cols) >= 3 and cols[0] and cols[2]:
            # Evitamos cabeceras de tabla
            if any(h in cols[0].lower() for h in ["local", "equipo", "fecha"]):
                continue
            partidos.append({
                "local": cols[0],
                "resultado": cols[1] if cols[1] else "vs",
                "visitante": cols[2],
                "estado": "Finalizado" if "-" in cols[1] else "Programado"
            })
    return {
        "nombre": nombre_completo,
        "ultima_actualizacion": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "partidos": partidos
    }

def main():
    competiciones = obtener_competiciones_malaga()
    # Filtramos primero las que mencionan Málaga o son provinciales, o todas si vienen ya filtradas
    ligas = []
    limite = 40  # Tope inicial para la primera prueba rápida

    for cod_comp, nombre_comp in competiciones:
        if len(ligas) >= limite:
            break
        grupos = obtener_grupos(cod_comp)
        time.sleep(0.5)
        for cod_grupo, nombre_grupo in grupos:
            if len(ligas) >= limite:
                break
            liga_id = f"{cod_comp}_{cod_grupo}"
            nombre_completo = f"{nombre_comp} - {nombre_grupo}"
            datos = descargar_partidos(cod_comp, cod_grupo, nombre_completo)
            with open(f"datos/{liga_id}.json", "w", encoding="utf-8") as f:
                json.dump(datos, f, ensure_ascii=False, indent=2)
            ligas.append({
                "id": liga_id,
                "nombre": nombre_completo,
                "partidos_count": len(datos["partidos"])
            })
            time.sleep(0.5)

    with open("ligas.json", "w", encoding="utf-8") as f:
        json.dump(ligas, f, ensure_ascii=False, indent=2)

    with open("debug.txt", "w", encoding="utf-8") as f:
        f.write(f"Competiciones encontradas (Málaga/2026-2027): {len(competiciones)}\n")
        f.write(f"Ligas/grupos descargados: {len(ligas)}\n")
        for l in ligas[:10]:
            f.write(f"  - {l['nombre']} ({l['partidos_count']} partidos)\n")

if __name__ == "__main__":
    main()
