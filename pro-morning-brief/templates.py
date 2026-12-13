from html import escape

from config import KST, NEWSLETTER_NAME, TOPIC

WEEKDAYS = "월화수목금토일"


def fmt(dt):
    return dt.astimezone(KST).strftime("%m-%d %H:%M")


def cov(a):
    n = a.get("coverage", 1)
    return f' · <b style="color:#1a5fb4">{n}개 언론 보도</b>' if n > 1 else ""


def subject(now):
    k = now.astimezone(KST)
    return f"[{NEWSLETTER_NAME}] {k:%Y-%m-%d} ({WEEKDAYS[k.weekday()]})"


def render_html(sections, start, end, subj=None, generated=None, indicators=None, base_day=None):
    subj = subj or subject(end)
    generated = generated or end
    total = sum(len(s["articles"]) for s in sections)
    toc = []
    for i, s in enumerate(sections):
        cnt = "실패" if s["error"] else f'{len(s["articles"])}'
        color = "#c0392b" if s["error"] else ("#999" if not s["articles"] else "#1a5fb4")
        toc.append(
            f'<a href="#k{i}" style="display:inline-block;margin:0 6px 6px 0;padding:4px 9px;'
            f'border:1px solid #dde3ea;border-radius:12px;font-size:12px;color:#333;text-decoration:none">'
            f'{escape(s["name"])} <b style="color:{color}">{cnt}</b></a>'
        )

    body = []
    for i, s in enumerate(sections):
        rows = []
        if s["error"]:
            rows.append(
                f'<tr><td style="padding:10px 0;color:#c0392b;font-size:14px">'
                f'수집 실패: {escape(s["error"])}</td></tr>'
            )
        elif not s["articles"]:
            rows.append(
                '<tr><td style="padding:10px 0;color:#888;font-size:14px">'
                "직전 24시간 내 기사가 없습니다.</td></tr>"
            )
        for n, a in enumerate(s["articles"], 1):
            rows.append(
                '<tr><td style="padding:9px 0;border-bottom:1px solid #eef1f4">'
                f'<div style="font-size:15px;line-height:1.45">'
                f'<span style="color:#999;margin-right:6px">{n}.</span>'
                f'<a href="{escape(a["link"])}" style="color:#111;text-decoration:none">{escape(a["title"])}</a></div>'
                f'<div style="font-size:12px;color:#888;margin-top:3px;padding-left:20px">'
                f'{escape(a["source"])} · {fmt(a["published"])}{cov(a)}</div></td></tr>'
            )
        badge = "수집 실패" if s["error"] else f'{len(s["articles"])}건'
        body.append(
            f'<tr><td id="k{i}" style="padding:22px 0 4px">'
            f'<div style="font-size:17px;font-weight:700;color:#0b2e59;border-left:4px solid #1a5fb4;padding-left:9px">'
            f'{escape(s["name"])} <span style="font-size:12px;font-weight:400;color:#888">{badge}</span></div>'
            f'</td></tr><tr><td><table width="100%" cellpadding="0" cellspacing="0">{"".join(rows)}</table></td></tr>'
        )

    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(subj)}</title></head>
