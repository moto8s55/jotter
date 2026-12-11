"""Phone-sized browser check of the jotter UI (run: python3 test/ui_check.py).

Serves the repo root, opens it at iPhone size and walks the behaviours the
plan names (a)-(g). Exits non-zero on the first failure; saves screenshots
to test/shots/.
"""
import http.server
import os
import re
import sys
import threading
from functools import partial

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'test', 'shots')
os.makedirs(SHOTS, exist_ok=True)

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


handler = partial(Quiet, directory=ROOT)
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_address[1]}/index.html'

# record mailto clicks instead of leaving the page
CATCH_MAIL = """
document.addEventListener('click', (e) => {
  const a = e.target.closest && e.target.closest('a');
  if (a && a.href.startsWith('mailto:')) { window.__mail = a.href; e.preventDefault(); }
}, true);
"""

failures = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        failures.append(name)


def center(page, sel):
    b = page.locator(sel).bounding_box()
    return b['x'] + b['width'] / 2, b['y'] + b['height'] / 2


def drag(page, x0, y0, dx, dy):
    page.mouse.move(x0, y0)
    page.mouse.down()
    for i in range(1, 9):
        page.mouse.move(x0 + dx * i / 8, y0 + dy * i / 8)
    page.mouse.up()


def long_press(page, x, y, ms=750):
    page.mouse.move(x, y)
    page.mouse.down()
    page.wait_for_timeout(ms)
    page.mouse.up()


