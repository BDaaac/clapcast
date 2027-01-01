/* Clapcast landing. ru/index.html is built from index.html by tools/build_site.mjs. */
(() => {
  'use strict';
  const root = document.documentElement;
  const $ = (s, p = document) => p.querySelector(s);
  const $$ = (s, p = document) => [...p.querySelectorAll(s)];
  const calm = matchMedia('(prefers-reduced-motion: reduce)');

  const SAY = root.lang === 'ru'
    ? { on: 'Слышу! Камера включена.', off: 'Камера выключена. Жду хлопок.' }
    : { on: 'Heard you! The camera is on.', off: 'The camera is off. Waiting for a clap.' };

  /* ---------- remember the chosen language ---------- */
  $$('.lang a').forEach(a => a.addEventListener('click', () => {
    try { localStorage.setItem('clapcast-lang', a.hreflang); } catch { /* private mode */ }
  }));

  /* ---------- hero: she listens, you clap ---------- */
  const hero = $('#hero');
  const status = $('#clap-status');
  let timers = [];
  const loadHero = () => $$('img[data-src]', hero).forEach(im => { im.src = im.dataset.src; im.removeAttribute('data-src'); });
  if (document.readyState === 'complete') loadHero(); else addEventListener('load', loadHero, { once: true });

  function clap() {
    loadHero();
    timers.forEach(clearTimeout);
    hero.dataset.state = 'listen';
    void hero.offsetWidth;              // restart the animations on a second clap
    hero.dataset.state = 'clap';
    timers = [
      setTimeout(() => { hero.dataset.state = 'win'; status.textContent = SAY.on; }, 520),
      setTimeout(() => { hero.dataset.state = 'listen'; status.textContent = SAY.off; }, 7000),
    ];
  }
  $('#clap').addEventListener('click', clap);

  /* ---------- pinned rail ---------- */
  const rail = $('.rail');
  const view = $('.rail-view');
  const track = $('.rail-track');
  const bar = $('.rail-bar i');
  const roomy = matchMedia('(min-width: 1000px) and (min-height: 600px)');
  let travel = 0;
  let queued = false;

  function moveRail() {
    queued = false;
    if (!travel) return;
    const p = Math.min(1, Math.max(0, -rail.getBoundingClientRect().top / travel));
    track.style.transform = `translate3d(${-p * travel}px,0,0)`;
    bar.style.transform = `scaleX(${p})`;
  }
  function layoutRail() {
    const pin = roomy.matches && !calm.matches;
    rail.classList.toggle('pinned', pin);
    if (pin) {
      view.removeAttribute('tabindex');
      view.scrollLeft = 0;
      travel = Math.max(0, track.scrollWidth - view.clientWidth);
      rail.style.height = `${innerHeight + travel}px`;
      moveRail();
    } else {
      view.tabIndex = 0;
      travel = 0;
      rail.style.height = track.style.transform = '';
    }
  }
  addEventListener('scroll', () => { if (travel && !queued) { queued = true; requestAnimationFrame(moveRail); } }, { passive: true });
  addEventListener('resize', layoutRail);
  roomy.addEventListener('change', layoutRail);
  calm.addEventListener('change', layoutRail);
  layoutRail();

  /* ---------- command cards ---------- */
  const deck = $('#deck');
  const prev = $('#prev');
  const next = $('#next');
  const step = () => { const c = $$('.card', deck); return c[1].offsetLeft - c[0].offsetLeft; };
  const go = d => deck.scrollBy({ left: d * step(), behavior: calm.matches ? 'auto' : 'smooth' });
  prev.addEventListener('click', () => go(-1));
  next.addEventListener('click', () => go(1));
  function ends() {
    // aria-disabled, not disabled: the button must not lose focus under the user's finger
    prev.setAttribute('aria-disabled', String(deck.scrollLeft < 8));
    next.setAttribute('aria-disabled', String(deck.scrollLeft + deck.clientWidth > deck.scrollWidth - 8));
  }
  deck.addEventListener('scroll', ends, { passive: true });
  addEventListener('resize', ends);

  /* ---------- sleep off-screen ---------- */
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver(list => list.forEach(e => e.target.classList.toggle('off', !e.isIntersecting)), { rootMargin: '80px' });
    $$('[data-anim]').forEach(el => io.observe(el));
  }

  ends();

  // the pin adds height after the browser has already jumped to #anchor
  if (location.hash.length > 1) {
    const target = document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (target) requestAnimationFrame(() => target.scrollIntoView({ behavior: 'instant' }));
  }
})();
