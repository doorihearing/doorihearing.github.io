#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
두리보청기 홈페이지 · 칼럼 게시판 생성기
========================================

`columns/posts/*.md` 한 편을 쓰고 이 스크립트를 실행하면 홈페이지 칼럼 게시판에 필요한
파일이 전부 다시 만들어집니다. (외부 패키지 없이 파이썬 3 표준 라이브러리만 사용)

생성/갱신되는 것
  - columns/{slug}.html          칼럼 본문 페이지 (헤더·푸터·JSON-LD·canonical 포함)
  - columns/index.html           칼럼 목록 페이지 (최신순 카드, 카테고리 필터, 더 보기)
  - columns/posts.json           목록 데이터 (다른 프로그램에서 읽기용)
  - index.html                   메인의 '보청기 · 난청 칼럼' 미리보기 (마커 사이만 교체)
  - sitemap.xml                  메인 · /columns/ · 난청 체험 · 전체 칼럼 URL
  - feed.xml                     RSS 2.0 피드 (난청 체험 + 최신 칼럼 30편, 본문 포함)

사용법
  python3 scripts/publish_column.py build
  python3 scripts/publish_column.py check          # 생성 결과가 최신이 아니면 exit 1
  python3 scripts/publish_column.py new \
      --slug 2026-12-05-busan-hearing-aid-battery \
      --title "충전식 vs 배터리식 보청기, 부산에서 고를 때 기준" \
      --category "보청기 첫걸음" \
      --summary "한 줄 요약" \
      --image assets/devices.jpg

새 글 쓰는 순서 (매일 07·13·19시 자동 작업용)
  1) new 로 뼈대를 만들고(또는 md를 직접 만들고) 본문을 채운다.
  2) build 로 HTML·목록·사이트맵을 갱신한다.
  3) git add -A && git commit && git push  → GitHub Pages 자동 배포.
