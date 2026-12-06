#!/usr/bin/env python3
"""Rebuild the documented systematic-review pipeline (resumable, saves to ~/search_work)."""
import json, re, os, time, urllib.request, urllib.parse, urllib.error, socket
socket.setdefaulttimeout(35)

WORK = os.path.expanduser('~/search_work')
os.makedirs(WORK, exist_ok=True)
def path(n): return os.path.join(WORK, n)
def load(n, default=None):
    try: return json.load(open(path(n)))
    except Exception: return default
def save(n, d): json.dump(d, open(path(n), 'w'), indent=1)

CANON = '/home/ocen/.local/share/opencode/tool-output/tool_2178b10a1001lczd15d2qtrfyr'
UA = {'User-Agent': 'systematic-review/1.0 (mailto:review@example.edu)'}

def http(url, accept=None, tries=4, data=None, raw=False):
    for i in range(tries):
        try:
            h = dict(UA)
            if accept: h['Accept'] = accept
            req = urllib.request.Request(url, headers=h, data=data)
            with urllib.request.urlopen(req, timeout=35) as r:
                b = r.read().decode('utf-8', 'replace')
                return b if raw else (json.loads(b) if b.lstrip().startswith('{') else None)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if e.code == 429: time.sleep(8 * (i + 1))
            else: time.sleep(3)
        except Exception as e:
            print('   retry', i, str(e)[:60], flush=True); time.sleep(4)
    return None

# ---------- Step A: canonical 502 ----------
if not load('canonical502.json'):
    recs = []
    for line in open(CANON):
        m = re.match(r'\s*"(\d+)\. \[(\d{4})\] (.*?) \|\| ([0-9].*?)"?,?$', line.strip())
        if m:
            recs.append({'y': int(m.group(2)), 't': m.group(3), 'doi': m.group(4).lower(), 'src': 'openalex'})
    save('canonical502.json', recs)
    print('A: canonical records:', len(recs), flush=True)
else:
    print('A: canonical502 cached', flush=True)

# ---------- Step B: supplementary search (10 concept blocks) ----------
SUP_QUERIES = [
 '"price dispersion" mobile phones markets',
 'mobile phones market information Cambodia',
 'farmer collective action link smallholders markets Kenya',
 'cooperative digital platform interorganizational collaboration',
 'mobile money Uganda coffee farmers marketing',
 'blockchain agri-food supply chain systematic literature review',
 'digital literacy technology adoption agriculture systematic review',
 'record keeping smallholder farmers',
 'information communication technology agricultural marketing developing countries',
 'postharvest losses smallholder farmers marketing developing countries',
]
sup = load('supplement.json', {'queries': [], 'records': []})
sup_by_doi = {r['doi']: r for r in sup['records']}
done_q = {e['q'] for e in sup['queries'] if e['src'] != 'FAILED'}

def s2_search(q, retries=4):
    url = ('https://api.semanticscholar.org/graph/v1/paper/search?limit=50'
           '&fields=title,year,venue,abstract,citationCount,externalIds&query=' + urllib.parse.quote(q))
    for i in range(retries):
        j = http(url, tries=1)
        if j is not None: return j
        time.sleep(8 * (i + 1))
    return None

def cr_search(q, rows=40):
    url = ('https://api.crossref.org/works?rows=%d&select=DOI,title,container-title,issued,abstract'
           % rows) + '&query.bibliographic=' + urllib.parse.quote(q) + '&mailto=review@example.edu'
    j = http(url)
    return (j or {}).get('message', {}).get('items') if j else None

