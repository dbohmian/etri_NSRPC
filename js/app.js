// ETRI 주간동향 아카이브 - 클라이언트 사이드 SPA
'use strict';

const state = {
  tab: 'briefs',
  briefs: [],
  focus: [],
  query: '',
  categories: new Set(),    // 선택된 카테고리
  years: new Set(),         // 선택된 연도
  keywords: new Set(),      // 선택된 키워드
  sort: 'desc',
  topKeywordLimit: 20,      // 상위 N개 키워드만 칩으로 표시
};

const $ = (sel) => document.querySelector(sel);

async function loadData() {
  const [briefs, focus] = await Promise.all([
    fetch('data/briefs.json').then(r => r.json()),
    fetch('data/weekly_focus.json').then(r => r.json()),
  ]);
  state.briefs = briefs;
  state.focus = focus;

  const issues = new Set([...briefs, ...focus].map(x => x.issue));
  $('#count-issues').textContent = issues.size;
  $('#count-briefs').textContent = briefs.length;
  $('#count-focus').textContent = focus.length;

  buildFilters();
  render();
}

function buildFilters() {
  const items = state.tab === 'briefs' ? state.briefs : state.focus;

  // 카테고리 (단신 탭에만)
  const catBox = $('#cat-filter');
  catBox.innerHTML = '<span class="label">카테고리</span>';
  if (state.tab === 'briefs') {
    const cats = [...new Set(items.map(x => x.category).filter(Boolean))].sort();
    for (const c of cats) {
      const b = document.createElement('button');
      b.className = 'chip' + (state.categories.has(c) ? ' active' : '');
      b.textContent = c;
      b.dataset.cat = c;
      b.addEventListener('click', () => {
        if (state.categories.has(c)) state.categories.delete(c);
        else state.categories.add(c);
        b.classList.toggle('active');
        render();
      });
      catBox.appendChild(b);
    }
    catBox.style.display = '';
  } else {
    catBox.style.display = 'none';
  }

  // 연도
  const yearBox = $('#year-filter');
  yearBox.innerHTML = '<span class="label">연도</span>';
  const years = [...new Set(items.map(x => x.date && x.date.slice(0,4)).filter(Boolean))].sort().reverse();
  for (const y of years) {
    const b = document.createElement('button');
    b.className = 'chip' + (state.years.has(y) ? ' active' : '');
    b.textContent = y;
    b.dataset.year = y;
    b.addEventListener('click', () => {
      if (state.years.has(y)) state.years.delete(y);
      else state.years.add(y);
      b.classList.toggle('active');
      render();
    });
    yearBox.appendChild(b);
  }

  // 키워드 (빈도 상위 N개를 칩으로, 선택된 것은 항상 표시)
  const kwBox = $('#keyword-filter');
  kwBox.innerHTML = '<span class="label">키워드</span>';
  const kwCount = new Map();
  for (const it of items) {
    for (const k of (it.keywords || [])) {
      kwCount.set(k, (kwCount.get(k) || 0) + 1);
    }
  }
  const sorted = [...kwCount.entries()].sort((a,b) => b[1]-a[1]);
  const topKws = new Set(sorted.slice(0, state.topKeywordLimit).map(([k]) => k));
  // 선택된 키워드도 항상 보이도록 추가
  for (const k of state.keywords) topKws.add(k);
  const orderedKws = [...topKws].sort((a,b) => (kwCount.get(b)||0) - (kwCount.get(a)||0));

  for (const k of orderedKws) {
    const b = document.createElement('button');
    b.className = 'chip keyword-chip' + (state.keywords.has(k) ? ' active' : '');
    b.textContent = `${k} (${kwCount.get(k) || 0})`;
    b.dataset.kw = k;
    b.addEventListener('click', () => {
      if (state.keywords.has(k)) state.keywords.delete(k);
      else state.keywords.add(k);
      render();
      buildFilters();
    });
    kwBox.appendChild(b);
  }
  // "더 보기" - 전체 키워드 펼침
  if (sorted.length > state.topKeywordLimit) {
    const more = document.createElement('button');
    more.className = 'chip chip-more';
    more.textContent = `+ ${sorted.length - state.topKeywordLimit}개 더`;
    more.addEventListener('click', () => {
      state.topKeywordLimit = sorted.length;
      buildFilters();
    });
    kwBox.appendChild(more);
  }
}

