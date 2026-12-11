// Jotter screen: one sheet to type on, swipe left to file it, long-press a
// metal corner to mail it to yourself, and an archive to reread or discard.
import { formatStamp, buildMailto, buildBackupMailto } from './lib/format.js';
import { createStore } from './lib/store.js';

const $ = (id) => document.getElementById(id);
const els = {
  stage: $('stage'), sheet: $('sheet'), stamp: $('stamp'), text: $('text'),
  setup: $('setup'), addr: $('addr'), addrError: $('addr-error'), setupSave: $('setup-save'),
  archive: $('archive'), list: $('list'), empty: $('empty'), discard: $('discard'), backup: $('backup'),
  selectToggle: $('select-toggle'), detail: $('detail'), detailStamp: $('detail-stamp'), detailText: $('detail-text'),
  toast: $('toast'), nostore: $('nostore'),
};

function safeLocalStorage() {
  try { const s = window.localStorage; s.getItem('jotter.probe'); return s; } catch { return null; }
}
const store = createStore(safeLocalStorage());

/* ---------- fit the 390x844 stage to the screen ---------- */
function fit() {
  const s = Math.min(window.innerWidth / 390, window.innerHeight / 844);
  document.documentElement.style.setProperty('--s', String(s));
}
window.addEventListener('resize', fit);
fit();

/* ---------- small helpers ---------- */
let toastTimer = 0;
function toast(msg) {
  els.toast.textContent = msg;
  els.toast.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => els.toast.classList.remove('show'), 1600);
}

// An <a> click is what iOS reliably hands to the Mail app.
function openMail(url) {
  const a = document.createElement('a');
  a.href = url;
  a.style.display = 'none';
  document.body.appendChild(a);
  a.click();
  a.remove();
}

function refreshStorageNotice() { els.nostore.hidden = store.available; }

/* ---------- the sheet ---------- */
let draft = { startedAt: null, text: '' };

function renderStamp() { els.stamp.textContent = draft.startedAt ? formatStamp(draft.startedAt) : ''; }

els.text.addEventListener('input', () => {
  draft = store.updateDraft(els.text.value, Date.now());
  renderStamp();
  refreshStorageNotice();
});

function freshSheet() {
  els.text.value = '';
  draft = store.updateDraft('', Date.now());
  renderStamp();
}

function fileSheet() {
  const text = els.text.value;
  const stamp = els.stamp.textContent;
  const saved = store.archiveDraft();
  refreshStorageNotice();
  if (!saved) { freshSheet(); return; }
  // paper flies off to the left; a blank one is already underneath
  const fly = document.createElement('div');
  fly.className = 'flying';
  fly.innerHTML = '<div class="f-stamp"></div><div class="f-text"></div>';
  fly.querySelector('.f-stamp').textContent = stamp;
  fly.querySelector('.f-text').textContent = text;
  els.stage.appendChild(fly);
  freshSheet();
  requestAnimationFrame(() => {
    fly.style.transform = 'translateX(-460px) rotate(-9deg)';
    fly.style.opacity = '0.9';
  });
  setTimeout(() => fly.remove(), 380);
  toast('保存しました');
}

/* swipe left on the paper: a quick flick (< 400 ms), at least 80 px left,
   no steeper than ~35 degrees. Touch is judged from touchstart/touchend:
   with the keyboard up iOS cancels the pointer to pan the page, but the
   touchend still arrives with where the finger lifted. */
