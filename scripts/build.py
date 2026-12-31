"""สร้างข้อมูลปฏิทินงานตามหนังสือ สสอ.บ้านไร่ จากไฟล์ส่งออกตารางบันทึกงาน (หนึ่ง JSON ต่อบรรทัด)
ใช้: python scripts/build.py <ไฟล์ส่งออก>
ได้: data.json และ ics/<คน>.ics (ตัดรหัสเข้าประชุมออกเสมอ)"""
import json, re, sys, datetime as dt, pathlib
HERE = pathlib.Path(__file__).resolve().parent.parent
TZ = dt.timezone(dt.timedelta(hours=7))
PEOPLE = [  # คีย์, ชื่อที่ใช้ค้นหา, ชื่อแสดง
    ('sso', 'สสอ.บ้านไร่', 'สสอ.บ้านไร่'), ('pattana', 'พัฒนา', 'พัฒนา'),
    ('nongluck', 'นงลักษณ์', 'นงลักษณ์'), ('jakrin', 'จักริน', 'จักริน'),
    ('juthamanee', 'จุฑามณี', 'จุฑามณี'), ('siwarin', 'ศิวรินทร์', 'ศิวรินทร์'),
    ('wiwat', 'วิวรรธน์', 'วิวรรธน์')]
FULL = {k: f for k, _, f in PEOPLE}
SECRET = re.compile(r'(Password|Passcode|passcode|password|รหัสผ่าน|รหัส)\s*[:：]?\s*[0-9A-Za-z]{3,}')

def owners(t):
    ow = t.get('owners')
    if isinstance(ow, list) and ow:
        o = [k for k, n, f in PEOPLE if n in ow or k in ow or f in ow]
        if o: return o
    title, note = t.get('title') or '', t.get('note') or ''
    seg = title.rsplit('—', 1)[1] if '—' in title else ''
    o = [k for k, n, _ in PEOPLE if n in seg or (k == 'sso' and 'สสอ.' in seg)]
    if not o:
        o = [k for k, n, _ in PEOPLE if any(x in note for x in ('มอบ'+n, 'มอบคุณ'+n, 'ผู้แทน ('+n, 'ผู้แทน (คุณ'+n))]
    return o or ['pattana']

def clean(s): return (s.rsplit('—', 1)[0] if '—' in s else s).strip()
def letters(n):
    m = re.search(r'หนังสือรับ\s*([\d ,]+)', n or ''); return m.group(1).strip(' ,') if m else ''
PERSON = re.compile(r'(?<![ก-๙])(นางสาว|นาง|นาย|น\.ส\.)(?!แพทย์|อำเภอ|กเทศ|กอบต|ก\s|ทหาร)[ก-๙]+(\s+[ก-๙]+)?')
PHONE = re.compile(r'0(?:[\s-]?\d){8,9}(\s*ต่อ\s*\d+)?')
EMAIL = re.compile(r'[\w.+-]+@[\w-]+(\.[\w-]+)+')

def sanitize(n):
    # ลิงก์เปิดสาธารณะ: ตัดรหัสเข้าประชุม ชื่อบุคคลภายนอก เบอร์โทร และอีเมลออก
    n = SECRET.sub(lambda m: m.group(1) + ' ดูในหนังสือ', n or '')
    n = PERSON.sub('(ชื่อดูในหนังสือ)', n)
    n = PHONE.sub('(เบอร์ดูในหนังสือ)', n)
    n = EMAIL.sub('(อีเมลดูในหนังสือ)', n)
    n = re.sub(r'คุณ(?=นงลักษณ์|ศิวรินทร์)', '', n)  # ไม่ใช้คำว่า "คุณ" นำหน้าชื่อเจ้าหน้าที่
    n = ' · '.join(p for p in n.split(' · ') if 'แชท' not in p)  # ตัดหมายเหตุภายใน
    return re.sub(r'^\s*หนังสือรับ\s*[\d ,]+\s*·?\s*', '', n).strip(' ·')

def load(path):
    rows = []
    for line in open(path, encoding='utf8'):
        i = line.find('{')
        if i < 0: continue
        try: rows.append(json.loads(line[i:]))
        except Exception: pass
    items = []
    for r in rows:
        t = r.get('data', {})
        if not t.get('date') or ('หนังสือรับ' not in (t.get('note') or '') + (t.get('title') or '') and not t.get('owners')): continue
        items.append({'id': r['id'], 'date': t['date'], 'time': t.get('time') or '', 'title': sanitize(clean(t.get('title') or '')),
                      'who': owners(t), 'rec': letters(t.get('note')), 'note': sanitize(t.get('note')),
                      'done': t.get('status') == 'done'})
    items.sort(key=lambda x: (x['date'], x['time'] or '99:99'))
    return items

