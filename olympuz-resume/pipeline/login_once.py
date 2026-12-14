#!/usr/bin/env python3
"""One employer sign-in. Prints lengths and page state only, never secrets."""
import os, sys, time
sys.path.insert(0, "/tmp/olympuz-work")
from cdp import CDP, page_ws

def click(c, x, y):
    c.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y})
    c.call("Input.dispatchMouseEvent", {
        "type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1, "buttons": 1,
    })
    c.call("Input.dispatchMouseEvent", {
        "type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1, "buttons": 0,
    })

def state(c):
    return c.eval(r"""(() => {
      const w = document.querySelector('#turnstileWidget');
      const ifr = document.querySelector('iframe[src*="turnstile"], iframe[src*="challenges.cloudflare"]');
      const el = (w && w.getBoundingClientRect().width > 0) ? w : ifr;
      const r = el ? el.getBoundingClientRect() : null;
      const t = document.querySelector('[name=cf-turnstile-response]');
      const src = ifr ? (ifr.src || '') : '';
      let challenge = 'none';
      if (src.includes('failure_retry')) challenge = 'failure_retry';
      else if (src.includes('failure')) challenge = 'failure';
      else if (src) challenge = 'widget';
      return {
        href: location.href.split('?')[0],
        title: document.title,
        iframeTitle: ifr ? (ifr.title || '') : '',
        challenge,
        box: r ? {left: r.left, top: r.top, width: r.width, height: r.height, id: el.id || ''} : null,
        tokenLen: t ? (t.value || '').length : -1,
        emailLen: (document.querySelector('#emailAddress') || {}).value ? document.querySelector('#emailAddress').value.length : 0,
      };
    })()""")

def attach():
    url, page, title = page_ws()
    print("attach", page.split("?")[0][:90], title[:60])
    c = CDP(url)
    c.call("Runtime.enable")
    return c

def wait_box(c, rounds=20):
    last = None
    for i in range(rounds):
        try:
            last = state(c)
        except Exception as e:
            print("state err", type(e).__name__)
            time.sleep(1)
            continue
        box = last.get("box")
        print(f"wait {i} token {last.get('tokenLen')} box {box} iframe {last.get('iframeTitle')!r} challenge {last.get('challenge')}")
        if box and box.get("width", 0) > 50 and box.get("height", 0) > 40:
            return last
        time.sleep(1)
    return last

def one_click(c):
    st = wait_box(c)
    box = (st or {}).get("box")
    if not box or box.get("width", 0) < 10:
        print("no widget")
        return 0
    x = box["left"] + 21
    y = box["top"] + 32.5
    print(f"click {x:.1f} {y:.1f} size {box['width']:.0f}x{box['height']:.0f}")
    click(c, x, y)
    time.sleep(4)
    st = state(c)
    print(f"after token {st.get('tokenLen')} challenge {st.get('challenge')} iframe {st.get('iframeTitle')!r}")
    return st.get("tokenLen") or 0

def main():
    c = attach()
    n = one_click(c)
    if not n:
        print("RELOAD")
        c.call("Page.reload", {"ignoreCache": True})
        time.sleep(4)
        try:
            n = one_click(c)
        except Exception as e:
            print("reload click", type(e).__name__)
            time.sleep(2)
            c = attach()
            n = one_click(c)
    if not n:
        print("CAPTCHA_BLOCKED")
        return 2
    email = os.environ["JOBSTREET_EMAIL"]
    password = os.environ["JOBSTREET_PASSWORD"]
    c.eval("document.querySelector('#emailAddress').focus()")
    time.sleep(0.2)
    c.call("Input.insertText", {"text": email})
    c.eval("document.querySelector('#password').focus()")
    time.sleep(0.2)
    c.call("Input.insertText", {"text": password})
    lens = c.eval("""(() => ({
      e: (document.querySelector('#emailAddress').value || '').length,
      p: (document.querySelector('#password').value || '').length
    }))()""")
    print("field lens", lens)
    if lens["e"] != len(email) or lens["p"] != len(password):
        print("FIELD_LEN_MISMATCH")
        return 3
    c.eval("document.querySelector('button[type=submit]').click()")
    for i in range(40):
        time.sleep(1)
        try:
            href = c.eval("location.href")
            title = c.eval("document.title")
        except Exception:
            time.sleep(1)
            c = attach()
            try:
                href = c.eval("location.href")
                title = c.eval("document.title")
            except Exception as e:
                print("nav", i, type(e).__name__)
                continue
        host = href.split("?")[0]
        print("href", host[:110], (title or "")[:50])
        if "ph.employer.seek.com" in href and "authenticate" not in href and "/oauth/login" not in href:
            if "login" in href and "employer.seek.com" in href and "jobs" not in href and "dashboard" not in href:
                continue
            print("LOGGED_IN")
            return 0
        if "error" in (title or "").lower() and i > 8:
            print("LOGIN_PAGE_STILL")
    print("LOGIN_TIMEOUT")
    return 4

if __name__ == "__main__":
    sys.exit(main())
