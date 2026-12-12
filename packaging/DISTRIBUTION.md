# Zienvert 發行與打包指南

## 建置流程

### 1. 安裝依賴

```bash
# 安裝建置工具
pip install ".[build]"

# 或手動安裝
pip install pyinstaller pillow
```

### 2. 建置執行檔

```bash
# 建置單一執行檔 + 目錄模式
python packaging/build_exe.py
```

輸出:
- `dist/Zienvert.exe` — 單一檔案 (約 50-100 MB)
- `dist/Zienvert/` — 目錄模式 (解壓縮後執行)

### 3. 打包 MSIX (選用)

```bash
# 需要 Windows 10 SDK
python packaging/build_msix.py
```

輸出:
- `dist/Zienvert.msix` — MSIX 套件

### 4. 簽署 MSIX (選用)

```bash
# 使用 signtool.exe (Windows SDK)
signtool sign /fd SHA256 /a dist/Zienvert.msix
```

### 5. 產生校驗碼

```bash
# Windows PowerShell
Get-FileHash dist/Zienvert.exe -Algorithm SHA256 | Out-File dist/SHA256SUMS.txt
Get-FileHash dist/Zienvert.zip -Algorithm SHA256 | Out-File dist/SHA256SUMS.txt -Append
Get-FileHash dist/Zienvert.msix -Algorithm SHA256 | Out-File dist/SHA256SUMS.txt -Append
```

## 發布流程

### GitHub Release

1. 建立 tag:
   ```bash
   git tag v6.2.0-beta.1
   git push origin v6.2.0-beta.1
   ```

2. GitHub Actions 會自動:
   - 在 Ubuntu / Windows / macOS 上跑測試 (Python 3.10–3.12)
   - 跑完整突變測試 (任一 mutant 存活即中止)
   - 建置單一執行檔與目錄模式 ZIP
   - 產生校驗碼
   - 建立 Draft Release（tag 含 `-` 時自動標為 prerelease）

3. 手動確認 Draft Release，按下 "Publish release"

### 發布資產清單

| 檔案 | 說明 | 大小 (估計) |
|------|------|-------------|
| `Zienvert.exe` | Windows 單一執行檔 | ~80 MB |
| `Zienvert-win64.zip` | Windows 目錄模式 | ~100 MB |
| `SHA256SUMS.txt` | 校驗碼 | ~1 KB |

MSIX 目前不在自動發布管線中；`packaging/build_msix.py` 仍可本機手動使用。

## 測試安裝

### 單一執行檔
```bash
dist/Zienvert.exe
```

### 目錄模式
```bash
dist/Zienvert/Zienvert.exe
```

### MSIX
```powershell
Add-AppxPackage -Path dist/Zienvert.msix
```

### 驗證功能
1. 啟動 GUI
2. 加入一個 MP3 檔案
3. 選擇輸出格式 (MP3)
4. 點選 "🚀 Launch"
5. 確認轉檔成功

## 故障排除

### PyInstaller 失敗
- 確保所有模組都在 `build_exe.py` 的 `--hidden-import` 中
- 清除 `build/` 和 `dist/` 目錄後重試

### MSIX 打包失敗
- 確認 `AppXManifest.xml` 格式正確
- 確認 `Assets/` 目錄包含所有必要的圖示
- 檢查 makeappx.exe 路徑

### 簽署失敗
- 確認有有效的程式碼簽署憑證
- 或使用自簽署憑證 (僅供測試)

## 版本號規範

遵循 [Semantic Versioning](https://semver.org/):

- **MAJOR** (X.0.0): 不相容的 API 變更
- **MINOR** (0.X.0): 向下相容的功能新增
- **PATCH** (0.0.X): 向下相容的 bug 修復

## 後續工作

### 自動化
- [ ] GitHub Actions workflow 自動建置
- [ ] 自動產生校驗碼
- [ ] 自動建立 Draft Release

### 打包
- [ ] PyPI 發布 (wheel + sdist)
- [ ] winget 提交
- [ ] Chocolatey 套件
- [ ] Homebrew formula (macOS)

### 簽署
- [ ] EV 程式碼簽署憑證
- [ ] Windows Hardware Developer Center
- [ ] Microsoft Store 提交