for q in SUP_QUERIES:
    if q in done_q:
        print('B: skip', q[:40], flush=True); continue
    print('B:', q, flush=True)
    n_new, src = 0, None
    d = s2_search(q)
    if d:
        src = 's2'
        for p in d.get('data') or []:
            doi = ((p.get('externalIds') or {}).get('DOI') or '').lower()
            if not doi: continue
            if doi not in sup_by_doi:
                sup_by_doi[doi] = {'doi': doi, 't': p.get('title') or '', 'y': p.get('year'),
                                   'venue': p.get('venue') or '', 'abstract': p.get('abstract') or '',
                                   'c': p.get('citationCount') or 0, 'q': [q]}
                n_new += 1
            else: sup_by_doi[doi]['q'].append(q)
    if not src:
        items = cr_search(q)
        if items:
            src = 'crossref'
            for it in items:
                doi = (it.get('DOI') or '').lower()
                if not doi: continue
                ab = ' '.join(re.sub(r'<[^>]+>', ' ', it.get('abstract') or '').split())
                if doi not in sup_by_doi:
                    sup_by_doi[doi] = {'doi': doi, 't': (it.get('title') or [''])[0],
                                       'y': ((it.get('issued') or {}).get('date-parts') or [[None]])[0][0],
                                       'venue': (it.get('container-title') or [''])[0],
                                       'abstract': ab, 'c': 0, 'q': [q]}
                    n_new += 1
                else: sup_by_doi[doi]['q'].append(q)
    sup['queries'].append({'q': q, 'src': src or 'FAILED', 'new': n_new})
    sup['records'] = list(sup_by_doi.values())
    save('supplement.json', sup)
    print('   ->', src, 'new=', n_new, 'pool=', len(sup_by_doi), flush=True)
    time.sleep(2.5)
print('B: supplement records:', len(sup['records']), flush=True)

# ---------- Step C: merge + dedupe + title screen ----------
if not load('title_screened.json'):
    recs = list(load('canonical502.json'))
    for r in sup['records']:
        if r.get('t'):
            recs.append({'y': r.get('y'), 't': r['t'], 'doi': r['doi'].lower(),
                         'abstract': r.get('abstract') or '', 'venue': r.get('venue') or '',
                         'c': r.get('c') or 0, 'src': 'supplement'})
    by_doi, dup_doi = {}, 0
    for r in recs:
        if r['doi'] in by_doi:
            dup_doi += 1
            if r.get('abstract') and not by_doi[r['doi']].get('abstract'): by_doi[r['doi']] = r
        else: by_doi[r['doi']] = r
    by_title, dup_title = {}, 0
    for r in by_doi.values():
        k = re.sub(r'[^a-z0-9]', '', r['t'].lower())
        if k in by_title:
            dup_title += 1
            if r.get('abstract') and not by_title[k].get('abstract'): by_title[k] = r
        else: by_title[k] = r
    uniq = list(by_title.values())
    incT = re.compile(r'farm|agric|crop|food|market|cooperat|traceab|livestock|rural|smallholder|value chain|e-commerce|agrifood|grain|dairy|coffee|maize|produce', re.I)
    excT = re.compile(r'cancer|patient|clinical|tumou?r|protein|gene |mouse|dose|therapy|breast|covid|virus|vaccine|dental|nursing|diabetes|hypertension|construction|psychiatr|education|student|teacher|school|tourism|hotel|bibliography|annual report|space exploration|mental health', re.I)
    t1 = [r for r in uniq if incT.search(r['t']) and not excT.search(r['t'])]
    save('title_screened.json', t1)
    save('merge_stats.json', {'merged_raw': len(recs), 'dup_doi': dup_doi, 'dup_title': dup_title,
                              'unique': len(uniq), 'title_excluded': len(uniq) - len(t1), 'title_pass': len(t1)})
    print('C: unique', len(uniq), 'title-pass', len(t1), flush=True)
else:
    print('C: title_screened cached', flush=True)

# ---------- Step D: abstracts ----------
title_rec = {r['doi']: r for r in load('title_screened.json')}
abstracts = load('abstracts.json', {})
print('D: need abstracts for', len([d for d in title_rec if d not in abstracts]), flush=True)

todo = [d for d in title_rec if d not in abstracts]
for start in range(0, len(todo), 100):
    chunk = todo[start:start + 100]
    body = json.dumps({'ids': ['DOI:' + d for d in chunk]}).encode()
    j = http('https://api.semanticscholar.org/graph/v1/paper/batch?fields=title,year,abstract',
             accept='application/json', tries=5, data=body)
    got = 0
    if j:
        for doi, p in zip(chunk, j):
            if p and p.get('abstract'):
                abstracts[doi] = {'abstract': p['abstract'], 'src': 's2'}
                got += 1
    save('abstracts.json', abstracts)
    print('D: s2 chunk', start, 'got', got, '/', len(chunk), flush=True)
    time.sleep(4)

