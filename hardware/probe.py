"""硬體探測模組 — 偵測 CPU、RAM、GPU、VRAM、DX12 支援。

設計原則：
- 純 stdlib 預設：psutil/pynvml/ctypes 缺失時優雅降級
- 結構化輸出：dataclass 或 dict，方便 JSON 序列化
- 快取結果：避免重複呼叫昂貴的探測函數
- Windows 優先：DX12 只在 Windows 探測，Linux/macOS 跳過

使用範例：
    from hardware.probe import HardwareProbe
    info = HardwareProbe.get_full_info()
    print(info.gpu.vendor)        # "NVIDIA" | "AMD" | "Intel" | "Apple" | "Unknown"
    print(info.gpu.vram_gb)       # 8.5
    print(info.dx12_supported)   # True | False | None
"""
from __future__ import annotations

import ctypes
import platform
import sys
from dataclasses import dataclass, asdict
from functools import lru_cache
from typing import Optional, Tuple

__all__ = ["HardwareProbe", "GPUInfo", "SystemInfo"]


@dataclass
class GPUInfo:
    """GPU 硬體資訊"""
    vendor: str = "Unknown"           # NVIDIA / AMD / Intel / Apple / Unknown
    name: str = ""                    # "NVIDIA GeForce RTX 3080"
    vram_gb: float = 0.0              # VRAM 容量 (GB)
    compute_capability: str = ""      # CUDA 計算能力 (如 "8.6")
    driver_version: str = ""          # 驅動版本
    cuda_cores: int = 0               # CUDA 核心數 (NVIDIA only)
    dx12_support: Optional[bool] = None  # True / False / None (未知)


@dataclass
class SystemInfo:
    """系統硬體資訊"""
    os: str = ""
    os_version: str = ""
    arch: str = ""                    # AMD64 / ARM64 / x86_64
    cpu_name: str = ""
    cpu_cores: int = 0                # 物理核心數
    cpu_threads: int = 0              # 邏輯執行緒數
    cpu_freq_mhz: float = 0.0         # 最大頻率 (MHz)
    ram_total_gb: float = 0.0
    ram_available_gb: float = 0.0


