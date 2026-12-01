# -*- coding: utf-8 -*-
"""우아해수욕장 정적 사이트 생성기 — 해양수산부 해수욕장 이용객(2015~2025, 지자체 집계) + 개폐장 일정(있으면).
출력: _site/ (해수욕장 페이지, 시도·시군구 허브, 연도별·증감 순위, 개폐장 일정, sitemap)"""
import json, re, shutil, sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from common import *  # noqa

sys.stdout.reconfigure(encoding="utf-8")
TODAY = (datetime.now(timezone.utc) + timedelta(hours=9)).date()
D = json.load(open(ROOT / "data" / "beach.json", encoding="utf-8"))
YEARS = D["years"]
LASTY = YEARS[-1]
BEACHES = D["beaches"]
SCHED = D.get("sched", {})
SIDO = {"강원": "강원", "충남": "충남", "부산": "부산", "인천": "인천", "울산": "울산", "전북": "전북", "전남": "전남", "경북": "경북", "경남": "경남", "제주": "제주"}


def clean(s):
    return re.sub(r"\s+", "-", re.sub(r"[\\/?#%]", "·", s.strip()))


def fi(n):
    return "{:,}".format(int(round(n)))


def f1(x):
    return "%.1f" % x


def man(n):
    """사람 수를 읽기 쉽게 (1만 이상은 '12.3만 명')"""
    if n is None:
        return "-"
    return ("{:,.1f}만 명".format(n / 10000.0)) if n >= 10000 else "%s명" % fi(n)


def disp(b):
    n = b["name"]
    return n if n.endswith(("해수욕장", "해변", "해안")) else n + "해수욕장"


# 슬러그(동명 구분)
cnt = defaultdict(int)
for b in BEACHES:
    cnt[b["name"]] += 1
for b in BEACHES:
    b["slug"] = clean(b["name"]) if cnt[b["name"]] == 1 else "%s-%s" % (clean(b["name"]), clean(b["sg"]))
    b["last"] = b["v"][-1]
    vals = [(v, y) for v, y in zip(b["v"], YEARS) if v]
    b["peak"] = max(vals) if vals else (0, "")
    b["total"] = sum(v for v in b["v"] if v)
IDX = {y: i for i, y in enumerate(YEARS)}


def bpath(b):
    return "/beach/%s/" % b["slug"]


def rank_in(lst, b, key):
    arr = sorted([x for x in lst if x[key]], key=lambda x: -x[key])
    return (arr.index(b) + 1, len(arr)) if b in arr else (0, len(arr))


def ysum(lst, i):
    return sum(x["v"][i] or 0 for x in lst)


def svg_bars(vals, labels, color="#0891B2", w=720, h=210):
    pts = [v or 0 for v in vals]
    hi = max(pts) * 1.12 or 1
    pl, pr, pt, pb = 52, 10, 16, 26
    gw = (w - pl - pr) / len(pts)
    out = ""
    for i, (v, lb) in enumerate(zip(vals, labels)):
        bh = (h - pt - pb) * (v or 0) / hi
        out += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" opacity=".85"><title>%s년 %s</title></rect><text x="%.1f" y="%d" font-size="10" fill="#6B7280" text-anchor="middle">%s</text>' % (
            pl + gw * i + gw * .15, h - pb - bh, gw * .7, bh, color, lb, man(v) if v else "자료 없음", pl + gw * (i + .5), h - 8, lb[2:])
    for t in range(4):
        v = hi * t / 3
        y = h - pb - (h - pt - pb) * t / 3
        out += '<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#F3F4F6"/><text x="2" y="%.1f" font-size="9" fill="#9CA3AF">%s</text>' % (pl, w - pr, y, y, y + 3, fi(v))
    return '<svg class="spark" viewBox="0 0 %d %d" role="img" aria-label="연도별 이용객 그래프">%s</svg>' % (w, h, out)


def tbl(head, rows, num_from=1):
    th = "".join('<th class="%s">%s</th>' % ("num" if i >= num_from else "", h) for i, h in enumerate(head))
    tb = "".join("<tr>%s</tr>" % "".join('<td class="%s">%s</td>' % ("num" if i >= num_from else "", c) for i, c in enumerate(r)) for r in rows)
    return '<div class="tbl-wrap"><table class="tbl"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (th, tb)


