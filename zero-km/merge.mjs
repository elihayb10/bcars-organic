// שומר הסף של הבמות: ענף הכנה אף פעם לא מעלה במה לאתר, וענף אישור רק מדליק במה שכבר הוכנה.
// claude/zero-prep-<id>     → הבמה <id> נכנסת ל-main עם ok=false, גם אם נכתב אחרת. במה מאושרת לא משתנה.
// claude/zero-color-<id>    → צבע נוסף לדגם שכבר אושר: עולה מיד (אליחי, 29.12.2026), רק אם הכול חוץ מהצבע והתמונות זהה לבמה המאושרת.
// claude/zero-approve-<id>  → ok=true לבמה <id> שכבר ב-main. שום קובץ אחר לא נלקח מהענף.
import { execFileSync as x } from 'node:child_process';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
const m = /^claude\/zero-(prep|approve|color)-([a-z0-9-]{3,80})$/.exec(process.env.LINE_REF || '');
if (!m) throw new Error('שם ענף לא מוכר');
const [, kind, id] = m, F = 'zero-km/stages.json';
const main = JSON.parse(readFileSync(F, 'utf8'));
const at = main.stages.findIndex(s => s.id === id);
if (kind === 'approve') {
  if (at < 0) throw new Error('אין במה כזאת ב-main: ' + id);
  main.stages[at].ok = true;
} else {
  if (at >= 0 && main.stages[at].ok === true) throw new Error('הבמה כבר מאושרת, לא משנים אותה: ' + id);
  const show = p => x('git', ['show', `origin/${process.env.LINE_REF}:${p}`], { maxBuffer: 2e7 });
  const s = JSON.parse(show(F)).stages.find(s => s.id === id);
  if (!s || s.views?.length !== 4) throw new Error('הבמה חסרה או לא שלמה בענף');
  s.ok = false;
  if (kind === 'color') {
    // אותו דגם, אותם נתונים, אותן נקודות. שונה רק: מזהה, צבע, תמונות וטקסט חלופי
    const bare = q => JSON.stringify({ ...q, id: 0, ok: 0, ver: 0, color: 0, cover: 0, views: q.views.map(v => ({ ...v, img: 0, alt: 0 })) }, (k, v) => v && typeof v === 'object' && !Array.isArray(v) ? Object.fromEntries(Object.entries(v).sort()) : v);
    if (!main.stages.some(q => q.ok === true && q.color !== s.color && bare(q) === bare(s))) throw new Error('אין במה מאושרת זהה לדגם הזה. דגם חדש עובר דרך אישור: ' + id);
    if (!/^[א-ת ]{2,30}$/.test(s.color || '')) throw new Error('צבע לא תקין');
    s.ok = true;
  }
  s.ver = at >= 0 ? (main.stages[at].ver || 1) + 1 : 1;
  mkdirSync('zero-km/' + id, { recursive: true });
  for (const v of s.views) {
    if (!new RegExp(`^${id}/(q1|side|q2|rear)\\.webp$`).test(v.img)) throw new Error('שם תמונה לא תקין: ' + v.img);
    const b = show('zero-km/' + v.img);
    if (b.length > 600000 || b.toString('latin1', 8, 12) !== 'WEBP') throw new Error('תמונה לא תקינה: ' + v.img);
    writeFileSync('zero-km/' + v.img, b);
  }
  if (s.cover !== `${id}/cover.webp`) throw new Error('חסרה תמונת שער (cover)');
  const c = show('zero-km/' + s.cover);
  if (c.length > 600000 || c.toString('latin1', 8, 12) !== 'WEBP') throw new Error('תמונת שער לא תקינה');
  writeFileSync('zero-km/' + s.cover, c);
  writeFileSync(`zero-km/${id}/preview.jpg`, show(`zero-km/${id}/preview.jpg`));
  if (at >= 0) main.stages[at] = s; else main.stages.push(s);
}
writeFileSync(F, JSON.stringify(main, null, 1) + '\n');
console.log(kind, id);