function matches(item) {
  // 검색어
  if (state.query) {
    const q = state.query.toLowerCase();
    const haystack = [
      item.title,
      item.key_summary,
      item.implication,
      item.intro,
      (item.bullets || []).join(' '),
      (item.implications || []).join(' '),
      (item.sections || []).map(s => s.heading + ' ' + (s.bullets||[]).join(' ')).join(' '),
    ].filter(Boolean).join(' ').toLowerCase();
    if (!haystack.includes(q)) return false;
  }
  // 카테고리
  if (state.tab === 'briefs' && state.categories.size > 0) {
    if (!item.category || !state.categories.has(item.category)) return false;
  }
  // 연도
  if (state.years.size > 0) {
    const y = item.date ? item.date.slice(0, 4) : '';
    if (!state.years.has(y)) return false;
  }
  // 키워드 (AND - 모든 선택 키워드를 포함해야 함)
  if (state.keywords.size > 0) {
    const itemKws = new Set(item.keywords || []);
    for (const k of state.keywords) {
      if (!itemKws.has(k)) return false;
    }
  }
  return true;
}

function render() {
  const items = state.tab === 'briefs' ? state.briefs : state.focus;
  const filtered = items.filter(matches).slice();
  filtered.sort((a, b) => {
    const da = (a.date || '') + '-' + String(a.issue).padStart(4,'0');
    const db = (b.date || '') + '-' + String(b.issue).padStart(4,'0');
    return state.sort === 'desc' ? db.localeCompare(da) : da.localeCompare(db);
  });

  $('#result-count').textContent = `${filtered.length}건`;
  const grid = $('#grid');
  grid.innerHTML = '';
  $('#empty').classList.toggle('hidden', filtered.length > 0);

  for (const item of filtered) {
    grid.appendChild(renderCard(item));
  }
}

function renderCard(item) {
  const div = document.createElement('article');
  div.className = 'card';
  div.addEventListener('click', () => openModal(item));

  const dateLabel = item.date || '날짜 미상';
  const issueLabel = item.issue ? `${item.issue}호` : '';
  const tag = state.tab === 'briefs'
    ? (item.category || '기타')
    : 'Weekly Focus';
  const tagCat = state.tab === 'briefs' ? (item.category || '') : 'focus';

  const summaryText = state.tab === 'briefs'
    ? (item.key_summary || '')
    : (item.intro || (item.body_text || '').slice(0, 200));

  const kwsHtml = (item.keywords || []).map(k => {
    const active = state.keywords.has(k) ? ' active' : '';
    return `<span class="kw-chip${active}" data-kw="${escapeHtml(k)}">${escapeHtml(k)}</span>`;
  }).join('');

  div.innerHTML = `
    <div class="meta">
      <span class="tag" data-cat="${escapeHtml(tagCat)}">${escapeHtml(tag)}</span>
      <span>${escapeHtml(dateLabel)}</span>
    </div>
    <h3>${escapeHtml(item.title || '(제목 없음)')}</h3>
    <p class="summary">${escapeHtml(summaryText)}</p>
    ${kwsHtml ? `<div class="kw-list">${kwsHtml}</div>` : ''}
    <div class="issue-line">${escapeHtml(issueLabel)}</div>
  `;
  div.querySelectorAll('.kw-chip').forEach(el => {
    el.addEventListener('click', (ev) => {
      ev.stopPropagation();
      const k = el.dataset.kw;
      if (state.keywords.has(k)) state.keywords.delete(k);
      else state.keywords.add(k);
      render();
      buildFilters();
    });
  });
  return div;
}

