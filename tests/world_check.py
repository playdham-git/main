BASE = "https://dham-web--2s0g5oxp.preview.emergentagent.com"
await page.set_viewport_size({"width": 430, "height": 900})
errs = []
page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
page.on("pageerror", lambda e: errs.append("PAGEERROR " + str(e)))
try:
    await page.goto(BASE + "/login", wait_until="domcontentloaded")
    await page.wait_for_selector('[data-testid="login-email"]', timeout=15000)
    await page.fill('[data-testid="login-email"]', "adminplaydham@gmail.com")
    await page.fill('[data-testid="login-password"]', "Herts@910022")
    await page.locator('[data-testid="login-password"]').press("Enter")
    await page.wait_for_timeout(4000)
    print("after login url", page.url)
    for path in WORLDS:
        errs.clear()
        await page.goto(BASE + path, wait_until="domcontentloaded")
        await page.wait_for_timeout(7000)
        for t in ["Decline", "Not now", "Later"]:
            b = page.get_by_role("button", name=t, exact=True)
            if await b.count():
                try: await b.first.click(timeout=1000)
                except Exception: pass
        info = await page.evaluate("""() => {
          const secs = [...document.querySelectorAll('.pl1000-section[data-championship]')];
          const out = secs.slice(0,4).map(s => {
            const cs = getComputedStyle(s);
            const bg = (cs.backgroundImage||'') + ' || ' + [...s.querySelectorAll('*')].slice(0,30).map(e=>getComputedStyle(e).backgroundImage).filter(b=>b&&b!=='none').join(' ');
            const maps = (bg.match(/(mega|ultra|legends|champ)[^\\/"]*?\\.(jpg|webp|png)/g)||[]);
            const levels = [...s.querySelectorAll('.pl1000-level')];
            const r = levels.map(l => l.getBoundingClientRect());
            let overlaps = 0;
            for (let i=0;i<r.length;i++) for (let j=i+1;j<r.length;j++){const a=r[i],b=r[j]; if(a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom) overlaps++;}
            const nums = levels.map(l => (l.querySelector('.pl1000-node-num')||{}).textContent).map(x=>(x||'').trim());
            const tops = r.map(x=>Math.round(x.top));
            const gaps = tops.slice(1).map((t,i)=>tops[i]-t);
            const ch = s.querySelector('[data-special-slot]');
            return {n: s.dataset.championship, h: Math.round(s.getBoundingClientRect().height), placeholder: s.classList.contains('pl1000-section-placeholder'),
              levels: levels.length, overlaps, nums: nums.join(','), gaps: [...new Set(gaps)].join(','),
              champTop: ch ? Math.round(ch.getBoundingClientRect().top) : null, lastLevelTop: tops.length? Math.min(...tops):null,
              champName: ch ? (ch.querySelector('.pl1000-champion-name')||{}).textContent : null,
              champPrize: ch ? (ch.querySelector('.pl1000-champion-prize')||{}).textContent : null,
              maps: [...new Set(maps)].join(' '), road: !!s.querySelector('svg path')};
          });
          const body = document.body.innerText;
          const m = body.match(/[\\d,]+ Levels • 100 Championships/);
          return {count: secs.length, out, intro: m ? m[0] : null, free: body.includes('Free World'),
            banner: (body.match(/₹[\\d,]+ every championship/)||[null])[0]};
        }""")
        print("=====", path, "sections:", info["count"], "intro:", info["intro"], "banner:", info["banner"], "FreeWorld:", info["free"])
        for o in info["out"]:
            print("  ", o)
        av = await page.evaluate("""() => { const a = document.querySelector('[class*="avatar"]'); return a ? a.className.toString().slice(0,80) : null; }""")
        print("  avatar el:", av)
        await page.screenshot(path=f".screenshots/w_{path.strip('/').replace('/','_')}.jpg", quality=40, full_page=False)
        print("  console errors:", [e for e in errs if '401' not in e][:5])
except Exception as e:
    print("ERR", e)
