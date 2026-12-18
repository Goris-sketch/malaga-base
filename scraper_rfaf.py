import requests

URL = "https://www.rfaf.es/pnfg/NPcd/NFG_CmpJornada_Exec"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://www.rfaf.es/pnfg/NPcd/NFG_CmpJornada?cod_primaria=1000120&temporada=22&Sch_Codigo_Delegacion=8",
}
PARAMS = {
    "cod_primaria": "1000120",
    "codcompeticion": "48465920",
    "Sch_Codigo_Delegacion": "8",
}

r = requests.get(URL, params=PARAMS, headers=HEADERS, timeout=20)
r.encoding = "iso-8859-1"

with open("debug.txt", "w", encoding="utf-8") as f:
    f.write(f"STATUS: {r.status_code}\n")
    f.write(f"LEN: {len(r.text)}\n\n")
    f.write(r.text[:4000])