"""

import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POSTS_DIR = ROOT / "columns" / "posts"
COLUMNS_DIR = ROOT / "columns"

SITE_URL = "https://doorihearing.github.io"
BRAND = "두리보청기"
NICK = "부산 범내골"
PHONE_1 = "010-4933-3258"
TEL_1 = "tel:01049333258"
ADDRESS = "부산광역시 부산진구 황령대로 13, 한라시그마 206호"
ADDRESS_NOTE = "상공회의소 맞은편 · 범내골역 6번 출구 도보 3분"
HOURS = "매일 10:00 - 19:00"
FORBIDDEN = ["전문센터", "신기원", "010-9408-4827", "9408-4827", "8번 출구"]  # 고객 노출 금지 표현 — 사이트 전체에서 사용 금지
SIMULATOR_URL = SITE_URL + "/simulator.html"
FEED_PATH = "feed.xml"
FEED_COUNT = 30
FEED_SIMULATOR_DATE = "2026-12-29 22:30"
PREVIEW_COUNT = 3
PAGE_STEP = 9

FAVICON = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 44 44'%3E"
    "%3Crect width='44' height='44' rx='11' fill='%230F2942'/%3E"
    "%3Ccircle cx='15.5' cy='22' r='2.8' fill='%23C99A3B'/%3E"
    "%3Cpath d='M22 15.5a9 9 0 0 1 0 13' stroke='%23fff' stroke-width='2.6' fill='none' stroke-linecap='round'/%3E"
    "%3Cpath d='M28 11.5a15 15 0 0 1 0 21' stroke='%23C99A3B' stroke-width='2.6' fill='none' stroke-linecap='round'/%3E"
    "%3C/svg%3E"
)

LOGO_SVG = (
    '<svg viewBox="0 0 44 44" aria-hidden="true">'
    '<rect width="44" height="44" rx="12" fill="#0F2942"/>'
    '<circle cx="15.5" cy="22" r="2.8" fill="#C99A3B"/>'
    '<path d="M22 15.5a9 9 0 0 1 0 13" stroke="#fff" stroke-width="2.6" fill="none" stroke-linecap="round"/>'
    '<path d="M28 11.5a15 15 0 0 1 0 21" stroke="#C99A3B" stroke-width="2.6" fill="none" stroke-linecap="round"/>'
    "</svg>"
)

ICON_ARROW = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h13M13 6l6 6-6 6"/></svg>'
)
ICON_CHEVRON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
    'stroke-linecap="round" stroke-linejoin="round"><path d="M9 6l6 6-6 6"/></svg>'
)
ICON_PHONE = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6 '
    'A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9'
    'a16 16 0 0 0 6 6l1.3-1.2a2 2 0 0 1 2.1-.5c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2Z"/></svg>'
)
ICON_PIN = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/>'
    '<circle cx="12" cy="10" r="2.6"/></svg>'
)


# ---------------------------------------------------------------------------
# 1. 글 읽기 (front matter + 본문)
# ---------------------------------------------------------------------------
class PostError(Exception):
    pass


def parse_post(path):
    raw = path.read_text(encoding="utf-8")
    lines = raw.splitlines()
    if not lines or lines[0].strip() != "---":
        raise PostError("%s: front matter(---)로 시작해야 합니다." % path.name)

    meta = {}
    i = 1
    while i < len(lines) and lines[i].strip() != "---":
        line = lines[i].strip()
        if line and not line.startswith("#") and ":" in line:
            key, _, value = line.partition(":")
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            meta[key.strip()] = value
        i += 1
    if i >= len(lines):
        raise PostError("%s: front matter가 닫히지 않았습니다." % path.name)

    body = "\n".join(lines[i + 1:]).strip("\n")
    name = path.stem

    slug = meta.get("slug") or name
    if slug != name:
        raise PostError("%s: slug(%s)는 파일명과 같아야 합니다." % (path.name, slug))
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", slug):
        raise PostError("%s: slug는 영소문자·숫자·하이픈만 쓸 수 있습니다." % path.name)

    date = meta.get("date", "")
    try:
        dt.date.fromisoformat(date)
    except ValueError:
        raise PostError("%s: date(YYYY-MM-DD)가 필요합니다." % path.name)

    for key in ("title", "category", "summary"):
        if not meta.get(key):
            raise PostError("%s: %s 값이 없습니다." % (path.name, key))

    image = meta.get("image", "").strip()
    if image and not (ROOT / image).is_file():
        raise PostError("%s: image 파일이 없습니다 → %s" % (path.name, image))

    text_all = "\n".join([meta.get("title", ""), meta.get("summary", ""), body])
    for banned in FORBIDDEN:
        if banned in text_all:
            raise PostError(
                "%s: '%s' 표현은 쓸 수 없습니다. '정품 취급' 또는 '1:1 맞춤 청력·보청기 상담'처럼 고객 노출 금지 표현을 바꿔 주세요."
                % (path.name, banned)
            )

    tags = [t.strip() for t in re.split(r"[,·]", meta.get("tags", "")) if t.strip()]
    plain = re.sub(r"[#>*_`\[\]()!|-]", "", body)
    minutes = max(1, round(len(plain) / 480))

    post = {
        "slug": slug,
        "title": meta["title"].strip(),
        "date": date,
        "time": meta.get("time", "09:00").strip(),
        "category": meta["category"].strip(),
        "summary": meta["summary"].strip(),
        "image": image,
        "image_alt": meta.get("image_alt", "").strip() or meta["title"].strip(),
        "tags": tags,
        "minutes": minutes,
        "body_md": body,
        "url": "%s/columns/%s.html" % (SITE_URL, slug),
    }
    return post


def load_posts():
    if not POSTS_DIR.is_dir():
        return []
    posts = [parse_post(p) for p in sorted(POSTS_DIR.glob("*.md"))]
    posts.sort(key=lambda p: (p["date"], p["time"], p["slug"]), reverse=True)
    if posts:
        slugs = [p["slug"] for p in posts]
        dup = {s for s in slugs if slugs.count(s) > 1}
        if dup:
            raise PostError("slug 중복: %s" % ", ".join(sorted(dup)))
    return posts


# ---------------------------------------------------------------------------
# 2. 마크다운 → HTML
# ---------------------------------------------------------------------------
def rewrite_url(url, asset_prefix):
    if re.match(r"^(https?:|mailto:|tel:|#)", url):
        return url
    if url.startswith("assets/"):
        return asset_prefix + url
    if url.startswith("/"):
        return url
    return asset_prefix + url


def inline(text, asset_prefix=""):
    t = html.escape(text, quote=False)
    t = re.sub(
        r"\[([^\]]+)\]\(([^)\s]+)\)",
        lambda m: '<a href="%s">%s</a>' % (rewrite_url(m.group(2), asset_prefix), m.group(1)),
        t,
    )
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return t


def split_cells(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def is_block_start(line):
    s = line.strip()
    if not s:
        return True
    return bool(
        s.startswith("## ")
        or s.startswith("### ")
        or s.startswith("# ")
        or s.startswith("|")
        or s.startswith("> ")
        or s.startswith("![")
        or s.startswith(":::")
        or re.match(r"^[-*] ", s)
        or re.match(r"^\d+[.)] ", s)
        or re.match(r"^(-{3,}|\*{3,})$", s)
    )


def render_table(rows, asset_prefix):
    head = split_cells(rows[0])
    body_rows = [split_cells(r) for r in rows[1:] if not re.match(r"^\|[\s:|-]+\|$", r.strip())]
    out = ['<div class="table-wrap"><table>', "<thead><tr>"]
    for c in head:
        out.append("<th>%s</th>" % inline(c, asset_prefix))
    out.append("</tr></thead><tbody>")
    for row in body_rows:
        out.append("<tr>")
        for i, c in enumerate(row):
            label = head[i] if 0 < i < len(head) else ""
            out.append(
                '<td data-label="%s">%s</td>' % (html.escape(label, quote=True), inline(c, asset_prefix))
            )
        out.append("</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def md_to_html(md, asset_prefix=""):
    lines = md.split("\n")
    n = len(lines)
    out = []
    i = 0
    while i < n:
        raw = lines[i]
        s = raw.strip()
        if not s:
            i += 1
            continue

        cm = re.match(r"^:::+[ \t]*(.*)$", s)
        if cm:
            title = re.sub(r"^(note|tip|info|check|warning)\b[\s:]*", "", cm.group(1).strip(), flags=re.I)
            i += 1
            inner = []
            while i < n and lines[i].strip() != ":::":
                inner.append(lines[i])
                i += 1
            i += 1
            out.append(
                '<div class="callout"><b>%s</b>%s</div>'
                % (inline(title, asset_prefix), md_to_html("\n".join(inner), asset_prefix))
            )
            continue

        if s.startswith("### "):
            out.append("<h3>%s</h3>" % inline(s[4:].strip(), asset_prefix))
            i += 1
            continue
        if s.startswith("## "):
            out.append("<h2>%s</h2>" % inline(s[3:].strip(), asset_prefix))
            i += 1
            continue
        if s.startswith("# "):
            out.append("<h2>%s</h2>" % inline(s[2:].strip(), asset_prefix))
            i += 1
            continue

        if re.match(r"^(-{3,}|\*{3,})$", s):
            out.append("<hr>")
            i += 1
            continue

        if s.startswith("|"):
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            out.append(render_table(rows, asset_prefix))
            continue

        m = re.match(r"^!\[(.*?)\]\(([^)\s]+)\)$", s)
        if m:
            alt, src = m.group(1), m.group(2)
            cap = "<figcaption>%s</figcaption>" % inline(alt, asset_prefix) if alt else ""
            out.append(
                '<figure><img src="%s" alt="%s" loading="lazy">%s</figure>'
                % (rewrite_url(src, asset_prefix), html.escape(alt, quote=True), cap)
            )
            i += 1
            continue

        if s.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append("<blockquote><p>%s</p></blockquote>" % inline(" ".join(buf), asset_prefix))
            continue

        if re.match(r"^[-*] ", s):
            items = []
            while i < n and re.match(r"^[-*] ", lines[i].strip()):
                items.append(lines[i].strip()[2:].strip())
                i += 1
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % inline(x, asset_prefix) for x in items))
            continue

        if re.match(r"^\d+[.)] ", s):
            items = []
            while i < n and re.match(r"^\d+[.)] ", lines[i].strip()):
                items.append(re.sub(r"^\d+[.)]\s*", "", lines[i].strip()))
                i += 1
            out.append("<ol>%s</ol>" % "".join("<li>%s</li>" % inline(x, asset_prefix) for x in items))
            continue

        buf = [s]
        i += 1
        while i < n and not is_block_start(lines[i]):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>%s</p>" % inline(" ".join(buf), asset_prefix))

    return "\n".join(out)


# ---------------------------------------------------------------------------
# 3. 공통 조각 (헤더 · 푸터 · 카드)
# ---------------------------------------------------------------------------
def nav_items(prefix, current="column"):
    """(라벨, href, 현재페이지여부) — prefix는 루트 페이지면 '', 칼럼 페이지면 '../'"""
    if prefix:
        base = prefix + "index.html"
        home, col = base, "./"
        items = [
            ("정찰가격표", base + "#price"),
            ("무료체험", base + "#trial"),
            ("난청 체험", prefix + "simulator.html"),
            ("진행절차", base + "#process"),
            ("FAQ", base + "#faq"),
            ("칼럼", col),
            ("오시는 길", base + "#location"),
        ]
    else:
        items = [
            ("정찰가격표", "#price"),
            ("무료체험", "#trial"),
            ("난청 체험", "simulator.html"),
            ("진행절차", "#process"),
            ("FAQ", "#faq"),
            ("칼럼", "columns/"),
            ("오시는 길", "#location"),
        ]
    return items


def header_html(prefix):
    items = nav_items(prefix)
    home = (prefix + "index.html") if prefix else "index.html"
    desk = []
    mob = []
    for label, href in items:
        cur = ' aria-current="page"' if label == "칼럼" else ""
        desk.append('<a href="%s"%s>%s</a>' % (href, cur, label))
        mob.append('<a class="mm-link" href="%s"%s>%s</a>' % (href, cur, label))
    trial = (prefix + "index.html#trial") if prefix else "#trial"
    return """<div class="utility">
  <div class="wrap">
    <div class="utility__left">
      <span class="utility__item">%(pin)s 부산 서면·범내골 · 한라시그마 206호</span>
      <span class="utility__sep"></span>
      <span class="utility__item">포낙 · 유니트론 · 벨톤 정품 취급</span>
    </div>
    <div class="utility__right">
      <span class="utility__item">%(phone)s <strong>%(p1)s</strong></span>
      <span class="utility__sep"></span>
      <a href="%(trial)s">1주일 무료체험 안내 →</a>
    </div>
  </div>
