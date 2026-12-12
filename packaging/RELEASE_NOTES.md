# Zienvert v6.1.0 — Release Notes

## English

**萬能核心影音處理工作站** — FFmpeg + AI 雙引擎

### Features
- **批次轉檔**: MP3 / WAV / M4A / MP4 / MKV 等 17 種格式
- **音訊處理**: 音量增益、降噪、EBU R128 標準化、速度調整
- **剪輯**: 起始/結束時間裁剪
- **ID3 Metadata**: 標題、演出者、專輯
- **自動化**: 遞迴掃描、ZIP 打包、原始檔刪除
- **即時預覽**: matplotlib 波形顯示
- **硬體探測**: CPU / GPU / RAM / DX12 自動偵測
- **CLI 模式**: 完整命令列界面，支援腳本自動化

### Installation
- Download `Zienvert.exe` (single file, no Python needed)
- Download `Zienvert.zip` (one-directory mode)
- `pip install zienvert` (PyPI, coming soon)

### Assets
| File | Description |
|------|-------------|
| `Zienvert.exe` | Windows x86_64 單一執行檔 |
| `Zienvert.zip` | Windows 目錄模式 (解壓縮後執行) |
| `Zienvert.msix` | Windows MSIX 套件 (可安裝到 Start Menu) |
| `SHA256SUMS.txt` | Checksums for all assets |

### Requirements
- Windows 10 / 11 (64-bit)
- 4 GB RAM minimum, 8 GB recommended
- GPU with DX12 support (optional, for AI features)

### Known Issues
- AI engine (Demucs / Whisper / Rembg) is placeholder only
- Video conversion (MP4) is disabled in GUI
- Hardware probe may be slow on systems without pynvml

### Changelog
- v6.1.0: 完整硬體探測、測試骨架、打包流程
- v5.6.0: GUI 穩定版
- v1.0.0: Initial release

---

## 繁體中文

**Zienvert v6.1.0 — 發行說明**

**萬能核心影音處理工作站** — FFmpeg + AI 雙引擎

### 功能特色
- **批次轉檔**: MP3 / WAV / M4A / MP4 / MKV 等 17 種格式
- **音訊處理**: 音量增益、降噪、EBU R128 標準化、速度調整
- **剪輯**: 起始/結束時間裁剪
- **ID3 Metadata**: 標題、演出者、專輯
- **自動化**: 遞迴掃描、ZIP 打包、原始檔刪除
- **即時預覽**: matplotlib 波形顯示
- **硬體探測**: CPU / GPU / RAM / DX12 自動偵測
- **CLI 模式**: 完整命令列界面，支援腳本自動化

### 安裝方式
- 下載 `Zienvert.exe` (單一檔案，不需 Python)
- 下載 `Zienvert.zip` (目錄模式，解壓縮後執行)
- `pip install zienvert` (PyPI，即將推出)

### 資產說明
| 檔案 | 說明 |
|------|------|
| `Zienvert.exe` | Windows x86_64 單一執行檔 |
| `Zienvert.zip` | Windows 目錄模式 (解壓縮後執行) |
| `Zienvert.msix` | Windows MSIX 套件 (可安裝到 Start Menu) |
| `SHA256SUMS.txt` | 所有資產的 SHA256 校驗碼 |

### 系統需求
- Windows 10 / 11 (64-bit)
- 最低 4 GB RAM，建議 8 GB
- 支援 DX12 的 GPU (選用，AI 功能需要)

### 已知問題
- AI 引擎 (Demucs / Whisper / Rembg) 僅為佔位
- 影片轉換 (MP4) 在 GUI 中停用
- 沒有 pynvml 的系統上硬體探測可能較慢

### 變更日誌
- v6.1.0: 完整硬體探測、測試骨架、打包流程
- v5.6.0: GUI 穩定版
- v1.0.0: 初始發行