function openModal(item) {
  const card = $('#modal-card');
  const dateLabel = item.date || '날짜 미상';
  const issueLabel = item.issue ? `제${item.issue}호` : '';
  const pdfLink = item.pdf ? `reports/${encodeURIComponent(item.pdf)}` : null;

  let html = '';
  if (state.tab === 'briefs') {
    const tagCat = item.category || '';
    html += `
      <div class="modal-header">
        <div>
          <div class="meta-line">
            ${tagCat ? `<span class="tag" data-cat="${escapeHtml(tagCat)}">${escapeHtml(tagCat)}</span>` : ''}
            <span>${escapeHtml(issueLabel)}</span>
            <span>${escapeHtml(dateLabel)}</span>
          </div>
          <h2>${escapeHtml(item.title || '')}</h2>
        </div>
        <button class="modal-close" aria-label="닫기">✕</button>
      </div>
    `;
    if (item.key_summary) {
      html += `<section><h4>핵심 요약</h4><div class="key-summary">${escapeHtml(item.key_summary)}</div></section>`;
    }
    if (item.bullets && item.bullets.length) {
      html += `<section><h4>주요 내용</h4><ul>${item.bullets.map(b => `<li>${escapeHtml(b)}</li>`).join('')}</ul></section>`;
    }
    if (item.implication) {
      html += `<section><h4>시사점</h4><div class="implication">${escapeHtml(item.implication)}</div></section>`;
    }
    if (item.source_url) {
      html += `<section><h4>참고</h4><p><a href="${escapeHtml(item.source_url)}" target="_blank" rel="noopener">${escapeHtml(item.source_url)}</a></p></section>`;
    }
  } else {
    html += `
      <div class="modal-header">
        <div>
          <div class="meta-line">
            <span class="tag" data-cat="focus">Weekly Focus</span>
            <span>${escapeHtml(issueLabel)}</span>
            <span>${escapeHtml(dateLabel)}</span>
          </div>
          <h2>${escapeHtml(item.title || '')}</h2>
        </div>
        <button class="modal-close" aria-label="닫기">✕</button>
      </div>
    `;
    if (item.intro) {
      html += `<section><h4>개요</h4><div class="focus-intro">${escapeHtml(item.intro)}</div></section>`;
    }

    const sectionsOk = (item.sections || []).some(s =>
      (s.bullets && s.bullets.length) || (s.heading && s.heading.length < 90)
    );
    if (sectionsOk && item.sections) {
      html += '<section><h4>주요 내용</h4>';
      for (const s of item.sections) {
        if (s.heading) html += `<div class="focus-section"><h5>${escapeHtml(s.heading)}</h5>`;
        if (s.bullets && s.bullets.length) {
          html += `<ul>${s.bullets.map(b => `<li>${escapeHtml(b)}</li>`).join('')}</ul>`;
        }
        if (s.heading) html += `</div>`;
      }
      html += '</section>';
    } else if (item.body_text) {
      html += `<section><h4>본문</h4><div class="raw-body">${escapeHtml(item.body_text)}</div></section>`;
    }

    if (item.implications && item.implications.length) {
      html += `<section><h4>시사점</h4><div class="implication"><ul>${item.implications.map(b => `<li>${escapeHtml(b)}</li>`).join('')}</ul></div></section>`;
    }
  }

  if (item.keywords && item.keywords.length) {
    const kwsHtml = item.keywords.map(k => {
      const active = state.keywords.has(k) ? ' active' : '';
      return `<button class="kw-chip${active}" data-kw="${escapeHtml(k)}">${escapeHtml(k)}</button>`;
    }).join('');
    html += `<section><h4>키워드</h4><div class="kw-list">${kwsHtml}</div></section>`;
  }
  if (pdfLink) {
    html += `<a class="pdf-link" href="${pdfLink}" target="_blank" rel="noopener">📄 원본 PDF 다운로드</a>`;
  }
  card.innerHTML = html;
  card.querySelector('.modal-close').addEventListener('click', closeModal);
  card.querySelectorAll('.kw-chip').forEach(el => {
    el.addEventListener('click', (ev) => {
      ev.stopPropagation();
      const k = el.dataset.kw;
      if (state.keywords.has(k)) state.keywords.delete(k);
      else state.keywords.add(k);
      closeModal();
      render();
      buildFilters();
    });
  });
  $('#modal').classList.remove('hidden');
  document.body.style.overflow = 'hidden';
}

function closeModal() {
  $('#modal').classList.add('hidden');
  document.body.style.overflow = '';
}

function escapeHtml(s) {
  if (s == null) return '';
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

// ===== Event wiring =====
document.querySelectorAll('.tab').forEach(t => {
  t.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach(x => x.classList.remove('active'));
    t.classList.add('active');
    state.tab = t.dataset.tab;
    state.categories.clear();
    state.years.clear();
    state.keywords.clear();
    state.topKeywordLimit = 20;
    buildFilters();
    render();
  });
});

$('#search').addEventListener('input', e => {
  state.query = e.target.value.trim();
  render();
});

$('#sort').addEventListener('change', e => {
  state.sort = e.target.value;
  render();
});

$('#reset').addEventListener('click', () => {
  state.query = '';
  state.categories.clear();
  state.years.clear();
  state.keywords.clear();
  $('#search').value = '';
  buildFilters();
  render();
});

$('#modal').addEventListener('click', e => {
  if (e.target.classList.contains('modal-backdrop')) closeModal();
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') closeModal();
});

loadData().catch(err => {
  console.error(err);
  $('#grid').innerHTML = `<p style="color:#b91c1c">데이터 로드 실패: ${escapeHtml(err.message)}</p>`;
});
