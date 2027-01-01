"""Язык интерфейса. Фразы в коде русские, здесь их английские пары."""
import ctypes

LANGUAGES = {"en": "English", "ru": "Русский"}
RUSSIAN_READERS = {0x19, 0x22, 0x23, 0x3F}      # Windows на русском, украинском, белорусском, казахском
current = "ru"


def system_language():
    try:
        code = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
    except (AttributeError, OSError):
        return "en"
    return "ru" if code in RUSSIAN_READERS else "en"


def choose(code):
    """Пустой или незнакомый код: язык Windows."""
    global current
    current = code if code in LANGUAGES else system_language()


def tr(text, *args, code=None):
    """Фраза на выбранном языке. {0}, {1} заменяются на args. После | пояснение, его не видно."""
    if (code or current) == "en":
        text = EN.get(text, text)
    text = text.split("|")[0]
    return text.format(*args) if args else text


EN = {
    # окно и состояния
    "Жесты": "Clapcast",
    "Пауза": "Paused",
    "Пауза|кнопка": "Pause",
    "Камера и микрофон выключены. Разбудить: {0} или кнопка.":
        "Camera and microphone are off. Wake me with {0} or the button.",
    "Сбой!": "Oh no!",
    "Есть!": "Done!",
    "Есть! ": "Done! ",
    "Понятно!": "Got it!",
    "Слышу!": "Heard you!",
    "Включаю": "Waking up",
    "Включаю камеру.": "Turning the camera on.",
    "Включаю камеру": "Turning the camera on",
    "Включаю камеру…": "Turning the camera on…",
    "Не вижу!": "Can't see!",
    "Дальше!": "Next!",
    "{0}: поза {1} из {2}": "{0}: pose {1} of {2}",
    "Покажи жест": "Show a sign",
    "Тренировка: команды не выполняются.": "Practice mode: commands won't run.",
    "Камера выключится сама, когда жестов нет.": "The camera turns itself off when there are no gestures.",
    "Не слышу!": "Can't hear!",
    "{0}. Камеру можно включить кнопкой или {1}.": "{0}. You can still turn the camera on with the button or {1}.",
    "Не мешаю": "Keeping quiet",
    "{0} использует микрофон: хлопки не слушаю. Камера включается через {1}.":
        "{0} is using the microphone, so I'm ignoring claps. Use {1} to turn the camera on.",
    "Хлопните два раза подряд": "Clap twice",
    "Хлопните два раза, и камера выключится. Без жестов она выключится сама.":
        "Clap twice to turn the camera off. With no signs it turns off by itself.",
    "Хлопните в ладоши": "Clap your hands",
    "Жду хлопок": "Clap for me",
    "{0} или нажмите {1}: камера включится.": "{0} or press {1} to turn the camera on.",
    "Новый жест": "New gesture",
    "Шпаргалка": "Cheat sheet",
    "Настройки": "Settings",
    "Повторить: микрофон": "Retry microphone",
    "Сработало случайно": "That wasn't a clap",
    "Открыть": "Open",
    "Выход": "Quit",
    "Включить камеру": "Turn camera on",
    "Выключить камеру": "Turn camera off",
    "Продолжить": "Resume",
    "Вернуть «{0}»": "Restore “{0}”",
    "Жестов пока нет. Нажмите «Новый жест», загрузите фото или снимите руку камерой и выберите действие.":
        "No gestures yet. Click “New gesture”, load a photo or film your hand, then pick a command.",
    "Команда «{0}» включена": "“{0}” is enabled",
    "Включить или выключить команду": "Turn this gesture on or off",
    "Не срабатывает? Проверить и переснять": "Not working? Test it and film it again",
    "Изменить команду": "Edit gesture",
    "Удалить команду": "Delete gesture",
    "«{0}» и «{1}» легко перепутать: {2}.": "“{0}” and “{1}” are easy to mix up: {2}.",
    "«{0}» не сработала: {1}": "“{0}” didn't work: {1}",
    "Закрыто: {0}": "Closed: {0}",
    "Теперь хлопок нужен громче.": "Got it, you'll need to clap louder now.",
    "Хлопок уже нужен громкий. Если мешает шум, включите двойной хлопок в настройках.":
        "Claps already have to be loud. If noise keeps waking me, turn on double clap in Settings.",
    "Микрофон не работает": "The microphone isn't working",
    "Микрофон не работает: {0}": "The microphone isn't working: {0}",
    "Микрофон не работает. Камера включается кнопкой или {0}":
        "No microphone. Use the button or {0} instead",
    "Клавиши {0} заняты другой программой. Выберите другие в настройках.":
        "{0} is taken by another app. Pick different keys in Settings.",
    "Не удалось сохранить команды: {0}": "Couldn't save your gestures: {0}",
    "Не удалось сохранить настройки: {0}": "Couldn't save the settings: {0}",
    "Программа работает в трее и ждёт хлопок. Выйти можно через её значок.":
        "I'm still here in the tray, waiting for a clap. Right-click my icon to quit.",
    "Файл с жестами был повреждён, взял последнюю копию.":
        "The gestures file was damaged, so I restored the latest backup.",
    # плашка и баннеры
    "Дальше?": "Next?",
    "Держи!": "Hold it!",
    "Кто управляет? Поднимите ладонь": "Who's in charge? Raise your palm",
    "Поднимите ладонь: кто управляет?": "Raise your palm: who's in charge?",
    "Не узнал жест": "Didn't recognize that",
    "Не увидел руку": "Didn't see a hand",
    "СЛЫШУ!": "HEARD YOU!",
    "ЕСТЬ!": "DONE!",
    "МИМО!": "MISSED!",
    # телевизор и переключатель
    "ВКЛ": "ON",
    "ВЫКЛ": "OFF",
    "КАМЕРА": "CAMERA",
    "МИКРОФОН": "MICROPHONE",
    "НАСТРОЙКА": "TUNING",
    "камера включается": "camera is starting",
    "ПАУЗА": "PAUSED",
    "хлопки не слушаю": "not listening for claps",
    "Микрофон слушает": "The microphone is listening",
    "Камера включается": "The camera is starting",
    "Изображение с камеры": "Camera image",
    # шпаргалка
    "Включённых жестов пока нет.": "No gestures are enabled yet.",
    "В тренировке жесты узнаются, но команды не выполняются.":
        "In practice mode gestures are recognized, but commands don't run.",
    "Показывайте жесты: команды не выполняются.": "Show your gestures: commands won't run.",
    "Потренироваться": "Practice",
    "Закончить": "Finish",
    "Закрыть": "Close",
    "Узнал: {0}": "Recognized: {0}",
    # редактор жеста
    "Новая команда": "New gesture",
    "Изменить жест": "Edit gesture",
    "Жест": "Gesture",
    "Одна поза: её нужно подержать около секунды. Несколько поз: показать по порядку, например ладонь, "
    "потом кулак. Для двух рук есть готовый жест «Ладони вместе»: разведите открытые ладони и сложите.":
        "One pose: hold it for about a second. Several poses: show them in order, for example a palm, "
        "then a fist. For two hands there is a ready-made gesture, “Palms together”: hold your open "
        "palms apart, then bring them together.",
    "Загрузить фото…": "Load photos…",
    "Снять с камеры": "Use the camera",
    "Снять через 3 секунды": "Capture in 3 seconds",
    "Снимаю через 3…": "Capturing in 3…",
    "Снимаю через {0}…": "Capturing in {0}…",
    "Держите руку…": "Hold still…",
    "Попробовать жест": "Test the gesture",
    "Закончить пробу": "Stop testing",
    "Что делать": "Command",
    "Название": "Name",
    "Можно не заполнять": "Optional",
    "Отмена": "Cancel",
    "Сохранить": "Save",
    "Поз пока нет. Загрузите фото, перетащите их сюда или": "No poses yet. Load photos, drop them here, or use",
    "Ладони вместе": "Palms together",
    "Переместить раньше": "Move earlier",
    "Переснять эту позу": "Film this pose again",
    "Удалить позу": "Delete pose",
    "Фото жеста": "Gesture photos",
    "Фото (*.jpg *.jpeg *.png *.webp *.bmp)": "Photos (*.jpg *.jpeg *.png *.webp *.bmp)",
    "Покажите жест. Команда при пробе не выполняется.": "Show the gesture. The command won't run during a test.",
    "Разведите открытые ладони и сложите их.": "Hold your open palms apart, then bring them together.",
    "Не узнаю позу {0}. Переснимите её кнопкой ↻ под рисунком.":
        "I can't recognize pose {0}. Film it again with the ↻ button under its picture.",
    "Жду позу {0} из {1}": "Waiting for pose {0} of {1}",
    "Получилось! Распознано раз: {0}": "It works! Times recognized: {0}",
    "Руку было плохо видно или она двигалась. Покажите кисть целиком и подержите её секунду.":
        "Your hand was hard to see or it moved. Show the whole hand and hold it still for a second.",
    "К жесту «Ладони вместе» нельзя добавить другие позы.": "“Palms together” can't be combined with other poses.",
    "В жесте может быть не больше {0} поз.": "A gesture can have up to {0} poses.",
    "Добавьте хотя бы одну позу.": "Add at least one pose.",
    "Позы {0} и {1} слишком похожи. Замените одну из них.": "Poses {0} and {1} are too similar. Replace one of them.",
    "Не сохранено. {0}": "Not saved. {0}",
    "Не сохранено. Измените жест или замените старую команду.": "Not saved. Change the gesture or replace the old one.",
    "Не сохранено. Жест мешает команде «{0}»: {1}. Начните с другой позы.":
        "Not saved. This gesture clashes with “{0}”: {1}. Start with a different pose.",
    "Не сохранено. Измените жест, чтобы он отличался от «{0}».":
        "Not saved. Change the gesture so it differs from “{0}”.",
    "один жест начинается так же, как другой целиком": "one gesture starts exactly like the other one",
    "все позы почти одинаковые": "all the poses are almost the same",
    "Жест уже занят": "Gesture already in use",
    "Этот жест сейчас запускает команду «{0}». Заменить её новой?":
        "This gesture already runs “{0}”. Replace it with the new one?",
    "Заменить": "Replace",
    "Жесты легко перепутать": "These gestures are easy to mix up",
    "Позы почти одинаковые: камера может выполнить не ту команду. Лучше заменить одну из поз.":
        "The poses are almost the same, so the camera may run the wrong command. "
        "It's better to replace one of them.",
    "Сохранить всё равно": "Save anyway",
    # выбор команды
    "Своё": "Your own",
    "Открыть программу, файл или сайт…": "Open an app, file or website…",
    "Нажать своё сочетание клавиш…": "Press a custom shortcut…",
    "Напечатать готовый текст…": "Type a saved text…",
    "youtube.com или путь к программе": "youtube.com or a path to an app",
    "Выбрать файл…": "Choose a file…",
    "Например, ваш адрес или шаблон ответа": "For example, your address or a reply template",
    "Что открывать жестом": "What should the gesture open",
    "Открыть {0}": "Open {0}",
    "Нажать {0}": "Press {0}",
    "Напечатать «{0}»": "Type “{0}”",
    "Укажите программу, файл или сайт.": "Enter an app, a file or a website.",
    "Введите текст, который нужно печатать.": "Enter the text to type.",
    "Окна": "Windows",
    "Свернуть все окна": "Minimize all windows",
    "Показать рабочий стол / вернуть окна": "Show desktop / restore windows",
    "Закрыть активное окно": "Close the active window",
    "Развернуть окно": "Maximize window",
    "Окно на левую половину": "Snap window left",
    "Окно на правую половину": "Snap window right",
    "Переключиться на прошлое окно": "Switch to the last window",
    "Показать все открытые окна": "Show all open windows",
    "Следующий рабочий стол": "Next desktop",
    "Предыдущий рабочий стол": "Previous desktop",
    "Вкладки браузера": "Browser tabs",
    "Закрыть вкладку": "Close tab",
    "Закрыть все вкладки (окно браузера)": "Close all tabs (browser window)",
    "Вернуть закрытую вкладку": "Reopen closed tab",
    "Новая вкладка": "New tab",
    "Следующая вкладка": "Next tab",
    "Предыдущая вкладка": "Previous tab",
    "Обновить страницу": "Refresh page",
    "Музыка и видео": "Music and video",
    "Пауза / продолжить": "Play / pause",
    "Следующий трек": "Next track",
    "Предыдущий трек": "Previous track",
    "Громче на 10%": "Volume up 10%",
    "Тише на 10%": "Volume down 10%",
    "Выключить / включить звук": "Mute / unmute",
    "Эта программа": "This app",
    "Уснуть до следующего хлопка": "Sleep until the next clap",
    "Пауза: выключить и микрофон": "Pause: microphone off too",
    "Экран и система": "Screen and system",
    "Скриншот области": "Screenshot an area",
    "Скриншот экрана в папку «Изображения»": "Save a full screenshot to Pictures",
    "Заблокировать компьютер": "Lock the computer",
    "Голосовой ввод текста": "Voice typing",
    "Открыть Проводник": "Open File Explorer",
    "Страница или слайд вперёд": "Next page or slide",
    "Страница или слайд назад": "Previous page or slide",
    # Рэйна в углу экрана
    "Просыпаюсь": "Waking up",
    "Скрыть до следующего хлопка": "Hide until the next clap",
    "Смотрю": "Watching",
    "Сплю": "Asleep",
    "Хлопки не слышу": "Not listening for claps",
    "Хлопните, и я проснусь": "Clap to wake me",
    "Хлопните два раза, и я проснусь": "Clap twice to wake me",
    "Разбудить: {0}": "Wake me: {0}",
    "Уже смотрю! Покажи жест": "Already watching! Show a sign",
    # настройки
    "Хлопните 3 раза": "Clap 3 times",
    "Нажмите кнопку и хлопните как обычно: громкость подберу сам.":
        "Click the button and clap as you normally do. I'll set the threshold for you.",
    "Включать и выключать камеру двойным хлопком": "Turn the camera on and off with a double clap",
    "Основная": "Main",
    "Вторая": "Second",
    "Третья": "Third",
    " сек": " s",
    "Все: большие и маленькие": "All: big and small",
    "Тихо: только маленькие": "Quiet: small ones only",
    "Только ошибки": "Errors only",
    "Не показывать баннеры на демонстрации экрана": "Hide banners when sharing the screen",
    "Не мешать во время звонков": "Stay out of the way during calls",
    "Пока микрофон занят другой программой, хлопки не включают камеру":
        "Claps won't turn the camera on while another app is using the microphone",
    "Запускать вместе с Windows": "Start with Windows",
    "Громкость сейчас": "Microphone level",
    "Порог хлопка": "Clap threshold",
    "Камера": "Camera",
    "Выключать камеру без жестов через": "Turn the idle camera off after",
    "Включить камеру клавишами": "Camera shortcut",
    "Открыть шпаргалку клавишами": "Cheat sheet shortcut",
    "Баннеры": "Banners",
    "Хлопайте с паузой около секунды: 0 из {0}": "Clap about once a second: 0 of {0}",
    "Хлопайте с паузой около секунды: {0} из {1}": "Clap about once a second: {0} of {1}",
    "Услышал хлопков: {0}": "Claps heard: {0}",
    "Готово! Хлопните ещё раз, чтобы проверить.": "Done! Clap once more to check.",
    "Для камеры и шпаргалки нужны разные клавиши.": "The camera and the cheat sheet need different shortcuts.",
    # ошибки команд и камеры
    "Windows не приняла нажатие клавиш. Возможно, активное окно запущено от имени администратора.":
        "Windows rejected the keystrokes. The active window may be running as administrator.",
    "нет открытого окна, которое можно закрыть": "there is no open window to close",
    "впереди сама программа жестов, её этим жестом не закрываю": "Clapcast itself is in front, and I won't close that",
    "Неизвестная клавиша: {0}": "Unknown key: {0}",
    "рабочий стол пока один, второй создаёт Ctrl+Win+D": "there's only one desktop, Ctrl+Win+D adds another",
    "сначала откройте окно браузера": "open a browser window first",
    "Windows не дала заблокировать экран": "Windows wouldn't lock the screen",
    "Камера не открылась. Проверьте, что она подключена и не занята другой программой.":
        "The camera didn't open. Check that it's connected and not in use by another app.",
    "Камера занята: {0}. Закончите звонок или закройте программу.":
        "{0} is using the camera. End the call or close that app.",
    "Камера «{0}» не найдена, включаю другую. Выбрать можно в настройках.":
        "Camera “{0}” wasn't found, so I'm using another one. You can choose it in Settings.",
    "Сбой камеры: {0}": "Camera error: {0}",
    "Камера не отдаёт изображение.": "The camera isn't sending a picture.",
    "Камера закрыта: откройте крышку": "Camera is covered: open the lid",
    "Телефон не отвечает. Откройте на нём Clapcast Camera и проверьте Wi-Fi.":
        "Your phone isn't responding. Open Clapcast Camera on it and check the Wi-Fi.",
    "Телефон не отвечает, включаю камеру «{0}».": "Your phone isn't responding, so I'm using “{0}”.",
    "Телефон не прислал картинку. Проверьте, не занята ли его камера другим приложением.":
        "No picture from your phone. Check whether another app is using its camera.",
    # подключение телефона
    "Телефон": "Phone",
    "Подключить телефон": "Connect a phone",
    "1. Наведите камеру телефона на этот код и поставьте Clapcast Camera. Нужен Android.":
        "1. Point your phone's camera at this code and install Clapcast Camera. Android only.",
    "2. Откройте приложение. Телефон и компьютер должны быть в одной сети Wi-Fi.":
        "2. Open the app. The phone and the PC must be on the same Wi-Fi network.",
    "Ищу телефон… Можно вписать его адрес": "Looking for your phone… or type its address",
    "3. Введите код с экрана телефона.": "3. Enter the code from the phone's screen.",
    "Связать": "Connect",
    "Другой телефон": "Another phone",
    "Связываюсь с телефоном…": "Connecting to your phone…",
    "Подключаюсь к «{0}».": "Connecting to “{0}”.",
    "Готово! Поставьте телефон горизонтально, чтобы в кадре были вы и ваши руки.":
        "Done! Stand the phone sideways so that you and your hands are in the picture.",
    "Для iPhone поставьте Camo или Iriun на телефон и на компьютер, а потом выберите его в списке камер.":
        "For an iPhone, install Camo or Iriun on both the phone and the PC, then pick it in the camera list.",
    "Телефон ответил непонятно. Обновите приложение на нём.": "Unexpected answer from the phone. Update the app on it.",
    "Телефон не отвечает. Проверьте, что на нём открыт Clapcast Camera и сеть Wi-Fi та же.":
        "The phone isn't responding. Check that Clapcast Camera is open on it and the Wi-Fi network is the same.",
    "Телефон сейчас не показывает код. Нажмите на нём «Другой компьютер».":
        "The phone isn't showing a code. Tap “Another computer” on it.",
    "Код не подошёл. Посмотрите на телефон и введите ещё раз.": "Wrong code. Check the phone and try again.",
    "Связь с телефоном прервалась. Попробуйте ещё раз.": "The connection to the phone was lost. Try again.",
    "Проверить ещё раз": "Try again",
    "Использовать телефон": "Use the phone",
    "Жду картинку…": "Waiting for the picture…",
    "Нет картинки": "No picture",
    "Сначала разведите ладони": "Move your palms apart first",
    "Мало света: руку плохо видно": "Too dark to see your hand",
    "Рука далеко, подвиньтесь ближе": "Too far away, come closer",
    "Покажите кисть целиком": "Show your whole hand",
    "Не удалось открыть файл как фото. Подойдут JPG, PNG, WEBP и BMP.":
        "Couldn't open this file as a photo. JPG, PNG, WEBP and BMP work.",
    "На фото не видно руки. Нужна вся кисть целиком, крупно и при хорошем свете.":
        "No hand found in the photo. Show the whole hand, close up and in good light.",
    # самопроверка
    "модели рук и лица загружены": "hand and face models loaded",
    "устройств звука {0}": "audio devices: {0}",
    "картинок {0}": "pictures: {0}",
}
