#!/usr/bin/env python3
"""Liga reytingini ilova uchun tayyorlaydi.
Ishlatish:
  python3 sync.py scores KEY VERSION OFFSET PARTS.txt
     PARTS.txt = read_artifact qismlari (OFFSET dan boshlab) birlashtirilgan matn.
     Faqat ballar (custom'siz) KEY.json ga yoziladi, meta.json yangilanadi.
  python3 sync.py full KEY VERSION page.html
     Butun sahifadan ham ballar, ham KEY_custom.json (personaj rasmlari) yoziladi.
"""
import json, re, sys, hashlib, os

OPEN = '<script type="application/json" id="data">'

def load_meta():
    try: return json.load(open('meta.json'))
    except Exception: return {}

def known_custom(key):
    try:
        c = json.load(open(key + '_custom.json'))
        return set(c.keys()) if isinstance(c, dict) else {x.get('id') for x in c}
    except Exception: return set()

def write_scores(key, d, version, offset=None):
    d = dict(d); d.pop('custom', None)
    known = known_custom(key)
    dropped = []
    for s in d.get('students', []):
        c = s.get('char')
        if c and str(c).startswith('cu') and c not in known:
            dropped.append((s.get('name'), c)); s.pop('char')
    with open(key + '.json', 'w') as f: json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
    m = load_meta(); e = m.setdefault(key, {})
    e['version'] = version; e['updatedAt'] = d.get('updatedAt')
    if offset: e['offset'] = int(offset)
    with open('meta.json', 'w') as f: json.dump(m, f, ensure_ascii=False, indent=1)
    print(key, 'students', len(d['students']), 'events', len(d['events']), 'updatedAt', d.get('updatedAt'))
    if dropped: print('DIQQAT: yangi personaj rasmi repoda yo\'q (full rejimda yangilang):', dropped)

def scores_from_parts(txt):
    i = txt.find(OPEN)
    if i < 0: raise SystemExit('XATO: data skripti topilmadi (offset siljigan)')
    body = txt[i + len(OPEN):]
    j = re.search(r',\s*"custom"\s*:\s*\{', body)
    if j:
        head = body[:j.start()] + '}'
    else:
        k = body.find('</script>')
        if k < 0: raise SystemExit('XATO: custom ham, </script> ham topilmadi - ko\'proq qism o\'qing')
        head = body[:k]
    head = head.replace('<\\/', '</')
    d = json.loads(head)
    assert 'students' in d and 'events' in d, 'students/events yo\'q - custom ulardan oldin turibdi'
    return d

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'scores':
        key, ver, off, path = sys.argv[2:6]
        write_scores(key, scores_from_parts(open(path, encoding='utf-8').read()), ver, off)
    elif mode == 'full':
        key, ver, path = sys.argv[2:5]
        t = open(path, encoding='utf-8').read()
        a = t.index(OPEN) + len(OPEN); z = t.index('</script>', a)
        d = json.loads(t[a:z].replace('<\\/', '</'))
        cu = d.get('custom', {})
        s = json.dumps(cu, ensure_ascii=False, separators=(',', ':'))
        with open(key + '_custom.json', 'w') as f: f.write(s)
        m = load_meta(); m.setdefault(key, {})['custom'] = hashlib.sha1(s.encode()).hexdigest()[:12]
        with open('meta.json', 'w') as f: json.dump(m, f, ensure_ascii=False, indent=1)
        write_scores(key, d, ver)
