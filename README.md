# ETRI 국가반도체센터 주간동향 아카이브

ETRI 국가반도체연구정책센터가 매주 발행하는 **반도체 분야 산업·정책·기술 주간동향** PDF 보고서를 정리한 웹 아카이브입니다.

- **단신**: 각 호의 3~4건 주요 뉴스
- **Weekly Focus**: 각 호의 심층 분석
- **자동 키워드 태그**: 기업·기술·정책 키워드를 자동으로 뽑아 태그로 표시
- 카테고리·연도·키워드 필터링과 원본 PDF 다운로드 지원

---

## 🖥️ 로컬에서 바로 확인하기

`site/` 폴더의 **`사이트_미리보기.bat`** 을 더블클릭하면 브라우저가 열리며 사이트가 표시됩니다. (검은 창은 닫지 마세요)

---

## 🚀 GitHub Pages 에 무료로 배포하는 방법

코딩 지식 없이 클릭만으로 따라 할 수 있도록 정리했습니다.

### 1단계 — GitHub 새 저장소 만들기
1. https://github.com/new 접속 (로그인 필요)
2. **Repository name**: 원하는 이름 (예: `semiconductor-weekly`)
3. **Public** 선택 (GitHub Pages 무료 사용을 위해 필수)
4. **Add a README file** 체크는 하지 말 것 (이미 README 있음)
5. **Create repository** 클릭

### 2단계 — 파일 업로드
1. 새로 만든 저장소 페이지에서 **"uploading an existing file"** 링크 클릭
   - 또는 **Add file → Upload files**
2. 이 `site/` 폴더 **안의 모든 파일과 폴더**를 드래그하여 업로드
   - `index.html`, `README.md`, `css/`, `js/`, `data/`, `reports/` 등 전부
   - ⚠️ `_tools/` 폴더와 `.bat` 파일은 GitHub 에 올리지 않아도 됩니다 (로컬 작업용)
3. 아래쪽 **Commit changes** 버튼 클릭

> 💡 파일이 100개 넘으면 한 번에 업로드가 어려울 수 있습니다.
> 그럴 때는 `reports/` 폴더만 따로, 나눠서 업로드해도 됩니다.

### 3단계 — GitHub Pages 켜기
1. 저장소 페이지 상단 **Settings** 탭 클릭
2. 왼쪽 메뉴에서 **Pages** 클릭
3. **Source** 항목에서:
   - **Deploy from a branch** 선택
   - Branch: **main** / Folder: **/(root)** 선택
   - **Save** 클릭
4. 1~2분 후 페이지 상단에 사이트 주소가 표시됩니다:
   ```
   https://<본인계정명>.github.io/<저장소이름>/
   ```
5. 그 주소를 클릭하면 사이트가 열립니다!

---

## ✏️ 매주 새 호(週) 업데이트하기 — 추천 워크플로우

가장 편한 방법은 **GitHub Desktop + 원클릭 배치 파일** 조합입니다.