</div>

<header class="site-header" id="top">
  <div class="wrap">
    <nav class="nav" aria-label="주요 메뉴">
      <a class="brand" href="%(home)s" aria-label="두리보청기 홈">
        %(logo)s
        <span class="brand__text">
          <span class="brand__name">두리보청기</span>
          <span class="brand__sub">Doori Hearing · Busan</span>
        </span>
      </a>

      <div class="nav__links">
        %(desk)s
      </div>

      <div class="nav__actions">
        <span class="nav__phone">
          <span>무료검사 예약</span>
          <strong>%(p1)s</strong>
        </span>
        <a class="btn btn--navy btn--sm nav__cta-desktop" href="%(tel1)s">
          %(phone_icon)s
          무료검사 예약
        </a>
        <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="mobileMenu" aria-label="메뉴 열기">
          <span></span><span></span><span></span>
        </button>
      </div>
    </nav>
  </div>

  <div class="mobile-menu" id="mobileMenu">
    %(mob)s
    <div class="mobile-menu__foot">
      <a class="btn btn--gold btn--block" href="%(tel1)s">무료검사 예약 %(p1)s</a>
      <p class="mobile-menu__phones">상담 <strong>%(p1)s</strong></p>
    </div>
  </div>
</header>
""" % {
        "pin": ICON_PIN,
        "phone": ICON_PHONE,
        "phone_icon": ICON_PHONE,
        "p1": PHONE_1,
        "tel1": TEL_1,
        "trial": trial,
        "home": home,
        "logo": LOGO_SVG,
        "desk": "\n        ".join(desk),
        "mob": "\n    ".join(mob),
    }


def footer_html(prefix):
    items = [i for i in nav_items(prefix) if i[0] != "칼럼"]
    links = "\n        ".join('<a href="%s">%s</a>' % (h, l) for l, h in items)
    col = (prefix + "index.html") if prefix else "index.html"
    return """<footer class="site-footer">
  <div class="wrap">
    <div class="footer__top">
      <div>
        <div class="footer__brand">
          %(logo)s
          <div>
            <b>두리보청기</b>
            <span>Doori Hearing · Busan</span>
          </div>
        </div>
        <p class="footer__addr">
          %(addr)s<br>
          <a href="%(tel1)s">%(p1)s</a>
        </p>
        <p class="footer__biz">
          <span>상호 <b>두리보청기</b></span>
          <span>대표 <b>이영주</b></span>
          <span>사업자등록번호 <b>415-09-68923</b></span>
          <span>의료기기판매업 신고번호 <b>제2025-3290024-00088호</b></span>
        </p>
      </div>
      <nav class="footer__nav" aria-label="바닥글 메뉴">
        %(links)s
        <a href="%(col)s">칼럼</a>
        <a href="https://map.naver.com/p/search/%%EB%%91%%90%%EB%%A6%%AC%%EB%%B3%%B4%%EC%%B2%%AD%%EA%%B8%%B0" target="_blank" rel="noopener">네이버 지도</a>
      </nav>
    </div>
    <p class="footer__notice">
      본 페이지의 가격은 2026년 기준 양이(양쪽) 정찰가이며, 제품 등급·착용 형태·구성 및 프로모션 재고에 따라 달라질 수 있습니다.
      보청기는 의료기기로, 사용 전 청력검사와 상담이 필요하며 청력 상태에 따라 적합한 제품이 다릅니다. 표시된 특가·프로모션은 기간과 수량에 따라 조기 종료될 수 있습니다.
      포낙(Phonak)·유니트론(Unitron)·벨톤(Beltone)은 각 사의 등록상표입니다.
    </p>
    <div class="footer__copy">
      <span>© 2026 두리보청기. All rights reserved.</span>
      <span>부산 범내골 · 스위스 소노바(포낙·유니트론) · 덴마크 GN(벨톤) 정품 취급</span>
    </div>
  </div>
