// เว็บปฏิทินงาน สสอ.บ้านไร่
// ชีตแรก: บันทึกการกดรับทราบ · ชีต "งานเพิ่มเอง": งานอื่น ๆ ที่เจ้าหน้าที่เพิ่มเองจากหน้าเว็บ (สร้างให้เองเมื่อมีงานแรก)
const PEOPLE = {sso: 'สสอ.บ้านไร่', pattana: 'พัฒนา', nongluck: 'นงลักษณ์', jakrin: 'จักริน', juthamanee: 'จุฑามณี', siwarin: 'ศิวรินทร์', wiwat: 'วิวรรธน์'};
const EXTRA = 'งานเพิ่มเอง';
const EXTRA_HEAD = ['รหัสงาน', 'เพิ่มเมื่อ', 'วันที่งาน', 'เวลา', 'ชื่องาน', 'รายละเอียด', 'รหัสผู้รับผิดชอบ', 'ผู้รับผิดชอบ', 'รหัสผู้เพิ่ม', 'ผู้เพิ่ม', 'สถานะ', 'แก้ไขล่าสุด', 'แก้ไขโดย'];
const ACK_ID = /^(t\d{8}-\d+|u\d{13}-[a-z0-9]{2,6})$/;
const EXTRA_ID = /^u\d{13}-[a-z0-9]{2,6}$/;

function ss_() { return SpreadsheetApp.getActiveSpreadsheet(); }
function sheet_() { return ss_().getSheets()[0]; }
function extra_(create) {
  let sh = ss_().getSheetByName(EXTRA);
  if (!sh && create) {
    sh = ss_().insertSheet(EXTRA, ss_().getSheets().length);
    sh.getRange('C:D').setNumberFormat('@');
    sh.appendRow(EXTRA_HEAD);
    sh.setFrozenRows(1);
  }
  return sh;
}
function json_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
function safe_(s, n) { s = String(s || '').replace(/[\r\n\t]+/g, ' ').trim().slice(0, n || 200); return /^[=+\-@]/.test(s) ? "'" + s : s; }
function txt_(v) { return String(v == null ? '' : v).replace(/^'/, ''); }
function isDate_(v) { return !!v && typeof v === 'object' && typeof v.getTime === 'function' && !isNaN(v.getTime()); }
function iso_(v) { return isDate_(v) ? new Date(v.getTime()).toISOString() : String(v || ''); }
function ymd_(v) { return isDate_(v) ? Utilities.formatDate(v, ss_().getSpreadsheetTimeZone(), 'yyyy-MM-dd') : txt_(v).slice(0, 10); }
function hm_(v) { return isDate_(v) ? Utilities.formatDate(v, ss_().getSpreadsheetTimeZone(), 'HH:mm') : txt_(v).slice(0, 5); }

function doGet() {
  const rows = sheet_().getDataRange().getValues().slice(1);
  const acks = rows.filter(r => r[1] && r[2]).map(r => ({id: String(r[1]), who: String(r[2]), at: iso_(r[0])}));
  const extras = [];
  const sh = extra_(false);
  if (sh) sh.getDataRange().getValues().slice(1).forEach(r => {
    if (!r[0] || String(r[10]) === 'ลบ') return;
    extras.push({id: String(r[0]), at: iso_(r[1]), date: ymd_(r[2]), time: hm_(r[3]), title: txt_(r[4]), note: txt_(r[5]), who: String(r[6]), by: String(r[8]), done: String(r[10]) === 'เสร็จแล้ว'});
  });
  return json_({ok: true, v: 2, acks: acks, extras: extras});
}

function doPost(e) {
  let p = {};
  try { p = JSON.parse(e.postData.contents); } catch (err) {}
  const act = String(p.action || 'ack');
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    if (act === 'ack') return ack_(p);
    if (act === 'add') return add_(p);
    if (act === 'done' || act === 'undo' || act === 'del') return mark_(p, act);
    return json_({ok: false});
  } finally { lock.releaseLock(); }
}

function ack_(p) {
  const id = String(p.id || ''), who = String(p.who || '');
  if (!ACK_ID.test(id) || !PEOPLE[who]) return json_({ok: false});
  const sh = sheet_();
  const dup = sh.getDataRange().getValues().some(r => String(r[1]) === id && String(r[2]) === who);
  if (!dup) sh.appendRow([new Date(), id, who, PEOPLE[who], safe_(p.date, 10), safe_(p.title)]);
  return json_({ok: true});
}

function add_(p) {
  const id = String(p.id || ''), who = String(p.who || ''), by = String(p.by || '');
  const date = String(p.date || ''), time = String(p.time || ''), title = safe_(p.title, 150);
  if (!EXTRA_ID.test(id) || !PEOPLE[who] || !PEOPLE[by] || !/^\d{4}-\d\d-\d\d$/.test(date) || !/^(\d\d:\d\d)?$/.test(time) || !title) return json_({ok: false});
  const sh = extra_(true);
  const ids = sh.getRange(1, 1, sh.getLastRow(), 1).getValues();
  if (ids.some(r => String(r[0]) === id)) return json_({ok: true});
  sh.appendRow([id, new Date(), date, time, title, safe_(p.note, 300), who, PEOPLE[who], by, PEOPLE[by], 'ยังไม่เสร็จ', new Date(), PEOPLE[by]]);
  return json_({ok: true});
}

function mark_(p, act) {
  const id = String(p.id || ''), by = String(p.by || '');
  if (!EXTRA_ID.test(id) || !PEOPLE[by]) return json_({ok: false});
  const sh = extra_(false);
  if (!sh) return json_({ok: false});
  const ids = sh.getRange(1, 1, sh.getLastRow(), 1).getValues();
  for (let i = 1; i < ids.length; i++) {
    if (String(ids[i][0]) !== id) continue;
    const st = act === 'done' ? 'เสร็จแล้ว' : act === 'del' ? 'ลบ' : 'ยังไม่เสร็จ';
    sh.getRange(i + 1, 11, 1, 3).setValues([[st, new Date(), PEOPLE[by]]]);
    return json_({ok: true});
  }
  return json_({ok: false});
}
