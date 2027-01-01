/* Clapcast landing. English lives in index.html, Russian lives here. */
(() => {
  'use strict';
  const root = document.documentElement;
  const $ = (s, p = document) => p.querySelector(s);
  const $$ = (s, p = document) => [...p.querySelectorAll(s)];
  const calm = matchMedia('(prefers-reduced-motion: reduce)');

  const RU = {
    'title': 'Clapcast: хлопните, покажите жест, и Windows послушается',
    'desc': 'Бесплатная программа для Windows с открытым кодом. Хлопок будит веб-камеру, жест запускает команду, которую вы выбрали. Без облака и регистрации.',
    'skip': 'Перейти к содержанию', 'logo': 'Clapcast', 'gh': 'Clapcast на GitHub', 'nav': 'Разделы', 'lang': 'Язык', 'foot.nav': 'Ссылки внизу страницы',
    'nav.screens': 'Экраны', 'nav.commands': 'Команды', 'nav.tour': 'Попробовать', 'nav.faq': 'Вопросы', 'nav.download': 'Скачать',
    'hero.small': 'Хлопните. Покажите жест.', 'hero.big': 'Windows послушается.',
    'hero.lead': 'Clapcast сидит в трее с выключенной камерой и ждёт хлопка. Потом будит веб-камеру, читает жест, выполняет команду, которую вы для него выбрали, и снова засыпает.',
    'hero.dl': 'Скачать для Windows', 'hero.tour': 'Сначала попробовать',
    'hero.note': 'Бесплатно, с открытым кодом. Без облака, без регистрации, перчатки не обязательны.',
    'ring': 'ХЛОПОК • ЖЕСТ • ЕСТЬ! • ХЛОПОК • ЖЕСТ • ЕСТЬ! • ХЛОПОК • ЖЕСТ • ЕСТЬ! • ',
    'alt.listen': 'Ирис в жёлтой куртке поднесла руку к уху и ждёт хлопка',
    'st.listen': 'Жду хлопок', 'st.clap': 'Хлоп!', 'st.win': 'Слышу!', 'clap': 'Хлопните здесь',
    'tv.mic': 'CH 01 МИКРОФОН', 'tv.cam': 'CH 02 КАМЕРА',
    'say.on': 'Слышу! Камера включена.', 'say.off': 'Камера выключена. Жду хлопок.',
    'g.screens': 'ЭКРАНЫ', 'g.commands': 'КОМАНДЫ', 'g.faq': 'ВОПРОСЫ', 'g.dl': 'СКАЧАТЬ',
    'screens.h': 'Как выглядит на деле',
    'screens.p': 'Настоящие экраны программы. Она говорит по-русски и по-английски, а при первом запуске берёт язык Windows.',
    'shot.wait.a': 'Главное окно ждёт хлопок: микрофон включён, камера выключена', 'shot.wait.t': 'Ждёт.', 'shot.wait.p': 'Микрофон включён, камера выключена.',
    'shot.active.a': 'Главное окно с включённой камерой: «Покажи жест»', 'shot.active.t': 'Смотрит.', 'shot.active.p': 'Вы хлопнули. Рейна хочет видеть руку.',
    'shot.done.a': 'Главное окно после выполненной команды', 'shot.done.t': 'Есть!', 'shot.done.p': 'Ладонь, кулак, и вкладок больше нет. На этот раз нарочно.',
    'shot.pause.a': 'Главное окно на паузе: микрофон и камера выключены', 'shot.pause.t': 'Пауза.', 'shot.pause.p': 'Микрофон и камера выключены. Аплодируйте сколько угодно.',
    'shot.editor.a': 'Редактор жеста: две позы, команда и название', 'shot.editor.t': 'Редактор жеста.', 'shot.editor.p': 'Сначала позы, потом команда.',
    'shot.settings.a': 'Настройки: громкость микрофона, порог хлопка, камера, клавиши', 'shot.settings.t': 'Настройки.', 'shot.settings.p': 'Хлопните 3 раза, и порог подберётся сам.',
    'soon': 'Скоро',
    'phone.a': 'Clapcast Camera на телефоне Android: Рейна спит, код для связи 151 423',
    'phone.zzz': 'Хррр… жду хлопок', 'phone.off': 'Камера выключена.', 'phone.pair': 'Подключите компьютер',
    'phone.h': 'Нет веб-камеры? Она у вас в кармане',
    'phone.p': 'Clapcast Camera для Android превращает телефон в камеру. Свяжите его с компьютером один раз: домашний Wi-Fi и код из 6 цифр. Картинка идёт в зашифрованном виде, а камера телефона включена, только пока программа на компьютере не спит.',
    'spells.h': 'Что можно наколдовать',
    'spells.p': 'Снимите позу на камеру или загрузите фото, при желании соберите цепочку из нескольких поз и назначьте любую команду. <kbd>Ctrl+Alt+G</kbd> будит камеру без хлопка: для библиотек и спящих соседей. <kbd>Ctrl+Alt+H</kbd> показывает все ваши жесты.',
    'prev': 'Предыдущие команды', 'next': 'Следующие команды',
    'c.win.h': 'Окна', 'c.win.p': 'Свернуть все, закрыть, развернуть, прижать к краю, переключить окно или рабочий стол.',
    'c.web.h': 'Браузер', 'c.web.p': 'Закрыть, вернуть, открыть, переключить или обновить вкладку. Или закрыть все и начать новую жизнь.',
    'c.med.h': 'Музыка и видео', 'c.med.p': 'Пауза, следующий и предыдущий трек, громкость, звук.',
    'c.sys.h': 'Система', 'c.sys.p': 'Скриншот, блокировка, голосовой ввод, Проводник, листание слайдов.',
    'c.app.h': 'Сам Clapcast', 'c.app.p': 'Уснуть до следующего хлопка или встать на паузу вместе с микрофоном.',
    'c.own.h': 'Своё', 'c.own.p': 'Открыть сайт, файл или программу, нажать сочетание клавиш, напечатать текст.', 'c.own.typed': 'С уважением,',
    'cast.h': 'Действующие лица',
    'iris.a': 'Ирис: рыжие волосы, жёлтая куртка, наушники, ладони сложены', 'iris.s': 'Слышит хлопок', 'iris.h': 'Ирис отвечает за микрофон',
    'iris.p': 'Она отличает хлопок от речи, печати и музыки по звуку: он резкий, короткий, шумный и одиночный.',
    'reina.a': 'Рейна: тёмный хвост, белый плащ, кулак в розовой перчатке', 'reina.s': 'Читает жесты', 'reina.h': 'Рейна отвечает за камеру',
    'reina.p': 'Она сравнивает 21 точку руки с вашими жестами и не теряет вас, когда в кадре есть кто-то ещё.',
    'akira.a': 'Акира: растрёпанные светлые волосы, очки набекрень, запутался в проводах', 'akira.s': 'Паникует за вас', 'akira.h': 'Акира отвечает за ошибки',
    'akira.p': 'Камера занята? Закрывать нечего? Он точно скажет, что случилось. Спокойствия не обещает.',
    'tour.h': 'Потрогайте сами',
    'tour.p': 'Копия программы, в которой всё нажимается. Ваши окна в безопасности: здесь жесты только притворяются.',
    'faq.h': 'Резонные вопросы', 'hush.a': 'Рейна приложила палец к губам',
    'q1': 'Она всё время слушает? И записывает?',
    'a1': '<p>Слушает, но ждёт только хлопка. Пока ждёт, камера выключена. Звук и видео обрабатываются на вашем компьютере, видео не сохраняется и никуда не отправляется.</p><p>От жеста программа хранит координаты точек руки, а не фото. На паузе выключается и микрофон.</p>',
    'q2': 'Почему Windows показывает синее окно?',
    'a2': '<p>У файла нет подписи, поэтому SmartScreen может его не узнать. Если доверяете, нажмите <b>Подробнее</b>, потом <b>Выполнить в любом случае</b>.</p><p>Если нет, прочитайте код и <a href="https://github.com/BDaaac/clapcast/blob/main/README.ru.md">запустите из исходников</a>. Понадобится Python 3.12.</p>',
    'q3': 'Как добавить свой жест?',
    'a3': '<p>Нажмите <b>Новый жест</b> и подержите руку перед камерой или загрузите фото руки. Нужна цепочка, например ладонь и потом кулак? Добавьте ещё позу. Выберите команду, сохраните, готово.</p><p>Делайте жесты непохожими: близкие программа может перепутать.</p>',
    'q4': 'А если в кадре ещё кто-то?',
    'a4': '<p>Рейна выбирает одного человека и следит за ним, так что коллега может махать руками спокойно. Если непонятно, кто главный, она попросит поднять ладонь.</p>',
    'q5': 'Хлопнула дверь, и камера проснулась. Что делать?',
    'a5': '<p>Нажмите в настройках <b>Хлопните 3 раза</b> и похлопайте как обычно: порог громкости подберётся сам. Если дома всё равно шумно, включите там же <b>двойной хлопок</b>, и одного удара будет мало.</p><p>А если камера всё-таки проснулась зря, она выключится сама, когда не увидит жестов.</p>',
    'q6': 'Много ест?',
    'a6': '<p>На ноутбуке автора в ожидании хлопка уходило около 140 МБ памяти и 0,1 % процессора, с включённой камерой около 450 МБ. На диске программа занимает около 320 МБ.</p>',
    'q7': 'Что пока хромает?',
    'a7': '<p>Это первая версия. Пока программа работала только на одном ноутбуке с Windows 11, а надёжность в ежедневной работе ещё проверяется. Хлопок поверх громкой музыки проверен только на смоделированном звуке: услышаны 33 из 40.</p><p>Если попробуете у себя, <a href="https://github.com/BDaaac/clapcast/issues">расскажите, как прошло</a>.</p>',
    'dl.h': 'Руки уже готовы',
    'dl.win.p': 'Нужны веб-камера и микрофон. Ставить ничего не надо.',
    'dl.s1': 'Распакуйте архив.', 'dl.s2': 'Откройте папку <code>clapcast</code> и запустите <code>Clapcast.exe</code>.', 'dl.s3': 'Хлопайте.',
    'dl.zip': 'Скачать архив', 'dl.src': 'Посмотреть исходный код',
    'dl.and.p': 'Clapcast Camera: телефон вместо веб-камеры. Работает вместе с программой для Windows, а не вместо неё.',
    'dl.a1': 'Связь по коду из 6 цифр', 'dl.a2': 'Только домашний Wi-Fi, с шифрованием', 'dl.a3': 'Камера включена, только пока программа на компьютере не спит',
    'hi.h': 'Аплодисменты принимаем на GitHub',
    'hi.p': 'У Clapcast открытый код и лицензия MIT. Звезда поможет другим найти программу, а сообщение об ошибке поможет Акире уснуть.',
    'hi.star': 'Поставить звезду', 'hi.issue': 'Сообщить о проблеме',
    'foot.p': 'Распознавание рук и лица: MediaPipe. Шрифт экрана: Handjet, SIL Open Font License. Герои нарисованы нейросетью.',
    'foot.issues': 'Ошибки и идеи', 'foot.mit': 'Лицензия MIT',
  };

  /* ---------- language ---------- */
  const EN = { 'say.on': 'Heard you! The camera is on.', 'say.off': 'The camera is off. Waiting for a clap.' };
  const desc = $('meta[name="description"]');
  EN.title = document.title;
  EN.desc = desc.content;
  const texts = $$('[data-t]').map(el => [el, el.dataset.t]);
  texts.forEach(([el, k]) => { EN[k] ??= el.innerHTML; });
  const attrs = $$('[data-ta]').map(el => { const [a, k] = el.dataset.ta.split(':'); EN[k] ??= el.getAttribute(a); return [el, a, k]; });
  const ghosts = $$('[data-ghost]').map(el => { EN[el.dataset.ghost] = el.textContent.trim().split(' ')[0]; return el; });
  const t = k => (root.lang === 'ru' && RU[k]) || EN[k];

  const relayout = new Set();
  function setLang(lang, tell) {
    root.lang = lang;
    texts.forEach(([el, k]) => { el.innerHTML = t(k); });
    attrs.forEach(([el, a, k]) => el.setAttribute(a, t(k)));
    ghosts.forEach(el => { el.textContent = (t(el.dataset.ghost) + ' ').repeat(12); });
    $$('[data-shot]').forEach(im => {
      const src = `assets/${im.dataset.shot}-${lang}.webp`;
      if (im.getAttribute('src') !== src) im.setAttribute('src', src);
    });
    document.title = t('title');
    desc.content = t('desc');
    $$('.lang button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.lang === lang)));
    relayout.forEach(f => f());
    if (tell) {
      try { localStorage.setItem('clapcast-lang', lang); } catch { /* private mode */ }
      document.dispatchEvent(new CustomEvent('langchange', { detail: lang }));
    }
  }
  $$('.lang button').forEach(b => b.addEventListener('click', () => {
    if (b.dataset.lang !== root.lang) setLang(b.dataset.lang, true);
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
      setTimeout(() => { hero.dataset.state = 'win'; status.textContent = t('say.on'); }, 520),
      setTimeout(() => { hero.dataset.state = 'listen'; status.textContent = t('say.off'); }, 7000),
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
  relayout.add(layoutRail);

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

  setLang(root.lang === 'ru' ? 'ru' : 'en', false);
  ends();

  // the pin adds height after the browser has already jumped to #anchor
  if (location.hash.length > 1) {
    const target = document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (target) requestAnimationFrame(() => target.scrollIntoView({ behavior: 'instant' }));
  }
})();