def beach_page(b):
    d = disp(b)
    sido = b["sido"]
    i25 = len(YEARS) - 1
    last = b["last"]
    prev = b["v"][i25 - 1]
    i19 = IDX.get("2019")
    v19 = b["v"][i19] if i19 is not None else None
    r_nat = rank_in(BEACHES, b, "last")
    same_sido = [x for x in BEACHES if x["sido"] == sido]
    r_sido = rank_in(same_sido, b, "last")
    pk_v, pk_y = b["peak"]
    sc = SCHED.get(b["name"]) or SCHED.get(d)
    bits = []
    if last:
        bits.append("%s년 이용객 %s" % (LASTY, man(last)))
        if r_nat[0]:
            bits.append("전국 %d위" % r_nat[0])
    elif pk_v:
        bits.append("최다 %s년 %s" % (pk_y, man(pk_v)))
    title = "%s 이용객 %s — %s~%s년 연도별 추이" % (d, ("%s(전국 %d위)" % (man(last), r_nat[0])) if last and r_nat[0] else "현황", YEARS[0], LASTY)
    desc = ("%s(%s %s) %s. %s%s년 연도별 이용객 추이와 %s 해수욕장 중 순위." % (d, sido, b["sg"], ", ".join(bits) if bits else "이용객 현황",
                                                                 ("개장 %s~폐장 %s. " % (sc["open"], sc["close"])) if sc else "", "%s~%s" % (YEARS[0], LASTY), sido))[:158]
    stats = [('<div class="stat"><small>%s년 이용객</small><b>%s</b></div>' % (LASTY, man(last)) if last else ""),
             ('<div class="stat"><small>전국 순위</small><b>%d / %d</b></div>' % r_nat if r_nat[0] else ""),
             ('<div class="stat"><small>%s 순위</small><b>%d / %d</b></div>' % (sido, r_sido[0], r_sido[1]) if r_sido[0] else ""),
             ('<div class="stat"><small>최다 이용 연도</small><b>%s년</b></div>' % pk_y if pk_v else "")]
    if sc:
        stats.append('<div class="stat"><small>%s 개장~폐장</small><b>%s ~ %s</b></div>' % ("2026", sc["open"][5:], sc["close"][5:]))
    body = ['<div class="page-head"><h1>%s</h1><p>%s %s · 연도별 이용객 %s~%s년</p></div>' % (esc(d), esc(sido), esc(b["sg"]), YEARS[0], LASTY), '<div class="stat-row">%s</div>' % "".join(s for s in stats if s), ad()]
    lead = "%s은(는) %s %s에 있는 해수욕장입니다." % (esc(d), esc(sido), esc(b["sg"]))
    if last:
        lead += " %s년 이용객은 %s으로 전국 %d개 해수욕장 중 %d위입니다." % (LASTY, man(last), r_nat[1], r_nat[0])
    if prev and last:
        lead += " 전년(%s년) 대비 %s%% %s했습니다." % (YEARS[i25 - 1], f1(abs((last - prev) * 100.0 / prev)), "증가" if last >= prev else "감소")
    if v19 and last:
        lead += " 코로나 이전인 2019년(%s)과 비교하면 %s%% %s입니다." % (man(v19), f1(abs((last - v19) * 100.0 / v19)), "많은 수준" if last >= v19 else "적은 수준")
    body.append('<p class="lead">%s</p>' % lead)
    body.append('<h2 class="group-title">연도별 이용객</h2>' + svg_bars(b["v"], YEARS))
    rows = []
    for k in range(len(YEARS) - 1, -1, -1):
        v = b["v"][k]
        p = b["v"][k - 1] if k > 0 else None
        rows.append([YEARS[k] + "년", fi(v) + "명" if v else "-", ("%s%%" % f1((v - p) * 100.0 / p)) if v and p else "-"])
    body.append(tbl(["연도", "이용객", "전년 대비"], rows))
    if sc:
        body.append('<h2 class="group-title">2026년 개장·폐장</h2><p class="lead">%s의 2026년 개장일은 %s, 폐장일은 %s입니다(해양수산부 개폐장 일정 기준). 지자체 사정에 따라 변경될 수 있습니다.</p>' % (esc(d), sc["open"], sc["close"]))
    near = [x for x in same_sido if x is not b and x["sg"] == b["sg"]][:12]
    if near:
        body.append('<h2 class="group-title">%s 다른 해수욕장</h2><div class="chips">%s</div>' % (esc(b["sg"]), "".join('<a class="chip" href="%s">%s</a>' % (q(bpath(x)), esc(disp(x))) for x in near)))
    body.append('<p style="margin:12px 0"><a class="btn" href="%s">%s 해수욕장 전체</a> <a class="btn" href="/rank/%s/">%s년 이용객 순위</a></p>' % (q("/region/%s/" % clean(sido)), esc(sido), LASTY, LASTY))
    body.append('<div class="note-box">이용객 수는 해양수산부가 지자체 자료를 모아 공개한 값이며 집계 방식이 지자체마다 다릅니다. 개장 기간·입장 통제·기상에 따라 크게 달라지므로 추이를 참고용으로 보세요. 안전 정보와 입수 가능 여부는 지자체 공지를 확인하세요.</div>')
    faq = []
    if last:
        faq.append(("%s 이용객은 몇 명인가요?" % d, "%s %s년 이용객은 %s이며 전국 해수욕장 중 %d위입니다." % (d, LASTY, ("%s명" % fi(last)), r_nat[0])))
    if pk_v:
        faq.append(("%s 이용객이 가장 많았던 해는요?" % d, "%s~%s년 중 %s년에 %s명으로 가장 많았습니다." % (YEARS[0], LASTY, pk_y, fi(pk_v))))
    if sc:
        faq.append(("%s 개장일은 언제인가요?" % d, "2026년 개장일은 %s, 폐장일은 %s입니다." % (sc["open"], sc["close"])))
    write(bpath(b), layout(bpath(b), title, desc, "\n".join(body), faq, [("홈", "/"), ("해수욕장", "/beach/"), (sido, "/region/%s/" % clean(sido)), (d, bpath(b))]), "0.7")


