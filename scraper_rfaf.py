import json
import os
import re
import time
from datetime import datetime
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.rfaf.es/pnfg/NPcd/NFG_CmpJornada"
EXEC_URL = "https://www.rfaf.es/pnfg/NPcd/NFG_CmpJornada_Exec"
CLASIF_URL = "https://www.rfaf.es/pnfg/NPcd/NFG_VisClasificacion"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "es-ES,es;q=0.9",
}

TEMPORADA_ACTUAL = "22"   # 2026-2027
DELEGACION_MALAGA = "8"   # Málaga

os.makedirs("datos", exist_ok=True)
session = requests.Session()
session.headers.update(HEADERS)

def renovar_sesion():
    global session
    session = requests.Session()
    session.headers.update(HEADERS)

def pedir_texto(url, params, referer=None):
    headers = {"Referer": referer} if referer else {}
    r = session.get(url, params=params, headers=headers, timeout=25)
    r.encoding = "iso-8859-1"
    return r.status_code, r.text

def obtener_competiciones_malaga():
    status, html = pedir_texto(BASE_URL, {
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
    return competiciones, status, len(html)

def obtener_grupos(cod_competicion):
    ref = f"{BASE_URL}?cod_primaria=1000120&temporada={TEMPORADA_ACTUAL}&Sch_Codigo_Delegacion={DELEGACION_MALAGA}"
    esperas = [15, 25]
    for intento in range(3):
        try:
            _, html = pedir_texto(EXEC_URL, {
                "cod_primaria": "1000120",
                "codcompeticion": cod_competicion,
                "Sch_Codigo_Delegacion": DELEGACION_MALAGA,
            }, referer=ref)
            grupos = []
            m = re.search(r'var\s+grupos\s*=\s*new\s+Array\s*\((.*?)\)', html, re.S | re.I)
            if m:
                pares = re.findall(r'"([^"]*)"', m.group(1))
                for i in range(0, len(pares) - 1, 2):
                    val, txt = pares[i].strip(), " ".join(pares[i + 1].split())
                    if val and val != "0" and "seleccione" not in txt.lower() and "cargando" not in txt.lower():
                        grupos.append((val, txt))
            if grupos:
                return grupos
        except Exception:
            pass
        if intento < len(esperas):
            renovar_sesion()
            time.sleep(esperas[intento])
    return []

def parsear_partidos_html(html):
    soup = BeautifulSoup(html, "html.parser")
    partidos = []
    ultimo_partido = None

    for fila in soup.select("table tr"):
        cols = [" ".join(td.get_text().split()) for td in fila.find_all("td")]
        if len(cols) < 3 or not cols[0] or not cols[2]:
            continue

        texto_fila = " ".join(cols)
        if any(h in cols[0].lower() for h in ["local", "equipo", "fecha"]):
            continue

        if "árbitro" in texto_fila.lower() or "arbitro" in texto_fila.lower() or "hierba" in texto_fila.lower():
            m_fecha = re.search(r'(\d{2}[-/]\d{2}[-/]\d{4}\s+\d{2}:\d{2})', texto_fila)
            m_arb = re.search(r'[ÁA]rbitro:\s*(.+)$', texto_fila, re.I)
            campo = re.sub(r'[ÁA]rbitro:.*$', '', texto_fila, flags=re.I).strip()
            detalle = {
                "fecha_hora": m_fecha.group(1) if m_fecha else "",
                "campo": campo[:120],
                "arbitro": m_arb.group(1).strip() if m_arb else ""
            }
            if ultimo_partido:
                ultimo_partido.update(detalle)
            continue

        centro = cols[1]
        es_marcador = bool(re.match(r'^\d{1,2}\s*[-:]\s*\d{1,2}$', centro))
        es_fecha = bool(re.search(r'\d{2}[-/]\d{2}[-/]\d{4}', centro))

        partido = {
            "local": cols[0],
            "resultado": centro if es_marcador else "VS",
            "fecha_hora": centro if es_fecha else "",
            "visitante": cols[2],
            "estado": "Finalizado" if es_marcador else "Programado",
            "campo": "",
            "arbitro": ""
        }
        partidos.append(partido)
        ultimo_partido = partido

    return partidos, soup

def detectar_jornada_anterior(soup):
    sel = soup.find("select", {"name": "jornada"})
    if not sel:
        return None
    opciones = []
    idx_actual = -1
    for opt in sel.find_all("option"):
        val = opt.get("value", "").strip()
        if not val or val == "0":
            continue
        opciones.append(val)
        if opt.has_attr("selected"):
            idx_actual = len(opciones) - 1
    if idx_actual > 0:
        return opciones[idx_actual - 1]
    return None

def descargar_clasificacion(cod_competicion, cod_grupo):
    try:
        _, html = pedir_texto(CLASIF_URL, {
            "cod_primaria": "1000120",
            "CodCompeticion": cod_competicion,
            "CodGrupo": cod_grupo,
            "CodTemporada": TEMPORADA_ACTUAL,
            "Sch_Codigo_Delegacion": DELEGACION_MALAGA,
        })
        soup = BeautifulSoup(html, "html.parser")
        tabla = []
        for fila in soup.select("table tr"):
            cols = [" ".join(td.get_text().split()) for td in fila.find_all("td")]
            if len(cols) >= 7 and cols[0].isdigit():
                tabla.append({
                    "pos": cols[0],
                    "equipo": cols[1],
                    "pts": cols[2],
                    "pj": cols[3],
                    "pg": cols[4],
                    "pe": cols[5],
                    "pp": cols[6],
                    "gf": cols[7] if len(cols) > 7 else "-",
                    "gc": cols[8] if len(cols) > 8 else "-",
                })
        return tabla
    except Exception:
        return []

def descargar_datos_grupo(cod_competicion, cod_grupo, nombre_completo):
    # 1. Jornada actual
    _, html_actual = pedir_texto(BASE_URL, {
        "cod_primaria": "1000120",
        "CodCompeticion": cod_competicion,
        "CodGrupo": cod_grupo,
        "CodTemporada": TEMPORADA_ACTUAL,
        "Sch_Codigo_Delegacion": DELEGACION_MALAGA,
    })
    partidos_actual, soup_actual = parsear_partidos_html(html_actual)

    # 2. Jornada anterior (resultados de la semana pasada)
    partidos_anterior = []
    cod_jornada_ant = detectar_jornada_anterior(soup_actual)
    if cod_jornada_ant:
        time.sleep(0.5)
        _, html_ant = pedir_texto(BASE_URL, {
            "cod_primaria": "1000120",
            "CodCompeticion": cod_competicion,
            "CodGrupo": cod_grupo,
            "CodTemporada": TEMPORADA_ACTUAL,
            "CodJornada": cod_jornada_ant,
            "Sch_Codigo_Delegacion": DELEGACION_MALAGA,
        })
        partidos_anterior, _ = parsear_partidos_html(html_ant)

    # 3. Clasificación
    time.sleep(0.5)
    clasificacion = descargar_clasificacion(cod_competicion, cod_grupo)

    return {
        "nombre": nombre_completo,
        "ultima_actualizacion": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "partidos": partidos_actual,
        "partidos_anterior": partidos_anterior,
        "clasificacion": clasificacion
    }

def cargar_ligas_previas():
    if os.path.exists("ligas.json"):
        try:
            with open("ligas.json", "r", encoding="utf-8") as f:
                return {l["id"]: l for l in json.load(f) if "id" in l}
        except Exception:
            return {}
    return {}

def main():
    competiciones, status, html_len = obtener_competiciones_malaga()
    debug_lineas = [
        f"Status HTTP inicial: {status}",
        f"Longitud HTML inicial: {html_len}",
        f"Competiciones encontradas (Málaga/2026-2027): {len(competiciones)}",
    ]

    if not competiciones:
        debug_lineas.append("AVISO: 0 competiciones. NO se sobrescribe ligas.json.")
        with open("debug.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(debug_lineas))
        return

    # Priorizamos Alevín
    competiciones.sort(key=lambda c: 0 if "alev" in c[1].lower() else 1)

    ligas_map = cargar_ligas_previas()
    nuevos = 0

    for cod_comp, nombre_comp in competiciones:
        try:
            grupos = obtener_grupos(cod_comp)
            debug_lineas.append(f"  [{cod_comp}] {nombre_comp}: {len(grupos)} grupos")
            time.sleep(0.8)

            for cod_grupo, nombre_grupo in grupos:
                liga_id = f"{cod_comp}_{cod_grupo}"
                nombre_completo = f"{nombre_comp} - {nombre_grupo}"
                datos = descargar_datos_grupo(cod_comp, cod_grupo, nombre_completo)
                with open(f"datos/{liga_id}.json", "w", encoding="utf-8") as f:
                    json.dump(datos, f, ensure_ascii=False, indent=2)
                ligas_map[liga_id] = {
                    "id": liga_id,
                    "nombre": nombre_completo,
                    "partidos_count": len(datos["partidos"]),
                    "clasif_count": len(datos["clasificacion"])
                }
                nuevos += 1
                time.sleep(0.8)
        except Exception as e:
            debug_lineas.append(f"  ERROR [{cod_comp}] {nombre_comp}: {e}")

    ligas_final = sorted(ligas_map.values(), key=lambda x: x["nombre"])
    if ligas_final:
        with open("ligas.json", "w", encoding="utf-8") as f:
            json.dump(ligas_final, f, ensure_ascii=False, indent=2)

    debug_lineas.append(f"Grupos actualizados en esta pasada: {nuevos}")
    debug_lineas.append(f"Total acumulado en ligas.json: {len(ligas_final)}")
    with open("debug.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(debug_lineas))

if __name__ == "__main__":
    main()
