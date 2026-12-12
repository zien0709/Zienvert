# Zienvert v6.2.0-beta.1 — Beta Release Notes

> This is a **prerelease (beta)**. The encoder path is the same code that shipped
> in v6.1.0, but the desktop UI was rebuilt from the window up. Please try it on
> copies of your files, not on the only copy of something irreplaceable.

## English

**Zienvert** is a batch audio/video converter built on FFmpeg with a Python GUI
and a CLI. Every conversion reads a file and writes a file; nothing is streamed
or processed in real time.

### What is in this beta

- **A new, flat interface.** The previous window was a stack of rounded cards and
  a tab bar that could not start. It is now one working surface: a navigation
  rail on the left, the source table and waveform in the middle, a settings
  inspector on the right, and a console strip along the bottom. Sections are
  separated by 1px rules and spacing; only real input surfaces (entries, the
  log, the list) have a filled background. No nested rounded containers.
- **Desktop UI repaired.** v6.1.0 could not import its own window: `ui/app.py`
  asked for `ui.theme` and `TabSystem`, and the package `__init__.py` files were
  missing from the repository. The window now starts, switches all four pages,
  and talks to `FFmpegEngine.run()` through one settings dict.
- **Real queue workflow.** Import files, folders, or ZIP archives with the buttons
  or drag-and-drop. The table keeps the size column pinned to the right edge and
  truncates long names by measured pixel width, so CJK names do not shift the
  column. The waveform panel previews the selected file; the console shows live
  progress, speed, and logs.
- **Cancellation is wired.** Stop terminates the active FFmpeg process, deletes
  the partial output, and leaves the source untouched.
- **Audio and video formats.** MP3, WAV, M4A, FLAC, OGG, MP4 (H.264), MP4
  (H.265/HEVC), WebM (VP9), GIF. Video options: resolution, bitrate, strip audio.
- **Audio DSP.** Volume, FFT denoise, EBU R128 loudness normalization, speed
  (including chained `atempo` outside 0.5x–2.0x), trim, sample rate, channels,
  and ID3 tags.
- **Safety fixes.**
  - `delete_after` now keeps the source if `send2trash` is unavailable. It never
    falls back to `os.remove()` on a user file.
  - Video targets are skipped for audio-only sources instead of handing FFmpeg a
    command that cannot produce a video stream.
  - Output folders are created before FFmpeg runs; ZIP output never silently
    overwrites an older package.
- **Docs and release pipeline.**
  - `tools/sync_docs.py --check` works again. It now finds the `MUTANTS` table and
    interpolates `{tests}`, `{mutants}`, and `{pythons}` in the README.
  - The tag build now publishes a Windows single-file EXE, a one-directory ZIP,
    and SHA256 checksums. Beta tags become GitHub prereleases.
  - The tag build also runs the mutation suite; a surviving or unapplied mutant
    blocks the build.

### Verification performed

- `pytest -q`: **157 test cases pass** on Windows 11, Python 3.12.10, including
  real-FFmpeg integration tests.
- `python tools/mutate.py`: **44 of 44 mutants killed** on Windows 11,
  Python 3.12.10. A mutant that cannot be applied counts as a failure.
- `python tools/sync_docs.py --check`: passes; no generated README region is stale.
- GUI smoke test on Windows: the window constructs, all four pages switch, the
  default format is MP3, theme switching repaints the queue and waveform, and the
  app closes cleanly.
- The packaged `Zienvert.exe` starts and reports its window title as
  `Zienvert (Convert Ultra) v6.2.0b1`.
- CI (when the tag is pushed): tests on Ubuntu, Windows, and macOS against Python
  3.10, 3.11, and 3.12; the mutation job must pass before the build job starts.

### Install and run

1. Download `Zienvert.exe` (single file, no Python required).
2. Or download `Zienvert-win64.zip`, extract it, and run `Zienvert\Zienvert.exe`.
3. Verify the download against `SHA256SUMS.txt`.
4. Windows SmartScreen may warn because this beta is not code-signed. Choose
   "More info" → "Run anyway" only if the checksum matches.

The build is `--windowed`: double-clicking starts the GUI. For CLI work, install
from source (`pip install -e .`) and run `zienvert ...` or `python main.py ...`.

### Known issues / not verified

- **AI is still a placeholder.** No Demucs, Whisper, or Rembg model is loaded. The
  AI page says so.
- **Software codecs only.** GPU encoders (NVENC, AMF, QSV) are not wired in, by
  design. Hardware detection does not change the encoder.