with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True)
    ctx.add_init_script(CATCH_MAIL)
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL)

    # (a) first launch asks for the address
    check('(a) setup shown on first launch', page.locator('#setup').is_visible())
    page.fill('#addr', 'me@example.com')
    page.click('#setup-save')
    check('(a) setup closes after saving', not page.locator('#setup').is_visible())
    page.screenshot(path=os.path.join(SHOTS, '1-blank.png'))

    # (b) typing stamps the sheet with the start time
    check('(b) stamp empty on a blank sheet', page.inner_text('#stamp').strip() == '')
    page.click('#text')
    page.keyboard.type('最初のアイデア & テスト+1')
    stamp = page.inner_text('#stamp').strip()
    check('(b) stamp format', re.fullmatch(r'\d{4}\.\d{2}\.\d{2} \w{3} \d{2}:\d{2}', stamp) is not None)
    page.screenshot(path=os.path.join(SHOTS, '2-typed.png'))

    # (d) a vertical drag is not a swipe
    x, y = center(page, '#sheet')
    drag(page, x, y - 60, 0, 120)
    check('(d) vertical drag keeps the text', page.input_value('#text') != '')

    # (e) long-press on a metal corner opens mail with this sheet
    cx, cy = center(page, '#corner-br')
    long_press(page, cx, cy)
    mail = page.evaluate('window.__mail || ""')
    check('(e) corner long-press opens mailto', mail.startswith('mailto:me@example.com?subject='))
    check('(e) mail body carries the memo', '最初のアイデア & テスト+1' in page.evaluate('decodeURIComponent(window.__mail || "")'))

    # mail opens on lift, not while the finger is still down (iOS needs the touch-end gesture)
    page.evaluate('window.__mail = ""')
    page.mouse.move(cx, cy); page.mouse.down(); page.wait_for_timeout(750)
    check('mail not opened while still pressing', page.evaluate('window.__mail || ""') == '')
    page.mouse.up()
    check('mail opened on lift after a long press', page.evaluate('window.__mail || ""').startswith('mailto:'))
    page.evaluate('window.__mail = ""')
    long_press(page, cx, cy, ms=250)
    check('short tap on corner does not mail', page.evaluate('window.__mail || ""') == '')

    # long-press then drag left (selecting text) must not file the sheet
    page.mouse.move(x + 100, y); page.mouse.down(); page.wait_for_timeout(700)
    for i in range(1, 9):
        page.mouse.move(x + 100 - 220 * i / 8, y)
    page.mouse.up()
    page.wait_for_timeout(400)
    check('hold-then-drag keeps the sheet', page.input_value('#text') != '')

    # (f) long-press inside the text does nothing
    page.evaluate('window.__mail = ""')
    long_press(page, x, y)
    check('(f) long-press in text does not open mail', page.evaluate('window.__mail || ""') == '')

    # iPhone evidence (2026-12-11): a natural finger flick drifts down (dx-214 dy124 in 271ms)
    # and with the keyboard up iOS sends pointercancel but still delivers touchend.
    SYNTH = """([x0, y0, x1, y1, ms, cancel]) => new Promise((done) => {
      const el = document.getElementById('text');
      const t = (x, y) => new Touch({ identifier: 7, target: el, clientX: x, clientY: y });
      const pe = (type, x, y) => el.dispatchEvent(new PointerEvent(type, { pointerId: 7, pointerType: 'touch', clientX: x, clientY: y, bubbles: true }));
      pe('pointerdown', x0, y0);
      el.dispatchEvent(new TouchEvent('touchstart', { touches: [t(x0, y0)], changedTouches: [t(x0, y0)], bubbles: true }));
      setTimeout(() => {
        if (cancel) pe('pointercancel', 0, 0); else pe('pointerup', x1, y1);
        el.dispatchEvent(new TouchEvent('touchend', { touches: [], changedTouches: [t(x1, y1)], bubbles: true }));
        setTimeout(done, 450);
      }, ms);
    })"""
    page.fill('#text', 'diagonal'); page.dispatch_event('#text', 'input')
    page.evaluate(SYNTH, [x + 100, y - 60, x - 114, y + 64, 270, False])
    check('diagonal finger flick files the sheet', page.input_value('#text') == '')
    page.fill('#text', 'keyboard up'); page.dispatch_event('#text', 'input')
    page.evaluate(SYNTH, [x + 100, y, x - 120, y + 10, 250, True])
    check('flick still files the sheet when iOS cancels the pointer', page.input_value('#text') == '')
    page.fill('#text', 'scroll'); page.dispatch_event('#text', 'input')
    page.evaluate(SYNTH, [x, y - 100, x - 40, y + 100, 250, True])
    check('mostly vertical drag is not a swipe', page.input_value('#text') == 'scroll')
    page.fill('#text', '最初のアイデア & テスト+1'); page.dispatch_event('#text', 'input')

    # (c) swipe left saves and gives a fresh sheet
    drag(page, x + 100, y, -220, 0)
    page.wait_for_timeout(500)
    check('(c) swipe clears the sheet', page.input_value('#text') == '')
    check('(c) swipe clears the stamp', page.inner_text('#stamp').strip() == '')
    page.click('#open-archive')
    check('(c) archive shows three notes', page.locator('.note').count() == 3)
    page.screenshot(path=os.path.join(SHOTS, '3-archive.png'))

    # (g) change the address from the archive, next mail uses it
    page.click('#change-addr')
    check('(g) setup prefilled with current address', page.input_value('#addr') == 'me@example.com')
    page.fill('#addr', 'new@example.com')
    page.click('#setup-save')
    page.locator('.note').first.click()
    page.evaluate('window.__mail = ""')
    page.click('#detail-mail')
    check('(g) mail uses the new address', page.evaluate('window.__mail || ""').startswith('mailto:new@example.com?'))
    page.click('#detail-close')

    # discard with confirmation
    page.click('#select-toggle')
    page.locator('.note').first.click()
    page.once('dialog', lambda d: d.accept())
    page.click('#discard')
    check('discard removes the picked note', page.locator('.note').count() == 2)
    page.click('#close-archive')

    # reload mid-draft: draft lands in the archive, sheet is blank
    page.click('#text')
    page.keyboard.type('書きかけ')
    page.reload()
    check('reload shows a blank sheet', page.input_value('#text') == '')
    page.click('#open-archive')
    check('reload recovered the draft into the archive', page.locator('.note').count() == 3)
    page.screenshot(path=os.path.join(SHOTS, '4-recovered.png'))

    # offline cold launch still opens the sheet (service worker cache)
    page.wait_for_timeout(500)
    page.evaluate('Promise.race([navigator.serviceWorker ? navigator.serviceWorker.ready.then(() => 1) : 0, new Promise((r) => setTimeout(() => r(0), 3000))])')
    ctx.set_offline(True)
    try:
        page.reload(timeout=8000)
        check('offline launch shows the sheet', page.locator('#text').count() == 1)
    except Exception as e:  # noqa: BLE001
        check('offline launch shows the sheet', False)
        print(e)
    ctx.set_offline(False)

    check('no page errors', not errors)
    if errors:
        print('\n'.join(errors))
    browser.close()

srv.shutdown()
sys.exit(1 if failures else 0)