def esc(s): return s.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')
def fold(line):
    out, cur, n = [], '', 0
    for ch in line:
        b = len(ch.encode('utf8'))
        if n + b > (75 if not out else 74): out.append(cur); cur, n = '', 0
        cur += ch; n += b
    out.append(cur); return '\r\n '.join(out)

def ics(items, calname, stamp):
    L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//SSO Banrai//Letters calendar//TH', 'CALSCALE:GREGORIAN',
         'METHOD:PUBLISH', 'X-WR-CALNAME:' + esc(calname), 'X-WR-TIMEZONE:Asia/Bangkok',
         'REFRESH-INTERVAL;VALUE=DURATION:PT6H', 'X-PUBLISHED-TTL:PT6H']
    for t in items:
        d = dt.date.fromisoformat(t['date']); who = ' + '.join(FULL[k] for k in t['who'])
        desc = (t['note'] + '\n' if t['note'] else '') + ('หนังสือรับ ' + t['rec'] + '\n' if t['rec'] else '') + 'ผู้รับผิดชอบ: ' + who + '\nรายละเอียดเต็มดูในหนังสือ e-Office'
        L += ['BEGIN:VEVENT', 'UID:' + t['id'] + '@ssobanrai.uthai', 'DTSTAMP:' + stamp,
              'SUMMARY:' + esc('[' + who + '] ' + t['title']), 'DESCRIPTION:' + esc(desc)]
        if t['time']:
            h, m = map(int, t['time'].split(':'))
            s = dt.datetime(d.year, d.month, d.day, h, m) - dt.timedelta(hours=7)
            mm = re.search(r'(\d{1,2})[.:](\d{2})\s*[–-]\s*(\d{1,2})[.:](\d{2})', t['note'])
            e = dt.datetime(d.year, d.month, d.day, int(mm.group(3)), int(mm.group(4))) - dt.timedelta(hours=7) if mm else s + dt.timedelta(hours=1)
            if e <= s: e = s + dt.timedelta(hours=1)
            L += ['DTSTART:' + s.strftime('%Y%m%dT%H%M%SZ'), 'DTEND:' + e.strftime('%Y%m%dT%H%M%SZ')]
            alarms = [('-P1D', 'พรุ่งนี้: '), ('-PT1H', 'อีก 1 ชั่วโมง: ')]
        else:
            L += ['DTSTART;VALUE=DATE:' + d.strftime('%Y%m%d'), 'DTEND;VALUE=DATE:' + (d + dt.timedelta(days=1)).strftime('%Y%m%d'), 'TRANSP:TRANSPARENT']
            alarms = [('-PT16H', 'พรุ่งนี้: '), ('PT8H', 'วันนี้: ')]
        for trig, pre in alarms:
            L += ['BEGIN:VALARM', 'ACTION:DISPLAY', 'TRIGGER:' + trig, 'DESCRIPTION:' + esc(pre + t['title']), 'END:VALARM']
        L.append('END:VEVENT')
    L.append('END:VCALENDAR')
    return '\r\n'.join(fold(x) for x in L) + '\r\n'

if __name__ == '__main__':
    items = load(sys.argv[1])
    now = dt.datetime.now(TZ)
    m = re.search(r"const APPV='([^']+)'", (HERE / 'index.html').read_text(encoding='utf8'))
    json.dump({'updated': now.strftime('%Y-%m-%dT%H:%M'), 'appv': m.group(1) if m else '', 'items': items},
              open(HERE / 'data.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    stamp = now.astimezone(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    feed = [t for t in items if not t['done']]
    (HERE / 'ics').mkdir(exist_ok=True)
    for k, _, f in PEOPLE:
        open(HERE / 'ics' / (k + '.ics'), 'w', encoding='utf8', newline='').write(ics([t for t in feed if k in t['who']], 'งานตามหนังสือ สสอ.บ้านไร่ — ' + f, stamp))
    open(HERE / 'ics' / 'all.ics', 'w', encoding='utf8', newline='').write(ics(feed, 'งานตามหนังสือ สสอ.บ้านไร่ (ทุกคน)', stamp))
    print(len(items), 'งาน', {k: sum(k in t['who'] for t in feed) for k, _, _ in PEOPLE})
