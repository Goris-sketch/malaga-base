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
session = requests.Session()
session.headers.update(HEADERS)

def pedir_pagina(params, usar_post=False):
    if usar_post:
        r = session.post(BASE_URL, data=params, timeout=20)
    else:
        r = session.get(BASE_URL, params=params, timeout=20)
    r.encoding = "iso-8859-1"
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

def extraer_grupos_de_soup(soup):
    grupos = []
    sel = soup.find("select", {"name": "grupo"})
    if sel:
        for opt in sel.find_all("option"):
            val = opt.get("value", "").strip()
            txt = " ".join(opt.get_text().split())
            if val and val != "0":
                grupos.append((val, txt))
    return grupos

def obtener_grupos(cod_competicion):
    # Probamos con las combinaciones típicas de la RFAF (GET y POST)
    intentos = [
        ("GET", {"cod_primaria": "1000120", "temporada": TEMPORADA_ACTUAL, "Sch_Codigo_Delegacion": DELEGACION_MALAGA, "cod_competicion": cod_competicion}),
        ("GET", {"cod_primaria": "1000120", "temporada": TEMPORADA_ACTUAL, "Sch_Codigo_Delegacion": DELEGACION_MALAGA, "competicion": cod_competicion}),
        ("POST", {"cod_primaria": "1000120", "temporada": TEMPORADA_ACTUAL, "Sch_Codigo_Delegacion": DELEGACION_MALAGA, "competicion": cod_competicion}),
    ]
    for metodo, params in intentos:
        soup = pedir_pagina(params, usar_post=(metodo == "POST"))
        grupos = extraer_grupos_de_soup(soup)
        if grupos:
            return grupos, metodo, params
    return [], "NINGUNO", {}

def descargar_partidos(base_params, cod_grupo, nombre_completo, usar_post=False):
    params = dict(base_params)
    params["grupo"] = cod_grupo
    params["cod_grupo"] = cod_grupo
    soup = pedir_pagina(params, usar_post=usar_post)
    partidos = []
    for fila in soup.select("table tr"):
        cols = [" ".join(td.get_text().split()) for td in fila.find_all("td")]
        if len(cols) >= 3 and cols[0] and cols[2]:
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
    ligas = []
    limite = 30
    debug_lineas = [f"Competiciones encontradas (Málaga/2026-2027): {len(competiciones)}"]

    for cod_comp, nombre_comp in competiciones:
        if len(ligas) >= limite:
            break
        grupos, metodo, base_params = obtener_grupos(cod_comp)
        if len(debug_lineas) < 8:
            debug_lineas.append(f"  Comp [{cod_comp}] {nombre_comp}: {len(grupos)} grupos (via {metodo})")
        time.sleep(0.4)
        for cod_grupo, nombre_grupo in grupos:
            if len(ligas) >= limite:
                break
            liga_id = f"{cod_comp}_{cod_grupo}"
            nombre_completo = f"{nombre_comp} - {nombre_grupo}"
            datos = descargar_partidos(base_params, cod_grupo, nombre_completo, usar_post=(metodo == "POST"))
            with open(f"datos/{liga_id}.json", "w", encoding="utf-8") as f:
                json.dump(datos, f, ensure_ascii=False, indent=2)
            ligas.append({
                "id": liga_id,
                "nombre": nombre_completo,
                "partidos_count": len(datos["partidos"])
            })
            time.sleep(0.4)

    with open("ligas.json", "w", encoding="utf-8") as f:
        json.dump(ligas, f, ensure_ascii=False, indent=2)

    debug_lineas.append(f"Ligas/grupos descargados: {len(ligas)}")
    with open("debug.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(debug_lineas))

if __name__ == "__main__":
    main()
