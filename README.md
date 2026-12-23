# Emilia Bridge — local Windows helper for Computer Use timeouts

**Early public alpha. Independent, unofficial project.** If ChatGPT Dot / Computer Use on Windows times out before a permission prompt (`js execution timed out; kernel reset, rerun your request`), this local helper provides separately tested Windows automation examples. It does **not** repair OpenAI's remote Computer Use service, bypass its approvals, or grant access to your computer. An already authorized remote command tool is required for use from a chat; the helper also runs locally.

## Install on Windows

1. Download the latest release ZIP and extract it to a new folder.
2. Double-click `Install.cmd`. It creates a private Python virtual environment and installs the listed dependencies. Python 3.12 x64 is required; the installer links to the official Python download if missing. No administrator access, remote server, new firewall rule or startup service is installed.
3. Run `Start.cmd doctor` or double-click `Start.cmd` to see help. Run the synthetic tests individually when you are ready for a test window to appear.
4. If you already use Desktop Commander or another authorized remote command connector, ask it to run only the specific command you approved on your own Windows machine. Do not send secrets to chat or disable security tools.

### Examples

```bat
Start.cmd doctor
Start.cmd notepad-demo
Start.cmd calculator-demo
Start.cmd browser-demo
Start.cmd office-demo
Start.cmd audio-devices
```

The demos use temporary synthetic data. Browser tests use an isolated Chrome session; Office tests require locally installed licensed Word and Excel. Screenshot outputs are local to the package. `doctor` checks availability; a successful doctor result is not proof every application works. Audio output selection depends on available devices and Windows version. Windows 10 has no supported per-process system loopback before build 20348. No audio or screen capture runs automatically.

For personal browser sessions, install the official [Playwright Extension](https://github.com/microsoft/playwright/tree/main/packages/extension) and explicitly authorize the desired tabs yourself; this package never imports or exports cookies or passwords. For manual remote takeover from an iPhone, use Google's official [Chrome Remote Desktop](https://remotedesktop.google.com/access); configure and enter your own PIN privately. The helper is not a remote desktop server.

## Why this exists

Related reports: [openai/codex #68632](https://github.com/openai/codex/issues/68632), [#69744](https://github.com/openai/codex/issues/69744). Symptoms include `cua.getState()` or `cua.getApp()` timing out, Windows Dot access being connected but native GUI actions not responding, while ordinary authorized commands continue to work. A separate local automation implementation worked in one Windows 10 22H2 environment. Results on other machines may differ.

## Feedback / say thanks

If it helped, please open **Discussions** and write **Thank you / Спасибо** with your Windows version and which test worked. For failures, report the exact error and app/version without logs containing sensitive information. Don't post API tokens, passwords, cookies or private screenshots. GitHub counts downloads of individual release assets; it does not count ZIP source downloads as installer downloads.

---

## Русский

**Неофициальная альфа для Windows 10/11.** Если ChatGPT Dot / Computer Use зависает, возвращает `js execution timed out; kernel reset` или не открывает Блокнот и Chrome, Emilia Bridge позволяет проверить отдельные локальные сценарии автоматизации через уже разрешённое подключение (например Desktop Commander). Это не исправление сервиса OpenAI, не обход запросов доступа и не универсальный удалённый сервис.

Скачайте архив релиза, распакуйте, запустите `Install.cmd`, затем `Start.cmd doctor`. Запускайте нужный тест отдельно. Существующие окна, файлы и пароли не импортируются. Для работы с Office нужны установленный Word и Excel, для браузерного теста — Chrome. Доступ к существующему профилю браузера предоставляется владельцем в официальном расширении Playwright. Удалённое управление с телефона — через официальный Chrome Remote Desktop.

Если помогло, напишите «Спасибо» в Discussions. Это особенно ценно для автора: укажите версию Windows и какой сценарий заработал.

### Self-contained Windows installer

The Windows GitHub Actions workflow builds `EmiliaBridgeSetup.exe`, bundles the official Python embeddable runtime and pinned dependencies, and smoke-tests the installation in a separate directory. A tagged prerelease publishes the executable and SHA256 checksum only if the workflow succeeds. If the installer is not available yet, use the ZIP/`Install.cmd` method. The unsigned alpha may show a Windows reputation warning; do not disable SmartScreen or antivirus, and download only from the repository's Releases page after checking the checksum. For source builds run `build_windows.ps1` in a fresh checkout on Windows x64 with Python 3.12.

For a specifically selected ordinary window, run `Start.cmd window --app notepad.exe --operation list` to identify a local window, then `Start.cmd window --app notepad.exe --operation capture --handle HANDLE --pid PID`. The owner must confirm the exact application/window in a local dialog before the one-shot capture or minimize/restore/maximize. Password, authentication, security and system windows are outside the public alpha's scope.

### Optional audio routing

`audio_router.py --output "exact non-default output name" --test --confirm` verifies a synthetic tone on the explicitly selected idle endpoint. With a separately installed FFmpeg executable on PATH, `--file "C:\path\to\local-file.wav" --output "exact output name" --confirm` plays a local media file directly to that endpoint. This is not arbitrary process capture; Windows 10 cannot universally route other applications, so no attempt is made to modify their settings. Audio is not stored.