- **macOS GUI was not manually tested.** CI runs the headless test suite there;
  TkinterDnD2 may need extra setup on a real Mac.
- **No MSIX in this beta.** Only the EXE and the one-directory ZIP are published.
- **No code signing.** Expect a SmartScreen prompt.
- **The queue is a native Tk list, not a virtualized table.** It is redrawn on
  resize and refresh; a queue of many thousands of files was not tested.

### Assets

| File | Description |
|---|---|
| `Zienvert.exe` | Windows x86_64 single-file build |
| `Zienvert-win64.zip` | Windows one-directory build (extract, then run `Zienvert\Zienvert.exe`) |
| `SHA256SUMS.txt` | SHA256 checksums for both files |

### Changes since v6.1.0

- Rebuilt the desktop window as a flat three-column workspace (rail, sources and
  waveform, inspector) with a bottom console; removed the tab view and every
  stacked rounded card.
- Added `ui/common.py`, a small set of shared flat controls (rules, section
  labels, fields, checkboxes, switches, compact buttons) so all four pages look
  the same.
- Added `ui/settings.py` so the GUI-to-engine contract can be tested without a
  display.
- Added `ui/__init__.py`, `ui/tabs/__init__.py`, and `ui/panels/__init__.py` to the
  repository; a fresh clone can now import the UI.
- Fixed `delete_after` so a missing `send2trash` cannot cause permanent deletion.
- Skipped video targets for audio sources and reported them as `skipped`.
- Created output directories before conversion and made ZIP packaging collision-safe.
- Fixed `sync_docs.py` mutant counting and placeholder interpolation.
- Added tests for the settings contract, UI wiring, version agreement, docs sync,
  and the new engine behaviours.
- Fixed the test fixture that broke when matplotlib passed a `Path` to
  `os.path.expanduser`.
- Added a packaging icon, collected CustomTkinter/TkinterDnD2 data files, and
  published a one-directory ZIP with checksums.

---

## 繁體中文

**Zienvert** 是以 FFmpeg 為核心的批次影音轉換器，提供 Python GUI 與 CLI。
每次轉檔都是讀取一個檔案、寫出一個檔案，不做即時串流。

> **這是 Beta 預發布版。** 編碼路徑沿用 v6.1.0，但桌面介面在這個版本整個重做。
> 請先在檔案的副本上試用，不要拿唯一一份重要檔案冒險。

### 這個 Beta 包含什麼

- **全新的平面介面。** 舊版是一層層圓角卡片加上根本開不起來的分頁列。現在只有
  一個工作平面：左側導覽列、中間來源清單與波形、右側設定 inspector、底部控制台。
  區塊之間只用 1px 細線與留白分隔；只有真正的輸入面（輸入框、日誌、清單）才有
  填色背景，沒有任何嵌套的圓角容器。
- **修好桌面 UI。** v6.1.0 的 `ui/app.py` 匯入不存在的 `ui.theme` 與
  `TabSystem`，而且 `ui` 套件的 `__init__.py` 沒有進版控，等於整個 GUI 無法啟動。
  現在視窗可以開啟、四個頁面都能切換，並透過單一 settings dict 呼叫
  `FFmpegEngine.run()`。
- **真正的佇列流程。** 可用按鈕或拖放匯入檔案、資料夾、ZIP；表格的大小欄固定貼齊
  右緣，長檔名用實際像素寬度截斷，中文檔名不會把欄位擠歪。波形面板預覽選取檔，
  控制台即時顯示進度、速度與日誌。
- **中止已接線。** 按終止會結束目前的 FFmpeg 程序、刪除半成品輸出，原始檔不動。
- **音訊與影片格式。** MP3、WAV、M4A、FLAC、OGG、MP4（H.264）、MP4（H.265/HEVC）、
  WebM（VP9）、GIF。影片可選解析度、位元率、移除音軌。
- **音訊 DSP。** 音量、FFT 降噪、EBU R128 響度標準化、變速（0.5x–2.0x 之外會串接
  `atempo`）、裁剪、取樣率、聲道、ID3 標籤。
- **安全修正。**
  - `delete_after` 在沒有 `send2trash` 時保留原始檔，絕不退回 `os.remove()` 永久刪除。
  - 音訊來源勾選影片格式時會直接略過，不再讓 FFmpeg 產生不可能的影片串流。
  - 轉檔前建立輸出資料夾；ZIP 輸出不會默默覆蓋舊檔。
