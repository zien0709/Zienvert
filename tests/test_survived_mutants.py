"""Additional tests for survived mutants (F3, F11, F12, F13)."""
import subprocess
from unittest.mock import patch


def test_mono_channel_setting(monkeypatch):
    """Mono channel setting must be applied (F3)."""
    from engine.ffmpeg_engine import FFmpegEngine
    engine = FFmpegEngine()
    monkeypatch.setattr(engine, 'get_exe', lambda: '/usr/bin/ffmpeg')

    calls = []
    class MockStderr:
        def readline(self): return ''
        def close(self): pass
    class MockProc:
        stderr = MockStderr()
        returncode = 0
        def wait(self): pass

    def mock_popen(cmd, **kwargs):
        calls.append(cmd)
        return MockProc()
    monkeypatch.setattr(subprocess, 'Popen', mock_popen)

    queue = [{'src': '/tmp/test.wav', 'name': 'test.wav'}]
    settings = {'target_formats': ['mp3'], 'channels': 'Mono', 'output_folder': '/tmp/out'}
    engine.run(queue, settings, lambda *a: None, lambda *a: None, lambda: False)

    assert calls, 'FFmpeg was not called'
    cmd = calls[0]
    assert '-ac' in cmd, f'Mono not applied: {cmd}'
    ac_idx = cmd.index('-ac')
    assert cmd[ac_idx + 1] == '1', f'Mono value wrong: {cmd}'


def test_duration_parsing_progress():
    """Progress must be calculated from parsed duration (F11, F12)."""
    from engine.ffmpeg_engine import FFmpegEngine
    engine = FFmpegEngine()
    assert engine.parse_time('00:01:00.00') == 60.0
    assert engine.parse_time('01:30:00.00') == 5400.0
    assert engine.parse_time('00:00:30.50') == 30.5


def test_source_file_not_overwritten(monkeypatch, tmp_path):
    """Source file must never be overwritten by output (F13)."""
    from engine.ffmpeg_engine import FFmpegEngine
    engine = FFmpegEngine()
    monkeypatch.setattr(engine, 'get_exe', lambda: '/usr/bin/ffmpeg')

    src = tmp_path / 'test.mp3'
    src.write_text('fake audio data', encoding='utf-8')

    calls = []
    class MockStderr:
        def readline(self): return ''
        def close(self): pass
    class MockProc:
        stderr = MockStderr()
        returncode = 0
        def wait(self): pass

    def mock_popen(cmd, **kwargs):
        calls.append(cmd)
        return MockProc()
    monkeypatch.setattr(subprocess, 'Popen', mock_popen)

    queue = [{'src': str(src), 'name': 'test.mp3'}]
    settings = {'target_formats': ['mp3'], 'output_folder': str(tmp_path)}
    engine.run(queue, settings, lambda *a: None, lambda *a: None, lambda: False)

    assert calls, 'FFmpeg was not called'
    cmd = calls[0]
    out_path = cmd[-1]
    assert out_path != str(src), f'Source would be overwritten: {out_path}'