class HardwareProbe:
    """硬體探測工具類別"""

    @staticmethod
    @lru_cache(maxsize=1)
    def get_cpu_cores() -> int:
        """取得 CPU 物理核心數，保留 1 個核心給系統"""
        try:
            import psutil
            cores = psutil.cpu_count(logical=False) or psutil.cpu_count(logical=True)
            return max(1, (cores or 2) - 1)  # 保留 1 個核心
        except ImportError:
            import os
            return max(1, (os.cpu_count() or 2) - 1)

    @staticmethod
    @lru_cache(maxsize=1)
    def get_cpu_info() -> Tuple[str, int, int, float]:
        """取得 CPU 名稱、物理核心、邏輯執行緒、頻率"""
        name, cores, threads, freq = "Unknown", 0, 0, 0.0
        try:
            import psutil
            name = platform.processor() or "Unknown"
            cores = psutil.cpu_count(logical=False) or 0
            threads = psutil.cpu_count(logical=True) or 0
            try:
                freq = psutil.cpu_freq().max if psutil.cpu_freq() else 0.0
            except Exception:
                freq = 0.0
        except ImportError:
            name = platform.processor() or "Unknown"
            import os
            threads = os.cpu_count() or 0
        return name, cores, threads, freq

    @staticmethod
    @lru_cache(maxsize=1)
    def get_ram_info() -> Tuple[float, float]:
        """取得總 RAM 與可用 RAM (GB)"""
        try:
            import psutil
            mem = psutil.virtual_memory()
            return mem.total / (1024**3), mem.available / (1024**3)
        except ImportError:
            return 0.0, 0.0

    @staticmethod
    @lru_cache(maxsize=1)
    def get_gpu_info() -> GPUInfo:
        """探測 GPU 資訊，優先使用 pynvml (NVIDIA)，降級到 wmic/dxgi"""
        gpu = GPUInfo()

        # 1) 嘗試 NVIDIA GPU (pynvml)
        try:
            import pynvml
            pynvml.nvmlInit()
            device_count = pynvml.nvmlDeviceGetCount()
            if device_count > 0:
                handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                name = pynvml.nvmlDeviceGetName(handle)
                if isinstance(name, bytes):
                    name = name.decode("utf-8")
                gpu.vendor = "NVIDIA"
                gpu.name = name
                mem_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                gpu.vram_gb = mem_info.total / (1024**3)
                try:
                    gpu.driver_version = pynvml.nvmlSystemGetDriverVersion()
                    if isinstance(gpu.driver_version, bytes):
                        gpu.driver_version = gpu.driver_version.decode("utf-8")
                except Exception:
                    pass
                try:
                    major, minor = pynvml.nvmlDeviceGetCudaComputeCapability(handle)
                    gpu.compute_capability = f"{major}.{minor}"
                except Exception:
                    pass
                try:
                    gpu.cuda_cores = pynvml.nvmlDeviceGetNumGpuCores(handle)
                except Exception:
                    pass
                gpu.dx12_support = True  # NVIDIA 現代 GPU 都支援 DX12
            pynvml.nvmlShutdown()
            return gpu
        except ImportError:
            pass
        except Exception:
            pass

        # 2) 嘗試 Windows WMI (wmic)
        if platform.system() == "Windows":
            try:
                import subprocess
                result = subprocess.run(
                    ["wmic", "path", "win32_VideoController", "get", "Name,AdapterRAM,DriverVersion", "/format:csv"],
                    capture_output=True, text=True, timeout=5, encoding="utf-8", errors="ignore"
                )
                if result.returncode == 0 and result.stdout:
                    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
                    if len(lines) >= 2:
                        # CSV 格式: Node,AdapterRAM,DriverVersion,Name
                        parts = lines[1].split(",")
                        if len(parts) >= 4:
                            vram_bytes = int(parts[1]) if parts[1].isdigit() else 0
                            gpu.name = parts[3]
                            gpu.vram_gb = vram_bytes / (1024**3)
                            gpu.driver_version = parts[2]
                            # 從名稱推斷廠商
                            name_lower = gpu.name.lower()
                            if "nvidia" in name_lower or "geforce" in name_lower or "quadro" in name_lower:
                                gpu.vendor = "NVIDIA"
                                gpu.dx12_support = True
                            elif "amd" in name_lower or "radeon" in name_lower:
                                gpu.vendor = "AMD"
                                gpu.dx12_support = True
                            elif "intel" in name_lower or "iris" in name_lower or "uhd" in name_lower:
                                gpu.vendor = "Intel"
                                # Intel UHD 630 之後支援 DX12
                                gpu.dx12_support = "uhd 6" in name_lower or "iris" in name_lower or "arc" in name_lower
            except Exception:
                pass

        # 3) 嘗試 Windows DXGI (ctypes)
        if platform.system() == "Windows" and gpu.vendor == "Unknown":
            try:
                dxgi = ctypes.WinDLL("dxgi.dll")
                # DXGI_ADAPTER_DESC 結構
                class DXGI_ADAPTER_DESC(ctypes.Structure):
                    _fields_ = [
                        ("Description", ctypes.c_wchar * 128),
                        ("VendorId", ctypes.c_uint),
                        ("DeviceId", ctypes.c_uint),
                        ("SubSysId", ctypes.c_uint),
                        ("Revision", ctypes.c_uint),
                        ("DedicatedVideoMemory", ctypes.c_size_t),
                        ("DedicatedSystemMemory", ctypes.c_size_t),
                        ("SharedSystemMemory", ctypes.c_size_t),
                        ("AdapterLuid", ctypes.c_longlong * 2),
                    ]

                # 建立 IDXGIFactory
                IID_IDXGIFactory = ctypes.c_char_p(b"\xc7\xb1\x68\x7b\x00\x00\x00\x00\xa0\x4d\x00\x00\x00\x00\x00\x00")
                factory = ctypes.c_void_p()
                hr = dxgi.CreateDXGIFactory(IID_IDXGIFactory, ctypes.byref(factory))
                if hr == 0 and factory:
                    # 列舉第一個 adapter
                    adapter = ctypes.c_void_p()
                    vtbl = ctypes.cast(factory, ctypes.POINTER(ctypes.c_void_p))[0]
                    # EnumAdapters 是 vtable 的第 7 個函數 (index 7)
                    enum_adapters = ctypes.cast(vtbl[7], ctypes.CFUNCTYPE(
                        ctypes.c_long, ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)
                    ))
                    hr = enum_adapters(factory, 0, ctypes.byref(adapter))
                    if hr == 0 and adapter:
                        # GetDesc 是 vtable 的第 8 個函數
                        get_desc = ctypes.cast(
                            ctypes.cast(adapter, ctypes.POINTER(ctypes.c_void_p))[0][8],
                            ctypes.CFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(DXGI_ADAPTER_DESC))
                        )
                        desc = DXGI_ADAPTER_DESC()
                        hr = get_desc(adapter, ctypes.byref(desc))
                        if hr == 0:
                            gpu.name = desc.Description
                            gpu.vram_gb = desc.DedicatedVideoMemory / (1024**3)
                            # VendorId 對應: 0x10DE=NVIDIA, 0x1002=AMD, 0x8086=Intel
                            if desc.VendorId == 0x10DE:
                                gpu.vendor = "NVIDIA"
                                gpu.dx12_support = True
                            elif desc.VendorId == 0x1002:
                                gpu.vendor = "AMD"
                                gpu.dx12_support = True
                            elif desc.VendorId == 0x8086:
                                gpu.vendor = "Intel"
                                gpu.dx12_support = None  # 需要進一步檢查
                        # Release adapter
                        release = ctypes.cast(
                            ctypes.cast(adapter, ctypes.POINTER(ctypes.c_void_p))[0][2],
                            ctypes.CFUNCTYPE(ctypes.c_long, ctypes.c_void_p)
                        )
                        release(adapter)
                    # Release factory
                    release = ctypes.cast(
                        ctypes.cast(factory, ctypes.POINTER(ctypes.c_void_p))[0][2],
                        ctypes.CFUNCTYPE(ctypes.c_long, ctypes.c_void_p)
                    )
                    release(factory)
            except Exception:
                pass

        return gpu

    @staticmethod
    def check_dx12_support() -> Optional[bool]:
        """檢查系統是否支援 DirectX 12 (Windows only)"""
        if platform.system() != "Windows":
            return None  # 非 Windows 無法判斷

        # 方法 1: 使用 dxcapsviewer 或 dxdiag (較慢)
        try:
            import subprocess
            result = subprocess.run(
                ["dxdiag", "/t", "dxdiag_output.txt"],
                capture_output=True, timeout=10, shell=True
            )
            # dxdiag /t 會輸出文字檔，但需要等待
            # 簡化：直接檢查 Windows 版本與 GPU
        except Exception:
            pass

        # 方法 2: 根據 Windows 版本與 GPU 判斷
        # Windows 10 1903+ 與 Windows 11 內建 DX12
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion")
            release_id, _ = winreg.QueryValueEx(key, "ReleaseId")
            current_build, _ = winreg.QueryValueEx(key, "CurrentBuild")
            winreg.CloseKey(key)
            build_num = int(current_build)
            # Build 18362 (1903) 之後支援 DX12 Ultimate
            if build_num >= 18362:
                gpu = HardwareProbe.get_gpu_info()
                if gpu.dx12_support is True:
                    return True
                elif gpu.dx12_support is False:
                    return False
                else:
                    # Intel 整合顯卡或未知，假設支援 (現代系統)
                    return build_num >= 19041  # Windows 10 2004+
        except Exception:
            pass

        # 方法 3: 使用 ctypes 檢查 D3D12
        try:
            d3d12 = ctypes.WinDLL("d3d12.dll")
            # 如果 d3d12.dll 存在，表示系統有 DX12 runtime
            return True
        except Exception:
            return False

    @staticmethod
    @lru_cache(maxsize=1)
    def get_system_info() -> SystemInfo:
        """取得完整系統資訊"""
        cpu_name, cpu_cores, cpu_threads, cpu_freq = HardwareProbe.get_cpu_info()
        ram_total, ram_avail = HardwareProbe.get_ram_info()

        return SystemInfo(
            os=platform.system(),
            os_version=platform.release(),
            arch=platform.machine(),
            cpu_name=cpu_name,
            cpu_cores=cpu_cores,
            cpu_threads=cpu_threads,
            cpu_freq_mhz=cpu_freq,
            ram_total_gb=round(ram_total, 2),
            ram_available_gb=round(ram_avail, 2),
        )

    @classmethod
    def get_full_info(cls) -> dict:
        """取得所有硬體資訊的字典，方便 JSON 序列化"""
        sys_info = cls.get_system_info()
        gpu_info = cls.get_gpu_info()
        dx12 = cls.check_dx12_support()

        return {
            "system": asdict(sys_info),
            "gpu": asdict(gpu_info),
            "dx12_supported": dx12,
            "python": {
                "version": sys.version,
                "executable": sys.executable,
                "platform": platform.platform(),
            },
        }

    @classmethod
    def summary(cls) -> str:
        """產生人類可讀的摘要"""
        info = cls.get_full_info()
        sys = info["system"]
        gpu = info["gpu"]
        lines = [
            "=== 系統資訊 ===",
            f"OS: {sys['os']} {sys['os_version']} ({sys['arch']})",
            f"CPU: {sys['cpu_name']}",
            f"  核心: {sys['cpu_cores']} 物理 / {sys['cpu_threads']} 邏輯",
            f"  頻率: {sys['cpu_freq_mhz']:.0f} MHz" if sys['cpu_freq_mhz'] else "  頻率: 未知",
            f"RAM: {sys['ram_total_gb']:.1f} GB 總計 / {sys['ram_available_gb']:.1f} GB 可用",
            "",
            "=== GPU 資訊 ===",
            f"廠商: {gpu['vendor']}",
            f"名稱: {gpu['name'] or '未偵測到獨立 GPU'}",
            f"VRAM: {gpu['vram_gb']:.2f} GB" if gpu['vram_gb'] > 0 else "VRAM: 未知",
        ]
        if gpu['compute_capability']:
            lines.append(f"CUDA 計算能力: {gpu['compute_capability']}")
        if gpu['cuda_cores']:
            lines.append(f"CUDA 核心數: {gpu['cuda_cores']}")
        lines.append(f"DX12 支援: {info['dx12_supported']}")
        return "\n".join(lines)


if __name__ == "__main__":
    print(HardwareProbe.summary())