<body style="margin:0;padding:0;background:#f3f5f8;font-family:'Apple SD Gothic Neo','Malgun Gothic',sans-serif">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f3f5f8"><tr><td align="center" style="padding:24px 12px">
<table width="100%" cellpadding="0" cellspacing="0" style="max-width:680px;background:#fff;border-radius:8px">
<tr><td style="background:#0b2e59;color:#fff;padding:22px 26px;border-radius:8px 8px 0 0">
<div style="font-size:12px;opacity:.75">{escape(TOPIC)} · 시장 리서치</div>
<div style="font-size:22px;font-weight:700;margin-top:4px">{escape(NEWSLETTER_NAME)}</div>
<div style="font-size:13px;opacity:.85;margin-top:8px">수집 기간 {fmt(start)} ~ {fmt(end)} (KST) · 총 {total}건</div>
</td></tr>
<tr><td style="padding:18px 26px 0">{"".join(toc)}</td></tr>
<tr><td style="padding:0 26px"><table width="100%" cellpadding="0" cellspacing="0">{render_indicators_html(indicators, base_day)}{"".join(body)}</table></td></tr>
<tr><td style="padding:22px 26px;font-size:11px;color:#999;border-top:1px solid #eef1f4">
출처: Google News RSS · 순위: 같은 소식을 다룬 언론사 수 → 주요 언론사 → 관련도 · 생성 {generated.astimezone(KST):%Y-%m-%d %H:%M} KST</td></tr>
</table></td></tr></table></body></html>"""


def render_text(sections, start, end, indicators=None, base_day=None):
    lines = [NEWSLETTER_NAME, f"수집 기간 {fmt(start)} ~ {fmt(end)} (KST)", ""]
    lines += render_indicators_text(indicators, base_day)
    for s in sections:
        lines.append(f"■ {s['name']}")
        if s["error"]:
            lines.append(f"  수집 실패: {s['error']}")
        elif not s["articles"]:
            lines.append("  직전 24시간 내 기사가 없습니다.")
        for n, a in enumerate(s["articles"], 1):
            c = f", {a['coverage']}개 언론 보도" if a.get("coverage", 1) > 1 else ""
            lines.append(f"  {n}. {a['title']} ({a['source']}, {fmt(a['published'])}{c})")
            lines.append(f"     {a['link']}")
        lines.append("")
    return "\n".join(lines)


def _num(v, kind):
    if kind == "rate":
        s = f"{v:.3f}".rstrip("0")
        return (s + "0" if s.endswith(".") or len(s.split(".")[1]) < 2 else s) + "%"
    return f"{v:,.2f}"


def _chg(v, base, kind):
    """(화살표 포함 문자열, 색) — 한국식: 상승 빨강, 하락 파랑."""
    if base is None:
        return "-", "#999"
    d = v - base
    arrow, color = ("▲", "#d6302f") if d > 0 else (("▼", "#1a5fb4") if d < 0 else ("-", "#888"))
    if kind == "rate":
        mag = _num(abs(d), "rate")[:-1]  # 소수 2~3자리
        return (f"{arrow} {mag}%p" if round(d, 6) else "0.00%p"), color
    pct = d / base * 100 if base else 0
    return (f"{arrow} {abs(d):,.2f} ({pct:+.2f}%)" if d else "0.00 (0.00%)"), color


def render_indicators_html(rows, base_day):
    if rows is None:
        return ""
    th = 'style="padding:7px 6px;font-size:12px;color:#555;font-weight:600;border-bottom:2px solid #0b2e59;text-align:{a}"'
    head = (f'<tr><th {th.format(a="left")}>주요 지표</th><th {th.format(a="right")}>수치/종가</th>'
            f'<th {th.format(a="right")}>전일 대비</th><th {th.format(a="right")}>1년전 동일 날짜 대비</th></tr>')
    body = []
    td = 'style="padding:7px 6px;font-size:13px;border-bottom:1px solid #eef1f4;text-align:{a};color:{c}"'
    for r in rows:
        name = f'<td {td.format(a="left", c="#111")}>{escape(r["name"])}</td>'
        if r["error"]:
            body.append(f'<tr>{name}<td colspan="3" {td.format(a="right", c="#c0392b")}>수집 실패</td></tr>')
            continue
        note = "" if r["date"] == base_day else f' <span style="font-size:11px;color:#999">({r["date"]:%m-%d})</span>'
        c1, k1 = _chg(r["value"], r["prev"], r["kind"])
        c2, k2 = _chg(r["value"], r["year"], r["kind"])
        body.append(f'<tr>{name}<td {td.format(a="right", c="#111")}><b>{_num(r["value"], r["kind"])}</b>{note}</td>'
                    f'<td {td.format(a="right", c=k1)}>{c1}</td><td {td.format(a="right", c=k2)}>{c2}</td></tr>')
    return (f'<tr><td style="padding:22px 0 4px"><div style="font-size:17px;font-weight:700;color:#0b2e59;'
            f'border-left:4px solid #1a5fb4;padding-left:9px">주요 금융지표 현황 '
            f'<span style="font-size:12px;font-weight:400;color:#888">({base_day:%Y-%m-%d} 기준)</span></div></td></tr>'
            f'<tr><td><table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse">{head}{"".join(body)}</table>'
            f'<div style="font-size:11px;color:#999;margin-top:6px">기준일 이전 가장 최근 종가 기준 (괄호는 값의 날짜). '
            f'국내: 한국은행 ECOS · 미국: FRED. 1년전 대비는 전년 같은 날짜(휴장 시 직전 거래일) 값과 비교.</div></td></tr>')


def render_indicators_text(rows, base_day):
    if rows is None:
        return []
    out = [f"■ 주요 금융지표 현황 ({base_day:%Y-%m-%d} 기준)"]
    for r in rows:
        if r["error"]:
            out.append(f"  {r['name']}: 수집 실패")
            continue
        out.append(f"  {r['name']}: {_num(r['value'], r['kind'])} | 전일 대비 {_chg(r['value'], r['prev'], r['kind'])[0]}"
                   f" | 1년전 대비 {_chg(r['value'], r['year'], r['kind'])[0]}")
    return out + [""]