- **文件與發布管線。**
  - `tools/sync_docs.py --check` 恢復正常：找得到 `MUTANTS` 清單，並會把
    `{tests}`、`{mutants}`、`{pythons}` 代入 README。
  - Tag 建置會產出 Windows 單檔 EXE、目錄模式 ZIP 與 SHA256 校驗碼；Beta tag
    會建立 GitHub prerelease。
  - Tag 建置也會跑突變測試；有 mutant 存活或無法套用，都不會進建置。

### 已驗證項目

- `pytest -q`：Windows 11 / Python 3.12.10 上 **157 個測試案例全數通過**，
  包含真正呼叫 FFmpeg 的整合測試。
- `python tools/mutate.py`：Windows 11 / Python 3.12.10 上 **44 個 mutant 全數被殺**。
  無法套用的 mutant 一律視為失敗。
- `python tools/sync_docs.py --check`：通過，README 沒有過期的生成區塊。
- Windows GUI 煙霧測試：視窗可建立、四個頁面都能切換、預設格式為 MP3、
  切換主題會重繪佇列與波形、可正常關閉。
- 打包後的 `Zienvert.exe` 可啟動，視窗標題為
  `Zienvert (Convert Ultra) v6.2.0b1`。
- Tag 推送後的 CI：Ubuntu / Windows / macOS × Python 3.10 / 3.11 / 3.12，
  且突變測試必須通過，才會開始建置。

### 安裝與執行

1. 下載 `Zienvert.exe`（單一檔案，不需安裝 Python）。
2. 或下載 `Zienvert-win64.zip`，解壓後執行 `Zienvert\Zienvert.exe`。
3. 用 `SHA256SUMS.txt` 核對下載檔案。
4. 這個 Beta 沒有程式碼簽章，Windows SmartScreen 可能示警。只有在 checksum
   吻合時，才選擇「更多資訊」→「仍要執行」。

建置採用 `--windowed`，雙擊即開 GUI。若要使用 CLI，請從原始碼安裝
（`pip install -e .`），再執行 `zienvert ...` 或 `python main.py ...`。

### 已知問題／尚未驗證

- **AI 仍是佔位。** 不會下載或載入 Demucs、Whisper、Rembg；AI 頁面已如實標示。
- **只用軟體編碼器。** 依設計不接 NVENC、AMF、QSV；偵測到硬體也不會改用 GPU 編碼。
- **macOS GUI 沒有手動測試。** CI 只跑無顯示測試；TkinterDnD2 在真實 Mac 上可能
  需要額外設定。
- **這個 Beta 沒有 MSIX。** 只發布 EXE 與目錄模式 ZIP。
- **沒有程式碼簽章。** 預期會看到 SmartScreen 提示。
- **佇列是原生 Tk 清單，不是虛擬化表格。** 視窗縮放與重新整理時會重繪；
  上千筆以上的佇列沒有實測。

### 資產說明

| 檔案 | 說明 |
|---|---|
| `Zienvert.exe` | Windows x86_64 單一執行檔 |
| `Zienvert-win64.zip` | Windows 目錄模式（解壓後執行 `Zienvert\Zienvert.exe`） |
| `SHA256SUMS.txt` | 兩個檔案的 SHA256 校驗碼 |

### 自 v6.1.0 以來的變更

- 桌面視窗重做為平面三欄工作區（導覽列、來源與波形、inspector）加底部控制台；
  移除分頁檢視與所有堆疊圓角卡片。
- 新增 `ui/common.py`：共用的平面控制項（細線、區塊標籤、輸入欄、勾選框、開關、
  精簡按鈕），四個頁面因此長得一致。
- 新增 `ui/settings.py`，讓 GUI→引擎的設定契約可以在沒有顯示器的環境測試。
- 把 `ui/__init__.py`、`ui/tabs/__init__.py`、`ui/panels/__init__.py` 納入版控，
  全新 clone 也能匯入 UI。
- 修正 `delete_after`：沒有 `send2trash` 時不再永久刪除。
- 音訊來源會略過影片格式，並在統計中記為 `skipped`。
- 轉檔前建立輸出資料夾；ZIP 打包改用不覆蓋的命名。
- 修正 `sync_docs.py` 的 mutant 計數與 placeholder 代入。
- 新增 GUI 設定契約、UI 接線、版本一致性、文件同步與新引擎行為的測試。
- 修正 matplotlib 傳入 `Path` 時讓 `os.path.expanduser` 測試 fixture 爆掉的問題。
- 加入打包圖示、收集 CustomTkinter/TkinterDnD2 資料檔，發布目錄模式 ZIP 與校驗碼。