def region_pages():
    by = defaultdict(lambda: defaultdict(list))
    for b in BEACHES:
        by[b["sido"]][b["sg"]].append(b)
    cards = []
    for sido, sgs in sorted(by.items(), key=lambda kv: -sum(len(v) for v in kv[1].values())):
        allb = [x for v in sgs.values() for x in v]
        i = len(YEARS) - 1
        tot = ysum(allb, i)
        rows = [['<a href="%s">%s</a>' % (q(bpath(b)), esc(disp(b))), esc(b["sg"]), fi(b["last"]) if b["last"] else "-", fi(b["peak"][0]) if b["peak"][0] else "-", b["peak"][1] or "-"] for b in sorted(allb, key=lambda x: -(x["last"] or 0))]
        sg_links = "".join('<a class="chip" href="%s">%s (%d)</a>' % (q("/region/%s/%s/" % (clean(sido), clean(sg))), esc(sg), len(v)) for sg, v in sorted(sgs.items(), key=lambda kv: -len(kv[1])))
        body = ['<div class="page-head"><h1>%s 해수욕장 이용객</h1><p>%d개 해수욕장 · %s년 합계 %s</p></div>' % (esc(sido), len(allb), LASTY, man(tot)), ad(), '<h2 class="group-title">시군구</h2><div class="chips">%s</div>' % sg_links,
                '<h2 class="group-title">해수욕장별 이용객</h2>' + tbl(["해수욕장", "시군구", "%s년 이용객" % LASTY, "최다 이용객", "최다 연도"], rows, 2)]
        p = "/region/%s/" % clean(sido)
        write(p, layout(p, "%s 해수욕장 이용객 %s년 — %d곳 순위·연도별 추이" % (sido, LASTY, len(allb)), "%s 해수욕장 %d곳의 %s년 이용객 순위입니다. %s 합계 %s, 1위는 %s입니다." % (sido, len(allb), LASTY, sido, man(tot), disp(max(allb, key=lambda x: x["last"] or 0))), "\n".join(body), None, [("홈", "/"), ("지역", "/region/"), (sido, p)]), "0.7")
        cards.append('<a class="card" href="%s"><b>%s</b><span>해수욕장 %d곳 · %s</span></a>' % (q(p), esc(sido), len(allb), man(tot)))
        for sg, lst in sgs.items():
            rows = [['<a href="%s">%s</a>' % (q(bpath(b)), esc(disp(b))), fi(b["last"]) if b["last"] else "-", fi(b["peak"][0]) if b["peak"][0] else "-"] for b in sorted(lst, key=lambda x: -(x["last"] or 0))]
            sp = "/region/%s/%s/" % (clean(sido), clean(sg))
            body = ['<div class="page-head"><h1>%s %s 해수욕장</h1><p>%d곳 · %s년 합계 %s</p></div>' % (esc(sido), esc(sg), len(lst), LASTY, man(ysum(lst, len(YEARS) - 1))), ad(), tbl(["해수욕장", "%s년 이용객" % LASTY, "최다 이용객"], rows, 1)]
            write(sp, layout(sp, "%s %s 해수욕장 이용객 %s년 — %d곳" % (sido, sg, LASTY, len(lst)), "%s %s의 해수욕장 %d곳 이용객 현황입니다. %s년 합계 %s." % (sido, sg, len(lst), LASTY, man(ysum(lst, len(YEARS) - 1))), "\n".join(body), None, [("홈", "/"), ("지역", "/region/"), (sido, p), (sg, sp)]), "0.5")
    write("/region/", layout("/region/", "지역별 해수욕장 이용객 — 시도별 순위", "강원·부산·충남·제주 등 시도별 해수욕장 이용객 합계와 해수욕장 목록을 확인하세요.", '<div class="page-head"><h1>지역별 해수욕장</h1></div>' + ad() + '<div class="card-grid">%s</div>' % "".join(cards), None, [("홈", "/"), ("지역", "/region/")]), "0.7")


