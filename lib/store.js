// Persistence for jotter notes: the sheet being written (draft), the saved
// sheets, and the mail address. Backed by a Storage-like object (localStorage);
// if that is missing or throws, everything keeps working in memory and
// `available` turns false so the UI can warn that nothing will survive a reload.

const K_DRAFT = 'jotter.draft';
const K_NOTES = 'jotter.notes';
const K_ADDR = 'jotter.address';

const newId = () =>
  globalThis.crypto?.randomUUID?.() ?? `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;

export function createStore(storage) {
  const mem = new Map();
  let available = !!storage;

  function read(key) {
    if (available) {
      try {
        const v = storage.getItem(key);
        const parsed = v == null ? null : JSON.parse(v);
        mem.set(key, parsed);   // keep a copy so a later storage failure doesn't hide saved notes
        return parsed;
      }
      catch { available = false; }
    }
    return mem.has(key) ? mem.get(key) : null;
  }
  function write(key, value) {
    mem.set(key, value);
    if (available) {
      try { storage.setItem(key, JSON.stringify(value)); } catch { available = false; }
    }
  }
  function drop(key) {
    mem.delete(key);
    if (available) {
      try { storage.removeItem(key); } catch { available = false; }
    }
  }

  // load everything once up front, so memory holds it if storage later fails
  for (const k of [K_DRAFT, K_NOTES, K_ADDR]) read(k);

  const notes = () => read(K_NOTES) ?? [];
  const hasText = (n) => !!n && n.text.trim() !== '';

  function archiveDraft() {
    const d = read(K_DRAFT);
    drop(K_DRAFT);
    if (!hasText(d)) return null;
    write(K_NOTES, [...notes(), d]);
    return d;
  }

  return {
    get available() { return available; },

    updateDraft(text, now) {
      const d = read(K_DRAFT) ?? { id: newId(), startedAt: null, text: '' };
      const startedAt = d.startedAt ?? (text.trim() !== '' ? now : null);
      const next = { ...d, text, startedAt };
      write(K_DRAFT, next);
      return next;
    },

    archiveDraft,

    recoverDraft() {
      return hasText(read(K_DRAFT)) ? archiveDraft() : (drop(K_DRAFT), null);
    },

    list() {
      return [...notes()].sort((a, b) => b.startedAt - a.startedAt);
    },

    remove(ids) {
      const gone = new Set(ids);
      write(K_NOTES, notes().filter((n) => !gone.has(n.id)));
    },

    getAddress() { return read(K_ADDR); },
    setAddress(addr) { write(K_ADDR, addr); },
  };
}
