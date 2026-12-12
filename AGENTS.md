# For AI Agents Working on Zienvert

## 專案概述

**Zienvert (Convert Ultra)** 是一個萬能核心影音處理工作站，使用 FFmpeg + AI 雙引擎。
主要功能包括批次轉檔、音訊處理、剪輯、ID3 metadata、自動化工作流。

## 架構

```
Zienvert/
├── engine/              # 轉檔引擎
│   ├── ffmpeg_engine.py # FFmpeg 命令列生成
│   └── ai_engine.py     # AI 引擎 (佔位)
├── task_queue/          # 佇列管理
│   └── queue_manager.py # 檔案掃描與去重
├── hardware/            # 硬體探測
│   └── probe.py         # CPU/GPU/RAM/DX12 偵測
├── ui/                  # GUI (CustomTkinter)
│   ├── app.py
│   ├── tabs/
│   └── panels/
├── tests/               # pytest 測試
│   ├── conftest.py
│   ├── test_queue_manager.py
│   ├── test_ffmpeg_engine.py
│   ├── test_cli.py
│   └── test_probe.py
├── packaging/           # 打包腳本
│   ├── build_exe.py     # PyInstaller
│   ├── build_msix.py    # MSIX
│   └── RELEASE_NOTES.md
├── cli.py               # CLI 入口
├── main.py              # 程式入口
└── pyproject.toml       # 依賴管理
```

## 重要決策

### 1. 測試覆蓋範圍
- **必須測試**: queue_manager, ffmpeg_engine, cli, hardware.probe
- **不測試**: UI 模組 (需要 GUI 環境)
- **使用 mock**: subprocess.Popen, psutil, pynvml

### 2. 硬體探測降級
- psutil/pynvml 缺失時優雅降級到 stdlib
- 所有探測函數使用 `lru_cache` 快取
- DX12 檢測只在 Windows 執行

### 3. CLI 參數
- `--ch` 和 `--channels` 是 aliases，argparse 使用 `dest='channels'`
- `--sr` 和 `--sample-rate` 同理
- 所有 DSP 選項 (volume, normalize, denoise) 都有預設值

### 4. 打包流程
- PyInstaller: `python packaging/build_exe.py`
- MSIX: `python packaging/build_msix.py` (需要 Windows SDK)
- 產出在 `dist/` 目錄

## 常見錯誤

### 1. 忘記 mock subprocess
```python
# ❌ 錯誤: 會真的執行 ffmpeg
def test_run():
    engine = FFmpegEngine()
    engine.run(...)

# ✅ 正確: mock Popen
def test_run():
    with patch("engine.ffmpeg_engine.subprocess.Popen") as mock_popen:
        # ... 設定 mock ...
        engine.run(...)
```

### 2. CLI 參數名稱錯誤
```python
# ❌ 錯誤: args.sr 不存在
parser.add_argument('--sr', '--sample-rate', default='保留原始')
settings["sample_rate"] = args.sr

# ✅ 正確: 使用 dest
parser.add_argument('--sr', '--sample-rate', dest='sample_rate', default='保留原始')
settings["sample_rate"] = args.sample_rate
```

### 3. 測試超時
- `test_probe.py` 中的硬體探測可能很慢
- 使用 `--timeout=30` 參數
- 或跳過慢的測試: `pytest -m "not slow"`

## 執行測試

```bash
# 所有測試
python -m pytest tests/ -v

# 特定模組
python -m pytest tests/test_queue_manager.py -v

# 含覆蓋率
python -m pytest tests/ --cov=engine --cov=task_queue --cov-report=html

# 跳過慢的測試
python -m pytest tests/ -m "not slow"
```

## 已知問題

1. **AI 引擎是空殼** — `engine/ai_engine.py` 只有 placeholder
2. **影片轉換停用** — GUI 中的 MP4 轉換按鈕是 disabled
3. **硬體探測慢** — 沒有 pynvml 時，DX12 檢測會呼叫 dxdiag (約 5-10 秒)
4. **Config 舊名** — `~/.ultra_station_config.json` 應該遷移到 `~/.zienvert_config.json`

## 下一步工作

### 優先級高
- [ ] 實作 AI 引擎 (Demucs, Whisper, Rembg)
- [ ] 啟用影片轉換 (MP4/H.264)
- [ ] 遷移 config 檔名

### 優先級中
- [ ] 加入 mutation testing (參考 zinc 專案)
- [ ] 完善 MSIX 打包流程
- [ ] 加入 winget 提交

### 優先級低
- [ ] macOS / Linux 打包
- [ ] PyPI 發布
- [ ] 多語言支援 (目前只有繁體中文)

## 參考資源

- [FFmpeg 文件](https://ffmpeg.org/documentation.html)
- [PyInstaller 文件](https://pyinstaller.org/en/stable/)
- [CustomTkinter 文件](https://customtkinter.tomschimansky.com/)
- [zinc 專案](https://github.com/zien0709/zinc) — 品質標竿