def rank_pages():
    cards = []
    for k in range(len(YEARS) - 1, -1, -1):
        y = YEARS[k]
        arr = sorted([b for b in BEACHES if b["v"][k]], key=lambda b: -b["v"][k])
        tot = sum(b["v"][k] for b in arr)
        rows = [[str(i + 1), '<a href="%s">%s</a>' % (q(bpath(b)), esc(disp(b))), esc(b["sido"] + " " + b["sg"]), fi(b["v"][k]), pct(b["v"][k], tot)] for i, b in enumerate(arr[:60])]
        body = ['<div class="page-head"><h1>%s년 해수욕장 이용객 순위</h1><p>전국 %d개 해수욕장 · 합계 %s</p></div>' % (y, len(arr), man(tot)), ad(), tbl(["순위", "해수욕장", "지역", "이용객", "비중"], rows, 3)]
        p = "/rank/%s/" % y
        write(p, layout(p, "%s년 해수욕장 이용객 순위 TOP 60 — 전국 합계 %s" % (y, man(tot)), "%s년 전국 %d개 해수욕장의 이용객 순위입니다. 1위 %s(%s), 전국 합계 %s." % (y, len(arr), disp(arr[0]), man(arr[0]["v"][k]), man(tot)), "\n".join(body), None, [("홈", "/"), ("이용객 순위", "/rank/"), ("%s년" % y, p)]), "0.7")
        cards.append('<a class="card" href="%s"><b>%s년</b><span>1위 %s · 합계 %s</span></a>' % (p, y, esc(disp(arr[0])), man(tot)))
    # 증감
    ia, ib = len(YEARS) - 1, len(YEARS) - 2
    both = [b for b in BEACHES if b["v"][ia] and b["v"][ib] and b["v"][ib] >= 10000]
    for slug, ttl, rev in (("growth", "이용객 증가율 높은 해수욕장", True), ("decline", "이용객 감소율 높은 해수욕장", False)):
        arr = sorted(both, key=lambda b: (b["v"][ia] - b["v"][ib]) / b["v"][ib], reverse=rev)[:40]
        rows = [[str(i + 1), '<a href="%s">%s</a>' % (q(bpath(b)), esc(disp(b))), fi(b["v"][ib]), fi(b["v"][ia]), "%s%%" % f1((b["v"][ia] - b["v"][ib]) * 100.0 / b["v"][ib])] for i, b in enumerate(arr)]
        body = ['<div class="page-head"><h1>%s</h1><p>%s년 대비 %s년 · 전년 1만 명 이상 해수욕장</p></div>' % (ttl, YEARS[ib], YEARS[ia]), ad(), tbl(["순위", "해수욕장", "%s년" % YEARS[ib], "%s년" % YEARS[ia], "증감률"], rows, 2)]
        p = "/rank/%s/" % slug
        write(p, layout(p, "%s %s년 — 전년 대비 TOP 40" % (ttl, YEARS[ia]), "%s년 해수욕장 이용객이 전년보다 %s 해수욕장 순위입니다. 1위는 %s입니다." % (YEARS[ia], "크게 늘어난" if rev else "크게 줄어든", disp(arr[0])), "\n".join(body), None, [("홈", "/"), ("이용객 순위", "/rank/"), (ttl, p)]), "0.6")
        cards.append('<a class="card" href="%s"><b>%s</b><span>1위 %s</span></a>' % (p, ttl, esc(disp(arr[0]))))
    write("/rank/", layout("/rank/", "해수욕장 이용객 순위 — 연도별·증감 (2015~%s)" % LASTY, "전국 해수욕장 이용객을 연도별로 정리했습니다. 연도별 순위와 전년 대비 증감 순위를 확인하세요.", '<div class="page-head"><h1>해수욕장 이용객 순위</h1></div>' + ad() + '<div class="card-grid">%s</div>' % "".join(cards), None, [("홈", "/"), ("이용객 순위", "/rank/")]), "0.8")


