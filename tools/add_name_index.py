#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guide/index.html 에 '대표 이름 전체 색인'을 붙인다 — index.html 의 DATA 만 읽는다.

사이트에 실제로 들어 있는 이름만 싣는다(맛집처럼 없는 항목은 넣지 않는다).
여러 번 실행해도 같은 자리에 다시 쓴다.
"""
import html
import json
import re
from pathlib import Path

ROOT = Path('/workspace/yangsan-merge')


def span(name, text):
    m = re.search(r'\bconst\s+' + name + r'\s*=\s*', text)
    if not m:
        return None
    i = m.end()
    ob, cb = ('{', '}') if text[i] == '{' else ('[', ']')
    depth = 0
    instr = False
    esc = False
    j = i
    while j < len(text):
        ch = text[j]
        if instr:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == '"':
                instr = False
        else:
            if ch == '"':
                instr = True
            elif ch == ob:
                depth += 1
            elif ch == cb:
                depth -= 1
                if depth == 0:
                    break
        j += 1
    return i, j + 1


def esc(s):
    return html.escape(str(s or ''), quote=True)


idx = (ROOT / 'index.html').read_text(encoding='utf-8')
a, b = span('DATA', idx)
DATA = json.loads(idx[a:b])
places = DATA['places']
kids = DATA['kids']
events = DATA['events']
brands = DATA['deals']['brands']

GROUPS = [
    ('🏥 병의원·약국', 'hospital/', [p['n'] for p in places if p.get('g') in ('clinic', 'pharm')]),
    ('🛒 마트·편의·전통시장', 'mart/', [p['n'] for p in places if p.get('g') == 'mart']),
    ('💪 운동·체육', 'sports/', [p['n'] for p in places if p.get('g') == 'fit']),
    ('🛝 놀이터·키즈카페', 'kids/', [p['n'] for p in places if p.get('g') == 'park']),
    ('🚗 아이 나들이', 'trip/', [k['n'] for k in kids]),
    ('🎪 축제·공연·전시', 'event/', [e['name'] for e in events]),
    ('🎁 내주변할인 브랜드', 'deal/', [x['name'] for x in brands]),
]

seen_total = 0
parts = ['<section class="namex" id="name-index">',
         '<h2>대표 이름 전체 색인</h2>',
         '<p class="note">양산 사이트에 실제로 들어 있는 이름을 주제별로 모두 적었습니다. '
         '제목을 누르면 그 목록으로 이동합니다.</p>']
for title, href, names in GROUPS:
    names = [n for n in dict.fromkeys(n.strip() for n in names if n and n.strip())]
    seen_total += len(names)
    parts.append(f'<h3><a href="{href}">{esc(title)}</a> <span class="n">{len(names):,}</span></h3>')
    parts.append('<p class="note">' + ' · '.join(esc(n) for n in names) + '</p>')
parts.append('</section>')

block = '\n'.join(parts)
page = (ROOT / 'guide' / 'index.html').read_text(encoding='utf-8')
page = re.sub(r'<section class="namex" id="name-index">.*?</section>\s*', '', page, flags=re.S)
i = page.rfind('</main>')
page = page[:i] + block + '\n' + page[i:]
(ROOT / 'guide' / 'index.html').write_text(page, encoding='utf-8')
print('names', seen_total, 'written', len(page))