# crossref fallback for still-missing (>150 chars only kept later)
missing = [d for d in title_rec if d not in abstracts or len(abstracts[d].get('abstract', '')) <= 150]
print('D: crossref fallback for', len(missing), flush=True)
for i, d in enumerate(missing):
    j = http('https://api.crossref.org/works/' + urllib.parse.quote(d) + '?mailto=review@example.edu')
    if j:
        m = j.get('message', {})
        ab = ' '.join(re.sub(r'<[^>]+>', ' ', m.get('abstract') or '').split())
        if len(ab) > 150:
            abstracts[d] = {'abstract': ab, 'src': 'crossref'}
    if i % 40 == 0:
        save('abstracts.json', abstracts)
        print('D: cr', i, '/', len(missing), 'have', len(abstracts), flush=True)
    time.sleep(1.0)
save('abstracts.json', abstracts)
have = sum(1 for d in title_rec if len(abstracts.get(d, {}).get('abstract', '')) > 150)
print('D: abstracts>150ch:', have, '/', len(title_rec), flush=True)

# ---------- Step E: abstract screen + eligibility ----------
def get_abs(doi, rec=None):
    if rec and rec.get('abstract'): return rec['abstract']
    return abstracts.get(doi, {}).get('abstract', '')

theme = re.compile(r'market information|price (information|dispersion|knowledge|transparency)|market participation|market access|market linkages|collective action|cooperativ|record[- ]?keeping|bookkeep|contract farming|traceab|market information service|e-commerce|digital platform|information asymmetry|mobile phone|market channel|marketing|bargaining|transaction|ict\b|information and communication technolog|digital', re.I)
context = re.compile(r'smallholder|small-scale|small farm|developing countr|sub-saharan|\bafrica\b|uganda|kenya|tanzania|malawi|ethiopia|ghana|rwanda|nigeria|india|bangladesh|cambodia|vietnam|niger\b|mozambique|zambia|zimbabwe|south africa|global south|low-income|rural', re.I)

t1 = load('title_screened.json')
have = [r for r in t1 if len(get_abs(r['doi'], r)) > 150]
noabs = [r for r in t1 if len(get_abs(r['doi'], r)) <= 150]
p_abs = [r for r in have if theme.search(r['t'] + ' ' + get_abs(r['doi'], r)) and context.search(r['t'] + ' ' + get_abs(r['doi'], r))]
p_noabs = [r for r in noabs if theme.search(r['t']) and context.search(r['t'])]
cands = p_abs + p_noabs
stage1 = load('merge_stats.json', {})
stage1.update({'with_abstract': len(have), 'abs_pass': len(p_abs), 'abs_fail': len(have) - len(p_abs),
               'no_abstract': len(noabs), 'noabs_title_pass': len(p_noabs), 'candidates': len(cands)})
save('stage1.json', stage1)
print('E: candidates', len(cands), flush=True)

PREPRINT = re.compile(r'10\.5281/zenodo|10\.2139/ssrn|10\.13140/rg\.|10\.6084/m9\.figshare|10\.22004/ag\.econ', re.I)
TITLE_DOMAIN = re.compile(
  r'market information|price (information|transparency|dispersion|knowledge)|market participation|market access|'
  r'market channel|market linkages|marketing|market intelligence|market constraints|commerciali[sz]ation|'
  r'selling|bargaining|market system|market performance|'
  r'cooperativ|collective|record|farmer producer|member|'
  r'contract|transaction|traceab|qr code|blockchain|e-commerce|digital|ict\b|mobile phone|information asymmetry|'
  r'transparency', re.I)