def pct(v, t):
    return "%s%%" % f1(v * 100.0 / t) if t else "-"


def sched_page():
    if not SCHED:
        return
    rows = [[esc(n), esc(s.get("sg", "")), s["open"], s["close"]] for n, s in sorted(SCHED.items(), key=lambda kv: (kv[1]["open"], kv[0]))]
    body = ['<div class="page-head"><h1>2026 해수욕장 개장·폐장 일정</h1><p>해양수산부 · %d개 해수욕장</p></div>' % len(rows), ad(), tbl(["해수욕장", "위치", "개장일", "폐장일"], rows, 2)]
    write("/schedule/", layout("/schedule/", "2026 해수욕장 개장일·폐장일 — 전국 %d곳 일정표" % len(rows), "해양수산부가 공개한 2026년 전국 %d개 해수욕장의 개장일과 폐장일을 한눈에 확인하세요." % len(rows), "\n".join(body), None, [("홈", "/"), ("개폐장 일정", "/schedule/")]), "0.8")


def home():
    i = len(YEARS) - 1
    arr = sorted([b for b in BEACHES if b["last"]], key=lambda b: -b["last"])
    tot = ysum(BEACHES, i)
    body = ['<div class="hero"><h1>해수욕장 이용객·개장 폐장</h1><p>전국 %d개 해수욕장 · %s~%s년 이용객 추이</p></div>' % (len(BEACHES), YEARS[0], LASTY),
            '<div class="stat-row"><div class="stat"><small>%s년 전국 이용객</small><b>%s</b></div><div class="stat"><small>1위</small><b>%s</b></div><div class="stat"><small>해수욕장</small><b>%d곳</b></div></div>' % (LASTY, man(tot), esc(disp(arr[0])), len(BEACHES)), ad(),
            '<div class="search-box"><input id="q" type="search" placeholder="해수욕장 검색 (예: 해운대)" autocomplete="off"><div id="sr" class="sr-list"></div></div><script src="/assets/js/search.js"></script>',
            '<div class="card-grid"><a class="card" href="/rank/%s/"><b>%s년 순위</b><span>이용객 TOP 60</span></a><a class="card" href="/region/"><b>지역별</b><span>시도·시군구</span></a>%s<a class="card" href="/rank/growth/"><b>증감 순위</b><span>전년 대비</span></a></div>' % (
                LASTY, LASTY, '<a class="card" href="/schedule/"><b>개폐장 일정</b><span>2026 전국 %d곳</span></a>' % len(SCHED) if SCHED else ""),
            '<h2 class="group-title">이용객 많은 해수욕장</h2><div class="chips">%s</div>' % "".join('<a class="chip" href="%s">%s</a>' % (q(bpath(b)), esc(disp(b))) for b in arr[:24])]
    faq = [("해수욕장 이용객은 누가 집계하나요?", "각 지자체가 집계한 자료를 해양수산부가 모아 공개합니다. 집계 방식이 지자체마다 다를 수 있습니다."),
           ("가장 이용객이 많은 해수욕장은 어디인가요?", "%s년 기준 %s이(가) %s으로 가장 많았습니다." % (LASTY, disp(arr[0]), man(arr[0]["last"])))]
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": "우아해수욕장", "url": BASE + "/"}]
    write("/", layout("/", "해수욕장 이용객 순위·개장 폐장일 — 전국 %d곳 | 우아해수욕장" % len(BEACHES), "전국 %d개 해수욕장의 연도별 이용객과 순위, 개장·폐장일을 해양수산부 공식 자료로 확인하세요." % len(BEACHES), "\n".join(body), faq, None, extra_ld=ld, coupang=True), "1.0")
    write("/beach/", layout("/beach/", "전국 해수욕장 목록 — 이용객 순 %d곳" % len(BEACHES), "전국 %d개 해수욕장을 이용객 순으로 확인하세요." % len(BEACHES), '<div class="page-head"><h1>전국 해수욕장 목록</h1></div>' + ad() + tbl(["해수욕장", "지역", "%s년 이용객" % LASTY], [['<a href="%s">%s</a>' % (q(bpath(b)), esc(disp(b))), esc(b["sido"] + " " + b["sg"]), fi(b["last"]) if b["last"] else "-"] for b in sorted(BEACHES, key=lambda b: -(b["last"] or 0))], 2), None, [("홈", "/"), ("해수욕장", "/beach/")]), "0.9")
    write("/about/", layout("/about/", "안내", "우아해수욕장 소개", '<div class="page-head"><h1>안내</h1></div><p class="lead">우아해수욕장은 해양수산부가 공공데이터포털에 공개한 해수욕장 이용객 현황(2015~%s년)%s을 해수욕장 단위로 정리한 사이트입니다. 이용객은 지자체 집계 자료이며 집계 방식이 다를 수 있습니다.</p>' % (LASTY, "과 개폐장 일정" if SCHED else ""), None, [("홈", "/"), ("안내", "/about/")]), "0.3")
    write("/privacy/", layout("/privacy/", "개인정보처리방침", "우아해수욕장 개인정보처리방침", '<div class="page-head"><h1>개인정보처리방침</h1></div><p class="lead">우아해수욕장은 회원가입을 받지 않으며 개인정보를 수집하지 않습니다. 방문 통계(Google Analytics)와 광고(Google AdSense, 쿠팡 파트너스)는 쿠키를 사용할 수 있으며, 브라우저 설정에서 거부할 수 있습니다.</p>', None, [("홈", "/"), ("개인정보처리방침", "/privacy/")]), "0.3")


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for b in BEACHES:
        beach_page(b)
    region_pages()
    rank_pages()
    sched_page()
    home()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    idx = [[disp(b), bpath(b), 0] for b in BEACHES]
    (OUT / "assets" / "search.json").write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for nf in ROOT.glob("naver*.html"):
        shutil.copy(nf, OUT / nf.name)
    urls = "".join("<url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>" % (BASE, q(p), TODAY.isoformat(), pr) for p, pr in WRITTEN)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % urls, encoding="utf-8")
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE, encoding="utf-8")
    (OUT / "CNAME").write_text("wooabeach.wooahouse.com\n", encoding="utf-8")
    (OUT / "404.html").write_text(layout("/404.html", "페이지를 찾을 수 없습니다", "요청한 페이지를 찾을 수 없습니다.", '<div class="page-head"><h1>페이지를 찾을 수 없습니다</h1></div><p class="lead"><a href="/">홈으로 돌아가기</a></p>', None, None, noindex=True), encoding="utf-8")
    print("페이지", len(WRITTEN), "(sitemap) / 해수욕장", len(BEACHES))


if __name__ == "__main__":
    build()
