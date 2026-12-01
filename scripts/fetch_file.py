import re, sys
from pathlib import Path
import requests
sys.stdout.reconfigure(encoding="utf-8")
S = requests.Session(); UA = {"User-Agent": "Mozilla/5.0"}
def hdr(pk): return {"X-Requested-With": "XMLHttpRequest", "Referer": f"https://www.data.go.kr/data/{pk}/fileData.do", "User-Agent": "Mozilla/5.0"}
def get(pk):
    page = S.get(f"https://www.data.go.kr/data/{pk}/fileData.do", headers=UA, timeout=60).text
    cur = re.search(r"uddi:[0-9a-f-]+", page).group(0)
    title = re.sub(r"\s+", " ", re.search(r"<title>([^<]*)", page).group(1))[:70]
    for sn in ("1", "2", "3"):
        r = S.post("https://www.data.go.kr/tcs/dss/selectFileDataDownload.do", data={"publicDataDetailPk": cur, "publicDataPk": pk, "atchFileId": "", "fileDetailSn": sn, "publicDataTyCode": "PR0051"}, headers=hdr(pk), timeout=60)
        try: j = r.json()
        except Exception: continue
        if j.get("status") and j.get("atchFileId"): break
    else:
        print(pk, "다운로드 정보 없음(캡차 한도?)", title); return
    resp = S.get("https://www.data.go.kr/cmm/cmm/fileDownload.do", params={"atchFileId": j["atchFileId"], "fileDetailSn": j["fileDetailSn"]}, headers=UA, timeout=(30, 300)); resp.raise_for_status()
    cd = resp.headers.get("Content-Disposition", "")
    try: fn = cd.encode("latin-1").decode("utf-8")
    except Exception: fn = cd
    m = re.search(r'filename="([^"]+)"', fn); name = m.group(1) if m else pk + ".bin"
    out = Path(f"{pk}_{name}"); out.write_bytes(resp.content)
    print(pk, title, len(resp.content), name)
for pk in sys.argv[1:]:
    get(pk)
