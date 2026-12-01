# -*- coding: utf-8 -*-
"""data/raw → data/beach.json  (해양수산부 해수욕장 이용객 2015~ + 개폐장 일정(있으면))"""
import csv, glob, io, json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"


def rd(p):
    b = Path(p).read_bytes()
    for e in ("utf-8-sig", "cp949"):
        try:
            return b.decode(e)
        except Exception:
            pass


def num(x):
    try:
        return int(float(str(x).replace(",", "").strip()))
    except Exception:
        return None


R = list(csv.reader(io.StringIO(rd(glob.glob(str(RAW / "15056088*"))[0]))))
H = R[0]
years = [h[:4] for h in H[3:]]
beaches = []
for r in R[1:]:
    if len(r) < 4 or not r[2].strip():
        continue
    v = [num(x) for x in r[3:]]
    beaches.append(dict(sido=r[0].strip(), sg=r[1].strip(), name=r[2].strip(), v=v))
sched = {}
for p in glob.glob(str(RAW / "15056091*")):
    import openpyxl
    ws = openpyxl.load_workbook(p, data_only=True).active
    rows = [[("" if c is None else str(c)).strip() for c in r] for r in ws.iter_rows(values_only=True)]
    hdr = next(i for i, r in enumerate(rows) if any("개장" in c for c in r))
    H2 = rows[hdr]
    ci = {k: i for i, k in enumerate(H2)}
    def col(*keys):
        for k in H2:
            if any(x in k for x in keys):
                return H2.index(k)
    ni, oi, ci_ = col("명칭", "해수욕장"), col("개장일"), col("폐장일")
    si, gi = col("시도", "시ㆍ도", "시·도"), col("시군구", "시ㆍ군ㆍ구", "시·군·구", "위치")
    for r in rows[hdr + 1:]:
        if len(r) > max(ni, oi, ci_) and r[ni]:
            sched[r[ni]] = dict(open=r[oi][:10], close=r[ci_][:10], sg=(r[gi] if gi is not None else ""))
out = dict(years=years, beaches=beaches, sched=sched)
json.dump(out, open(ROOT / "data" / "beach.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("해수욕장", len(beaches), "연도", years[0], "~", years[-1], "개폐장 일정", len(sched))
