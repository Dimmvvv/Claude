# Библиотека анимаций (Apple-стиль)

Каждая папка — самостоятельная сцена HyperFrames 1080×1920, 30 fps. Открыть: `cd <папка> && npx hyperframes preview`, рендер: `npx hyperframes render`.

| # | Название | Тип | Длит. | Теги |
|---|---|---|---|---|
| 01 | [Ряд иконок с пружинкой](01-icon-row-pop/) | иконки / соцсети | 4 с | pop, stagger, spring, exit-wave |
| 02 | [Кнопка со свечением (hover)](02-glow-button-hover/) | кнопка / CTA | 6.15 с | glow, hover, shine, particles |
| 03 | [Плашка с ником](03-handle-pill/) | ник / подпись | 4 с | pop, reveal, letters, pill |
| 04 | [Переписка iMessage](04-imessage-chat/) | чат / диалог | 14 с | typing, bubble, words, imessage |
| 05 | [Карусель карточек](05-cover-carousel/) | карусель / выбор | 6 с | carousel, coverflow, step |
| 06 | [Аватар с орбитой приложений](06-orbit-cluster/) | кластер / экосистема | 10.5 с | cluster, relayout, collapse, hero-icon |
| 07 | [Слайды с заголовками (параллакс)](07-slide-titles/) | слайдшоу / меню | 7.6 с | slide, parallax, bold-title |
| 08 | [Нажатие «Подписаться»](08-subscribe-click/) | кнопка / CTA | 4 с | click, cursor, state-change |
| 09 | [Облачко статистики](09-stats-bubble/) | уведомление / цифры | 2.05 с | notification, blur-in, counters |
| 10 | [Запрос к ассистенту](10-ai-prompt-flow/) | интерфейс / сценарий | 13 с | typing, shimmer, morph, spinner, logo |
| 11 | [Лента сторис](11-story-carousel/) | карусель / сторис | 4.7 с | carousel, stories, step-loop |
| 12 | [Призыв: строки из-под маски](12-cta-line-reveal/) | текст / CTA | 6 с | mask-reveal, kinetic-type, bounce |
| 13 | [Нанять → отзывы → орбита](13-hire-cards-orbit/) | промо-история | 13 с | card-build, click, flip, orbit, camera-zoom, arc-labels |
| 14 | [Дата → виджет → док → фото](14-widgets-dock-photo/) | интерфейс / виджеты | 9.2 с | calendar, widget, dock, magnify, expand |
| 15 | [Карточка поста](15-post-card/) | карточка / цитата | 5 с | card, avatar-pop, blur-in, words |
| 16 | [Папка → окно → фото](16-folder-open/) | интерфейс / галерея | 15 с | folder, hover, expand, fullscreen, collapse |
| 17 | [Сайт: картинки → генерация сетки](17-gallery-generate/) | интерфейс / генерация | 8 с | float-in, click, blur-swap, grid-reveal |
| 18 | [Карусель направлений](18-destination-carousel/) | карусель / фото | 12 с | slide, zoom-in, gallery |
| 19 | [Чек-лист задач](19-checklist-toggle/) | интерфейс / чек-лист | 5.5 с | hover, spinner, check, strike |
| 20 | [Облако уведомлений → календарь → фраза](20-notification-cloud/) | промо / настроение | 10 с | depth-parallax, push-in, calendar, words |
| 21 | [Перекидной календарь 1 → 31](21-calendar-flip/) | иконка / счётчик | 9.3 с | flip, counter, decelerate |
| 22 | [Кнопка «Продолжить» → «Готово»](22-continue-done/) | кнопка / состояние | 4 с | press, squash, elastic |
| 23 | [Пять звёзд](23-five-stars/) | рейтинг | 3 с | stagger, pop, spin-out |
| 24 | [Стопка уведомлений на iPhone](24-notification-stack/) | телефон / уведомления | 3 с | lock-screen, stack, drop-in |
| 25 | [Баннер сообщения](25-message-banner/) | уведомление | 3 с | banner, words |
| 26 | [Аватар LIVE](26-live-avatar/) | аватар / эфир | 4 с | ring-draw, confetti, pill |
| 27 | [Лента операций](27-transactions-feed/) | список / финансы | 4 с | list, shift, blur |
| 28 | [Линейный график](28-line-chart/) | график | 4 с | line-to-card, path-draw |
| 29 | [Кольцевая диаграмма](29-donut-chart/) | график | 4 с | donut, counter |
| 30 | [Столбчатая диаграмма](30-bar-chart/) | график | 4 с | bars, counter |
| 31 | [Переписка в iPhone](31-phone-chat/) | чат / телефон | 10 с | bubble-grow, words, reaction |
| 32 | [Иконка-кнопка Play](32-icon-pop/) | иконка | 3 с | pop, overshoot |

## Стили роликов (целиком)

Готовые утверждённые стили: структура ролика, цвета, шрифты, субтитры, иконки, звук и проверки. Описание — `styles/<id>/STYLE.md`, список — `styles/styles.json`.

| Стиль | Откуда | Коротко |
|---|---|---|
| [Пиксель + бирюза: «пополам» ↔ спикер](styles/gastro-pixel-teal/STYLE.md) | «Гастро», 2026-11-11 (gastro_v5.mp4) | Говорящая голова поверх нарезки пользователя: бирюзовая панель 40 % сверху с пиксельными иконками и плашками чередуется со спикером во весь экран; белые строчные субтитры SF Pro, стеклянная бирюзовая капсула; хук — крупное слово за спиной спикера и пиксельная иконка снизу |
| [Бирюза и золото: Apple-минимализм со светлыми вставками](styles/painting-teal-gold/STYLE.md) | «Вау-картина за 20 минут», 2026-11-09 (vau_kartina_v8.mp4) | Спикер ↔ полноэкранные светлые вставки-интерфейсы (крупная цифра бирюза→золото, iPhone, iMessage, окно нейросети, «было/стало», кнопка) |
| [Заметки монтажёра: салатовый пиксель на тёмном](styles/editor-notes-lime-pixel/STYLE.md) | «Заметки монтажёра #2 — правило трёх секунд», 2026-11-06 (черновик v13) | Рубрика-разбор: тёмный пиксельный фон, титул с капсулой серии и цифрой из салатовых вокселей, фильмы-примеры с хроматическими краями и таймером длины плана, пиксельные иконки, экран пополам, светлая «салатовая дымка» |

## Общие правила стиля

Цвета, шрифт и тени заданы CSS-переменными в начале каждого файла (`--font`, `--bg`, `--ink`, `--blue` …). Шрифт: SF Pro на Mac, иначе Helvetica Neue / Inter.

Перед тем как делать новую анимацию — проверь эту таблицу: возможно, подходящая уже есть.
