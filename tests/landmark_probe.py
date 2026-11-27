# Playwright helper snippets (reference) for landmark badge probing; used inline in browser_automation.
JS_SCROLL_TO = """([ch, off]) => {
  const vp = document.querySelector('.pl2d-viewport');
  const s = document.querySelector('.pl1000-section[data-championship="' + ch + '"]');
  if (!s) return 'nosec';
  const box = vp.getBoundingClientRect();
  const centre = box.top + box.height / 2;
  const r = s.getBoundingClientRect();
  vp.scrollTop += (r.bottom - off) - centre;
  return [Math.round(r.height), s.classList.contains('pl1000-section-placeholder')];
}"""