let swipe = null;
function swipeStart(x, y, t) { swipe = { x, y, t }; }
function swipeEnd(x, y, t) {
  if (!swipe) return;
  const s = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--s')) || 1;
  const dx = (x - swipe.x) / s;
  const dy = (y - swipe.y) / s;
  const quick = t - swipe.t < 400;   // a hold before dragging means selecting text
  window.__jotterLog?.(`swipe? dx${Math.round(dx)} dy${Math.round(dy)} dt${Math.round(t - swipe.t)} quick=${quick} overlay=${overlayOpen()}`);
  swipe = null;
  if (quick && dx <= -80 && Math.abs(dy) <= Math.abs(dx) * 0.7 && !overlayOpen()) {
    els.text.blur();
    fileSheet();
  }
}
els.sheet.addEventListener('touchstart', (e) => {
  if (e.touches.length !== 1) { swipe = null; return; }
  const p = e.touches[0];
  swipeStart(p.clientX, p.clientY, e.timeStamp);
}, { passive: true });
window.addEventListener('touchend', (e) => {
  const p = e.changedTouches[0];
  if (p) swipeEnd(p.clientX, p.clientY, e.timeStamp);
});
window.addEventListener('touchcancel', () => { swipe = null; });
// mouse / pen (and iPhone Mirroring click-drag)
els.sheet.addEventListener('pointerdown', (e) => {
  if (e.pointerType !== 'touch') swipeStart(e.clientX, e.clientY, e.timeStamp);
});
window.addEventListener('pointerup', (e) => {
  if (e.pointerType !== 'touch') swipeEnd(e.clientX, e.clientY, e.timeStamp);
});

/* ---------- long-press a metal corner to mail ---------- */
function currentNote() {
  return { id: 'sheet', startedAt: draft.startedAt ?? Date.now(), text: els.text.value };
}

function mailNote(note) {
  const to = store.getAddress();
  if (!to) { openSetup(); return; }
  openMail(buildMailto(to, note));
}

// The ring fills while the finger is down; the mail opens when it lifts.
// iOS only lets a page hand off to Mail from a touch-end gesture, so the
// hand-off happens in pointerup, never from the timer.
for (const btn of document.querySelectorAll('.corner')) {
  let press = null;   // { x, y, armed }
  let timer = 0;
  const reset = () => { clearTimeout(timer); btn.classList.remove('pressing'); press = null; };
  btn.addEventListener('pointerdown', (e) => {
    e.preventDefault();
    press = { x: e.clientX, y: e.clientY, armed: false };
    btn.classList.add('pressing');
    timer = setTimeout(() => { if (press) press.armed = true; }, 600);
  });
  btn.addEventListener('pointermove', (e) => {
    if (press && Math.hypot(e.clientX - press.x, e.clientY - press.y) > 10) reset();
  });
  btn.addEventListener('pointerup', () => {
    const fire = press && press.armed;
    reset();
    if (!fire) return;
    if (els.text.value.trim() === '') { toast('紙が白紙です'); return; }
    mailNote(currentNote());
  });
  btn.addEventListener('pointerleave', reset);
  btn.addEventListener('pointercancel', reset);
  btn.addEventListener('contextmenu', (e) => e.preventDefault());
}

/* ---------- address setup ---------- */
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
let afterSetup = null;

function openSetup(then) {
  afterSetup = then || null;
  const cur = store.getAddress();
  els.addr.value = cur || '';
  els.setupSave.textContent = cur ? '保存する' : 'はじめる';
  els.addrError.hidden = true;
  els.archive.hidden = true;
  els.setup.hidden = false;
}

els.setupSave.addEventListener('click', () => {
  const v = els.addr.value.trim();
  if (!EMAIL.test(v)) { els.addrError.hidden = false; return; }
  store.setAddress(v);
  refreshStorageNotice();
  els.setup.hidden = true;
  const next = afterSetup; afterSetup = null;
  if (next) next();
});

/* ---------- archive ---------- */
let selecting = false;
const picked = new Set();

function overlayOpen() { return !els.archive.hidden || !els.detail.hidden || !els.setup.hidden; }