</footer>

<div class="mobile-cta">
  <a class="btn btn--line" href="%(tel1)s">
    %(phone_icon)s
    전화 상담
  </a>
  <a class="btn btn--gold" href="%(tel1)s">무료검사 예약</a>
</div>
""" % {
        "logo": LOGO_SVG,
        "addr": ADDRESS,
        "p1": PHONE_1,
        "tel1": TEL_1,
        "links": links,
        "col": col,
        "phone_icon": ICON_PHONE,
    }


def date_text(post):
    d = dt.date.fromisoformat(post["date"])
    return "%d년 %d월 %d일" % (d.year, d.month, d.day)


def card_html(post, link_prefix="", asset_prefix="", lazy=True):
    href = link_prefix + post["slug"] + ".html"
    if post["image"]:
        media = (
            '<div class="col-card__media"><img src="%s%s" alt="%s" width="800" height="500"%s></div>'
            % (asset_prefix, post["image"], html.escape(post["image_alt"], quote=True),
               ' loading="lazy"' if lazy else "")
        )
    else:
        media = '<div class="col-card__media col-card__media--empty">%s</div>' % LOGO_SVG
    return """<article class="col-card" data-category="%(cat)s">
          <a class="col-card__link" href="%(href)s">
            %(media)s
            <div class="col-card__body">
              <div class="col-card__meta">
                <span class="col-card__cat">%(cat)s</span>
                <span class="col-card__dot"></span>
                <time datetime="%(date)s">%(date_text)s</time>
              </div>
              <h3 class="col-card__title">%(title)s</h3>
              <p class="col-card__summary">%(summary)s</p>
              <span class="col-card__more">읽어보기 %(arrow)s</span>
            </div>
          </a>
        </article>""" % {
        "cat": html.escape(post["category"], quote=True),
        "href": href,
        "media": media,
        "date": post["date"],
        "date_text": date_text(post),
        "title": html.escape(post["title"]),
        "summary": html.escape(post["summary"]),
        "arrow": ICON_ARROW,
    }


def simulator_banner(prefix):
    return """<aside class="sim-banner" aria-label="난청 체험 오디오 시뮬레이터">
        <div class="sim-banner__body">
          <span class="sim-banner__tag">🎧 10초 체험 · 난청 체험 오디오</span>
          <p class="sim-banner__title">부모님께는 내 목소리가 이렇게 들립니다</p>
          <p class="sim-banner__desc">‘정상 청력 · 60대 고주파 난청 · TV·가족모임 소음 속 난청’을 버튼 한 번으로 번갈아 들어보세요. 왜 “말소리는 들리는데 뜻을 못 알아듣겠다”고 하시는지 바로 이해됩니다.</p>
        </div>
        <a class="btn btn--gold sim-banner__btn" href="%ssimulator.html">난청 체험 해보기 →</a>
      </aside>""" % prefix


def author_box(prefix):
    return """<aside class="author-box">
        <div class="author-box__top">
          <span class="author-box__logo">%(logo)s</span>
          <div>
            <p class="author-box__name">두리보청기</p>
            <p class="author-box__sub">부산 범내골 · 정품 취급 · 투명 정찰제</p>
          </div>
        </div>
        <p>무료 정밀 청력검사로 지금 상태를 확인하고, 포낙·유니트론·벨톤 세 브랜드를 같은 자리에서 비교해 드립니다. 1주일 무료체험으로 집에서 소리를 확인하신 뒤에 결정하셔도 됩니다.</p>
        <div class="author-box__list">
          <span>무료 청력검사</span>
          <span>1주일 무료체험</span>
          <span>투명 정찰제</span>
          <span>1:1 맞춤 청력·보청기 상담</span>
        </div>
        <p class="author-box__addr">
          <b>%(addr)s</b><br>
          %(note)s · %(hours)s
        </p>
        <div class="author-box__btns">
          <a class="btn btn--gold" href="%(tel1)s">%(icon)s %(p1)s</a>
        </div>
      </aside>""" % {
        "logo": LOGO_SVG,
        "addr": ADDRESS,
        "note": ADDRESS_NOTE,
        "hours": HOURS,
        "p1": PHONE_1,
        "tel1": TEL_1,
        "icon": ICON_PHONE,
    }


# ---------------------------------------------------------------------------
# 4. 페이지 만들기
# ---------------------------------------------------------------------------
def build_article(post, prev_post, next_post, related):
    canonical = post["url"]
    body_html = md_to_html(post["body_md"], asset_prefix="../")
    body_html = body_html.replace("<p>", '<p class="article-lead">', 1)

    if post["image"]:
        cover = (
            '<figure class="article-cover"><img src="../%s" alt="%s" width="1400" height="788"></figure>'
            % (post["image"], html.escape(post["image_alt"], quote=True))
        )
    else:
        cover = ""

    abs_image = (SITE_URL + "/" + post["image"]) if post["image"] else SITE_URL + "/assets/hero.jpg"
    published = "%sT%s:00+09:00" % (post["date"], post["time"])

    article_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": post["title"],
            "description": post["summary"],
            "datePublished": published,
            "dateModified": published,
            "image": [abs_image],
            "author": {"@type": "Organization", "name": BRAND, "url": SITE_URL + "/"},
            "publisher": {
                "@type": "Organization",
                "name": BRAND,
                "logo": {"@type": "ImageObject", "url": SITE_URL + "/assets/hero.jpg"},
            },
            "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
            "articleSection": post["category"],
            "keywords": ", ".join(post["tags"]),
            "inLanguage": "ko-KR",
        },
        ensure_ascii=False,
        indent=2,
    )
    crumb_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "홈", "item": SITE_URL + "/"},
                {"@type": "ListItem", "position": 2, "name": "칼럼", "item": SITE_URL + "/columns/"},
                {"@type": "ListItem", "position": 3, "name": post["title"], "item": canonical},
            ],
        },
        ensure_ascii=False,
        indent=2,
    )

    def pager_item(p, label, kind):
        if not p:
            return (
                '<div class="pager__item pager__item--%s pager__item--empty">'
                '<span class="pager__label">%s</span>'
                '<span class="pager__title">없음</span></div>' % (kind, label)
            )
        return (
            '<a class="pager__item pager__item--%s" href="%s.html">'
            '<span class="pager__label">%s</span>'
            '<span class="pager__title">%s</span></a>'
            % (kind, p["slug"], label, html.escape(p["title"]))
        )

    if prev_post or next_post:
        pager_class = "pager" if (prev_post and next_post) else "pager pager--single"
        pager_html = (
            '<nav class="%s" aria-label="이전·다음 칼럼">\n        %s\n        %s\n      </nav>'
            % (pager_class, pager_item(prev_post, "이전 칼럼", "prev"), pager_item(next_post, "다음 칼럼", "next"))
        )
    else:
        pager_html = ""

    related_html = ""
    if related:
        cards = "\n        ".join(
            card_html(p, link_prefix="", asset_prefix="../") for p in related
        )
        related_html = """<section class="related" aria-labelledby="relatedTitle">
        <h2 id="relatedTitle">이어서 읽어보세요</h2>
        <div class="col-grid">
        %s
        </div>
      </section>""" % cards

    tpl = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{{TITLE}} | 두리보청기 칼럼</title>
<meta name="description" content="{{SUMMARY}}">
<meta name="theme-color" content="#0F2942">
<link rel="canonical" href="{{CANONICAL}}">
<link rel="alternate" type="application/rss+xml" title="두리보청기 칼럼 RSS" href="https://doorihearing.github.io/feed.xml">
<meta property="og:type" content="article">
<meta property="og:site_name" content="두리보청기">
<meta property="og:title" content="{{TITLE}}">
<meta property="og:description" content="{{SUMMARY}}">
<meta property="og:url" content="{{CANONICAL}}">
<meta property="og:image" content="{{ABS_IMAGE}}">
<meta property="og:locale" content="ko_KR">
<meta property="article:published_time" content="{{PUBLISHED}}">
<meta property="article:section" content="{{CATEGORY}}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{{TITLE}}">
<meta name="twitter:description" content="{{SUMMARY}}">
<meta name="twitter:image" content="{{ABS_IMAGE}}">
<link rel="icon" href="{{FAVICON}}">
<link rel="stylesheet" href="../assets/site.css">
<link rel="stylesheet" href="../assets/column.css">
<script type="application/ld+json">{{ARTICLE_LD}}</script>
<script type="application/ld+json">{{CRUMB_LD}}</script>
</head>
<body>
<a class="skip" href="#main">본문 바로가기</a>
{{HEADER}}

<main id="main">
  <div class="article-head">
    <div class="wrap">
      <nav class="breadcrumb" aria-label="현재 위치">
        <a href="../index.html">홈</a>{{CHEV}}<a href="./">칼럼</a>{{CHEV}}<span aria-current="page">{{TITLE}}</span>
      </nav>
      <div class="article-head__inner">
        <div class="article-head__meta">
          <span class="col-card__cat">{{CATEGORY}}</span>
          <span class="col-card__dot"></span>
          <time datetime="{{DATE}}">{{DATE_TEXT}}</time>
          <span class="col-card__dot"></span>
          <span>약 {{MINUTES}}분</span>
        </div>
        <h1>{{TITLE}}</h1>
        <p class="article-head__summary">{{SUMMARY}}</p>
        <div class="article-head__info">
          <span class="article-head__avatar">{{LOGO}}</span>
          <span>두리보청기 · 부산 범내골</span>
        </div>
      </div>
    </div>
  </div>

  <div class="article-body">
    <div class="wrap">
      {{COVER}}
      <div class="prose">
{{BODY}}
      </div>
      {{AUTHOR}}
      {{SIM_BANNER}}
{{PAGER}}
      {{RELATED}}
    </div>
  </div>
</main>

{{FOOTER}}
<script src="../assets/site.js" defer></script>
</body>
</html>
"""
    values = {
        "TITLE": html.escape(post["title"]),
        "SUMMARY": html.escape(post["summary"], quote=True),
        "CANONICAL": canonical,
        "ABS_IMAGE": abs_image,
        "PUBLISHED": published,
        "CATEGORY": html.escape(post["category"], quote=True),
        "FAVICON": FAVICON,
        "ARTICLE_LD": article_ld,
        "CRUMB_LD": crumb_ld,
        "HEADER": header_html("../"),
        "CHEV": ICON_CHEVRON,
        "DATE": post["date"],
        "DATE_TEXT": date_text(post),
        "MINUTES": str(post["minutes"]),
        "LOGO": LOGO_SVG,
        "COVER": cover,
        "BODY": body_html,
        "AUTHOR": author_box("../"),
        "SIM_BANNER": simulator_banner("../"),
        "PAGER": pager_html,
        "RELATED": related_html,
        "FOOTER": footer_html("../"),
    }
    out = tpl
    for key, value in values.items():
        out = out.replace("{{%s}}" % key, value)
    return out


