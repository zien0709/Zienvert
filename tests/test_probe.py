"""HardwareProbe 行為測試。

測試重點:
- 結構化輸出驗證
- DX12 檢測邏輯
- 快取機制 (lru_cache)

注意: 不測試 psutil/pynvml 缺失的情況，因為動態 reload 會導致測試不穩定。
實際使用時，probe.py 內部已經有 try/except 處理 ImportError。
"""
import platform
import sys
from unittest.mock import patch

import pytest

from hardware.probe import HardwareProbe, GPUInfo, SystemInfo


class TestGPUInfoDataclass:
    """測試 GPUInfo dataclass"""

    def test_default_values(self):
        gpu = GPUInfo()
        assert gpu.vendor == "Unknown"
        assert gpu.name == ""
        assert gpu.vram_gb == 0.0
        assert gpu.compute_capability == ""
        assert gpu.driver_version == ""
        assert gpu.cuda_cores == 0
        assert gpu.dx12_support is None

    def test_custom_values(self):
        gpu = GPUInfo(
            vendor="NVIDIA",
            name="RTX 3080",
            vram_gb=10.0,
            compute_capability="8.6",
            driver_version="535.0",
            cuda_cores=8704,
            dx12_support=True,
        )
        assert gpu.vendor == "NVIDIA"
        assert gpu.vram_gb == 10.0
        assert gpu.cuda_cores == 8704


class TestSystemInfoDataclass:
    """測試 SystemInfo dataclass"""

    def test_default_values(self):
        sys_info = SystemInfo()
        assert sys_info.os == ""
        assert sys_info.cpu_cores == 0
        assert sys_info.ram_total_gb == 0.0


class TestHardwareProbeCPU:
    """測試 CPU 探測"""

    def test_get_cpu_cores_returns_positive_int(self):
        cores = HardwareProbe.get_cpu_cores()
        assert isinstance(cores, int)
        assert cores >= 1

    def test_get_cpu_info_returns_tuple(self):
        name, cores, threads, freq = HardwareProbe.get_cpu_info()
        assert isinstance(name, str)
        assert isinstance(cores, int)
        assert isinstance(threads, int)
        assert isinstance(freq, (int, float))


class TestHardwareProbeRAM:
    """測試 RAM 探測"""

    def test_get_ram_info_returns_tuple(self):
        total, available = HardwareProbe.get_ram_info()
        assert isinstance(total, float)
        assert isinstance(available, float)
        assert total >= 0.0
        assert available >= 0.0


class TestHardwareProbeGPU:
    """測試 GPU 探測"""

    def test_get_gpu_info_returns_gpuinfo(self):
        gpu = HardwareProbe.get_gpu_info()
        assert isinstance(gpu, GPUInfo)

    def test_gpu_vendor_is_valid(self):
        """vendor 應該是已知值之一"""
        gpu = HardwareProbe.get_gpu_info()
        valid_vendors = {"Unknown", "NVIDIA", "AMD", "Intel", "Apple"}
        assert gpu.vendor in valid_vendors


class TestHardwareProbeDX12:
    """測試 DX12 檢測"""

    def test_check_dx12_support_returns_bool_or_none(self):
        result = HardwareProbe.check_dx12_support()
        assert result is None or isinstance(result, bool)

    def test_dx12_on_linux_returns_none(self):
        """非 Windows 系統應該回傳 None"""
        with patch("platform.system", return_value="Linux"):
            result = HardwareProbe.check_dx12_support()
            assert result is None


class TestHardwareProbeSystemInfo:
    """測試完整系統資訊"""

    def test_get_system_info_returns_systeminfo(self):
        sys_info = HardwareProbe.get_system_info()
        assert isinstance(sys_info, SystemInfo)

    def test_get_system_info_has_os(self):
        sys_info = HardwareProbe.get_system_info()
        assert sys_info.os in {"Windows", "Linux", "Darwin", ""}

    def test_get_system_info_has_arch(self):
        sys_info = HardwareProbe.get_system_info()
        assert isinstance(sys_info.arch, str)


class TestHardwareProbeFullInfo:
    """測試完整資訊字典"""

    def test_get_full_info_returns_dict(self):
        info = HardwareProbe.get_full_info()
        assert isinstance(info, dict)

    def test_get_full_info_has_required_keys(self):
        info = HardwareProbe.get_full_info()
        required_keys = {"system", "gpu", "dx12_supported", "python"}
        assert required_keys.issubset(info.keys())

    def test_get_full_info_system_is_dict(self):
        info = HardwareProbe.get_full_info()
        assert isinstance(info["system"], dict)

    def test_get_full_info_gpu_is_dict(self):
        info = HardwareProbe.get_full_info()
        assert isinstance(info["gpu"], dict)

    def test_get_full_info_python_has_version(self):
        info = HardwareProbe.get_full_info()
        assert "version" in info["python"]
        assert sys.version in info["python"]["version"]


class TestHardwareProbeSummary:
    """測試人類可讀摘要"""

    def test_summary_returns_string(self):
        summary = HardwareProbe.summary()
        assert isinstance(summary, str)

    def test_summary_contains_sections(self):
        summary = HardwareProbe.summary()
        assert "系統資訊" in summary or "System" in summary
        assert "GPU" in summary or "gpu" in summary.lower()

    def test_summary_not_empty(self):
        summary = HardwareProbe.summary()
        assert len(summary) > 10


class TestLRUCache:
    """測試 lru_cache 快取機制"""

    def test_get_cpu_cores_is_cached(self):
        HardwareProbe.get_cpu_cores.cache_clear()
        result1 = HardwareProbe.get_cpu_cores()
        result2 = HardwareProbe.get_cpu_cores()
        assert result1 == result2
        # 驗證 cache_info 顯示 hits
        info = HardwareProbe.get_cpu_cores.cache_info()
        assert info.hits >= 1

    def test_get_ram_info_is_cached(self):
        HardwareProbe.get_ram_info.cache_clear()
        result1 = HardwareProbe.get_ram_info()
        result2 = HardwareProbe.get_ram_info()
        assert result1 == result2
        info = HardwareProbe.get_ram_info.cache_info()
        assert info.hits >= 1
