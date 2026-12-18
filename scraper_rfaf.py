import json
import os
import re
import time
from datetime import datetime
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.rfaf.es/pnfg/NPcd/NFG_CmpJornada"
EXEC_URL = "https://www.rfaf.es/pnfg/NPcd/NFG_CmpJornada_Exec"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://www.rfaf.es/pnfg/NPcd/NFG_CmpJornada?cod_primaria=1000120&temporada=22&Sch_Codigo_Delegacion=8",
}

TEMPORADA_ACTUAL = "22"   # 2026-2027
DELEGACION_MALAGA = "8"   # Málaga

os.makedirs("datos", exist_ok=True)
session = requests.Session()
session.headers.update(HEADERS)

def pedir_texto(url, params):
    r = session.get(url, params=params, timeout=20)
    r.encoding = "iso-8859-1"
    return r.text

def obtener_competiciones_malaga():
    html = pedir_texto(BASE_URL, {
        "cod_primaria": "1000120",
        "temporada": TEMPORADA_ACTUAL,
        "Sch_Codigo_Delegacion": DELEGACION_MALAGA,
    })
    soup = BeautifulSoup(html, "html.parser")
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
    html = pedir_texto(EXEC_URL, {
        "cod_primaria": "1000120",
        "codcompeticion": cod_competicion,
        "Sch_Codigo_Delegacion": DELEGACION_MALAGA,
    })
    grupos = []
    # Patrón exacto confirmado: var grupos=new Array("0","-- Seleccione --","48465921","GRUPO UNICO");
    m = re.search(r'var\s+grupos\s*=\s*new\s+Array\s*\((.*?)\)', html, re.S | re.I)
    if m:
        pares = re.findall(r'"([^"]*)"', m.group(1))
        for i in range(0, len(pares) - 1, 2):
            val, txt = pares[i].strip(), " ".join(pares[i + 1].split())
            if val and val != "0" and "seleccione" not in txt.lower() and "cargando" not in txt.lower():
                grupos.append((val, txt))
    return grupos

def descargar_partidos(cod_competicion, cod_grupo, nombre_completo):
    html = pedir_texto(BASE_URL, {
        "cod_primaria": "1000120",
        "CodCompeticion": cod_competicion,
        "CodGrupo": cod_grupo,
        "CodTemporada": TEMPORADA_ACTUAL,
        "Sch_Codigo_Delegacion": DELEGACION_MALAGA,
    })
    soup = BeautifulSoup(html, "html.parser")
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
    limite = 40  # Tope inicial para la primera prueba rápida (luego puedes subirlo o quitarlo)
    debug_lineas = [f"Competiciones encontradas (Málaga/2026-2027): {len(competiciones)}"]

    for cod_comp, nombre_comp in competiciones:
        if len(ligas) >= limite:
            break
        grupos = obtener_grupos(cod_comp)
        if len(debug_lineas) < 12:
            debug_lineas.append(f"  [{cod_comp}] {nombre_comp}: {len(grupos)} grupos")
        time.sleep(0.25)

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
            time.sleep(0.25)

    with open("ligas.json", "w", encoding="utf-8") as f:
        json.dump(ligas, f, ensure_ascii=False, indent=2)

    debug_lineas.append(f"Ligas/grupos descargados: {len(ligas)}")
    with open("debug.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(debug_lineas))

if __name__ == "__main__":
    main()
