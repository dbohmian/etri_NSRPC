"""
ETRI 국가반도체센터 주간동향 PDF 파서.

전략:
  1) PDF 텍스트를 normalize (\\x00 → 공백).
  2) 페이지 1에서 "요약" 블록을 찾아 각 단신의 (카테고리, 제목) 목록을 확보.
  3) 각 "핵심 요약" 마커를 단신 본문의 시작점으로 사용.
  4) 단신 i 의 본문은 [핵심요약_i ~ 핵심요약_{i+1}) 슬라이스에서
     다음 단신의 제목 위치 직전까지로 자른다.
  5) 본문에서 key_summary, bullets, implication, source_url 을 추출.
  6) 페이지 2 이후에서 [Weekly Focus] 영역을 별도 파싱.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

import pdfplumber


ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT.parent
DATA_DIR = ROOT / "data"

# ===== 키워드 사전 (반도체 도메인) =====
# 긴 키워드부터 매칭하기 위해 정렬은 함수에서 처리.
# 동의어 그룹은 첫 항목을 정규명으로 사용.
KEYWORD_SYNONYMS: list[tuple[str, list[str]]] = [
    # 기업
    ("TSMC", ["TSMC"]),
    ("삼성전자", ["삼성전자", "삼성 전자"]),
    ("SK하이닉스", ["SK하이닉스", "SK 하이닉스", "하이닉스"]),
    ("엔비디아", ["엔비디아", "NVIDIA", "Nvidia"]),
    ("인텔", ["인텔", "Intel"]),
    ("AMD", ["AMD"]),
    ("마이크론", ["마이크론", "Micron"]),
    ("ASML", ["ASML"]),
    ("화웨이", ["화웨이", "Huawei"]),
    ("SMIC", ["SMIC"]),
    ("라피더스", ["라피더스", "Rapidus"]),
    ("퀄컴", ["퀄컴", "Qualcomm"]),
    ("미디어텍", ["미디어텍", "MediaTek"]),
    ("글로벌파운드리", ["글로벌파운드리", "글로벌 파운드리", "GlobalFoundries"]),
    ("UMC", ["UMC"]),
    ("오픈AI", ["오픈AI", "OpenAI"]),
    ("구글", ["구글", "Google"]),
    ("애플", ["애플", "Apple"]),
    ("메타", ["메타 "]),  # 'Meta' 는 다른 단어와 충돌하므로 한글만
    ("테슬라", ["테슬라", "Tesla"]),
    ("IBM", ["IBM"]),
    ("CXMT", ["CXMT"]),
    ("퓨리오사AI", ["퓨리오사AI", "퓨리오사"]),
    ("리벨리온", ["리벨리온"]),
    ("사피온", ["사피온"]),
    ("KAIST", ["KAIST", "카이스트"]),
    ("ETRI", ["ETRI"]),
    ("삼성SDS", ["삼성SDS", "삼성 SDS"]),
    ("케이던스", ["케이던스", "Cadence"]),
    ("시놉시스", ["시놉시스", "Synopsys"]),
    ("도쿄일렉트론", ["도쿄일렉트론", "도쿄 일렉트론"]),
    ("울프스피드", ["울프스피드", "Wolfspeed"]),
    # 기술/제품
    ("HBM4", ["HBM4"]),
    ("HBM3E", ["HBM3E"]),
    ("HBM", ["HBM"]),
    ("DRAM", ["DRAM", "디램"]),
    ("NAND", ["NAND", "낸드"]),
    ("GDDR", ["GDDR"]),
    ("LPDDR", ["LPDDR"]),
    ("EUV", ["EUV"]),
    ("DUV", ["DUV"]),
    ("파운드리", ["파운드리"]),
    ("패키징", ["패키징"]),
    ("하이브리드 본딩", ["하이브리드 본딩", "Hybrid Bonding"]),
    ("CoWoS", ["CoWoS"]),
    ("칩렛", ["칩렛"]),
    ("GAA", ["GAA"]),
    ("2나노", ["2나노", "2nm"]),
    ("3나노", ["3나노", "3nm"]),
    ("5나노", ["5나노", "5nm"]),
    ("7나노", ["7나노", "7nm"]),
    ("AI 반도체", ["AI 반도체", "AI반도체", "인공지능 반도체"]),
    ("GPU", ["GPU"]),
    ("NPU", ["NPU"]),
    ("ASIC", ["ASIC"]),
    ("GaN", ["GaN"]),
    ("SiC", ["SiC"]),
    ("실리콘 포토닉스", ["실리콘 포토닉스", "실리콘포토닉스", "Silicon Photonics"]),
    ("전력반도체", ["전력반도체", "전력 반도체"]),
    ("ARM", ["ARM"]),
    ("RISC-V", ["RISC-V"]),
    ("EDA", ["EDA"]),
    ("팹리스", ["팹리스"]),
    ("OSAT", ["OSAT"]),
    # 정책/공급망
    ("CHIPS법", ["CHIPS법", "칩스법", "CHIPS Act"]),
    ("수출통제", ["수출통제", "수출 통제"]),
    ("보조금", ["보조금"]),
    ("관세", ["관세"]),
    ("공급망", ["공급망"]),
    ("미중 갈등", ["미중", "미·중", "美中"]),
    ("데이터센터", ["데이터센터", "데이터 센터"]),
    ("K-반도체", ["K-반도체", "K 반도체"]),
    ("국가 AI컴퓨팅센터", ["국가 AI컴퓨팅센터", "국가AI컴퓨팅센터"]),
    ("희토류", ["희토류"]),
    ("유리기판", ["유리기판", "유리 기판"]),
]


CATEGORY_PREFIX_RE = re.compile(r"^\s*\((산업|기술|정책|시장|기업|국제|연구|동향|행사)\)\s*(.+)")
HEADER_RE = re.compile(r"제\s*(\d+)\s*호\s*\(([\d\.\-]+)\)")
WEEKLY_RE = re.compile(r"\[Weekly Focus\]\s*(.+)")
KEY_SUMMARY_RE = re.compile(r"핵심\s*요약\s*[:：]")
IMPL_RE = re.compile(r"시사점\s*[:：]")
URL_RE = re.compile(r"https?://\S+")
SUMMARY_KW_RE = re.compile(r"(?<![가-힣A-Za-z0-9])요약\s*$", re.MULTILINE)
BULLET_RE = re.compile(r"\n\s*[-▪•·]\s*")


def extract_keywords(text: str, top_n: int = 4) -> list[str]:
    """본문 텍스트에서 도메인 키워드를 빈도 기반으로 상위 N개 추출.

    - 긴 동의어부터 매칭 후 마스킹하여 짧은 키워드와의 중복 카운트를 방지.
    - 동일 빈도일 때는 사전 정의 순서를 우선.
    """
    if not text:
        return []
    masked = text
    counts: list[tuple[str, int]] = []
    # 동의어 항목들을 (정규명, 매칭문자열) 쌍 리스트로 펼침. 길이 내림차순.
    flat: list[tuple[str, str, int]] = []  # (canonical, synonym, dict_index)
    for idx, (canon, syns) in enumerate(KEYWORD_SYNONYMS):
        for syn in syns:
            flat.append((canon, syn, idx))
    flat.sort(key=lambda x: -len(x[1]))

    accum: dict[str, tuple[int, int]] = {}  # canonical -> (count, min_idx)
    for canon, syn, idx in flat:
        if not syn:
            continue
        c = masked.count(syn)
        if c == 0:
            continue
        masked = masked.replace(syn, " " * len(syn))
        prev = accum.get(canon)
        if prev:
            accum[canon] = (prev[0] + c, min(prev[1], idx))
        else:
            accum[canon] = (c, idx)

    ranked = sorted(accum.items(), key=lambda kv: (-kv[1][0], kv[1][1]))
    return [k for k, _ in ranked[:top_n]]


def brief_text_for_keywords(brief: dict) -> str:
    return " ".join([
        brief.get("title", "") or "",
        brief.get("key_summary", "") or "",
        " ".join(brief.get("bullets", []) or []),
        brief.get("implication", "") or "",
    ])


def focus_text_for_keywords(focus: dict) -> str:
    parts = [
        focus.get("title", "") or "",
        focus.get("intro", "") or "",
        focus.get("body_text", "") or "",
    ]
    for s in focus.get("sections", []) or []:
        parts.append(s.get("heading", "") or "")
        parts.extend(s.get("bullets", []) or [])
    parts.extend(focus.get("implications", []) or [])
    return " ".join(parts)


LABEL_INTRO_RE = re.compile(
    r"^\(?\s*(요\s*약|요지|개\s*요|Summary|Abstract)\s*\)?\s*[:：]?\s*$",
    re.IGNORECASE,
)
LABEL_PREFIX_RE = re.compile(
    r"^\(?\s*(요\s*약|요지|개\s*요|Summary|Abstract)\s*\)?\s*[:：]?\s*",
    re.IGNORECASE,
)


def strip_label_prefix(text: str) -> str:
    if not text:
        return ""
    return LABEL_PREFIX_RE.sub("", text).strip()


def derive_focus_intro_fallback(focus: dict) -> str:
    """intro 가 비어있거나 '(요 약)' 같은 라벨만 있으면 본문으로 채운다.

    우선순위:
      1) 기존 intro 가 의미있는 문장이면 그대로 사용
      2) 첫 섹션의 heading 이 비었거나 라벨이고 bullets 가 있으면 그 첫 N개 bullets 사용
      3) body_text 의 첫 산문 단락 또는 첫 bullets
    """
    cur = strip_label_prefix((focus.get("intro") or "").strip())
    if cur and not LABEL_INTRO_RE.match(cur) and len(cur) >= 30:
        return cur

    sections = focus.get("sections") or []
    if sections:
        first = sections[0]
        head = (first.get("heading") or "").strip()
        bullets = first.get("bullets") or []
        if bullets and (not head or LABEL_INTRO_RE.match(head)):
            return " ".join(bullets[:3])

    body = focus.get("body_text", "") or ""
    if not body:
        return ""

    # body 에서 첫 산문 단락 + bullets 폴백
    paragraph: list[str] = []
    bullet_items: list[str] = []
    total = 0
    for raw in body.splitlines():
        ln = raw.strip()
        if not ln:
            if paragraph or bullet_items:
                break
            continue
        if LABEL_INTRO_RE.match(ln):
            continue
        if re.match(r"^\s*시사점\s*[:：]?\s*$", ln):
            break
        if ln.startswith(("-", "▪", "•", "·")):
            content = re.sub(r"^[-▪•·]\s*", "", ln).strip()
            if paragraph:
                # 산문 단락 후 bullet 이 나오면 산문에 우선
                break
            bullet_items.append(content)
            total += len(content)
            if total > 280 or len(bullet_items) >= 3:
                break
            continue
        is_short_heading = (len(ln) <= 50 and not ln.endswith((".","음","다","임","함")))
        if is_short_heading and paragraph:
            break
        if is_short_heading and not paragraph and not bullet_items:
            continue
        # bullet 연속 라인 처리
        if bullet_items and not paragraph:
            bullet_items[-1] = clean(bullet_items[-1] + " " + ln)
            total += len(ln)
            if total > 280:
                break
            continue
        paragraph.append(ln)
        total += len(ln)
        if total > 280:
            break

    if paragraph:
        return strip_label_prefix(clean(" ".join(paragraph)))
    if bullet_items:
        return strip_label_prefix(" ".join(bullet_items))
    return ""


def clean(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def norm_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def normalize_pdf_text(text: str) -> str:
    if not text:
        return ""
    text = text.replace("\x00", " ")
    text = re.sub(r"[\x01-\x08\x0b\x0c\x0e-\x1f]", " ", text)
    return text


def parse_issue_number(filename: str) -> Optional[int]:
    m = re.search(r"_(\d+)호", filename)
    return int(m.group(1)) if m else None


def parse_header_date(text: str) -> Optional[str]:
    m = HEADER_RE.search(text)
    if not m:
        return None
    raw_date = m.group(2).strip(".").replace(".", "-")
    parts = [p for p in raw_date.split("-") if p]
    if len(parts) == 3:
        try:
            return f"{int(parts[0])}-{int(parts[1]):02d}-{int(parts[2]):02d}"
        except ValueError:
            return None
    return None


def extract_summary_titles(page_text: str) -> list[tuple[Optional[str], str]]:
    """페이지 1에서 '요약' 블록의 (카테고리, 제목) 목록을 추출.

    - 카테고리 prefix `(산업)/(기술)/(정책)/...` 라인이 하나라도 있으면 그 라인들만 사용.
    - 없으면 각 비어있지 않은 라인을 별도 제목으로 처리 (구형 PDF).
    """
    sm = SUMMARY_KW_RE.search(page_text)
    if not sm:
        return []
    ks_m = KEY_SUMMARY_RE.search(page_text, sm.end())
    if not ks_m:
        return []
    block = page_text[sm.end():ks_m.start()]

    lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
    has_prefix = any(CATEGORY_PREFIX_RE.match(ln) for ln in lines)

    titles: list[tuple[Optional[str], str]] = []
    if has_prefix:
        for ln in lines:
            if CATEGORY_PREFIX_RE.match(ln):
                titles.append(_split_category(ln))
    else:
        for ln in lines:
            titles.append(_split_category(ln))
    return titles


def _split_category(line: str) -> tuple[Optional[str], str]:
    cm = CATEGORY_PREFIX_RE.match(line)
    if cm:
        return cm.group(1), norm_whitespace(cm.group(2))
    return None, norm_whitespace(line)


def find_title_position(text: str, title: str, start: int = 0) -> Optional[int]:
    """title 의 모든 공백 변형을 허용해 text 내 첫 위치를 찾는다."""
    if not title:
        return None
    nt = re.sub(r"\s+", "", title)
    if not nt:
        return None
    pattern = "".join(re.escape(c) + r"\s*" for c in nt)
    m = re.search(pattern, text[start:])
    return start + m.start() if m else None


def extract_title_from_prelude(prelude: str) -> str:
    """핵심요약 직전 텍스트(prelude)에서 단신 제목 라인을 찾는다."""
    lines = [ln.strip() for ln in prelude.splitlines() if ln.strip()]
    for ln in reversed(lines):
        if HEADER_RE.search(ln):
            continue
        if ln == "요약":
            continue
        if ln.startswith("반도체 분야"):
            continue
        if URL_RE.search(ln):
            continue
        if "시사점" in ln:
            continue
        if ln.startswith(("-", "▪", "•", "·")):
            continue
        return norm_whitespace(ln)
    return ""


def extract_briefs_from_page1(page_text: str) -> list[dict]:
    key_matches = list(KEY_SUMMARY_RE.finditer(page_text))
    if not key_matches:
        return []
    n_briefs = len(key_matches)

    # 1) prelude 로부터 raw 제목 후보 추출
    raw_titles: list[str] = []
    for i, km in enumerate(key_matches):
        prev_end = key_matches[i - 1].end() if i > 0 else 0
        prelude = page_text[prev_end:km.start()]
        raw_titles.append(extract_title_from_prelude(prelude))

    # 2) 카테고리 prefix 매핑 (요약 블록의 메타)
    summary = extract_summary_titles(page_text)

    def _match_key(s: str) -> str:
        # 비교용 키: 모든 공백 제거 + 일반화 변형
        s = re.sub(r"\s+", "", s)
        return s.lower()

    cat_by_key: dict[str, Optional[str]] = {}
    for cat, t in summary:
        if t:
            cat_by_key[_match_key(t)] = cat

    briefs: list[dict] = []
    for i, km in enumerate(key_matches):
        title = raw_titles[i] or (summary[i][1] if i < len(summary) else "")
        category: Optional[str] = None
        cm = CATEGORY_PREFIX_RE.match(title)
        if cm:
            category = cm.group(1)
            title = norm_whitespace(cm.group(2))
        else:
            # 가장 유사한 summary 항목으로 매칭 (prefix 기반)
            tkey = _match_key(title)
            category = cat_by_key.get(tkey)
            if category is None:
                # title 의 앞 절반이 어떤 summary 키의 시작 부분과 일치하면 매칭
                for sk, sc in cat_by_key.items():
                    if not sk:
                        continue
                    if tkey and (tkey.startswith(sk[:max(8, len(sk)//2)])
                                  or sk.startswith(tkey[:max(8, len(tkey)//2)])):
                        category = sc
                        break

        # 3) 본문 슬라이스 - 다음 단신 제목 위치에서 자름
        next_km_start = key_matches[i + 1].start() if i + 1 < n_briefs else len(page_text)
        body_full = page_text[km.end():next_km_start]

        next_title = raw_titles[i + 1] if i + 1 < n_briefs else None
        if next_title:
            cut = find_title_position(body_full, next_title)
            if cut is not None:
                body = body_full[:cut]
            else:
                body = body_full
        else:
            body = body_full

        # 본문 분해: 시사점 위치
        impl = ""
        m_impl = IMPL_RE.search(body)
        if m_impl:
            before_impl = body[:m_impl.start()]
            impl_raw = body[m_impl.end():]
            url_m = URL_RE.search(impl_raw)
            if url_m:
                impl_raw = impl_raw[:url_m.start()]
            impl = clean(impl_raw.replace("\n", " "))
        else:
            before_impl = body

        # bullets
        bullets: list[str] = []
        marker_positions = [m.start() for m in BULLET_RE.finditer(before_impl)]
        if marker_positions:
            key_summary_text = clean(before_impl[:marker_positions[0]].replace("\n", " "))
            for j, pos in enumerate(marker_positions):
                next_pos = marker_positions[j + 1] if j + 1 < len(marker_positions) else len(before_impl)
                bm = BULLET_RE.search(before_impl, pos)
                start = bm.end() if bm else pos
                bullets.append(clean(before_impl[start:next_pos].replace("\n", " ")))
        else:
            key_summary_text = clean(before_impl.replace("\n", " "))

        # URL
        url_m = URL_RE.search(body)
        url = url_m.group(0) if url_m else None

        briefs.append({
            "category": category,
            "title": title,
            "key_summary": key_summary_text,
            "bullets": bullets,
            "implication": impl,
            "source_url": url,
        })
    return briefs


def parse_weekly_focus(page_text: str) -> Optional[dict]:
    m = WEEKLY_RE.search(page_text)
    if not m:
        return None
    title = clean(m.group(1))
    body = page_text[m.end():]
    body = re.sub(r"제\s*\d+\s*호\s*\([\d\.\-]+\)\s*국가반도체연구정책센터", "", body)
    body_text_raw = body.strip()

    lines = [ln.rstrip() for ln in body.splitlines() if ln.strip()]

    intro_lines: list[str] = []
    sections: list[dict] = []
    implications: list[str] = []

    cur_section: Optional[dict] = None
    in_impl = False
    started_sections = False
    bullet_re = re.compile(r"^\s*[-▪•·]\s*")

    for ln in lines:
        if re.match(r"^\s*시사점\s*[:：]?\s*$", ln):
            if cur_section:
                sections.append(cur_section)
                cur_section = None
            in_impl = True
            continue
        m_impl_inline = re.match(r"^\s*시사점\s*[:：]\s*(.+)$", ln)
        if m_impl_inline and not in_impl:
            if cur_section:
                sections.append(cur_section)
                cur_section = None
            in_impl = True
            implications.append(clean(m_impl_inline.group(1)))
            continue

        if in_impl:
            if bullet_re.match(ln):
                implications.append(clean(bullet_re.sub("", ln)))
            else:
                if implications:
                    implications[-1] = clean(implications[-1] + " " + ln.strip())
                else:
                    implications.append(clean(ln))
            continue

        if bullet_re.match(ln):
            content = clean(bullet_re.sub("", ln))
            if cur_section is None:
                cur_section = {"heading": "", "bullets": []}
            cur_section["bullets"].append(content)
            started_sections = True
        else:
            stripped = ln.strip()
            # 보수적 헤더 인식: 콜론/말줄임표 등 강한 신호가 있어야 헤딩으로 간주.
            # 그렇지 않은 비-bullet 라인은 직전 bullet 의 연속 라인으로 처리.
            has_heading_signal = bool(
                re.search(r"[:：]", stripped) or "…" in stripped or "···" in stripped
            )
            is_heading = (len(stripped) <= 90
                          and not stripped.endswith((".", "음", "다", "임", "함"))
                          and has_heading_signal)
            if cur_section and cur_section.get("bullets"):
                if is_heading:
                    sections.append(cur_section)
                    cur_section = {"heading": stripped, "bullets": []}
                else:
                    cur_section["bullets"][-1] = clean(
                        cur_section["bullets"][-1] + " " + stripped
                    )
            elif cur_section is not None and not cur_section.get("bullets"):
                cur_section["heading"] = clean(cur_section["heading"] + " " + stripped)
            else:
                if not started_sections:
                    if is_heading and intro_lines:
                        cur_section = {"heading": stripped, "bullets": []}
                        started_sections = True
                    else:
                        intro_lines.append(stripped)
                else:
                    cur_section = {"heading": stripped, "bullets": []}

    if cur_section and (cur_section.get("heading") or cur_section.get("bullets")):
        sections.append(cur_section)

    # 인라인 (시사점) 패턴: bullet 안에 "(시사점)" 또는 "- (시사점)" 으로 포함된 경우 분리
    inline_impl_re = re.compile(r"\(?\s*시사점\s*\)?\s*[:：]?\s*(.+)$")
    for sec in sections:
        new_bullets = []
        for b in sec["bullets"]:
            mim = re.match(r"\s*\(\s*시사점\s*\)\s*(.+)$", b)
            if mim:
                implications.append(clean(mim.group(1)))
            else:
                new_bullets.append(b)
        sec["bullets"] = new_bullets

    return {
        "title": title,
        "intro": clean(" ".join(intro_lines)),
        "sections": sections,
        "implications": implications,
        "body_text": body_text_raw,
    }


def parse_pdf(pdf_path: Path) -> dict:
    issue = parse_issue_number(pdf_path.name)
    with pdfplumber.open(pdf_path) as pdf:
        page_texts = [normalize_pdf_text(p.extract_text() or "") for p in pdf.pages]
    full_text = "\n".join(page_texts)
    date_iso = parse_header_date(full_text)

    page1 = page_texts[0] if page_texts else ""
    briefs = extract_briefs_from_page1(page1)

    wf_text = "\n".join(page_texts[1:]) if len(page_texts) > 1 else ""
    weekly = parse_weekly_focus(wf_text)

    return {
        "issue": issue,
        "date": date_iso,
        "pdf_filename": pdf_path.name,
        "briefs": briefs,
        "weekly_focus": weekly,
    }


def main() -> None:
    pdfs = sorted(PDF_DIR.glob("*.pdf"), key=lambda p: parse_issue_number(p.name) or 0)
    print(f"발견한 PDF: {len(pdfs)}개", flush=True)

    all_briefs: list[dict] = []
    all_focus: list[dict] = []
    errors: list[str] = []

    for pdf in pdfs:
        try:
            parsed = parse_pdf(pdf)
        except Exception as e:
            errors.append(f"{pdf.name}: {e!r}")
            continue
        issue = parsed["issue"]
        date_iso = parsed["date"]
        for idx, brief in enumerate(parsed["briefs"], start=1):
            entry = {
                "id": f"{issue}-{idx}",
                "issue": issue,
                "date": date_iso,
                "pdf": parsed["pdf_filename"],
                **brief,
            }
            entry["keywords"] = extract_keywords(brief_text_for_keywords(entry))
            all_briefs.append(entry)
        if parsed["weekly_focus"]:
            wf = dict(parsed["weekly_focus"])
            wf["intro"] = derive_focus_intro_fallback(wf)
            entry = {
                "id": f"wf-{issue}",
                "issue": issue,
                "date": date_iso,
                "pdf": parsed["pdf_filename"],
                **wf,
            }
            entry["keywords"] = extract_keywords(focus_text_for_keywords(entry))
            all_focus.append(entry)
        wf_mark = ", Weekly Focus 있음" if parsed["weekly_focus"] else ""
        print(f"  - {issue}호 ({date_iso}): 단신 {len(parsed['briefs'])}건{wf_mark}", flush=True)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "briefs.json").write_text(
        json.dumps(all_briefs, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (DATA_DIR / "weekly_focus.json").write_text(
        json.dumps(all_focus, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\n총 단신 {len(all_briefs)}건, Weekly Focus {len(all_focus)}건 저장 완료.")
    if errors:
        print(f"\n오류 {len(errors)}건:")
        for e in errors:
            print(f"  ! {e}")


if __name__ == "__main__":
    main()
