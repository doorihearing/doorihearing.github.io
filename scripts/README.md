# 칼럼 게시판 운영 방법

매일 07·13·19시 자동 작업이 **칼럼 한 편**을 추가할 때 쓰는 절차입니다.
글은 마크다운 한 파일로 쓰고, 스크립트가 홈페이지에 필요한 파일을 전부 다시 만듭니다.

## 1. 새 글 만들기

```bash
python3 scripts/publish_column.py new \
  --slug 2026-12-05-busan-hearing-aid-battery \
  --title "충전식 vs 배터리식 보청기, 부산에서 고를 때 기준" \
  --category "보청기 첫걸음" \
  --summary "한두 문장 요약 (목록 카드와 검색 결과에 그대로 나옵니다)" \
  --image assets/devices.jpg \
  --image-alt "사진 설명" \
  --date 2026-12-05 --time 13:00
```

- `--slug`는 파일명이 되고 URL이 됩니다. **영소문자·숫자·하이픈**만, 날짜로 시작하는 것을 권합니다
  (`2026-12-05-...`). 한 번 발행한 slug는 바꾸지 마세요(주소가 바뀝니다).
- `--image`는 저장소 안의 실제 이미지 경로(`assets/...`)여야 합니다. 없으면 오류가 납니다.
- 만들어지는 파일: `columns/posts/{slug}.md`

## 2. 본문 채우기

`columns/posts/{slug}.md` 위쪽 `---` 사이가 글 정보(front matter), 아래가 본문입니다.

| 문법 | 결과 |
| --- | --- |
| `## 제목` / `### 소제목` | 본문 소제목 |
| 빈 줄로 구분한 문단 | 문단 |
| `**굵게**` | 강조 |
| `- 항목` / `1. 항목` | 목록 |
| `![설명](assets/x.jpg)` | 사진 + 캡션(설명) |
| `\| 표 \|` | 표 (모바일에서 가로 스크롤) |
| `:::note 제목` … `:::` | 파란 안내 박스 |
| `> 인용` | 노란 인용 박스 |
| `[문구](https://...)` | 링크 |

**주의**
- `전문센터`라는 단어는 쓸 수 없습니다(별도 계약이 필요한 표현). `정품 취급`, `1:1 맞춤 청력·보청기 상담`으로 씁니다.
  스크립트가 이 단어를 발견하면 빌드를 중단합니다.
- 사진은 2~3장 이상, `assets/` 안의 실제 파일을 씁니다.
- 첫 문단은 목록·검색 결과 요약처럼 크게 표시됩니다.

## 3. 빌드

```bash
python3 scripts/publish_column.py build   # HTML·목록·posts.json·메인 미리보기·sitemap.xml 갱신
python3 scripts/publish_column.py check   # 최신 상태인지 확인 (아니면 exit 1)
```

`build`가 만드는 파일

| 파일 | 내용 |
| --- | --- |
| `columns/{slug}.html` | 칼럼 본문 페이지 (헤더·푸터·canonical·JSON-LD 포함) |
| `columns/index.html` | 칼럼 목록 (최신순, 카테고리 필터, 더 보기) |
| `columns/posts.json` | 글 목록 데이터 |
| `index.html` | 메인의 `COLUMNS:PREVIEW` 마커 사이 최신 3편 카드 |
| `sitemap.xml` | 메인 · `/columns/` · `simulator.html` · 전체 칼럼 |
| `feed.xml` | RSS 2.0 피드 (난청 체험 페이지 + 최신 칼럼 30편, 본문 포함) |

`index.html`은 마커 사이만 바뀌므로 본문 디자인은 건드리지 않습니다.

## 4. 배포

```bash
git add -A
git commit -m "칼럼: {제목}"
git push
```

GitHub Pages가 30~60초 안에 반영합니다. 확인할 주소:

- <https://doorihearing.github.io/> — 상단 메뉴 `칼럼`, 하단 `보청기 · 난청 칼럼` 미리보기
- <https://doorihearing.github.io/columns/> — 목록
- <https://doorihearing.github.io/columns/{slug}.html> — 본문

## 5. RSS · IndexNow

- `feed.xml`은 `publish_column.py build`가 함께 갱신합니다(별도 명령 없음).
- 키 파일: 저장소 루트 `21d4ccefbf493ad8447fb4e771beaea8.txt` (내용 = 같은 문자열).
- 발행 URL이 라이브 200으로 확인된 뒤에만 핑합니다.

```bash
python3 scripts/indexnow_ping.py --urls https://doorihearing.github.io/columns/{slug}.html https://doorihearing.github.io/columns/ --engine all
```

- 응답 `200`(네이버) / `202`(Bing·글로벌, 수신 확인 중) 둘 다 정상입니다. 429·5xx이면 1회 재시도하고, 계속 실패하면 실패 코드를 보고합니다.
- `--dry-run`으로 보낼 JSON을 먼저 확인할 수 있습니다.

## 참고

- 디자인은 `assets/site.css`(기존 홈페이지 공통 스타일)와 `assets/column.css`(칼럼 전용)로 나뉩니다.
- 목록의 필터·더 보기는 `assets/columns.js`, 공통 메뉴 동작은 `assets/site.js`입니다.
- 글을 지우려면 `columns/posts/{slug}.md`를 지우고 `build`를 실행합니다(남은 HTML도 정리됩니다).