def build_list_page(posts):
    total = len(posts)
    cats = []
    for p in posts:
        if p["category"] not in cats:
            cats.append(p["category"])
    chips = ['<button class="chip" type="button" data-filter="all" aria-pressed="true">전체</button>']
    for c in cats:
        chips.append(
            '<button class="chip" type="button" data-filter="%s" aria-pressed="false">%s</button>'
            % (html.escape(c, quote=True), html.escape(c))
        )

    if posts:
        cards = "\n        ".join(card_html(p, "", "../") for p in posts)
        empty = '<div class="col-empty" id="colEmpty" hidden>해당 카테고리의 칼럼이 아직 없습니다.</div>'
        list_html = '<div class="col-list" id="colList">\n        %s\n      </div>' % cards
    else:
        empty = (
            '<div class="col-empty" id="colEmpty">아직 등록된 칼럼이 없습니다. 곧 새로운 글로 찾아뵙겠습니다.</div>'
        )
        list_html = ""

    tpl = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>부산 보청기 · 서면 보청기 칼럼 | 두리보청기</title>
<meta name="description" content="부산 보청기·서면 보청기 두리보청기(서면역 1정거장·범내골역 6번 출구)가 직접 쓰는 보청기·난청 칼럼. 보청기 가격과 정찰제, 무료 청력검사, 1주일 무료체험, 관리법까지 구매 전에 궁금한 것을 정리했습니다.">
<meta name="theme-color" content="#0F2942">
<link rel="canonical" href="{{SITE}}/columns/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="두리보청기">
<meta property="og:title" content="부산 보청기 · 서면 보청기 칼럼 | 두리보청기">
<meta property="og:description" content="보청기 가격과 정찰제, 무료 청력검사, 1주일 무료체험까지 — 부산·서면 두리보청기가 직접 정리한 칼럼.">
<meta property="og:url" content="{{SITE}}/columns/">
<meta property="og:image" content="{{SITE}}/assets/hero.jpg">
<meta property="og:locale" content="ko_KR">
<link rel="icon" href="{{FAVICON}}">
<link rel="stylesheet" href="../assets/site.css">
<link rel="stylesheet" href="../assets/column.css">
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "Blog",
  "name": "두리보청기 보청기·난청 칼럼",
  "url": "{{SITE}}/columns/",
  "description": "부산·서면 보청기 두리보청기가 직접 쓰는 보청기·난청 칼럼",
  "publisher": {"@type": "Organization", "name": "두리보청기", "url": "{{SITE}}/"},
  "inLanguage": "ko-KR"
}
</script>
</head>
<body>
<a class="skip" href="#main">본문 바로가기</a>
{{HEADER}}

