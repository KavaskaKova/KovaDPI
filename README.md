# KovaDPI

Простая графическая оболочка на Python для обхода DPI-блокировок в Windows.

**Сделано на основе [zapret-discord-youtube](https://github.com/Flowseal/zapret-discord-youtube) от Flowseal** (версия 1.9.9c). Оттуда взяты стратегии (частично упрощены) и `.bin`-файлы. `winws.exe`, WinDivert и `cygwin1.dll` взяты из [zapret-win-bundle](https://github.com/bol-van/zapret-win-bundle). Обход для Telegram: [tg-ws-proxy](https://github.com/Flowseal/tg-ws-proxy) от Flowseal (папка `proxy/`). KovaDPI не является официальной частью этих проектов.

## Возможности
- выбор сервисов: YouTube, Discord, Instagram/Facebook, X и другие;
- 6 стратегий обхода и автоподбор рабочей;
- выбор провайдера (задаёт порядок перебора стратегий);
- свои домены в `my_sites.txt`;
- Telegram Desktop через локальный прокси.

## Требования
- Windows 10/11 x64
- Python 3.9+ с tkinter (при установке отметить «Add to PATH»)
- права администратора

## Запуск
1. Скачайте репозиторий и распакуйте в папку без русских букв.
2. Закройте другие zapret, GoodbyeDPI и VPN.
3. Запустите `start.bat`.
4. Выберите провайдера и нажмите «Автоподбор». Дальше достаточно «Запустить».

## Сборка в .exe
Для сборки нужны Windows и Python: запустите `build.bat`. Готовая программа появится в `dist/KovaDPI`. Эту папку целиком можно отдать другим, Python и pip им не нужны.

## Telegram
Нажмите «Telegram: запустить прокси и подключить» и подтвердите добавление прокси в Telegram. Прокси работает, пока открыта программа. Не публикуйте `config.json` и `tg.log`: в них секрет прокси.

## Ограничения
- Это не VPN: IP-адрес не меняется и не скрывается.
- Блокировки по IP и DNS не обходятся. Instagram и Facebook при проверке не открывались.
- Порядок стратегий для провайдеров предположительный.
- Проверка показывает доступность сайта, но не скорость.
- Во время работы программа включает TCP timestamps в настройках Windows.
- Антивирус может реагировать на драйвер WinDivert.

## Авторы
- **bol-van**: [zapret](https://github.com/bol-van/zapret) и [zapret-win-bundle](https://github.com/bol-van/zapret-win-bundle), движок winws
- **Flowseal**: [zapret-discord-youtube](https://github.com/Flowseal/zapret-discord-youtube) и [tg-ws-proxy](https://github.com/Flowseal/tg-ws-proxy)
- **basil00**: [WinDivert](https://github.com/basil00/WinDivert)
- **проект Cygwin**: [cygwin1.dll](https://cygwin.com)
- **ValdikSS**: [GoodbyeDPI](https://github.com/ValdikSS/GoodbyeDPI), рассматривался как пример, код не используется

Python-библиотеки: cryptography, certifi, httpx.

Лицензии: `LICENSE-zapret.txt`, `LICENSE-tg-ws-proxy.txt`. У WinDivert и Cygwin свои лицензии (LGPL/GPL).
