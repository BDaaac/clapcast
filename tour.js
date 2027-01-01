/* Clapcast: живое демо для лендинга. Монтируется в <div id="tour-app"></div>.
   Без библиотек и сетевых запросов. Все классы с префиксом ct-, глобальных имён нет. */
(function () {
  "use strict";

  var ART = (document.documentElement.dataset.base || "") + "assets/tour/";
  var AFTER_SIGN = 10000;   // после команды камера ждёт ещё 10 секунд
  var AFTER_CLAP = 20000;   // после хлопка в демо даём время прочитать кнопки
  var MIC_LIMIT = 15000;

  var TEXT = {
    en: {
      region: "Clapcast demo: a small Windows desktop",
      desk: "Demo desktop", bar: "Taskbar", controls: "Demo controls",
      asleep: "Asleep", watching: "Watching", camOff: "Camera off",
      clap: "Clap", clapKey: "or press C", clapAgain: "She is already watching", clapUnlock: "to unlock",
      mic: "Clap for real", micAsk: "Waiting for permission. Cancel", micOn: "Listening. Clap! Or press to stop",
      micNote: "Uses your microphone until the first clap, 15 seconds at most. The sound never leaves this page.",
      reset: "Start over",
      s_min: "Palm, then fist", s_min_sub: "minimize all windows",
      s_shot: "Peace sign", s_shot_sub: "screenshot an area",
      s_lock: "Palms together", s_lock_sub: "lock the computer",
      s_tabs: "One finger", s_tabs_sub: "close all tabs",
      heard: "HEARD YOU!", done: "DONE!", missed: "MISSED!",
      c_wake: "Camera is on", c_min: "All windows minimized", c_shot: "Screenshot taken", c_lock: "Computer locked",
      c_tabs: "All tabs closed", c_miss: "Open a browser window first",
      idle: "Reina is asleep and the camera is off. Clap to wake her.",
      woke: "Heard you! The camera is on. Now pick a sign.",
      already: "She is already watching. Pick a sign.",
      needClap: "She is asleep and can't see your hands. Clap first.",
      reading: "Reading your hand…",
      r_min: "Every window is down. The boss may come in now. Taskbar icons bring them back.",
      r_minNone: "There was nothing left to minimize, but she did it anyway. Taskbar icons bring windows back.",
      r_shot: "Snap. In the real app Windows opens its snipping tool and you choose the area.",
      r_lock: "Locked. Click the screen or clap to get back in. Real Windows will still want your PIN.",
      unlocked: "Unlocked. Nobody saw anything.",
      needUnlock: "The screen is locked. Click it or clap first.",
      r_tabs: "All tabs closed. Yes, even the one you were saving for later.",
      r_miss: "The browser isn't in front, so nothing was closed. Click the browser, then try again.",
      r_missGone: "The browser is closed, so there is nothing to close. Open it from the taskbar, then try again.",
      ready: "The browser is in front now. Show one finger again.",
      dozed: "No more signs, so she dozed off and the camera is off. Clap to wake her.",
      restarted: "Everything is back in place. Clap to begin.",
      m_ask: "Your browser is asking about the microphone. That's for the clap, nothing else.",
      m_on: "Listening. One sharp clap, please.",
      m_time: "No clap in 15 seconds, so the microphone is off. Try again or use the Clap button.",
      m_off: "The microphone is off. The Clap button works without it.",
      m_denied: "No microphone access, no problem. The Clap button does the same thing.",
      m_none: "No microphone found. The Clap button does the same thing.",
      m_no: "This browser won't share a microphone here. The Clap button does the same thing.",
      browser: "Browser", music: "Music", notes: "Notes",
      st_open: "open", st_front: "in front", st_min: "minimized", st_closed: "closed",
      minimize: "Minimize {0}", tabsLabel: "Tabs", newTab: "New tab",
      newHead: "So much space", newBody: "Not a single tab left. Enjoy the silence.", restore: "Bring the tabs back",
      play: "Play", pause: "Pause", next: "Next track", prev: "Previous track", artist: "The Quiet Neighbours",
      mute: "Silent demo. The neighbours approve.",
      todo: "Today", thumb: "Screenshot saved. Dismiss it", thumbCap: "Screenshot", lockHint: "Click or clap to unlock",
      pages: [
        ["Cactus care", "cactus.example/care", "Cactus care", "Water it once a month. Spend the rest of the time apologizing."],
        ["Soup, step 1", "soup.example/step-1", "Soup for one", "Step 1: boil the water. Step 2: remember why you came to the kitchen."],
        ["Night trains", "trains.example/night", "Night trains", "The 23:40 leaves at 23:52. It always has."],
        ["Read later", "later.example/47", "Tab number 47", "You opened this in March. It still believes in you."]
      ],
      tracks: ["Night Bus", "Paper Umbrella", "Slow Elevator"],
      todos: ["Buy tea", "Call Grandma back", "Look busy at 3 pm"]
    },
    ru: {
      region: "Демо Clapcast: маленький рабочий стол Windows",
      desk: "Рабочий стол", bar: "Панель задач", controls: "Управление демо",
      asleep: "Сплю", watching: "Смотрю", camOff: "Камера выключена",
      clap: "Хлопнуть", clapKey: "или клавиша C", clapAgain: "Рейна уже смотрит", clapUnlock: "чтобы разблокировать",
      mic: "Хлопнуть по-настоящему", micAsk: "Жду разрешения. Отменить", micOn: "Слушаю. Хлопайте! Или нажмите, чтобы выключить",
      micNote: "Микрофон работает до первого хлопка, но не дольше 15 секунд. Звук не покидает эту страницу.",
      reset: "Начать заново",
      s_min: "Ладонь и кулак", s_min_sub: "свернуть все окна",
      s_shot: "Знак V", s_shot_sub: "скриншот области",
      s_lock: "Ладони вместе", s_lock_sub: "заблокировать компьютер",
      s_tabs: "Один палец", s_tabs_sub: "закрыть все вкладки",
      heard: "СЛЫШУ!", done: "ЕСТЬ!", missed: "МИМО!",
      c_wake: "Включаю камеру", c_min: "Все окна свёрнуты", c_shot: "Скриншот готов", c_lock: "Компьютер заблокирован",
      c_tabs: "Все вкладки закрыты", c_miss: "Сначала откройте окно браузера",
      idle: "Рейна спит, камера выключена. Хлопните, чтобы её разбудить.",
      woke: "Слышу! Камера включена. Теперь выберите жест.",
      already: "Рейна уже смотрит. Выберите жест.",
      needClap: "Рейна спит и не видит ваших рук. Сначала хлопните.",
      reading: "Рассматриваю руку…",
      r_min: "Все окна свёрнуты, начальник может заходить. Вернуть их можно значками на панели задач.",
      r_minNone: "Сворачивать было уже нечего, но Рейна старалась. Окна открываются с панели задач.",
      r_shot: "Щёлк. В самой программе откроются «Ножницы» Windows, и область вы выберете сами.",
      r_lock: "Заблокировано. Нажмите на экран или хлопните, чтобы вернуться. Настоящая Windows всё-таки спросит ПИН-код.",
      unlocked: "Разблокировано. Никто ничего не видел.",
      needUnlock: "Экран заблокирован. Нажмите на него или хлопните.",
      r_tabs: "Все вкладки закрыты. Да, и та, которую вы берегли на потом.",
      r_miss: "Впереди не браузер, поэтому ничего не закрылось. Нажмите на окно браузера и повторите жест.",
      r_missGone: "Браузер закрыт, закрывать нечего. Откройте его с панели задач и повторите жест.",
      ready: "Теперь браузер впереди. Покажите один палец ещё раз.",
      dozed: "Жестов больше не было, и Рейна уснула. Камера выключена. Хлопните, чтобы её разбудить.",
      restarted: "Всё снова на местах. Хлопните, чтобы начать.",
      m_ask: "Браузер спрашивает про микрофон. Он нужен только для хлопка.",
      m_on: "Слушаю. Хлопните один раз, резко.",
      m_time: "За 15 секунд хлопка не было, микрофон выключен. Попробуйте ещё раз или нажмите «Хлопнуть».",
      m_off: "Микрофон выключен. Кнопка «Хлопнуть» работает и без него.",
      m_denied: "Нет доступа к микрофону? Не беда: кнопка «Хлопнуть» делает то же самое.",
      m_none: "Микрофон не нашёлся. Кнопка «Хлопнуть» делает то же самое.",
      m_no: "Этот браузер не даёт здесь микрофон. Кнопка «Хлопнуть» делает то же самое.",
      browser: "Браузер", music: "Музыка", notes: "Заметки",
      st_open: "открыто", st_front: "впереди", st_min: "свёрнуто", st_closed: "закрыто",
      minimize: "Свернуть: {0}", tabsLabel: "Вкладки", newTab: "Новая вкладка",
      newHead: "Сколько места", newBody: "Ни одной вкладки. Наслаждайтесь тишиной.", restore: "Вернуть вкладки",
      play: "Играть", pause: "Пауза", next: "Следующий трек", prev: "Предыдущий трек", artist: "Тихие соседи",
      mute: "Демо без звука. Соседи одобряют.",
      todo: "На сегодня", thumb: "Скриншот сохранён. Убрать", thumbCap: "Скриншот", lockHint: "Нажмите или хлопните, чтобы войти",
      pages: [
        ["Уход за кактусом", "cactus.example/care", "Уход за кактусом", "Поливайте раз в месяц. Остальное время извиняйтесь."],
        ["Суп, шаг 1", "soup.example/step-1", "Суп на одного", "Шаг 1: вскипятите воду. Шаг 2: вспомните, зачем пришли на кухню."],
        ["Ночные поезда", "trains.example/night", "Ночные поезда", "Поезд в 23:40 отправляется в 23:52. Как и всегда."],
        ["На потом", "later.example/47", "Вкладка номер 47", "Вы открыли её в марте. Она всё ещё в вас верит."]
      ],
      tracks: ["Ночной автобус", "Бумажный зонт", "Медленный лифт"],
      todos: ["Купить чай", "Перезвонить бабушке", "В 15:00 изобразить работу"]
    }
  };

  /* --- значки ------------------------------------------------------------ */

  function hand(body, label) {
    return '<svg class="ct-hand" viewBox="0 0 48 48" aria-hidden="true" focusable="false" data-pose="' + label + '">' + body + "</svg>";
  }
  function line(d, w, c) { return '<path d="' + d + '" fill="none" stroke="' + (c || "#fff") + '" stroke-width="' + w + '" stroke-linecap="round" stroke-linejoin="round"/>'; }
  function over(d, w) { return line(d, w + 2.6, "#08090d") + line(d, w); }   // палец поверх ладони
  function cuff(d) { return '<path class="ct-cuff" d="' + d + '" stroke="#08090d" stroke-width="1.4"/>'; }
  var PALM = '<path d="M20 36.500 17.800 32.500 16.500 27.500 22.100 21 26.200 20.800 29.500 22.300 32 25.500 29 37Z" fill="#fff" stroke="#fff" stroke-width="4.200" stroke-linejoin="round"/>';
  var THUMB = line("M18 33 14.900 27 10.400 19", 4.6);
  var ICON = {
    palm: hand(line("M22.100 21 20.100 5.900", 4.2) + line("M26.200 21 28.700 4.400", 4.2) + line("M29.500 22.500 32.500 7.800", 3.9) +
      line("M32 25.500 37.400 15", 3.6) + THUMB + PALM + cuff("M16.300 37.500 14 44 32.200 46.300 31.700 39.500Z"), "palm"),
    fist: hand('<path d="M16.500 32 15.500 20 34.500 20 32.500 33.500Z" fill="#fff" stroke="#fff" stroke-width="7" stroke-linejoin="round"/>' +
      over("M17.200 12.500V20.500", 5) + over("M23 10.500V20.500", 5) + over("M28.800 11.500V21", 4.8) + over("M34.200 14.500V21.500", 4.4) +
      over("M14.200 25.500C17 27.500 22 28 26.500 26.500", 5) + cuff("M13.300 37.300 11.600 45 36.400 45 34.700 37.300Z"), "fist"),
    peace: hand(line("M22.100 21 17.500 5.500", 4.6) + line("M27 21 31.500 5", 4.6) + PALM +
      over("M29.200 19.500V26", 4.2) + over("M33.300 22.500V28", 3.8) + over("M15.500 24.500 20 30.500 27 29.500", 4.4) +
      cuff("M16.300 37.500 14 44 32.200 46.300 31.700 39.500Z"), "peace"),
    palms: hand('<path d="M23.200 5C21 5 20 7.500 19.300 11.500L17.800 21 12.500 29.500C11 32 11.300 34 12.800 36L17 41 23.200 34.500Z" fill="#fff"/>' +
      '<path d="M24.800 5C27 5 28 7.500 28.700 11.500L30.200 21 35.500 29.500C37 32 36.700 34 35.200 36L31 41 24.800 34.500Z" fill="#fff"/>' +
      line("M19.200 22.500 20.500 27.500", 1.5, "#08090d") + line("M28.800 22.500 27.500 27.500", 1.5, "#08090d") +
      cuff("M11 34.300 5.500 39.500 12.200 46.300 17.800 40.800Z") + cuff("M37 34.300 42.500 39.500 35.800 46.300 30.200 40.800Z") +
      line("M10.500 10.500 13.500 13.500M7.500 18H11.500M37.500 10.500 34.500 13.500M40.500 18H36.500", 1.8, "#eebf45"), "palms"),
    point: hand(line("M22.300 21 21 5", 4.6) + PALM + over("M26.300 17.500V25", 4.2) + over("M30 19V26", 4.1) + over("M33.600 22V28", 3.7) +
      over("M15.500 24.500 20 30.500 27 29.500", 4.4) + cuff("M16.300 37.500 14 44 32.200 46.300 31.700 39.500Z"), "point")
  };
  function glyph(d, extra) {
    return '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"' + (extra || "") + ">" + d + "</svg>";
  }
  var G = {
    browser: glyph('<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c5 5 5 13 0 18M12 3c-5 5-5 13 0 18"/>'),
    music: glyph('<path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/>'),
    notes: glyph('<path d="M5 3h14v18H5zM9 8h6M9 12h6M9 16h3"/>'),
    min: glyph('<path d="M5 13h14"/>'),
    play: glyph('<path d="M7 4l13 8-13 8z" fill="currentColor"/>'),
    pause: glyph('<path d="M8 5v14M16 5v14" stroke-width="4"/>'),
    next: glyph('<path d="M5 5l10 7-10 7z" fill="currentColor"/><path d="M19 5v14"/>'),
    prev: glyph('<path d="M19 5L9 12l10 7z" fill="currentColor"/><path d="M5 5v14"/>'),
    cam: glyph('<path d="M3 7h12v10H3zM15 11l6-3v8l-6-3"/><path class="ct-strike" d="M3 21L21 3"/>'),
    mic: glyph('<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>'),
    lock: glyph('<rect x="5" y="11" width="14" height="9" rx="1"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>'),
    clap: '<svg class="ct-clapicon" viewBox="0 0 48 48" aria-hidden="true" focusable="false"><path d="M22.700 11C20.500 11 19.500 13.500 18.800 17.500L17.300 26 12 34C10.500 36.500 10.800 38.500 12.300 40.500L17 46 22.700 39Z" fill="currentColor"/>' +
      '<path d="M25.300 11C27.500 11 28.500 13.500 29.200 17.500L30.700 26 36 34C37.500 36.500 37.200 38.500 35.700 40.500L31 46 25.300 39Z" fill="currentColor"/>' +
      '<path d="M24 2V6M13 5 15.500 9M35 5 32.500 9M5.500 13.500 10 16M42.500 13.500 38 16" fill="none" stroke="currentColor" stroke-width="3.400" stroke-linecap="round"/></svg>'
  };

  var SIGNS = [["min", ["palm", "fist"]], ["shot", ["peace"]], ["lock", ["palms"]], ["tabs", ["point"]]];
  var APPS = ["browser", "music", "notes"];

  /* --- разметка ---------------------------------------------------------- */

  function win(id, inner) {
    return '<section class="ct-win ct-win-' + id + '" data-win="' + id + '" data-ta="' + id + '">' +
      '<header class="ct-title">' + '<span class="ct-ico">' + G[id] + '</span><span class="ct-title-text" data-t="' + id + '"></span>' +
      '<button type="button" class="ct-min" data-min="' + id + '">' + G.min + "</button></header>" + inner + "</section>";
  }

  function markup() {
    return '<div class="ct-desk" role="group" data-ta="desk">' +
      '<div class="ct-wins">' +
        win("notes", '<div class="ct-notes"><b data-t="todo"></b><ul class="ct-todos">' + [0, 1, 2].map(function (i) {
          return '<li><button type="button" role="checkbox" class="ct-check" data-check="' + i + '"><i aria-hidden="true"></i><span></span></button></li>';
        }).join("") + "</ul></div>") +
        win("browser", '<div class="ct-tabs" role="group" data-ta="tabsLabel"></div><div class="ct-url"><span></span></div><div class="ct-page"></div>') +
        win("music", '<div class="ct-player"><div class="ct-cover" aria-hidden="true"><i></i><i></i><i></i><i></i></div><div class="ct-track"><b></b><span data-t="artist"></span></div>' +
          '<div class="ct-seek" aria-hidden="true"><i></i></div><div class="ct-keys">' +
          '<button type="button" data-player="prev" data-ta="prev">' + G.prev + '</button><button type="button" class="ct-play" data-player="toggle"></button>' +
          '<button type="button" data-player="next" data-ta="next">' + G.next + '</button></div><small data-t="mute"></small></div>') +
      "</div>" +
      '<div class="ct-card" aria-hidden="true"><div class="ct-plate"><div><b></b><span class="ct-hint" data-t="camOff"></span><span class="ct-left"><i></i></span></div></div>' +
        '<div class="ct-face"><div>' + ["asleep", "yawn", "awake"].map(function (n) {
          return '<img class="ct-' + n + '" src="' + ART + "reina-" + n + '.webp" alt="" width="300" height="300" loading="lazy" decoding="async">';
        }).join("") + '</div></div><div class="ct-zzz"><i>Z</i><i>Z</i><i>Z</i></div></div>' +
      '<div class="ct-bar" role="group" data-ta="bar"><span class="ct-start" aria-hidden="true"></span>' + APPS.map(function (id) {
        return '<button type="button" class="ct-task ct-task-' + id + '" data-task="' + id + '">' + G[id] + "</button>";
      }).join("") + '<span class="ct-tray" aria-hidden="true"><span class="ct-cam">' + G.cam + '</span><time class="ct-clock"></time></span></div>' +
      '<div class="ct-shot" aria-hidden="true"><i></i></div>' +
      '<button type="button" class="ct-thumb" data-ta="thumb" hidden><span class="ct-thumb-pic" aria-hidden="true"></span><span class="ct-thumb-cap" aria-hidden="true" data-t="thumbCap"></span></button>' +
      '<button type="button" class="ct-lock" data-ta="lockHint" hidden><time class="ct-clock"></time><span class="ct-lock-ico">' + G.lock + '</span><span class="ct-lock-hint" data-t="lockHint"></span></button>' +
      '<div class="ct-chip" aria-hidden="true"></div>' +
      '<div class="ct-cut" aria-hidden="true"></div>' +
      '<div class="ct-flash" aria-hidden="true"></div>' +
    "</div>" +
    '<p class="ct-status" role="status" aria-live="polite" aria-atomic="true"></p>' +
    '<div class="ct-strip" role="group" data-ta="controls">' +
      '<button type="button" class="ct-clap" aria-keyshortcuts="C"><span>' + G.clap + '<span class="ct-clap-text"><b data-t="clap"></b><small></small></span></span></button>' +
      '<div class="ct-signs">' + SIGNS.map(function (s) {
        return '<button type="button" class="ct-sign" data-sign="' + s[0] + '"><span class="ct-tiles">' + s[1].map(function (p) {
          return '<span class="ct-tile">' + ICON[p] + "</span>";
        }).join("") + '</span><span class="ct-sign-text"><b data-t="s_' + s[0] + '"></b><small data-t="s_' + s[0] + '_sub"></small></span></button>';
      }).join("") + "</div></div>" +
    '<div class="ct-foot"><button type="button" class="ct-mic" aria-describedby="ct-mic-note">' + G.mic + '<span></span><i class="ct-level" aria-hidden="true"><i></i></i></button>' +
      '<span class="ct-note" id="ct-mic-note" data-t="micNote"></span>' +
      '<button type="button" class="ct-reset" data-t="reset"></button></div>';
  }

  /* --- само демо --------------------------------------------------------- */

  function mount(host) {
    if (host.querySelector(".ct-root")) return;
    var root = document.createElement("div");
    root.className = "ct-root";
    root.tabIndex = -1;                       // щелчок по демо включает клавишу C
    root.setAttribute("role", "region");
    root.innerHTML = markup();
    host.appendChild(root);

    var $ = function (q) { return root.querySelector(q); };
    var $$ = function (q) { return Array.prototype.slice.call(root.querySelectorAll(q)); };
    var calm = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : { matches: false };
    var lang = pick(document.documentElement.lang);
    var S, tasks = [], frame = 0, last = 0, onScreen = true, drawnBrowser = "", cut = null;

    function pick(code) { return /^ru/i.test(String(code || "")) ? "ru" : "en"; }
    function t(key) { return TEXT[lang][key]; }

    function fresh() {
      return {
        awake: false, face: "asleep", left: 0, total: AFTER_CLAP, locked: false, busy: false,
        order: ["notes", "browser", "music"],
        win: { notes: "open", browser: "open", music: "open" },     // open, min, closed
        tab: 0, empty: false, track: 0, playing: false, pos: 0.32,
        checks: [false, false, true], status: "idle", missed: false, mic: "off"
      };
    }

    /* время идёт, только пока демо видно */
    function after(name, ms, fn) { cancel(name); tasks.push({ name: name, left: ms, fn: fn }); kick(); }
    function cancel(name) { tasks = tasks.filter(function (x) { return x.name !== name; }); }
    function live() { return onScreen && !document.hidden; }
    function kick() {
      if (!frame && live() && (tasks.length || S.awake || S.playing)) {
        last = performance.now();
        frame = requestAnimationFrame(step);
      }
    }
    function step(now) {
      frame = 0;
      var dt = Math.min(250, Math.max(0, now - last));
      var due = [];
      tasks.forEach(function (x) { x.left -= dt; if (x.left <= 0) due.push(x); });
      tasks = tasks.filter(function (x) { return x.left > 0; });
      due.forEach(function (x) { x.fn(); });
      if (S.awake && !S.busy) {
        S.left -= dt / S.total;
        if (S.left <= 0) doze();
      }
      if (S.playing) {
        S.pos += dt / 60000;
        if (S.pos >= 1) { S.pos = 0; S.track = (S.track + 1) % 3; render(); }
      }
      meters();
      last = now;
      if (!frame && live() && (tasks.length || S.awake || S.playing)) frame = requestAnimationFrame(step);
    }
    function visible() {
      root.classList.toggle("ct-paused", !live());
      if (!live()) {
        if (frame) { cancelAnimationFrame(frame); frame = 0; }
        if (mic.on()) stopMic("m_off");
      } else kick();
    }

    /* --- Рейна --- */
    function say(key) { S.status = key; }
    function wake() {
      S.awake = true; S.total = AFTER_CLAP; S.left = 1; S.face = "yawn";
      after("face", 350, function () { S.face = "awake"; render(); });
    }
    function doze() {
      S.awake = false; S.left = 0; S.face = "yawn"; say("dozed");
      after("face", 650, function () { S.face = "asleep"; render(); });
      render();
    }
    function clap() {
      if (mic.on()) stopMic();
      if (S.locked) {
        if (!S.awake) { wake(); banner("wake"); } else S.left = 1;
        S.locked = false; say("unlocked");
      } else if (S.awake) {
        if (!S.busy) { S.left = 1; say("already"); }
      } else {
        wake(); say("woke"); banner("wake");
      }
      render(); kick();
    }

    /* --- жесты --- */
    function sign(id) {
      if (S.busy) return;
      if (!S.awake) { say(S.locked ? "needUnlock" : "needClap"); nudge($(".ct-clap")); return render(); }
      if (S.locked) { say("needUnlock"); nudge($(".ct-lock")); return render(); }
      S.busy = true; S.left = 1; say("reading");
      hideCut(); dropShot();
      var poses = SIGNS.filter(function (s) { return s[0] === id; })[0][1];
      chip(poses, 0);
      if (poses.length > 1) after("pose", 480, function () { chip(poses, 1); });
      after("cast", poses.length > 1 ? 980 : 560, function () { chip(null); cast[id](); });
      render();
    }
    function finish(kind, caption, status, wait) {
      after("cast", wait, function () {
        S.busy = false; S.left = 1; S.total = kind === "fail" ? AFTER_CLAP : AFTER_SIGN;
        S.missed = kind === "fail";
        say(status); banner(kind, caption); render();
      });
    }
    var cast = {
      min: function () {
        var open = APPS.filter(function (id) { return S.win[id] === "open"; });
        open.forEach(function (id) { aim(id); S.win[id] = "min"; });
        render();
        finish("done", "c_min", open.length ? "r_min" : "r_minNone", 480);
      },
      shot: function () {
        var box = area(), el = $(".ct-shot");
        ["left", "top", "width", "height"].forEach(function (k) { el.firstChild.style[k] = box[k] + "px"; });
        el.classList.add("ct-on");
        after("cast", calm.matches ? 300 : 780, function () {
          el.classList.remove("ct-on");
          flash(); keepShot(box);
          finish("done", "c_shot", "r_shot", 420);
        });
      },
      lock: function () { S.locked = true; render(); finish("done", "c_lock", "r_lock", 380); },
      tabs: function () {
        if (front() === "browser") {
          S.win.browser = "closed"; S.empty = true; render();
          finish("done", "c_tabs", "r_tabs", 380);
        } else finish("fail", "c_miss", S.win.browser === "closed" ? "r_missGone" : "r_miss", 60);
      }
    };

    /* --- окна --- */
    function front() {
      var up = S.order.filter(function (id) { return S.win[id] === "open"; });
      return up[up.length - 1];
    }
    function raise(id) {
      if (S.win[id] === "open" && front() === id) return;
      S.order = S.order.filter(function (x) { return x !== id; }).concat(id);
      S.win[id] = "open";
      if (S.missed && id === "browser" && S.awake && !S.busy) { say("ready"); S.missed = false; }
      render();
    }
    function minimize(id) { aim(id); S.win[id] = "min"; render(); }
    function aim(id) {                        // куда улетает окно: к своему значку
      var w = $('[data-win="' + id + '"]'), b = $('[data-task="' + id + '"]'), bar = $(".ct-bar");
      w.style.setProperty("--ct-dx", (bar.offsetLeft + b.offsetLeft + b.offsetWidth / 2 - w.offsetLeft - w.offsetWidth / 2) + "px");
      w.style.setProperty("--ct-dy", (bar.offsetTop + bar.offsetHeight / 2 - w.offsetTop - w.offsetHeight / 2) + "px");
    }
    function toggleTask(id) {
      if (S.win[id] === "open" && front() === id) minimize(id); else raise(id);
    }

    /* --- скриншот --- */
    function area() {
      var desk = $(".ct-wins"), W = desk.clientWidth, H = desk.clientHeight, id = front();
      var x = W * 0.2, y = H * 0.18, w = W * 0.6, h = H * 0.6;
      if (id) {
        var el = $('[data-win="' + id + '"]');
        x = el.offsetLeft - 14; y = el.offsetTop - 14; w = el.offsetWidth + 28; h = el.offsetHeight + 28;
      }
      var left = Math.max(4, x), top = Math.max(4, y);
      return { left: left, top: top, width: Math.min(W - 4, x + w) - left, height: Math.min(H - 4, y + h) - top };
    }
    function keepShot(box) {
      var src = $(".ct-wins"), copy = src.cloneNode(true), thumb = $(".ct-thumb"), pic = $(".ct-thumb-pic");
      var k = Math.min(150 / box.width, 96 / box.height) * (root.clientWidth < 620 ? 0.72 : 1);
      copy.className += " ct-copy";
      copy.setAttribute("inert", "");
      [].forEach.call(copy.querySelectorAll("button"), function (b) { b.outerHTML = b.outerHTML.replace(/^<button/, "<span").replace(/button>$/, "span>"); });
      [].forEach.call(copy.querySelectorAll("[role]"), function (b) { b.removeAttribute("role"); });
      copy.style.width = src.clientWidth + "px";
      copy.style.height = src.clientHeight + "px";
      copy.style.transform = "scale(" + k + ") translate(" + -box.left + "px," + -box.top + "px)";
      pic.style.width = Math.round(box.width * k) + "px";
      pic.style.height = Math.round(box.height * k) + "px";
      pic.textContent = "";
      pic.appendChild(copy);
      thumb.hidden = false;
    }
    function dropShot() { $(".ct-thumb").hidden = true; $(".ct-thumb-pic").textContent = ""; $(".ct-shot").classList.remove("ct-on"); }
    function flash() {
      if (calm.matches) return;
      var f = $(".ct-flash");
      f.classList.add("ct-on");
      after("flash", 60, function () { f.classList.remove("ct-on"); });
    }

    /* --- плашки и баннер --- */
    function chip(poses, now) {
      var el = $(".ct-chip");
      el.classList.toggle("ct-on", !!poses);
      if (poses) el.innerHTML = poses.map(function (p, i) {
        return '<span class="ct-tile' + (i === now ? " ct-now" : "") + '">' + ICON[p] + "</span>";
      }).join("");
    }
    function nudge(el) {
      el.classList.remove("ct-nudge");
      void el.offsetWidth;
      el.classList.add("ct-nudge");
      after("nudge", 500, function () { el.classList.remove("ct-nudge"); });
    }
    var LOOK = {   // рисунок, цвет плиты, текст, возглас, кадр: центр и размер (как в skin.py)
      wake: ["cut-wake", "#eebf45", "#08090d", "heard", 0.47, 0.50, 768],
      done: ["cut-done", "#d9447c", "#08090d", "done", 0.40, 0.50, 694],
      fail: ["cut-fail", "#ffffff", "#b3002d", "missed", 0.52, 0.47, 860]
    };
    function banner(kind, caption) {
      cut = { kind: kind, caption: caption || "c_wake" };
      drawCut();
      var el = $(".ct-cut");
      el.classList.remove("ct-on");
      void el.offsetWidth;
      el.classList.add("ct-on");
      after("cut", 1600, hideCut);
    }
    function hideCut() { cancel("cut"); $(".ct-cut").classList.remove("ct-on"); }
    function drawCut() {
      if (!cut) return;
      var L = LOOK[cut.kind], w = L[6], h = w * 3 / 7, strip = "34,46 812,14 786,200 8,228";
      $(".ct-cut").innerHTML = '<svg viewBox="0 0 820 244" focusable="false"><defs><clipPath id="ct-strip"><polygon points="' + strip + '"/></clipPath>' +
        '<clipPath id="ct-side"><polygon points="365,0 820,0 820,244 314,244"/></clipPath>' +
        '<pattern id="ct-lines" width="15" height="15" patternUnits="userSpaceOnUse" patternTransform="rotate(20)"><path d="M3 0V15" stroke="#08090d" stroke-opacity=".18" stroke-width="5"/></pattern></defs>' +
        '<polygon points="' + strip + '" transform="translate(6 7)" fill="#08090d"/>' +
        '<g clip-path="url(#ct-strip)"><rect width="820" height="244" fill="' + L[1] + '"/><rect width="820" height="244" fill="url(#ct-lines)"/>' +
        '<g clip-path="url(#ct-side)"><image href="' + ART + L[0] + '.webp" x="' + (578 - L[4] * w) + '" y="' + (121 - L[5] * h) + '" width="' + w + '" height="' + h + '" transform="rotate(-2.200 578 121)"/></g>' +
        '<path d="M365 0 314 244" stroke="#08090d" stroke-width="9"/></g>' +
        '<polygon points="' + strip + '" fill="none" stroke="#08090d" stroke-width="5"/><path d="M38 40 814 8" stroke="' + L[1] + '" stroke-width="5"/>' +
        '<g transform="translate(170 137) rotate(-5)"><polygon points="-121,-39 159,-43 145,-9 163,-13 139,57 -143,61 -129,25 -147,29" fill="#08090d"/>' +
        '<polygon points="-129,-48 151,-52 137,-18 155,-22 131,48 -151,52 -137,16 -155,20" fill="' + L[1] + '" stroke="#08090d" stroke-width="5"/>' +
        '<text class="ct-shout" text-anchor="middle" fill="' + L[2] + '" font-size="74" y="26">' + t(L[3]) + "</text></g></svg><span>" + t(cut.caption) + "</span>";
      var word = $(".ct-shout"), size = 74;
      try {
        var wide = word.getComputedTextLength();
        if (wide > 240) size = 74 * 240 / wide;
      } catch (e) { size = 52; }
      word.setAttribute("font-size", size.toFixed(1));
      word.setAttribute("y", (size * 0.36).toFixed(1));
    }

    /* --- микрофон: только по нажатию, звук разбирается на месте --- */
    var mic = { turn: 0, stream: null, ctx: null, poll: 0, limit: 0, on: function () { return S.mic !== "off"; } };
    function stopMic(status) {
      mic.turn++;
      clearInterval(mic.poll); clearTimeout(mic.limit);
      if (mic.stream) mic.stream.getTracks().forEach(function (x) { x.stop(); });
      if (mic.ctx) try { mic.ctx.close(); } catch (e) { /* уже закрыт */ }
      mic.stream = mic.ctx = null;
      S.mic = "off";
      $(".ct-level").firstChild.style.transform = "";
      if (status) say(status);
      render();
    }
    function startMic() {
      var Ctx = window.AudioContext || window.webkitAudioContext;
      if (S.awake && !S.locked) { say("already"); return render(); }
      if (!Ctx || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) { say("m_no"); return render(); }
      var turn = ++mic.turn;
      S.mic = "ask"; say("m_ask"); render();
      try { mic.ctx = new Ctx(); if (mic.ctx.resume) mic.ctx.resume(); } catch (e) { return stopMic("m_no"); }
      navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } }).then(function (stream) {
        if (turn !== mic.turn) { stream.getTracks().forEach(function (x) { x.stop(); }); return; }
        mic.stream = stream;
        S.mic = "on"; say("m_on"); render();
        listen(turn);
        mic.limit = setTimeout(function () { stopMic("m_time"); }, MIC_LIMIT);
        stream.getTracks()[0].onended = function () { if (turn === mic.turn) stopMic("m_off"); };
      }).catch(function (e) {
        if (turn !== mic.turn) return;
        stopMic(e && e.name === "NotFoundError" ? "m_none" : e && /NotAllowed|Security/.test(e.name) ? "m_denied" : "m_no");
      });
    }
    function listen(turn) {
      var node = mic.ctx.createAnalyser(), rate = mic.ctx.sampleRate;
      node.fftSize = 2048;
      mic.ctx.createMediaStreamSource(mic.stream).connect(node);
      var data = new Float32Array(2048), floor = 0.01, hit = null, rest = 12;   // первые кадры только слушаем фон
      var bar = $(".ct-level").firstChild;
      mic.poll = setInterval(function () {
        if (turn !== mic.turn) return;
        node.getFloatTimeDomainData(data);
        var peak = 0, sum = 0, diff = 0, i, from = 2048 - Math.min(2048, Math.round(rate * 0.022));
        for (i = from; i < 2048; i++) {
          var v = Math.abs(data[i]);
          if (v > peak) peak = v;
          sum += v;
          diff += Math.abs(data[i] - data[i - 1]);
        }
        bar.style.transform = "scaleX(" + Math.min(1, peak * 1.6).toFixed(2) + ")";
        if (rest > 0) { rest--; floor += (Math.min(peak, 0.1) - floor) * 0.2; return; }
        if (hit) {
          hit.n++;
          hit.peak = Math.max(hit.peak, hit.n < 3 ? peak : 0);
          if (hit.n >= 8) {                   // через 160 мс хлопок уже стих, а голос тянется
            var short = peak < hit.peak * 0.35;
            hit = null;
            if (short) { stopMic(); clap(); } else rest = 10;
          }
          return;
        }
        // резкий удар над фоном, и в нём много высоких частот: глухой стук не подойдёт
        var bright = sum ? diff / sum * rate / 48000 : 0;
        if (peak > 0.12 && peak > floor * 6 && bright > 0.09) hit = { peak: peak, n: 0 };
        else floor += (peak - floor) * 0.05;
      }, 20);
    }

    /* --- вывод --- */
    function meters() {
      $(".ct-left").firstChild.style.transform = "scaleX(" + Math.max(0, S.left).toFixed(3) + ")";
      $(".ct-seek").firstChild.style.transform = "scaleX(" + S.pos.toFixed(4) + ")";
    }
    function put(el, text) { if (el.textContent !== text) el.textContent = text; }
    function drawBrowser() {
      var key = [lang, S.tab, S.empty].join();
      if (key === drawnBrowser) return;
      drawnBrowser = key;
      var tabs = $(".ct-tabs"), page = $(".ct-page"), had = root.contains(document.activeElement) && document.activeElement.getAttribute("data-tab");
      var pages = t("pages"), cur = S.empty ? [t("newTab"), "", t("newHead"), t("newBody")] : pages[S.tab];
      tabs.innerHTML = S.empty ? '<span class="ct-tab ct-cur">' + cur[0] + "</span>" : pages.map(function (p, i) {
        return '<button type="button" class="ct-tab' + (i === S.tab ? ' ct-cur" aria-current="true' : "") + '" data-tab="' + i + '">' + p[0] + "</button>";
      }).join("");
      put($(".ct-url span"), cur[1] || "…");
      page.innerHTML = '<b class="ct-h">' + cur[2] + "</b><p>" + cur[3] + "</p>" + (S.empty
        ? '<button type="button" class="ct-restore" data-restore>' + t("restore") + "</button>"
        : '<span class="ct-lines" aria-hidden="true"><i></i><i></i><i></i></span>');
      page.setAttribute("data-page", S.empty ? "new" : S.tab);
      if (had !== null && had !== false) { var again = tabs.querySelector('[data-tab="' + had + '"]'); if (again) again.focus({ preventScroll: true }); }
    }
    function render() {
      var top = front(), up = S.awake && !S.locked;
      root.lang = lang;
      root.setAttribute("aria-label", t("region"));
      $$("[data-t]").forEach(function (el) { put(el, t(el.getAttribute("data-t"))); });
      $$("[data-ta]").forEach(function (el) { el.setAttribute("aria-label", t(el.getAttribute("data-ta"))); });
      root.classList.toggle("ct-awake", S.awake);
      root.classList.toggle("ct-locked", S.locked);
      root.classList.toggle("ct-playing", S.playing);
      root.setAttribute("data-face", S.face);
      put($(".ct-plate b"), S.awake ? t("watching") : t("asleep"));
      put($(".ct-status"), t(S.status));

      drawBrowser();
      APPS.forEach(function (id) {
        var el = $('[data-win="' + id + '"]'), state = S.win[id], b = $('[data-task="' + id + '"]');
        el.classList.toggle("ct-is-min", state === "min");
        el.classList.toggle("ct-is-closed", state === "closed");
        el.classList.toggle("ct-front", id === top);
        el.style.zIndex = S.order.indexOf(id) + 1;
        el.toggleAttribute("inert", state !== "open");
        $('[data-min="' + id + '"]').setAttribute("aria-label", t("minimize").replace("{0}", t(id)));
        b.setAttribute("aria-label", t(id) + ", " + t(state === "min" ? "st_min" : state === "closed" ? "st_closed" : id === top ? "st_front" : "st_open"));
        b.classList.toggle("ct-run", state !== "closed");
        b.classList.toggle("ct-cur", id === top);
      });
      $$(".ct-check").forEach(function (el, i) {
        if (i >= S.checks.length) return;        // дальше идёт копия окон на скриншоте
        el.setAttribute("aria-checked", S.checks[i]);
        put(el.lastChild, t("todos")[i]);
      });
      put($(".ct-track b"), t("tracks")[S.track]);
      $(".ct-cover").setAttribute("data-track", S.track);
      var play = $(".ct-play"), mode = S.playing ? "pause" : "play";
      if (play.getAttribute("data-mode") !== mode) { play.innerHTML = G[mode]; play.setAttribute("data-mode", mode); }
      play.setAttribute("aria-label", t(mode));

      [".ct-wins", ".ct-bar"].forEach(function (q) { $(q).toggleAttribute("inert", S.locked); });
      var lock = $(".ct-lock");
      if (!S.locked && !lock.hidden && document.activeElement === lock) root.focus({ preventScroll: true });
      lock.hidden = !S.locked;
      var now = new Date().toLocaleTimeString(lang === "ru" ? "ru-RU" : "en-GB", { hour: "2-digit", minute: "2-digit" });
      $$(".ct-clock").forEach(function (el) { put(el, now); });

      put($(".ct-clap small"), S.locked ? t("clapUnlock") : S.awake ? t("clapAgain") : t("clapKey"));
      $$(".ct-sign").forEach(function (el) { el.setAttribute("aria-disabled", String(!up)); });
      var m = $(".ct-mic");
      m.classList.toggle("ct-on", S.mic === "on");
      put(m.querySelector("span"), t(S.mic === "on" ? "micOn" : S.mic === "ask" ? "micAsk" : "mic"));
      meters();
    }

    function reset() {
      if (S && mic.on()) stopMic();
      tasks = [];
      S = fresh(); S.status = "restarted";
      cut = null; chip(null); hideCut(); dropShot();
      $(".ct-flash").classList.remove("ct-on");
      $$(".ct-nudge").forEach(function (el) { el.classList.remove("ct-nudge"); });
      render();
    }

    /* --- события --- */
    root.addEventListener("click", function (e) {
      var b = e.target.closest("button");
      if (!b || !root.contains(b)) return;
      var d = b.dataset;
      if (b.matches(".ct-clap")) clap();
      else if (d.sign) sign(d.sign);
      else if (d.task) toggleTask(d.task);
      else if (d.min) { minimize(d.min); $('[data-task="' + d.min + '"]').focus({ preventScroll: true }); }
      else if (d.tab) { S.tab = +d.tab; render(); }
      else if ("restore" in d) { S.empty = false; S.tab = 0; render(); $('[data-tab="0"]').focus({ preventScroll: true }); }
      else if (d.check) { S.checks[+d.check] = !S.checks[+d.check]; render(); }
      else if (d.player) {
        if (d.player === "toggle") S.playing = !S.playing;
        else { S.track = (S.track + (d.player === "next" ? 1 : 2)) % 3; S.pos = 0; }
        render(); kick();
      } else if (b.matches(".ct-lock")) { S.locked = false; say("unlocked"); render(); }
      else if (b.matches(".ct-thumb")) { dropShot(); root.focus({ preventScroll: true }); }
      else if (b.matches(".ct-mic")) { if (mic.on()) stopMic("m_off"); else startMic(); }
      else if (b.matches(".ct-reset")) reset();
    });
    function touchWindow(e) {
      var w = e.target.closest("[data-win]");
      if (w && !w.hasAttribute("inert") && !w.closest(".ct-copy")) raise(w.getAttribute("data-win"));
    }
    root.addEventListener("pointerdown", touchWindow);
    root.addEventListener("focusin", touchWindow);
    root.addEventListener("keydown", function (e) {
      if (e.ctrlKey || e.altKey || e.metaKey || e.repeat) return;
      if (e.code === "KeyC" || e.key === "c" || e.key === "C") { e.preventDefault(); clap(); }
    });
    document.addEventListener("langchange", function (e) {
      if (e.detail !== "en" && e.detail !== "ru") return;
      lang = e.detail;
      render(); drawCut();
    });
    document.addEventListener("visibilitychange", visible);
    window.addEventListener("pagehide", function () { if (mic.on()) stopMic("m_off"); });
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (list) {
        onScreen = list[list.length - 1].isIntersecting;
        visible();
        if (onScreen && !root.dataset.ready) {      // баннеры заранее, но не раньше, чем демо показалось
          root.dataset.ready = "1";
          Object.keys(LOOK).forEach(function (k) { new Image().src = ART + LOOK[k][0] + ".webp"; });
        }
      }).observe(root);
    }

    S = fresh();
    render();
    visible();
  }

  function start() { var host = document.getElementById("tour-app"); if (host) mount(host); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
