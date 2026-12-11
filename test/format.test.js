import { test } from 'node:test';
import assert from 'node:assert/strict';
import { formatStamp, buildMailto, buildBackupMailto } from '../lib/format.js';

const t = new Date(2026, 11, 11, 18, 29).getTime();
const t2 = new Date(2026, 0, 5, 7, 3).getTime();

test('stamp', () => {
  assert.equal(formatStamp(t), '2026.12.11 Fri 18:29');
  assert.equal(formatStamp(t2), '2026.01.05 Mon 07:03');
});

test('mailto encodes everything', () => {
  const u = buildMailto('me@example.com', { id: 'a', startedAt: t, text: 'A&B?#C+D\n😀日本' });
  assert.ok(u.startsWith('mailto:me@example.com?subject='));
  const q = new URLSearchParams(u.split('?')[1].replace(/\+/g, '%2B'));
  assert.equal(q.get('subject'), 'ジョッター 2026.12.11 Fri 18:29');
  assert.equal(q.get('body'), '2026.12.11 Fri 18:29\n\nA&B?#C+D\n😀日本');
  assert.ok(!u.includes('+'));
});

test('long memo kept whole', () => {
  const text = 'あ'.repeat(5000);
  const u = buildMailto('me@example.com', { id: 'a', startedAt: t, text });
  assert.ok(decodeURIComponent(u).includes(text));
});

test('backup joins newest first with separators', () => {
  const u = decodeURIComponent(buildBackupMailto('me@example.com', [
    { id: '2', startedAt: t, text: 'new' }, { id: '1', startedAt: t2, text: 'old' }]));
  assert.ok(u.indexOf('new') < u.indexOf('old'));
  assert.ok(u.includes('ジョッター 全件 (2)'));
});

test('a lone surrogate does not break mail links', () => {
  const broken = { id: 'x', startedAt: t, text: 'half \uD83D emoji' };
  assert.doesNotThrow(() => buildMailto('me@example.com', broken));
  assert.doesNotThrow(() => buildBackupMailto('me@example.com', [broken]));
});
