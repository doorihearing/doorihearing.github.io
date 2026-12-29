#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IndexNow 핑 — 새·변경 URL을 네이버 서치어드바이저·Bing·글로벌 IndexNow에 통보한다.

키 파일: 사이트 루트 `{KEY}.txt` (내용 = KEY, 32자리 hex)
엔드포인트:
  - naver  : https://searchadvisor.naver.com/indexnow
  - bing   : https://www.bing.com/indexnow
  - global : https://api.indexnow.org/indexnow

사용 예
  python3 scripts/indexnow_ping.py --urls https://doorihearing.github.io/simulator.html
  python3 scripts/indexnow_ping.py --urls https://doorihearing.github.io/columns/xxx.html https://doorihearing.github.io/columns/ --engine all
  python3 scripts/indexnow_ping.py --urls ... --dry-run

정상 응답은 200(Success) 또는 202(Accepted, 키 확인 중)이며, 둘 다 성공으로 본다.
403(키 무효), 429(과호출) 등이면 1회만 잠시 뒤 재시도하고, 계속 실패하면 exit 1.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = "doorihearing.github.io"
KEY = "21d4ccefbf493ad8447fb4e771beaea8"
KEY_LOCATION = "https://%s/%s.txt" % (HOST, KEY)
ENDPOINTS = {
    "naver": "https://searchadvisor.naver.com/indexnow",
    "bing": "https://www.bing.com/indexnow",
    "global": "https://api.indexnow.org/indexnow",
}


def check_key_file():
    path = ROOT / ("%s.txt" % KEY)
    if not path.is_file():
        return False, "키 파일이 없습니다: %s" % path
    content = path.read_text(encoding="utf-8").strip()
    if content != KEY:
        return False, "키 파일 내용이 KEY와 다릅니다: %s" % path
    return True, str(path)


def post_batch(endpoint, urls, timeout=20):
    body = json.dumps({
        "host": HOST,
        "key": KEY,
        "keyLocation": KEY_LOCATION,
        "urlList": urls,
    }).encode("utf-8")
    req = urllib.request.Request(
        endpoint, data=body, method="POST",
        headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": "doorihearing-indexnow/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.status, ""
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:300]
        except Exception:
            pass
        return exc.code, detail
    except Exception as exc:  # 네트워크 오류
        return 0, str(exc)[:300]


def main(argv=None):
    ap = argparse.ArgumentParser(description="IndexNow URL 통보 (네이버·Bing·글로벌)")
    ap.add_argument("--urls", nargs="+", required=True, help="통보할 절대 URL (https://doorihearing.github.io/...)")
    ap.add_argument("--engine", default="all", choices=["all", "naver", "bing", "global"])
    ap.add_argument("--dry-run", action="store_true", help="요청 본문만 출력하고 전송하지 않음")
    ap.add_argument("--retry-wait", type=int, default=5, help="429/5xx 시 재시도 전 대기(초), 기본 5")
    args = ap.parse_args(argv)

    urls = []
    for u in args.urls:
        u = u.strip()
        if not u.startswith("https://%s/" % HOST):
            print("[indexnow] 호스트가 다릅니다(무시): %s" % u, file=sys.stderr)
            continue
        if u not in urls:
            urls.append(u)
    if not urls:
        print("[indexnow] 보낼 URL이 없습니다.", file=sys.stderr)
        return 2
    urls = urls[:10000]

    ok_key, key_msg = check_key_file()
    if not ok_key:
        print("[indexnow] 경고: %s" % key_msg, file=sys.stderr)

    targets = ENDPOINTS if args.engine == "all" else {args.engine: ENDPOINTS[args.engine]}
    payload = {"host": HOST, "key": KEY, "keyLocation": KEY_LOCATION, "urlList": urls}
    print("[indexnow] key=%s keyLocation=%s urls=%d" % (KEY, KEY_LOCATION, len(urls)))
    if args.dry_run:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    rc = 0
    for name, endpoint in targets.items():
        status, detail = post_batch(endpoint, urls)
        if status in (429, 500, 502, 503, 504) and args.retry_wait > 0:
            print("[indexnow] %s: HTTP %s — %d초 뒤 1회 재시도" % (name, status, args.retry_wait))
            time.sleep(args.retry_wait)
            status, detail = post_batch(endpoint, urls)
        good = status in (200, 202)
        print("[indexnow] %s: HTTP %s %s%s" % (name, status, "OK" if good else "FAIL", (" — " + detail) if detail else ""))
        if not good:
            rc = 1
        if name != list(targets)[-1]:
            time.sleep(1)
    return rc


if __name__ == "__main__":
    sys.exit(main())