CONTEXT = re.compile(r'smallholder|small-scale|small farm|farmer|developing|africa|uganda|kenya|tanzania|malawi|ethiopia|ghana|nigeria|india|bangladesh|cambodia|vietnam|zambia|zimbabwe|rwanda|mozambique|niger|global south', re.I)
BAD_TYPE = re.compile(r'\b(protocol|editorial|commentary|slides|presentation|template|erratum|correction|bibliography)\b', re.I)
BAD_TOPIC = re.compile(r'climate|weather|pest|fall armyworm|fertiliz|irrigation|nutrition|diet|health|medical|poultry|dairy cattle breeding|pesticide|antibiotic', re.I)

elig, reasons = [], {}
for r in cands:
    t, a, d = r['t'], get_abs(r['doi'], r), r['doi']
    def rej(k): reasons[k] = reasons.get(k, 0) + 1
    if PREPRINT.search(d): rej('not a peer-reviewed journal article (preprint/repository)'); continue
    if BAD_TYPE.search(t): rej('wrong publication type'); continue
    if not TITLE_DOMAIN.search(t): rej('did not address the focal domains'); continue
    if not CONTEXT.search(t + ' ' + a[:600]): rej('population/context outside scope'); continue
    if BAD_TOPIC.search(t) and not TITLE_DOMAIN.search(t): rej('topic outside scope'); continue
    r['abstract'] = a
    elig.append(r)
print('E: eligible', len(elig), 'excluded', sum(reasons.values()), flush=True)

# full-text rules E1/E2/E3
E1 = re.compile(r'10\.20868/upm\.thesis|10\.9783|10\.1007/978-1-349|10\.4324/978|10\.3920/978|'
                r'10\.2499/capriwp|10\.20944/preprints|10\.1257/rct|10\.2499/p15738coll2|10\.21273/td-|'
                r'10\.2212/spr\.2007\.6:|10\.21955/gatesopenres', re.I)
E3 = re.compile(r'destination marketing|climate change awareness|water use efficiency|fall armyworm|'
                r'pest surveillance|black coffee twig borer|weather information|weather forecast|'
                r'horticultural practices|training challenges|nutrition|misinformation and information asymmetry distort climate|'
                r'digital credit|agricultural credit|digital financial services|financial inclusion|agrifinance|'
                r'civilizational transformation|nine-pillar|youth aspirations and entrepreneurial', re.I)
E5 = re.compile(r'Grow Smart App|AgroMart|AGROCRAFT|Smart Agriculture Assistant|'
                r'Agriculture E-Commerce for Increasing Revenue of Farmers Using Cloud|'
                r'Research on the Operation of Agricultural Products E-Commerce Platform Based on Cloud|'
                r'A Survey on Agricultural E-Commerce Application for Small Scale Farmers with Crop Yield|'
                r'Development of a Web-Based E-Commerce Platform|E-Commerce Platform for Farmers$|'
                r'Scalable Information Systems for Agribusiness|The Impact of E-commerce on the Sales of Agricultural and Sideline', re.I)
