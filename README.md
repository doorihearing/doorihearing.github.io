# 두리보청기 원페이지 소개 웹사이트

`tsound.kr`(더사운드보청기)의 구성과 흐름을 참고해 만든 **단일 페이지 소개 사이트**입니다.
인터넷 없이도 그대로 열립니다(폰트·이미지 모두 로컬).

## 구성

```
index.html                     메인 페이지 (스타일은 assets/site.css)
assets/site.css                공통 디자인 (색상·폰트·해더·푸터·버튼)
assets/column.css              칼럼 게시판 전용 스타일
assets/site.js                 공통 동작 (모바일 메뉴·스크롤·등장 애니메이션)
assets/columns.js              칼럼 목록의 카테고리 필터·더 보기
assets/hero.jpg                히어로 — 보청기를 착용한 어머니와 자녀
assets/consult.jpg             상담 장면 (왜 두리보청기)
assets/devices.jpg             보청기 제품 (정찰 가격표)
assets/test.jpg                청력검사 장면 (무료체험)
fonts/PretendardVariable.woff2 Pretendard 가변 폰트 (SIL OFL 1.1)
columns/posts/*.md             칼럼 원고 (front matter + 본문)
columns/*.html                 칼럼 본문·목록 페이지 (생성물 — 직접 수정 금지)
columns/posts.json             칼럼 목록 데이터 (생성물)
scripts/publish_column.py      칼럼 게시판 생성 스크립트
scripts/README.md              칼럼 발행 방법
```

### 칼럼 게시판

칼럼은 마크다운으로 쓰고 스크립트로 발행합니다. 자세한 절차는 [`scripts/README.md`](scripts/README.md).

```bash
python3 scripts/publish_column.py new --slug 2026-12-05-... --title "..."   # 원고 뼈대
python3 scripts/publish_column.py build                                    # HTML·목록·사이트맵 생성
python3 scripts/publish_column.py check                                    # 최신 상태 확인
```

## 여는 방법 / 올리는 방법

- **PC에서 보기**: `index.html`을 더블클릭하면 브라우저에서 바로 열립니다.
- **휴대폰에서 보기**: 폴더(`index.html` + `assets/` + `fonts/`)를 통째로 압축해 보내고, 압축을 푼 뒤 `index.html`을 열면 됩니다. 폴더 구조를 바꾸지 마세요.
- **웹에 올리기**: 위 폴더의 내용을 그대로 웹 호스팅(예: 카페24·가비아·Netlify·Vercel)의 루트에 업로드하면 `index.html`이 첫 화면이 됩니다. 서버·데이터베이스는 필요 없습니다.

## 내용을 바꿀 때

`index.html`을 메모장이나 편집기로 열고 아래 부분만 고치면 됩니다.

| 항목 | 찾을 문자열 |
| --- | --- |
| 전화번호 | `010-4933-3258`, `010-9408-4827`, `tel:01049333258`, `tel:01094084827` |
| 주소 | `황령대로 13`, `한라시그마 206호` |
| 영업시간 | `매일 10:00 – 19:00` |
| 가격 | `<p class="amount">260<span class="unit">만원</span></p>` 형태 (등급별 2곳씩) |
| 프로모션 | `정상가 <s>800만원</s> → <strong>200만원</strong>` |
| 네이버 지도 링크 | `https://map.naver.com/p/search/두리보청기` (2곳) |
| 사진 | `assets/` 안의 같은 이름 파일을 교체 (가로 1400px, JPG 권장) |

- 사진은 실제 매장·상담 사진으로 바꾸는 것을 권합니다. 지금 이미지는 AI로 만든 예시 사진입니다.
- 가격·영업시간은 네이버 플레이스(2026-11-29 확인)와 상담 자료를 기준으로 넣었습니다.

## 확인한 것

- 1440 / 834 / 768 / 390px 폭에서 가로 스크롤 없음, 콘솔 오류·깨진 이미지 없음
- 모바일 햄버거 메뉴 열기/닫기, 앵커 이동, FAQ 아코디언 동작 확인
- 모바일 하단 고정 상담 바, 전화 걸기(`tel:`) 링크 포함
