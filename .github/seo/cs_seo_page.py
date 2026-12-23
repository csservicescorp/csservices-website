"""SEO robot of csservicesfl.com: the only page edits it may make. Standard library only.
The same file lives in csservices-website (.github/seo/cs_seo_page.py): Agency OS checks a change before accepting it and the
website repository checks it again before publishing. Keep both copies identical.

A change is {"title", "description", "paragraphs": [{"find", "replace"}], "faq": [{"q", "a"}]}. It can set the search title and
description, rewrite plain paragraphs and append questions to a FAQ that already exists. Prices, phone, numbers, links, forms,
customer reviews, awards, team texts, headings, scripts and layout are out of reach: anything else raises Refused."""
import html as H
import json
import re

SITE = 'https://csservicesfl.com'
# file -> public path (what the canonical link and Search Console use)
PAGES = {'index.html': '/', 'services.html': '/services.html', 'service-areas.html': '/service-areas.html',
         'hoa-maintenance.html': '/hoa-maintenance.html', 'hoa-maintenance-delray-beach.html': '/hoa-maintenance-delray-beach.html',
         'hoa-maintenance-boca-raton.html': '/hoa-maintenance-boca-raton.html',
         'hoa-maintenance-boynton-beach.html': '/hoa-maintenance-boynton-beach.html',
         'hoa-maintenance-pompano-beach.html': '/hoa-maintenance-pompano-beach.html',
         'hoa-maintenance-fort-lauderdale.html': '/hoa-maintenance-fort-lauderdale.html',
         'painting.html': '/painting.html', 'custom-remodeling.html': '/custom-remodeling.html',
         'property-maintenance.html': '/property-maintenance.html', 'parking-lot-striping.html': '/parking-lot-striping',
         'pressure-cleaning.html': '/pressure-cleaning'}
BRAND = ' | CS Services Corp'
TITLE, DESCRIPTION, PARAGRAPH, QUESTION, ANSWER = (25, 60), (110, 165), (60, 700), (15, 120), (60, 500)
MAX_PARAGRAPHS, MAX_FAQ, MAX_FAQ_PAGE = 3, 2, 8
FORBIDDEN = ('best', '#1', 'number one', 'cheap', 'cheapest', 'lowest price', 'low price', 'affordable', 'discount', 'free', 'guarantee',
             'guaranteed', 'warranty', 'licensed', 'license', 'insured', 'insurance', 'bonded', 'certified', 'award', 'awards',
             'award-winning', 'top-rated', 'rated', 'reviews', 'same day', 'same-day', 'leading', 'premier', 'unmatched', 'price',
             'prices', 'pricing', 'cost', 'costs', 'hour', 'hours', 'years', 'legal', 'inspector', 'engineer')
PRIVATE = re.compile(r'review|award|team|author|testimonial|quote', re.I)
_DROP = re.compile(r'<!--[\s\S]*?-->|<(script|style|noscript|template|nav|footer|form|svg|blockquote)\b[\s\S]*?</\1>', re.I)
_P = re.compile(r'<p\b([^>]*)>([^<>]+)</p>')
_LD = re.compile(r'(<script type="application/ld\+json">)([\s\S]*?)(</script>)')


class Refused(ValueError):
    pass


def _one(pattern, page, what):
    hits = list(re.finditer(pattern, page))
    if len(hits) != 1:
        raise Refused('a página não tem exatamente um campo de %s' % what)
    return hits[0]


def _blank(page):
    """Same length as the page, with the untouchable regions blanked: positions still match."""
    body = page.find('<body')
    out = _DROP.sub(lambda m: ' ' * len(m.group(0)), page)
    return ' ' * body + out[body:]


def _spans(page):
    out = []
    for m in _P.finditer(_blank(page)):
        text = H.unescape(m.group(2)).strip()
        if len(text) >= PARAGRAPH[0] and not PRIVATE.search(m.group(1)) and text[0] not in '"“\'':
            out.append((m.start(2), m.end(2), text))
    return out


def _faq_ld(page):
    for m in _LD.finditer(page):
        data = json.loads(m.group(2))
        nodes = data.get('@graph') if isinstance(data.get('@graph'), list) else [data]
        for node in nodes:
            if node.get('@type') == 'FAQPage':
                return m, data, node
    return None


