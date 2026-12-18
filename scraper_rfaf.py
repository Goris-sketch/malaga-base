import re
import requests
from bs4 import BeautifulSoup

URL = "https://www.rfaf.es/pnfg/NPcd/NFG_CmpJornada?cod_primaria=1000120&temporada=22&Sch_Codigo_Delegacion=8"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

r = requests.get(URL, headers=HEADERS, timeout=20)
r.encoding = "iso-8859-1"
html = r.text
soup = BeautifulSoup(html, "html.parser")

lineas = ["=== SELECT competicion (onchange) ==="]
sel = soup.find("select", {"name": "competicion"})
if sel:
    lineas.append(str(sel.attrs))

lineas.append("\n=== FORMS ===")
for f in soup.find_all("form"):
    lineas.append(str(f.attrs))

lineas.append("\n=== ENDPOINTS / AJAX EN SCRIPTS ===")
patrones = set(re.findall(r'(/pnfg/[^\s\'"<>]+|NFG_[A-Za-z0-9_]+\.[^\s\'"<>]+|NFG_[A-Za-z0-9_]+\?[^\s\'"<>]*)', html))
for p in sorted(patrones):
    if any(k in p.lower() for k in ["grupo", "comp", "jornada", "ajx", "ajax", "carga", "combo", "select", "lst"]):
        lineas.append(f"  - {p}")

with open("debug.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lineas))