E6 = re.compile(r'Digital agriculture in India: Transforming farm economics|'
                r'GNSS-Driven Digital Agriculture|Smart agriculture 5.0|'
                r'systems-oriented framework for wise, equitable|'
                r'ICT-driven agricultural extension and its influence on post-harvest|'
                r'Cost-benefit analysis of ICT investment|'
                r'Digital transformation in smallholder agriculture: A systematic review of ai adoption|'
                r'A systematic review of digital agricultural extension services|'
                r'Digital agricultural extension for smallholder farmers: Innovations|'
                r'Analysis of Current Landscape and Emerging Trends in Digital Agricultural Extension|'
                r'Digital Agriculture as an Inclusive Innovation Pathway|'
                r'Artificial Intelligence and Digital Agriculture for Smallholder Farming|'
                r'Artificial Intelligence and Digital Agricultural Marketing|'
                r'Digital agricultural technologies and sustainable agri-food system transformations|'
                r'The Influence of Mobile Phone-Based Agricultural Information Platforms on Access to Extension|'
                r'Mobile Agricultural Applications as Digital Extension Tools|'
                r'Farmers’ perception and role of mobile phone for maize production|'
                r'Crop Production, Gender Roles and the Use of Mobile Phones and Radios|'
                r'Use of Mobile Phone Applications by Farmers in North West Nigeria|'
                r'Diversified Use of Mobile Phones by the Farmers in Bangladesh|'
                r'MOBILE PHONE: AN INSTRUMENT OF DISSEMINATING REQUISITE|'
                r'Emerging Market of Sub-Saharan Africa and Technology Adoption|'
                r'Incorporation of Telecommunications Technologies into Agricultural Market Information Systems|'
                r'Understanding Crowdsourcing of Agricultural Market Information|'
                r'An assessment of mobile phone-based dissemination of weather and market information|'
                r'Fresh insights: user research towards a market information service|'
                r'Evaluation of Farmers Market Information System to Connect with Some Social Stakeholders|'
                r'Accessibility of Improved Chicken Farming Business Information|'
                r'Use of Mobile Phones for Information Dissemination among Fish Marketers|'
                r'Post-production decisions in agriculture|'
                r'Postharvest losses among smallholder fruit crop farmers|'
                r'Welfare impact of market participation|'
                r'Influences of the Transaction Intention of Farmland Transfer|'
                r'Reducing the buyer-seller information asymmetry in agricultural inputs markets|'
                r'Digital integration to enhance market efficiency and inclusion of smallholder farmers: a proposed model|'
                r'Research on the Mode of E-Commerce Assisting Agricultural Innovation|'
                r'Institutional Factors and Technology Adoption amongst Smallholder Coffee Farmers|'
                r'The Impact of Market Information Asymmetry on Food Prices|'
                r'Modelling Consumer Resistance Towards QR Code-Based Product Verification|'
                r'Enhancing Transparency in Agri-Food Supply Chain by Securing IoT|'
                r'Modeling the blockchain enabled traceability in agriculture supply chain|'
                r'Blockchain-based secured traceability system for the agriculture supply chain of ginger|'
                r'Digital Commerce and Agricultural Marketing: Examining the Role of E-Commerce Platforms', re.I)
E7_DOI = {'10.18174/451420'}

def ft_reason(r):
    t, d, y = r['t'], r['doi'], r.get('y')
    if d in E7_DOI: return 'E7 insufficient metadata to verify eligibility'
    if E1.search(d): return 'E1 not a peer-reviewed journal article (thesis/book chapter/working paper/preprint/report)'
    if y and y < 2000: return 'E2 published before 2000 (predates the mobile/ICT era)'
    if E3.search(t): return 'E3 topic outside the three focal domains'
    if E5.search(t): return 'E5 technical system proposal without empirical user evaluation'
    if E6.search(t): return 'E6 not directly addressing a review objective'
    return None

final, ft_excl = [], []
for r in elig:
    rs = ft_reason(r)
    if rs: ft_excl.append({**r, 'reason': rs})
    else: final.append(r)
from collections import Counter
ft_counts = Counter(e['reason'].split(' ')[0] for e in ft_excl)
save('screening.json', {'stage1': stage1, 'eligibility_reasons': reasons,
                        'eligibility_n': len(elig), 'ft_excluded': dict(ft_counts),
                        'ft_excluded_n': len(ft_excl), 'final_before_verification': len(final)})
save('final_set.json', final)
print('E: FINAL before verification:', len(final), '| ft excl:', dict(ft_counts), flush=True)

# ---------- Step F: reference metadata ----------
refmeta = load('refmeta.json', {})
todo = [r for r in final if r['doi'] not in refmeta]
print('F: refmeta to fetch:', len(todo), flush=True)
for i, r in enumerate(todo):
    d = r['doi']
    j = http('https://api.crossref.org/works/' + urllib.parse.quote(d) + '?mailto=review@example.edu')
    if j is None:
        refmeta[d] = {'status': 'not_found'}
    else:
        m = j.get('message', {})
        authors = [' '.join(x for x in [a.get('given', ''), a.get('family', '')] if x) for a in (m.get('author') or [])]
        refmeta[d] = {'status': 'ok', 'type': m.get('type'), 'title': (m.get('title') or [''])[0],
                      'authors': authors, 'year': ((m.get('issued') or {}).get('date-parts') or [[None]])[0][0],
                      'journal': (m.get('container-title') or [''])[0], 'vol': m.get('volume'),
                      'issue': m.get('issue'), 'pages': m.get('page'), 'publisher': m.get('publisher')}
    if i % 30 == 0:
        save('refmeta.json', refmeta)
        print('F:', i, '/', len(todo), flush=True)
    time.sleep(0.7)
