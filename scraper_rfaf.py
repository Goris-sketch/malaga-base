import re
import requests

URL = "https://www.rfaf.es/pnfg/NPcd/NFG_CmpJornada?cod_primaria=1000120&temporada=22&Sch_Codigo_Delegacion=8"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

r = requests.get(URL, headers=HEADERS, timeout=20)
r.encoding = "iso-8859-1"
html = r.text

m = re.search(r'function\s+BuscarGrupos\s*\([^)]*\)\s*\{[^}]{0,2500}\}', html, re.S)
salida = m.group(0) if m else "No encontrada con regex simple."

with open("debug.txt", "w", encoding="utf-8") as f:
    f.write(salida)
