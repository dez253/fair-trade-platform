#!/usr/bin/env python3
"""Generate MDPI-style \\bibitem entries from ~/search_work/final_included.json + refmeta.json."""
import json, re, os

WORK = os.path.expanduser('~/search_work')
inc = json.load(open(os.path.join(WORK, 'final_included.json')))
refmeta = json.load(open(os.path.join(WORK, 'refmeta.json')))

# Stable cite-keys for works referenced by key in manuscript.tex (Introduction/Methods).
KEY_OVERRIDE = {
    '10.1257/app.2.3.46': 'ref:aker2010',
    '10.1016/j.worlddev.2009.05.004': 'ref:worlddev2009',
    '10.4018/jictrda.2010040101': 'ref:jictrda2010',
    '10.1684/agr.2014.0708': 'ref:agro2014',
    '10.5897/jdae12.081': 'ref:jdae2012',
    '10.1111/j.1541-1338.2010.00462.x': 'ref:ajae2010collective',
    '10.1016/j.worlddev.2011.11.018': 'ref:worlddev2011kenya',
    '10.1016/j.worlddev.2011.09.006': 'ref:worlddev2011contracts',
    '10.1073/pnas.1909501116': 'ref:pnastransactions',
    '10.1016/j.jrurstud.2024.103388': 'ref:jrurstud2024',
    '10.1111/agec.12360': 'ref:agec2022mobilemoney',
    '10.1080/02681102.2015.1048184': 'ref:wyche2015',
    '10.1016/j.foodpol.2015.10.005': 'ref:foodpol2015cambodia',
    '10.1016/j.foodpol.2015.03.006': 'ref:foodpol2015niger',
    '10.1111/agec.12012': 'ref:agec2013quality',
    '10.1016/j.foodpol.2013.01.002': 'ref:foodpol2013contract',
}

# Works cited in Methods/Introduction that are NOT (and must not be) in the
# included set -- screening-methods papers are excluded by eligibility rules.
# Metadata hand-verified against Crossref/doi.org.
EXTRA_REFS = [
    {'key': 'ref:prisma2009',
     'label': 'Moher et al.(2009)',
     'text': 'Moher, D.; Liberati, A.; Tetzlaff, J.; Altman, D.G.; The PRISMA Group. '
             'Preferred reporting items for systematic reviews and meta-analyses: the PRISMA statement. '
             '{\\em BMJ} {\\bf 2009}, {\\em 339}, b2535. https://doi.org/10.1136/bmj.b2535.'},
]

def initials(given):
    toks = [t for t in re.split(r'[\s.]+', given) if t]
    if not toks: return ''
    if all(len(t) <= 1 for t in toks):
        return ''.join(t.upper() + '.' for t in toks)
    return ' '.join(t + '.' if len(t) <= 2 else t for t in toks)

def fmt_authors(authors):
    authors = [a.strip() for a in authors if a and a.strip()]
    out = []
    for a in authors[:10]:
        if ',' in a:
            fam, _, giv = a.partition(',')
            out.append(fam.strip() + ', ' + initials(giv.strip()))
        else:
            toks = a.strip().split()
            if len(toks) == 1:
                out.append(toks[0])
            else:
                out.append(toks[-1] + ', ' + initials(' '.join(toks[:-1])))
    s = '; '.join(out)
    if len(authors) > 10:
        s += '; et al.'
    return s if s else 'Anon.'

def esc(s):
    s = s or ''
    for ch, rep in [('&', r'\&'), ('%', r'\%'), ('_', r'\_'), ('#', r'\#'),
                    ('$', r'\$'), ('{', r'\{'), ('}', r'\}'), ('~', ' '), ('^', r'\textasciicircum ')]:
        s = s.replace(ch, rep)
    return s

def fmt_pages(p):
    if not p: return None
    p = str(p).strip()
    p = re.sub(r'(\d)\s*[-\u2013\u2014]\s*(\d)', r'\1--\2', p)
    return p

lines = []
keys = {}
n = 0
missing = []
for r in sorted(inc, key=lambda x: (x.get('y') or 9999, x['t'].lower())):
    d = r['doi']
    m = refmeta.get(d, {})
    if not m.get('authors'):
        missing.append(d)
        continue
    n += 1
    key = KEY_OVERRIDE.get(d, 'ref' + re.sub(r'[^a-z0-9]', '', d.split('/', 1)[-1].lower())[:28])
    keys[d] = key
    m['authors'] = [a.strip() for a in m['authors'] if a and a.strip()]
    if not m['authors']:
        missing.append(d)
        continue
    year = m.get('year') or r.get('y') or 'n.d.'
    first = m['authors'][0].split(',')[0].split()[-1]
    label = f"{first} et al.({year})" if len(m['authors']) > 1 else f"{first}({year})"
    au = fmt_authors(m['authors'])
    title = esc((m.get('title') or r['t']).rstrip())
    if not title.endswith(('.', '?', '!')): title += '.'
    j = esc(m.get('journal') or m.get('publisher') or '')
    parts = [f"\\bibitem[{label}]{{{key}}}", f"{au} {title}"]
    tail = ''
    if j:
        tail = '{\\em ' + j + '} '
    tail += '{\\bf ' + str(year) + '}'
    if m.get('vol'):
        tail += ', {\\em ' + str(m['vol']) + '}'
    elif m.get('issue'):
        tail += ', ({m[\"issue\"]})'
    pg = fmt_pages(m.get('pages'))
    if pg:
        tail += ', ' + pg
    tail += '.'
    if d.startswith('10.'):
        tail += ' https://doi.org/' + d.replace('_', r'\_').replace('%', r'\%').replace('#', r'\#') + '.'
    parts.append(tail)
    lines.append('\n'.join(parts))

# Append non-eligible methods references (e.g., PRISMA) cited in Methods.
for e in EXTRA_REFS:
    lines.append('\\bibitem[' + e['label'] + ']{' + e['key'] + '}\n' + e['text'])

os.makedirs(WORK, exist_ok=True)
with open(os.path.join(WORK, 'references.tex'), 'w') as f:
    f.write('\n'.join(lines) + '\n')
json.dump(keys, open(os.path.join(WORK, 'citekeys.json'), 'w'), indent=1)
print('generated', len(lines), 'bibitems;', len(missing), 'missing-author refs skipped')
if missing: print('missing:', missing)

# Report manuscript-cited keys whose DOI is NOT in the included set,
# so Introduction citations can be re-pointed to included studies.
cited_doi = set(KEY_OVERRIDE)
inc_dois = {r['doi'] for r in inc}
for d, k in sorted(KEY_OVERRIDE.items(), key=lambda x: x[1]):
    if d not in inc_dois:
        print('NOT IN INCLUDED SET:', k, '->', d)
