# بيع تلقائي عند سعر محدد في موقع سهم (يعمل على كمبيوترك، وأنت تسجّل الدخول بنفسك)
# Owner's request 2026-12-07: watch one stock and sell all shares on the Sahm web app when the price reaches the target.
#
# التثبيت مرة واحدة:   pip install playwright   ثم   python -m playwright install chromium
# التجربة أولاً:        python sahm_sell.py --test     (يجهّز كل شيء ولا يضغط التأكيد الأخير)
# التشغيل الحقيقي:      python sahm_sell.py
#
# 1) يفتح متصفحاً. سجّل الدخول في سهم بنفسك.
# 2) افتح سهم WST، اختر «بيع»، نوع الأمر «سوق»، واكتب الكمية كاملة. لا ترسل.
# 3) ارجع لنافذة البرنامج واضغط Enter، ثم اضغط زر البيع في المتصفح مرة واحدة:
#    البرنامج يحفظ مكانه ويمنع الضغطة، فلا يُرسل شيء.
# 4) اترك المتصفح مفتوحاً والكمبيوتر لا ينام. عند وصول السعر يضغط الزر ثم يتأكد من نافذة التأكيد ويضغطها.
# أي اختلاف = يتوقف ولا يضغط، ويصدر صوتاً لتبيع أنت.

SYMBOL = "WST"
TARGET = 403.0        # يبيع عند هذا السعر أو أعلى
QTY = None            # ضع عدد أسهمك هنا، مثلاً QTY = 12  (إلزامي في التشغيل الحقيقي)
CHECK_EVERY = 15      # ثوانٍ بين كل فحص
URL = "https://app.sahmcapital.com/"

import json, re, sys, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

TEST = "--test" in sys.argv
if "--qty" in sys.argv: QTY = int(sys.argv[sys.argv.index("--qty") + 1])
PROFILE = Path.home() / ".sahm_sell_profile"
SELL_WORDS = re.compile(r"sell|بيع", re.I)
CONFIRM_WORDS = re.compile(r"confirm|submit|place|تأكيد|تاكيد|إرسال|ارسال|موافق|بيع|sell", re.I)

def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)

def alarm(msg):
    log("!!!", msg)
    if sys.platform == "win32":
        import winsound, ctypes
        for _ in range(6): winsound.Beep(1500, 350)
        ctypes.windll.user32.MessageBoxW(0, msg, "سهم", 0x40000)
    else:
        print("\a" * 5)

def price():
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{SYMBOL}?interval=1m&range=1d&includePrePost=true"
    d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=15))
    r = d["chart"]["result"][0]
    closes = [c for c in (r["indicators"]["quote"][0].get("close") or []) if c]
    return closes[-1] if closes else r["meta"]["regularMarketPrice"]

RECORD_JS = r"""() => new Promise(res => {
  const path = el => { const p=[]; while (el && el.nodeType===1 && el!==document.body) {
      let s=el.tagName.toLowerCase(); const sib=[...el.parentNode.children].filter(x=>x.tagName===el.tagName);
      if (sib.length>1) s+=`:nth-of-type(${sib.indexOf(el)+1})`; p.unshift(s); el=el.parentElement } return 'body > '+p.join(' > ') };
  const h = e => { e.preventDefault(); e.stopPropagation(); e.stopImmediatePropagation();
      document.removeEventListener('click', h, true);
      const b = e.target.closest('button,[role=button],a') || e.target;
      res({sel: path(b), text: (b.innerText||'').trim().slice(0,60)}) };
  document.addEventListener('click', h, true);
})"""

def page_text(pg): return pg.evaluate("() => document.body.innerText")

def ticket_ok(pg, btn_text):
    t = page_text(pg); probs = []
    if SYMBOL not in t: probs.append(f"لا أرى {SYMBOL} في الصفحة")
    if not SELL_WORDS.search(btn_text): probs.append(f"الزر المحفوظ ليس زر بيع: «{btn_text}»")
    vals = pg.evaluate("() => [...document.querySelectorAll('input')].map(i => i.value)")
    if QTY is not None and str(QTY) not in [v.replace(',', '').strip() for v in vals]:
        probs.append(f"لا أرى الكمية {QTY} في خانات الأمر")
    return probs