def _details(page):
    return list(re.finditer(r'[ \t]*<details class="faq-item"[\s\S]*?</details>\n?', page))


def read(page):
    """What the agent receives: the current public text it may improve."""
    ld = _faq_ld(page)
    title = H.unescape(_one(r'<title>([^<]*)</title>', page, 'título').group(1))
    return {'title': title[:-len(BRAND)] if title.endswith(BRAND) else title,
            'description': H.unescape(_one(r'<meta name="description" content="([^"]*)">', page, 'descrição').group(1)),
            'headings': [re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', x))).strip()
                         for _, x in re.findall(r'<(h[1-3])\b[^>]*>([\s\S]*?)</\1>', _blank(page))],
            'paragraphs': [t for _, _, t in _spans(page)],
            'faq': [{'q': x['name'], 'a': x['acceptedAnswer']['text']} for x in ld[2]['mainEntity']] if ld and _details(page) else None}


def _numbers(text):
    return re.findall(r'\d+(?:[.,]\d+)*', text)


def _visible(page):
    return H.unescape(re.sub(r'<[^>]+>', ' ', _DROP.sub(' ', page[page.find('<body'):])))


def _text(value, limits, what, allowed_numbers, known):
    if not isinstance(value, str) or value != value.strip() or not limits[0] <= len(value) <= limits[1]:
        raise Refused('%s precisa ter de %d a %d caracteres' % (what, *limits))
    if re.search(r'[<>{}\\\r\n\t\x00-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff]|[–—]|  ', value):
        raise Refused('%s tem código, quebra de linha ou travessão' % what)
    if re.search(r'https?:|www\.|@|\$|\.(?:com|net|org)\b', value, re.I):
        raise Refused('%s não pode ter link, e-mail ou preço' % what)
    extra = [n for n in _numbers(value) if n not in allowed_numbers]
    if extra:
        raise Refused('%s traz número que não está na página: %s' % (what, ', '.join(extra)))
    for word in FORBIDDEN:
        rx = r'(?<![\w#])' + re.escape(word) + r'(?!\w)'
        if re.search(rx, value, re.I) and not re.search(rx, known, re.I):
            raise Refused('%s usa promessa ou termo que não está na página: %s' % (what, word))


def _swap(page, start, end, text):
    return page[:start] + text + page[end:]