function renderList() {
  const notes = store.list();
  els.list.replaceChildren();
  for (const n of notes) {
    const li = document.createElement('li');
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'note' + (picked.has(n.id) ? ' picked' : '');
    if (selecting) {
      const dot = document.createElement('span');
      dot.className = 'dot';
      dot.setAttribute('aria-hidden', 'true');
      b.appendChild(dot);
      b.setAttribute('aria-pressed', String(picked.has(n.id)));
    }
    const body = document.createElement('span');
    body.className = 'body';
    const date = document.createElement('span'); date.className = 'date'; date.textContent = formatStamp(n.startedAt);
    const line = document.createElement('span'); line.className = 'line'; line.textContent = n.text.trim();
    body.append(date, line);
    b.appendChild(body);
    b.addEventListener('click', () => {
      if (selecting) {
        picked.has(n.id) ? picked.delete(n.id) : picked.add(n.id);
        renderList();
      } else {
        openDetail(n);
      }
    });
    li.appendChild(b);
    els.list.appendChild(li);
  }
  els.empty.hidden = notes.length > 0;
  els.selectToggle.textContent = selecting ? '完了' : '選ぶ';
  els.discard.hidden = !selecting;
  els.backup.hidden = selecting;
  els.discard.disabled = picked.size === 0;
  els.discard.textContent = `選んだ${picked.size}枚を捨てる`;
}

function openArchive() {
  selecting = false; picked.clear();
  els.text.blur();
  renderList();
  els.archive.hidden = false;
}

$('open-archive').addEventListener('click', openArchive);
$('close-archive').addEventListener('click', () => { els.archive.hidden = true; });
$('change-addr').addEventListener('click', () => openSetup(openArchive));
els.selectToggle.addEventListener('click', () => { selecting = !selecting; picked.clear(); renderList(); });

els.discard.addEventListener('click', () => {
  if (picked.size === 0) return;
  if (!window.confirm(`${picked.size}枚の紙を捨てます。元に戻せません。よろしいですか？`)) return;
  store.remove([...picked]);
  picked.clear(); selecting = false;
  renderList();
  toast('捨てました');
});

els.backup.addEventListener('click', () => {
  const notes = store.list();
  if (notes.length === 0) { toast('送る紙がありません'); return; }
  const to = store.getAddress();
  if (!to) { openSetup(openArchive); return; }
  openMail(buildBackupMailto(to, notes));
});

let detailNote = null;
function openDetail(n) {
  detailNote = n;
  els.detailStamp.textContent = formatStamp(n.startedAt);
  els.detailText.textContent = n.text;
  els.detail.hidden = false;
}
$('detail-close').addEventListener('click', () => { els.detail.hidden = true; detailNote = null; });
$('detail-mail').addEventListener('click', () => { if (detailNote) mailNote(detailNote); });

/* ---------- launch ---------- */
store.recoverDraft();
freshSheet();
refreshStorageNotice();
if (!store.getAddress()) openSetup();

/* ---------- offline: cache the app so it opens without a network ---------- */
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('./sw.js').catch(() => {});
}

/* ---------- diagnostics: open with ?debug to see touch events and swipe decisions ---------- */
if (new URLSearchParams(location.search).has('debug')) {
  const box = document.createElement('pre');
  box.style.cssText = 'position:fixed;left:0;right:0;bottom:0;max-height:38vh;overflow:auto;margin:0;padding:6px;' +
    'background:rgba(0,0,0,.85);color:#9f9;font:11px/1.35 ui-monospace,monospace;z-index:99;pointer-events:none;white-space:pre-wrap';
  document.body.appendChild(box);
  const lines = [];
  const log = (s) => { lines.push(s); if (lines.length > 30) lines.shift(); box.textContent = lines.join('\n'); };
  window.__jotterLog = log;
  let t0 = 0;
  for (const type of ['pointerdown', 'pointerup', 'pointercancel', 'touchstart', 'touchend', 'touchcancel', 'focusin', 'focusout']) {
    window.addEventListener(type, (e) => {
      if (type === 'pointerdown') t0 = e.timeStamp;
      const tgt = e.target.id || e.target.className || e.target.tagName;
      const xy = e.clientX != null ? ` x${Math.round(e.clientX)} y${Math.round(e.clientY)}` : '';
      log(`${Math.round(e.timeStamp - t0)}ms ${type} ${tgt}${xy} vv${Math.round(window.visualViewport?.offsetTop ?? 0)}/${Math.round(window.scrollY)}`);
    }, true);
  }
  log('debug on — write, then swipe');
}
