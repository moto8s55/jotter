// Date stamps and mailto: links for jotter notes.
// A Note is { id: string, startedAt: number (ms), text: string }.

const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const pad = (n) => String(n).padStart(2, '0');

/** "2026.12.11 Fri 18:29" in the device's local time. */
export function formatStamp(ms) {
  const d = new Date(ms);
  return `${d.getFullYear()}.${pad(d.getMonth() + 1)}.${pad(d.getDate())} ${DAYS[d.getDay()]} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

// encodeURIComponent, not URLSearchParams: the latter turns spaces into "+",
// which mail apps would show literally and confuse with a typed "+".
// encodeURIComponent throws on a lone surrogate (half an emoji); swap those for U+FFFD.
const wellFormed = (s) =>
  s.toWellFormed ? s.toWellFormed() : s.replace(/[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/g, '\uFFFD');

function mailto(to, subject, body) {
  return `mailto:${to}?subject=${encodeURIComponent(wellFormed(subject))}&body=${encodeURIComponent(wellFormed(body))}`;
}

function noteBody(note) {
  return `${formatStamp(note.startedAt)}\n\n${note.text}`;
}

/** Mail link for one note: subject "ジョッター <stamp>", body = stamp + blank line + text. */
export function buildMailto(to, note) {
  return mailto(to, `ジョッター ${formatStamp(note.startedAt)}`, noteBody(note));
}

/** Mail link carrying every note (already ordered newest first) as a backup. */
export function buildBackupMailto(to, notes) {
  return mailto(to, `ジョッター 全件 (${notes.length})`, notes.map(noteBody).join('\n\n――――\n\n'));
}
