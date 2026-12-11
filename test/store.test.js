import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createStore } from '../lib/store.js';

function fake() {
  const m = new Map();
  return {
    getItem: (k) => (m.has(k) ? m.get(k) : null),
    setItem: (k, v) => m.set(k, String(v)),
    removeItem: (k) => m.delete(k),
  };
}

test('startedAt fixed at first character', () => {
  const s = createStore(fake());
  assert.equal(s.updateDraft('', 1000).startedAt, null);
  assert.equal(s.updateDraft('a', 2000).startedAt, 2000);
  assert.equal(s.updateDraft('ab', 3000).startedAt, 2000);
});

test('blank sheet is not archived', () => {
  const s = createStore(fake()); s.updateDraft('   \n', 1);
  assert.equal(s.archiveDraft(), null); assert.equal(s.list().length, 0);
});

test('archive then list newest first, remove', () => {
  const s = createStore(fake());
  s.updateDraft('one', 1); s.archiveDraft(); s.updateDraft('two', 2); s.archiveDraft();
  assert.deepEqual(s.list().map((n) => n.text), ['two', 'one']);
  s.remove([s.list()[0].id]); assert.deepEqual(s.list().map((n) => n.text), ['one']);
});

test('new sheet after archive gets a fresh startedAt', () => {
  const s = createStore(fake());
  s.updateDraft('one', 1); s.archiveDraft();
  assert.equal(s.updateDraft('', 5).startedAt, null);
  assert.equal(s.updateDraft('x', 9).startedAt, 9);
});

test('closed mid-draft is recovered into list on next launch', () => {
  const st = fake(); createStore(st).updateDraft('idea', 5);
  const s2 = createStore(st);
  assert.equal(s2.recoverDraft().text, 'idea');
  assert.equal(s2.list().length, 1); assert.equal(s2.recoverDraft(), null);
});

test('address round-trips', () => {
  const st = fake(); const s = createStore(st);
  assert.equal(s.getAddress(), null);
  s.setAddress('me@example.com');
  assert.equal(createStore(st).getAddress(), 'me@example.com');
});

test('no storage does not throw', () => {
  const s = createStore(null); assert.equal(s.available, false);
  assert.doesNotThrow(() => { s.updateDraft('x', 1); s.archiveDraft(); s.list(); });
  assert.equal(s.list().length, 1);
});

test('throwing storage falls back to memory', () => {
  const bad = { getItem() { throw new Error('denied'); }, setItem() { throw new Error('full'); }, removeItem() { throw new Error('x'); } };
  const s = createStore(bad);
  s.updateDraft('x', 1); s.archiveDraft();
  assert.equal(s.available, false); assert.equal(s.list().length, 1);
});

test('notes saved earlier stay visible after storage starts failing', () => {
  const st = fake(); const s1 = createStore(st);
  s1.updateDraft('old note', 1); s1.archiveDraft(); s1.setAddress('me@example.com');
  const flaky = { ...st, setItem() { throw new Error('quota'); } };
  const s2 = createStore(flaky);
  s2.updateDraft('new', 2);           // first write fails -> memory fallback
  assert.equal(s2.available, false);
  assert.deepEqual(s2.list().map((n) => n.text), ['old note']);
  assert.equal(s2.getAddress(), 'me@example.com');
});