def main():
    if not TEST and not QTY:
        sys.exit("اكتب عدد أسهمك في QTY أعلى الملف أولاً، أو شغّل بـ --test للتجربة.")
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(str(PROFILE), headless=False, viewport=None, args=["--start-maximized"])
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        try: pg.goto(URL, timeout=90000)
        except Exception as e: log("الصفحة بطيئة، افتح الرابط يدوياً في نفس النافذة:", URL, e)
        input(f"\nسجّل الدخول، وجهّز أمر بيع {SYMBOL} (سوق، الكمية كاملة) ولا ترسله. ثم اضغط Enter هنا... ")
        pg = ctx.pages[-1]; pg.bring_to_front()
        log("الآن اضغط زر البيع في المتصفح مرة واحدة. لن يُرسل شيء، فقط أحفظ مكانه.")
        rec = pg.evaluate(RECORD_JS)
        log("حفظت الزر:", rec["text"] or rec["sel"])
        probs = ticket_ok(pg, rec["text"])
        if probs: alarm("التجهيز غير صحيح: " + " | ".join(probs)); return
        log(f"جاهز. أراقب {SYMBOL} حتى {TARGET}" + (" (تجربة)" if TEST else ""))
        px = None
        while True:
            try: px = price(); log(SYMBOL, px)
            except Exception as e: log("تعذّر جلب السعر:", e); time.sleep(CHECK_EVERY); continue
            if px >= TARGET or TEST: break
            pg.mouse.move(5, 5)
            time.sleep(CHECK_EVERY)
        probs = ticket_ok(pg, rec["text"])
        btn = pg.locator(rec["sel"])
        if btn.count() != 1: probs.append("لم أجد زر البيع المحفوظ (تغيّرت الصفحة)")
        if probs: alarm(f"{SYMBOL} وصل {px} لكني لم أبع: " + " | ".join(probs) + ". بِع بنفسك الآن."); return
        btn.first.click()
        log("ضغطت زر البيع، أنتظر نافذة التأكيد...")
        pg.wait_for_timeout(2500)
        dlg = pg.locator("[role=dialog], .el-dialog, .modal, [class*=dialog], [class*=modal], [class*=popup]").filter(has_text=SYMBOL)
        if dlg.count() == 0:
            alarm("لم تظهر نافذة تأكيد. تحقق من «الأوامر» في سهم الآن."); return
        dt = dlg.first.inner_text(); bad = []
        if not SELL_WORDS.search(dt): bad.append("النافذة لا تقول بيع")
        if QTY is not None and not re.search(rf"(?<!\d){QTY}(?!\d)", dt.replace(",", "")): bad.append(f"النافذة لا تذكر الكمية {QTY}")
        if bad: alarm("لم أؤكد البيع: " + " | ".join(bad)); return
        ok = [b for b in dlg.first.locator("button,[role=button]").all()
              if CONFIRM_WORDS.search(b.inner_text() or "") and not re.search(r"cancel|إلغاء|الغاء", b.inner_text() or "", re.I)]
        if len(ok) != 1: alarm(f"وجدت {len(ok)} زر تأكيد، لن أخمّن. اضغط التأكيد بنفسك."); return
        if TEST:
            alarm(f"التجربة نجحت، زر التأكيد «{ok[0].inner_text().strip()}». لم أضغطه. ألغِ النافذة بنفسك."); return
        ok[0].click()
        pg.wait_for_timeout(3000)
        pg.screenshot(path=str(Path.home() / f"sahm_sell_{SYMBOL}_{time.strftime('%Y%m%d_%H%M%S')}.png"))
        alarm(f"أرسلت أمر بيع {QTY} سهم {SYMBOL} عند {px}. تأكد من التنفيذ في «الأوامر».")
        input("اضغط Enter لإغلاق المتصفح...")

if __name__ == "__main__":
    main()
