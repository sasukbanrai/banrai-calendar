// บันทึกการกดรับทราบจากเว็บปฏิทินงาน สสอ.บ้านไร่ ลงชีตแรกของไฟล์ Google Sheet นี้
const PEOPLE = {sso: 'สสอ.บ้านไร่', pattana: 'พัฒนา', nongluck: 'นงลักษณ์', jakrin: 'จักริน', juthamanee: 'จุฑามณี', siwarin: 'ศิวรินทร์', wiwat: 'วิวรรธน์'};

function sheet_() { return SpreadsheetApp.getActiveSpreadsheet().getSheets()[0]; }
function json_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
function safe_(s) { s = String(s || '').slice(0, 200); return /^[=+\-@]/.test(s) ? "'" + s : s; }

function doGet() {
  const rows = sheet_().getDataRange().getValues().slice(1);
  const acks = rows.filter(r => r[1] && r[2]).map(r => ({id: String(r[1]), who: String(r[2]), at: r[0] instanceof Date ? r[0].toISOString() : String(r[0])}));
  return json_({ok: true, acks: acks});
}

function doPost(e) {
  let p = {};
  try { p = JSON.parse(e.postData.contents); } catch (err) {}
  const id = String(p.id || ''), who = String(p.who || '');
  if (!/^t\d{8}-\d+$/.test(id) || !PEOPLE[who]) return json_({ok: false});
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const sh = sheet_();
    const dup = sh.getDataRange().getValues().some(r => String(r[1]) === id && String(r[2]) === who);
    if (!dup) sh.appendRow([new Date(), id, who, PEOPLE[who], safe_(p.date).slice(0, 10), safe_(p.title)]);
  } finally { lock.releaseLock(); }
  return json_({ok: true});
}