def apply(page, change):
    """Returns the new page. Raises Refused when any part of the change is outside the rules; never a partial edit."""
    if not isinstance(change, dict) or set(change) - {'title', 'description', 'paragraphs', 'faq'}:
        raise Refused('campos desconhecidos na mudança')
    if '\r' in page:
        raise Refused('a página tem quebras de linha fora do padrão')
    now, known = read(page), _visible(page)
    known += ' ' + now['title'] + ' ' + now['description']
    numbers = set(_numbers(known))
    paragraphs, faq = change.get('paragraphs') or [], change.get('faq') or []
    if not isinstance(paragraphs, list) or len(paragraphs) > MAX_PARAGRAPHS or not isinstance(faq, list) or len(faq) > MAX_FAQ:
        raise Refused('no máximo %d parágrafos e %d perguntas por vez' % (MAX_PARAGRAPHS, MAX_FAQ))
    new = page
    for p in paragraphs:
        if not isinstance(p, dict) or set(p) != {'find', 'replace'}:
            raise Refused('parágrafo precisa de find e replace')
        spans = [s for s in _spans(new) if s[2] == p['find']]
        if len(spans) != 1:
            raise Refused('o parágrafo original não aparece uma única vez na página')
        find, value = p['find'], p['replace']
        if value == find:
            raise Refused('o parágrafo novo é igual ao atual')
        _text(value, PARAGRAPH, 'Parágrafo', numbers, known)
        if sorted(_numbers(value)) != sorted(_numbers(find)):
            raise Refused('os números do parágrafo não podem mudar')
        if len(value) > max(2 * len(find), 320):
            raise Refused('o parágrafo novo ficou grande demais para o lugar dele')
        new = _swap(new, spans[0][0], spans[0][1], H.escape(value, quote=False))
    if faq:
        ld, items = _faq_ld(new), _details(new)
        if not ld or not items:
            raise Refused('esta página não tem perguntas frequentes')
        asked = {x['name'].strip().lower() for x in ld[2]['mainEntity']}
        if len(ld[2]['mainEntity']) + len(faq) > MAX_FAQ_PAGE:
            raise Refused('a página já tem perguntas demais')
        blocks = ''
        for x in faq:
            if not isinstance(x, dict) or set(x) != {'q', 'a'}:
                raise Refused('pergunta precisa de q e a')
            _text(x['q'], QUESTION, 'Pergunta', numbers, known)
            _text(x['a'], ANSWER, 'Resposta', numbers, known)
            if not x['q'].endswith('?') or x['q'].lower() in asked:
                raise Refused('a pergunta não termina com ? ou já existe na página')
            asked.add(x['q'].lower())
            ld[2]['mainEntity'].append({'@type': 'Question', 'name': x['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': x['a']}})
            block, n = re.subn(r'(<summary[^>]*>)[^<]*', lambda m: m.group(1) + H.escape(x['q'], quote=False) + ' ', items[-1].group(0), count=1)
            block, k = re.subn(r'(</summary>\s*<p[^>]*>)[^<]*(</p>)', lambda m: m.group(1) + H.escape(x['a'], quote=False) + m.group(2), block, count=1)
            if n != 1 or k != 1:
                raise Refused('as perguntas desta página têm um formato diferente')
            blocks += block if block.endswith('\n') else block + '\n'
        # the script goes first when it sits after the list, so the earlier positions stay valid
        data = '\n' + json.dumps(ld[1], ensure_ascii=False, indent=2).replace('</', '<\\/') + '\n'
        for start, end, text in sorted([(ld[0].start(2), ld[0].end(2), data), (items[-1].end(), items[-1].end(), blocks)], reverse=True):
            new = _swap(new, start, end, text)
    if change.get('title') is not None:
        _text(change['title'], TITLE, 'Título', numbers, known)
        if 'cs services' in change['title'].lower() or '|' in change['title']:
            raise Refused('o nome da empresa entra sozinho no título')
        full = H.escape(change['title'] + BRAND, quote=False)
        m = _one(r'<title>([^<]*)</title>', new, 'título')
        new = _swap(new, m.start(1), m.end(1), full)
        for prop in ('property="og:title"', 'name="twitter:title"'):
            m = _one('<meta %s content="([^"]*)">' % prop, new, 'título para redes')
            new = _swap(new, m.start(1), m.end(1), H.escape(change['title'] + BRAND))
    if change.get('description') is not None:
        _text(change['description'], DESCRIPTION, 'Descrição', numbers, known)
        for prop in ('name="description"', 'property="og:description"', 'name="twitter:description"'):
            m = _one('<meta %s content="([^"]*)">' % prop, new, 'descrição')
            new = _swap(new, m.start(1), m.end(1), H.escape(change['description']))
    if new == page:
        raise Refused('a mudança não altera nada')
    if _frame(new) != _frame(page):
        raise Refused('a mudança mexeria em algo além do texto')
    for m in _LD.finditer(new):
        json.loads(m.group(2))
    return new


def _frame(page):
    """Everything the robot must never touch: tags and attributes outside the FAQ, scripts, forms, links and headings."""
    page = _LD.sub(lambda m: m.group(1) + ('' if '"FAQPage"' in m.group(2) else m.group(2)) + m.group(3), page)
    page = re.sub(r'<details class="faq-item"[\s\S]*?</details>\n?', '', page)
    page = re.sub(r'<title>[^<]*</title>|(<meta (?:name|property)="(?:og:|twitter:)?(?:title|description)" content=)"[^"]*"', r'\1', page)
    blank = _blank(page)
    spans = [(m.start(2), m.end(2)) for m in _P.finditer(blank)]
    for start, end in reversed(spans):
        page = page[:start] + page[end:]
    return re.sub(r'\s+', ' ', page)


def shown(page, change):
    """True when every requested text is on the published page (compares the parsed text, not the markup)."""
    now = read(page)
    texts = set(now['paragraphs'])
    questions = {(x['q'], x['a']) for x in now['faq'] or []}
    return ((change.get('title') is None or now['title'] == change['title']) and
            (change.get('description') is None or now['description'] == change['description']) and
            all(p['replace'] in texts for p in change.get('paragraphs') or []) and
            all((x['q'], x['a']) in questions for x in change.get('faq') or []))