<main id="main">
  <div class="page-band">
    <div class="wrap">
      <div class="page-band__inner">
        <span class="eyebrow">Column</span>
        <h1>보청기 · 난청 칼럼</h1>
        <p>가격과 정찰제, 청력검사, 무료체험, 관리법까지. 부산·서면 두리보청기(범내골역 6번 출구 도보 3분)가 상담에서 자주 받는 질문을 글로 정리합니다.</p>
      </div>
    </div>
  </div>

  <section class="section">
    <div class="wrap">
      <div class="columns-tools">
        <div class="chips" role="group" aria-label="카테고리 선택">
          {{CHIPS}}
        </div>
        <p class="columns-count" id="colCount">총 <b>{{TOTAL}}</b>편</p>
      </div>
      {{LIST}}
      {{EMPTY}}
      <div class="col-more-wrap" id="colMoreWrap">
        <button class="btn btn--line" type="button" id="colMore">칼럼 더 보기</button>
      </div>
    </div>
  </section>
</main>

{{FOOTER}}
<script src="../assets/site.js" defer></script>
<script src="../assets/columns.js" defer></script>
</body>
</html>
"""
    values = {
        "SITE": SITE_URL,
        "FAVICON": FAVICON,
        "HEADER": header_html("../"),
        "CHIPS": "\n          ".join(chips),
        "TOTAL": str(total),
        "LIST": list_html,
        "EMPTY": empty,
        "FOOTER": footer_html("../"),
    }
    out = tpl
    for key, value in values.items():
        out = out.replace("{{%s}}" % key, value)
    return out


PREVIEW_START = "<!-- COLUMNS:PREVIEW:START -->"
PREVIEW_END = "<!-- COLUMNS:PREVIEW:END -->"


def build_index(posts):
    index_path = ROOT / "index.html"
    src = index_path.read_text(encoding="utf-8")
    if PREVIEW_START not in src or PREVIEW_END not in src:
        raise PostError("index.html에 COLUMNS:PREVIEW 마커가 없습니다.")

    head, rest = src.split(PREVIEW_START, 1)
    _, tail = rest.split(PREVIEW_END, 1)

    cards = posts[:PREVIEW_COUNT]
    if cards:
        inner = "\n        ".join(card_html(p, link_prefix="columns/", asset_prefix="") for p in cards)
    else:
        inner = (
            '<p class="col-card__summary" style="grid-column:1/-1">첫 칼럼을 준비하고 있습니다.</p>'
        )
    return head + PREVIEW_START + "\n        " + inner + "\n        " + PREVIEW_END + tail


def build_sitemap(posts):
    last = max([p["date"] for p in posts], default="2026-12-04")
    urls = [
        ("%s/" % SITE_URL, last, "weekly", "1.0"),
        (SIMULATOR_URL, "2026-12-29", "weekly", "0.9"),
        ("%s/columns/" % SITE_URL, last, "daily", "0.8"),
    ]
    for p in posts:
        urls.append((p["url"], p["date"], "monthly", "0.7"))
    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, mod, freq, prio in urls:
        parts.append(
            "  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n"
            "    <changefreq>%s</changefreq>\n    <priority>%s</priority>\n  </url>"
            % (loc, mod, freq, prio)
        )
    parts.append("</urlset>\n")
    return "\n".join(parts)


def build_posts_json(posts):
    data = {
        "site": SITE_URL,
        "columns_url": SITE_URL + "/columns/",
        "generated_by": "scripts/publish_column.py",
        "count": len(posts),
        "posts": [
            {
                "slug": p["slug"],
                "title": p["title"],
                "date": p["date"],
                "time": p["time"],
                "category": p["category"],
                "summary": p["summary"],
                "image": p["image"],
                "image_alt": p["image_alt"],
                "tags": p["tags"],
                "reading_minutes": p["minutes"],
                "url": p["url"],
                "file": "columns/%s.html" % p["slug"],
            }
            for p in posts
        ],
    }
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def _rfc822(d):
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return "%s, %02d %s %04d %02d:%02d:%02d +0900" % (
        days[d.weekday()], d.day, months[d.month - 1], d.year, d.hour, d.minute, d.second
    )


def build_feed(posts):
    """RSS 2.0 피드(feed.xml) — 난청 체험 페이지 + 최신 칼럼 30편 본문 전체."""
    esc = lambda s: html.escape(s, quote=False)
    sim_dt = dt.datetime.fromisoformat(FEED_SIMULATOR_DATE.replace(" ", "T") + ":00+09:00")
    sim_title = "부모님 귀 난청 체험 오디오 — 내 목소리가 이렇게 들립니다"
    sim_desc = (
        "<p>‘정상 청력 · 60대 고주파 난청 · TV·가족모임 소음 속 난청’을 버튼 한 번으로 번갈아 들어보는 무료 난청 체험 시뮬레이터입니다. "
        "설날 D-Day 1주일 무료체험 · TV 볼륨 체크리스트 · 프라이빗 2층 1인 예약실 · 포낙·유니트론·벨톤 정찰제 안내도 함께 담았습니다.</p>"
        "<p><a href=\"%s\">난청 체험 해보기 →</a></p>" % SIMULATOR_URL
    )

    entries = [(
        sim_dt,
        "    <item>\n"
        "      <title>%s</title>\n"
        "      <link>%s</link>\n"
        "      <guid isPermaLink=\"true\">%s</guid>\n"
        "      <pubDate>%s</pubDate>\n"
        "      <category>난청 체험</category>\n"
        "      <description>%s</description>\n"
        "    </item>" % (esc(sim_title), SIMULATOR_URL, SIMULATOR_URL, _rfc822(sim_dt), esc(sim_desc)),
    )]

    for p in posts[:FEED_COUNT]:
        when = dt.datetime.fromisoformat("%sT%s:00+09:00" % (p["date"], p["time"]))
        body_html = md_to_html(p["body_md"], asset_prefix=SITE_URL + "/")
        entries.append((
            when,
            "    <item>\n"
            "      <title>%s</title>\n"
            "      <link>%s</link>\n"
            "      <guid isPermaLink=\"true\">%s</guid>\n"
            "      <pubDate>%s</pubDate>\n"
            "      <category>%s</category>\n"
            "      <description>%s</description>\n"
            "    </item>" % (
                esc(p["title"]), p["url"], p["url"], _rfc822(when),
                esc(p["category"]), esc(body_html),
            ),
        ))

    last_build = max(e[0] for e in entries)
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
        "  <channel>",
        "    <title>두리보청기 칼럼 · 부산·서면 보청기·난청 정보</title>",
        "    <link>%s/</link>" % SITE_URL,
        "    <description>부산 범내골 두리보청기가 전하는 부산·서면 보청기·난청·무료 청력검사·1주일 무료체험 정보입니다.</description>",
        "    <language>ko-KR</language>",
        "    <lastBuildDate>%s</lastBuildDate>" % _rfc822(last_build),
        '    <atom:link href="%s/%s" rel="self" type="application/rss+xml" />' % (SITE_URL, FEED_PATH),
    ]
    parts.extend(e[1] for e in entries)
    parts.append("  </channel>")
    parts.append("</rss>\n")
    return "\n".join(parts)


def build_all():
    """{상대경로: 내용} 을 돌려준다."""
    posts = load_posts()
    files = {}

    for idx, post in enumerate(posts):
        newer = posts[idx - 1] if idx > 0 else None
        older = posts[idx + 1] if idx + 1 < len(posts) else None
        related = [p for p in posts if p["slug"] != post["slug"]][:3]
        files["columns/%s.html" % post["slug"]] = build_article(post, older, newer, related)

    files["columns/index.html"] = build_list_page(posts)
    files["columns/posts.json"] = build_posts_json(posts)
    files["index.html"] = build_index(posts)
    files["sitemap.xml"] = build_sitemap(posts)
    files[FEED_PATH] = build_feed(posts)

    # 글이 지워졌을 때 남은 HTML 정리 (생성물만; md 원본은 건드리지 않음)
    keep = {"columns/%s.html" % p["slug"] for p in posts}
    for existing in COLUMNS_DIR.glob("*.html"):
        rel = "columns/%s" % existing.name
        if rel not in keep and existing.name != "index.html":
            files[rel] = None  # 삭제 표시

    return files


# ---------------------------------------------------------------------------
# 5. 쓰기 / 검사
# ---------------------------------------------------------------------------
def cmd_build():
    files = build_all()
    written, removed = [], []
    for rel, content in files.items():
        path = ROOT / rel
        if content is None:
            if path.exists():
                path.unlink()
                removed.append(rel)
            continue
        old = path.read_text(encoding="utf-8") if path.exists() else None
        if old != content:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            written.append(rel)
    print("생성 완료: %d개 갱신, %d개 삭제" % (len(written), len(removed)))
    for rel in written:
        print("  + " + rel)
    for rel in removed:
        print("  - " + rel)
    if not written and not removed:
        print("  (변경 없음)")
    return 0


def cmd_check():
    files = build_all()
    diffs = []
    for rel, content in files.items():
        path = ROOT / rel
        if content is None:
            if path.exists():
                diffs.append("%s (남아 있는 파일 — build로 정리 필요)" % rel)
            continue
        if not path.exists():
            diffs.append("%s (없음)" % rel)
            continue
        if path.read_text(encoding="utf-8") != content:
            diffs.append("%s (내용 다름)" % rel)
    if diffs:
        print("최신 상태가 아닙니다. `python3 scripts/publish_column.py build`를 실행하세요.")
        for d in diffs:
            print("  ! " + d)
        return 1
    print("최신 상태입니다. (%d개 파일 일치)" % len([f for f in files.values() if f is not None]))
    return 0


STUB_BODY = """{summary}