save('refmeta.json', refmeta)

# fill gaps: S2 for not_found / authorless
gaps = [d for d, v in refmeta.items() if v['status'] == 'not_found' or not v.get('authors')]
print('F: gap fill for', len(gaps), flush=True)
for d in gaps:
    j = http('https://api.semanticscholar.org/graph/v1/paper/DOI:' + urllib.parse.quote(d) +
             '?fields=title,year,venue,authors', tries=3)
    if j and j.get('title'):
        rec = next((r for r in final if r['doi'] == d), None)
        claimed = (rec['t'] if rec else '').lower()
        got = j['title'].lower()
        if claimed[:30] and (claimed[:30] in got or got[:30] in claimed):
            refmeta[d] = {'status': 'ok_s2', 'type': 'journal-article', 'title': j['title'],
                          'authors': [a['name'] for a in (j.get('authors') or [])],
                          'year': j.get('year'), 'journal': j.get('venue'),
                          'vol': None, 'issue': None, 'pages': None}
        else:
            refmeta[d] = {'status': 'mismatch', 'title': j['title']}
    time.sleep(3)
save('refmeta.json', refmeta)

# HTML scrape for remaining authorless
auth_missing = [d for d, v in refmeta.items() if v['status'].startswith('ok') and not v.get('authors')]
for d in auth_missing:
    page = http('https://doi.org/' + d, tries=2, raw=True)
    if page:
        aus = re.findall(r'<meta[^>]+name=["\']citation_author["\'][^>]+content=["\']([^"\']+)', page, re.I)
        if not aus:
            aus = re.findall(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']citation_author["\']', page, re.I)
        if aus: refmeta[d]['authors'] = aus; refmeta[d]['status'] = 'ok_html'
    time.sleep(2)
save('refmeta.json', refmeta)

# ---------- Step G: lock final included ----------
EXCLUDE = {}
for d, v in refmeta.items():
    if v['status'] == 'not_found' and 'found_doi' not in v:
        EXCLUDE[d] = 'citation metadata could not be verified'
    elif v['status'] == 'mismatch':
        EXCLUDE[d] = 'DOI resolved to a different article'
    elif not v.get('authors'):
        EXCLUDE[d] = 'author metadata unavailable; citation could not be verified'
included = [r for r in final if r['doi'] not in EXCLUDE]
save('final_included.json', included)
save('verification_excluded.json', EXCLUDE)
print('G: EXCLUDED verification:', len(EXCLUDE), EXCLUDE, flush=True)
print('G: FINAL INCLUDED:', len(included), flush=True)

# summary stats for the manuscript
years = Counter(r.get('y') for r in included)
themes = {'market_information': 0, 'cooperatives_records': 0, 'contracts_transactions': 0, 'digital_platforms': 0, 'traceability': 0}
for r in included:
    t = r['t'].lower()
    if re.search(r'traceab|qr code|blockchain', t): themes['traceability'] += 1
    elif re.search(r'contract|transaction|mobile money', t): themes['contracts_transactions'] += 1
    elif re.search(r'cooperativ|collective|record|member|farmer producer|farmer producer', t): themes['cooperatives_records'] += 1
    elif re.search(r'digital|e-commerce|platform|ict|mobile phone|information|price|market', t): themes['market_information'] += 1
    else: themes['digital_platforms'] += 1
save('summary.json', {'n': len(included), 'years': dict(sorted(years.items(), key=lambda x: (x[0] is None, x[0]))),
                      'themes': themes})
print('G: years:', dict(sorted(years.items(), key=lambda x: (x[0] is None, x[0]))), flush=True)
print('G: themes:', themes, flush=True)
print('PIPELINE DONE', flush=True)
