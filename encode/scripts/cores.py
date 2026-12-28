"""Đo với các tập lõi vật lý trên Windows 64-bit, một nhóm bộ xử lý."""
import ctypes as ct
import random
import sys

from generate import Dataset


def physical_cores(api):
    # Windows trả một mặt nạ cho mỗi lõi, gồm tất cả CPU logic của lõi đó.
    # Không giả định hai chỉ số CPU kề nhau thuộc cùng một lõi.
    class Entry(ct.Structure):
        _fields_ = [("mask", ct.c_size_t), ("relationship", ct.c_int),
                    ("detail", ct.c_ulonglong * 2)]

    size = ct.c_ulong()
    api.GetLogicalProcessorInformation(None, ct.byref(size))
    entries = (Entry * (size.value // ct.sizeof(Entry)))()
    if not api.GetLogicalProcessorInformation(entries, ct.byref(size)):
        raise ct.WinError()
    return [e.mask for e in entries if e.relationship == 0]


def windows_hardware():
    import winreg

    api = ct.windll.kernel32
    ram = ct.c_ulonglong()
    if not api.GetPhysicallyInstalledSystemMemory(ct.byref(ram)):
        raise ct.WinError()
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
        cpu = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    gpu = []
    devices = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, devices) as key:
        for i in range(winreg.QueryInfoKey(key)[0]):
            name = winreg.EnumKey(key, i)
            if name.isdigit():
                try:
                    with winreg.OpenKey(key, name) as adapter:
                        gpu.append(winreg.QueryValueEx(adapter, "DriverDesc")[0])
                except OSError:
                    continue
    return dict(cpu=cpu, gpu=gpu, ram_bytes=1024 * ram.value, physical_cores=len(physical_cores(api)))


def benchmark_cores(exe, repeat):
    from benchmark import measure

    if sys.platform != "win32" or ct.sizeof(ct.c_void_p) != 8:
        raise RuntimeError("Thí nghiệm cores cần Windows và Python 64 bit.")
    api = ct.windll.kernel32
    if api.GetActiveProcessorGroupCount() != 1:
        raise RuntimeError("Chỉ hỗ trợ máy có một nhóm bộ xử lý.")
    handle = ct.c_void_p(-1)
    original, system = ct.c_size_t(), ct.c_size_t()
    if not api.GetProcessAffinityMask(handle, ct.byref(original), ct.byref(system)):
        raise ct.WinError()
    cores = [mask for mask in physical_cores(api) if mask & original.value == mask]
    if len(cores) < 6:
        raise RuntimeError("Cần ít nhất 6 lõi vật lý được phép sử dụng.")
    data = Dataset(32 * 2**20, 2 * 2**20)
    rng = random.Random(data.seed)
    configs = [(count, mode, threads) for count in (2, 4, 6)
               for mode, threads in (("seq", 1), ("static", 4))]
    rows = []
    # Tiến trình con kế thừa tập CPU. Kiểm tra lại mặt nạ do chính C++ trả về.
    try:
        for trial in range(1, repeat + 1):
            print(f"[cores] Vòng {trial}/{repeat}", flush=True)
            rng.shuffle(configs)
            for count, mode, threads in configs:
                mask = sum(cores[:count])
                if not api.SetProcessAffinityMask(handle, ct.c_size_t(mask)):
                    raise ct.WinError()
                row = measure(exe, mode, threads, data)
                if row["mask"] != hex(mask):
                    raise RuntimeError("Tiến trình nén không dùng đúng tập lõi.")
                rows.append(dict(trial=trial, cores=count, **row))
    finally:
        if not api.SetProcessAffinityMask(handle, original):
            raise ct.WinError()
    return rows