### 사전 준비 (최초 1회만)
1. **GitHub Desktop 설치**: https://desktop.github.com 에서 다운로드 → 설치 → GitHub 계정으로 로그인
2. 위에서 만든 저장소를 **Clone** 으로 내려받습니다
   - GitHub Desktop → **File → Clone repository** → 본인 저장소 선택 → 적당한 위치(예: `D:\github\`)
3. **중요**: 이 `site/` 폴더의 모든 파일이 clone 받은 폴더에도 있어야 합니다 (1회 복사)
4. Python 과 pdfplumber 가 설치되어 있어야 합니다:
   ```powershell
   pip install pdfplumber
   ```

### 매주 반복하는 절차 (총 5분)

1. **새 PDF 추가**
   - 새로 만든 주간동향 PDF 를 `D:\0.2026-ETRI-반도체연구정책센터\0. 바이브코딩 공부\웹사이트-주간동향\` 폴더에 저장

2. **`새호_업데이트.bat` 더블클릭**
   - 자동으로 PDF 를 `reports/` 로 복사
   - 자동으로 JSON 데이터 갱신 (키워드, intro 폴백 포함)
   - 완료 안내문 확인

3. **(선택) 로컬에서 미리보기**
   - `사이트_미리보기.bat` 더블클릭으로 브라우저에서 확인

4. **GitHub Desktop 으로 한 번에 반영**
   - GitHub Desktop 을 열면 자동으로 변경된 파일들이 보입니다
   - 좌하단 **Summary** 칸에 메모 입력 (예: `61호 추가`)
   - **Commit to main** 버튼 클릭
   - 우상단 **Push origin** 버튼 클릭
   - 1~2분 후 GitHub Pages 사이트에 반영됨 ✅

### 대안: 웹에서 직접 업로드
GitHub Desktop 을 쓰지 않는다면, GitHub 저장소 웹페이지에서 **Add file → Upload files** 로 변경된 파일들만 업로드해도 됩니다:
- `data/briefs.json`
- `data/weekly_focus.json`
- `reports/` 안의 새 PDF

---

## 🏷️ 키워드 태그 작동 방식

각 단신·Weekly Focus 본문을 분석해 **반도체 도메인 키워드 사전**(`_tools/parse_pdfs.py` 의 `KEYWORD_SYNONYMS`) 에서 자주 등장하는 것을 빈도순 상위 4개씩 자동 추출합니다.

- **기업**: TSMC, 삼성전자, SK하이닉스, 엔비디아, ASML, 화웨이, SMIC, 라피더스 등
- **기술/제품**: HBM4, HBM3E, EUV, DUV, 파운드리, 패키징, GAA, 2나노/3나노, AI 반도체, GPU/NPU/ASIC, 실리콘 포토닉스 등
- **정책/공급망**: CHIPS법, 수출통제, 보조금, 관세, 공급망, 미중 갈등, K-반도체, 데이터센터 등

**새 키워드를 추가하려면** `_tools/parse_pdfs.py` 의 `KEYWORD_SYNONYMS` 리스트에 다음 형식으로 추가:
```python
("대표명", ["동의어1", "동의어2", "영문명"]),
```
그리고 `새호_업데이트.bat` 다시 실행.

---

## 📁 파일 구성

```
site/
├─ index.html              # 메인 페이지
├─ css/style.css           # 디자인
├─ js/app.js               # 필터/검색/모달 로직
├─ data/
│  ├─ briefs.json          # 단신 데이터 (키워드 포함)
│  └─ weekly_focus.json    # Weekly Focus 데이터 (키워드/intro 포함)
├─ reports/                # 원본 PDF 보관 (다운로드용)
├─ _tools/                 # 로컬 작업용 - GitHub 업로드 불필요
│  ├─ parse_pdfs.py        # PDF → JSON 변환기 (키워드 추출 포함)
│  └─ ...
├─ 사이트_미리보기.bat       # 로컬 미리보기 실행
├─ 새호_업데이트.bat         # 새 PDF 추가 시 한 번에 처리
└─ README.md
```

---

## ❓ 자주 묻는 질문

**Q. 사이트 주소를 내 도메인으로 바꿀 수 있나요?**
A. 네. GitHub Settings → Pages → Custom domain 에서 보유 도메인을 연결할 수 있습니다.

**Q. PDF 가 너무 많아 업로드가 안 됩니다.**
A. GitHub 는 한 번 업로드에 100개 파일 제한이 있습니다. `reports/` 폴더를 여러 번에 나누어 올리세요.

**Q. 카테고리가 비어있는 카드가 있는데?**
A. 초기 호(1~19호)에는 (산업)/(기술)/(정책) 표시가 PDF 에 없어서 카테고리가 비어있습니다. 키워드 태그는 정상적으로 추출됩니다.

**Q. 빠진 호수가 있는데?**
A. 33~40호 등 일부 호는 PDF 가 없어 누락되어 있습니다. 추후 PDF 를 폴더에 추가하고 `새호_업데이트.bat` 실행하면 자동 반영됩니다.

**Q. Weekly Focus 의 요약(intro)은 어떻게 만들어지나요?**
A. PDF 에 명시적 요약 단락이 있으면 그대로 사용하고, 없는 경우(주로 구형 호) 본문의 첫 산문 단락을 자동으로 요약으로 채워 넣습니다.

**Q. 키워드를 직접 수정하려면?**
A. `data/briefs.json` 또는 `data/weekly_focus.json` 을 메모장으로 열어 해당 항목의 `keywords` 배열을 수정하면 됩니다. 다만 `새호_업데이트.bat` 를 다시 실행하면 자동 추출로 덮어쓰이니, 영구 변경은 키워드 사전(`_tools/parse_pdfs.py`) 을 수정하는 편이 좋습니다.

---

원본 출처: ETRI 국가반도체연구정책센터
