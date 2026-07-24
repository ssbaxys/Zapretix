# Zapretix

Форк обхода DPI на **zapret2** (`winws2`) с general-списком доменов, современным GUI и опцией **Zapretix DNS**.

- Движок: [bol-van/zapret2](https://github.com/bol-van/zapret2) / [zapret-win-bundle](https://github.com/bol-van/zapret-win-bundle)
- База стратегий: [Flowseal/zapret-discord-youtube](https://github.com/Flowseal/zapret-discord-youtube)

> [!CAUTION]
> Доверяйте только [ssbaxys/Zapretix](https://github.com/ssbaxys/Zapretix). Всё остальное от имени Zapretix — фейк.

> [!WARNING]
> WinDivert может триггерить антивирус. Добавьте папку Zapretix в исключения / отключите PUA. Сам драйвер не вирус — см. [zapret-win-bundle](https://github.com/bol-van/zapret-win-bundle).

## Быстрый старт

1. Включите Secure DNS в браузере / Windows 11.
2. Скачайте **`Portable_ZapretixSetup.exe`** из релиза.
3. Запустите Setup (админ) — распакует папку `Zapretix` **рядом с собой**.
4. Откройте `Zapretix\Zapretix.exe` → стратегия → **Включить обход**.
5. **Повторный запуск** `Portable_ZapretixSetup.exe` = удаление portable-папки и Zapretix DNS из hosts.

Без установщика (dev): `python gui/app.py` или `zapretix-console.bat`.

## Сборка

```bat
installer\fetch_binaries.ps1
installer\build.bat
```

В Git — только исходники (presets, gui, lists, bat/ps1). Бинарники `exe/`, `bin/*.bin`, `dist/` в `.gitignore`.

## GUI

- Старт / стоп обхода одной кнопкой
- Быстрая смена пресета (перезапуск winws2 ~1–2 с)
- Game Filter
- Переключатель **Zapretix DNS** (hosts)

Не запускайте `exe\winws2.exe` напрямую — только через GUI / console / service.

## Zapretix DNS — что разблокирует (гео)

Пишет записи в `C:\Windows\System32\drivers\etc\hosts` между маркерами `# BEGIN Zapretix DNS` … `# END Zapretix DNS`.  
Список: [`lists/zapretix-dns-hosts.txt`](./lists/zapretix-dns-hosts.txt) (IP `72.56.93.144` и точечно `5.178.109.10`).

| Сервис | Примеры доменов |
|---|---|
| **OpenAI / ChatGPT / Sora** | chatgpt.com, openai.com, sora.com, oaiusercontent, cdn.oaistatic… |
| **Google Gemini & AI** | gemini.google.com, aistudio, NotebookLM, DeepMind, Jules, Opal, Bard… |
| **Anthropic / Claude** | claude.ai, anthropic.com |
| **Microsoft Copilot** | copilot.microsoft.com, Bing Sydney / rewards, Designer, Xbox Live… |
| **xAI / Grok** | grok.com, x.ai |
| **Meta AI** | meta.ai |
| **Manus** | manus.im |
| **Trae AI** | trae.ai |
| **Codeium / Windsurf** | codeium.com, windsurf.com |
| **GitHub Copilot** | api.individual.githubcopilot.com |
| **TikTok** | tiktok.com |
| **Spotify** | spotify.com, scdn.co, spotifycdn… |
| **JetBrains** | jetbrains.com / .space, marketplace, YouTrack, Datalore… |

Это **гео-обход через hosts**, не замена DPI-стратегий. Для Discord/YouTube по-прежнему нужен включённый обход + Secure DNS.

## Структура

```
Zapretix/                  (portable папка рядом с Setup)
  Zapretix.exe             GUI
  zapretix-console.bat
  service.bat
  exe/ lua/ presets/ lists/
```

Репозиторий (исходники): `gui/`, `installer/`, `presets/`, `lists/`, `utils/*.py|ps1|bat`, `service.bat`.
Сборка даёт `dist\Portable_ZapretixSetup.exe`.

## service.bat / console

Те же функции: Install/Remove Service, IPSet, hosts update Flowseal, diagnostics. URL обновлений — `ssbaxys/Zapretix`.

## Добавление доменов в обход

- `lists/list-general-user.txt`
- `lists/list-exclude-user.txt`
- `lists/ipset-all.txt` / `ipset-exclude-user.txt`

## Сборка GUI и Setup (разработчику)

```bat
pip install customtkinter pyinstaller pillow
installer\fetch_binaries.ps1
installer\build.bat
```

Артефакт: `dist\Portable_ZapretixSetup.exe` (+ `dist\Zapretix.exe`).

## Лицензия и благодарности

MIT. Спасибо [bol-van](https://github.com/bol-van) (zapret / zapret2) и [Flowseal](https://github.com/Flowseal).