## 1. 소제목을 입력하세요

본문을 여기에 씁니다. **굵게** 표시할 내용은 별표 두 개로 감쌉니다.

- 목록 항목 하나
- 목록 항목 둘

:::note 상담 안내
강조해서 보여줄 짧은 안내는 이렇게 감쌉니다.
:::

## 2. 사진 넣는 방법

![사진 설명 — 캡션으로 표시됩니다]({image})

## 3. 표가 필요할 때

| 항목 | 내용 |
| --- | --- |
| 예시 | 값 |

## 4. 마무리

부산 범내골 두리보청기에서 상담하실 수 있습니다. 무료 청력검사와 1주일 무료체험, 투명 정찰제로 안내합니다.
"""


def cmd_new(args):
    slug = args.slug
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", slug):
        print("slug는 영소문자·숫자·하이픈만 쓸 수 있습니다.", file=sys.stderr)
        return 2
    path = POSTS_DIR / (slug + ".md")
    if path.exists():
        print("이미 있습니다: %s" % path, file=sys.stderr)
        return 2

    today = dt.date.today().isoformat()
    date = args.date or today
    try:
        dt.date.fromisoformat(date)
    except ValueError:
        print("date는 YYYY-MM-DD 형식이어야 합니다.", file=sys.stderr)
        return 2

    if args.image and not (ROOT / args.image).is_file():
        print("이미지 파일이 없습니다: %s" % args.image, file=sys.stderr)
        return 2

    front = [
        "---",
        "title: %s" % args.title,
        "slug: %s" % slug,
        "date: %s" % date,
        "time: %s" % (args.time or "09:00"),
        "category: %s" % (args.category or "보청기 이야기"),
        "summary: %s" % (args.summary or args.title),
        "image: %s" % (args.image or "assets/devices.jpg"),
        "image_alt: %s" % (args.image_alt or args.title),
        "tags: %s" % (args.tags or "부산 보청기, 범내골 보청기, 두리보청기"),
        "---",
        "",
    ]
    body = STUB_BODY.format(summary=args.summary or args.title, image=args.image or "assets/devices.jpg")
    POSTS_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(front) + body, encoding="utf-8")
    print("새 글 뼈대를 만들었습니다: %s" % path.relative_to(ROOT))
    print("본문을 채운 뒤 `python3 scripts/publish_column.py build`를 실행하세요.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="두리보청기 칼럼 게시판 생성기")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("build", help="HTML·목록·사이트맵을 생성/갱신")
    sub.add_parser("check", help="생성 결과가 최신인지 확인")
    p_new = sub.add_parser("new", help="새 글 md 뼈대 만들기")
    p_new.add_argument("--slug", required=True)
    p_new.add_argument("--title", required=True)
    p_new.add_argument("--date")
    p_new.add_argument("--time")
    p_new.add_argument("--category")
    p_new.add_argument("--summary")
    p_new.add_argument("--image")
    p_new.add_argument("--image-alt", dest="image_alt")
    p_new.add_argument("--tags")

    args = parser.parse_args(argv)
    cmd = args.cmd or "build"
    try:
        if cmd == "build":
            return cmd_build()
        if cmd == "check":
            return cmd_check()
        if cmd == "new":
            return cmd_new(args)
    except PostError as exc:
        print("오류: %s" % exc, file=sys.stderr)
        return 1
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
