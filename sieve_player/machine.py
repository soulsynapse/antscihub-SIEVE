"""The machine, sampled: its memory, cores, disks and GPU as this process's and everything else's
against the whole, and the hard page faults, read through psutil and, for what psutil does not give
on Windows, the system's performance counters. `Machine.read()` is one sample in plain values and
`Watch` hands one a period to a sink that takes it as `Ledger.sample` does. `full_speed` has Windows
leave this process's threads off its efficiency cores, and `children_end_with_this_process` end
what it started with it. Nothing of the player is imported.
"""
import os
import sys
import threading
import time
import traceback

import psutil

_COUNTERS = {"faults": r"\Memory\Page Reads/sec", "idle": r"\PhysicalDisk(_Total)\% Idle Time",
             "gpu": r"\GPU Engine(*)\Utilization Percentage"}

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    class _Value(ctypes.Structure):
        _fields_ = [("status", wintypes.DWORD), ("value", ctypes.c_double)]

    class _Item(ctypes.Structure):
        _fields_ = [("name", wintypes.LPWSTR), ("v", _Value)]

    _H, _DOUBLE = wintypes.HANDLE, 0x200
    _pdh = ctypes.WinDLL("pdh")
    _pdh.PdhOpenQueryW.argtypes = [wintypes.LPCWSTR, ctypes.c_size_t, ctypes.POINTER(_H)]
    _pdh.PdhAddEnglishCounterW.argtypes = [_H, wintypes.LPCWSTR, ctypes.c_size_t, ctypes.POINTER(_H)]
    _pdh.PdhCollectQueryData.argtypes = [_H]
    _pdh.PdhCloseQuery.argtypes = [_H]
    _pdh.PdhGetFormattedCounterValue.argtypes = [_H, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(_Value)]
    _pdh.PdhGetFormattedCounterArrayW.argtypes = [_H, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
                                                  ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    _k32 = ctypes.WinDLL("kernel32")       # own handle: argtypes set on the shared windll.kernel32 are process-global
    _k32.OpenThread.restype = _H
    _k32.OpenThread.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _k32.GetThreadTimes.argtypes = [_H] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    _k32.CloseHandle.argtypes = [_H]
    _k32.GetCurrentProcess.restype = _H
    _k32.SetProcessInformation.argtypes = [_H, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    _QUERY_LIMITED = 0x0800
    _POWER_THROTTLING, _EXECUTION_SPEED = 4, 0x1    # ProcessPowerThrottling, and PROCESS_POWER_THROTTLING_EXECUTION_SPEED

    class _Throttling(ctypes.Structure):
        _fields_ = [("Version", wintypes.ULONG), ("ControlMask", wintypes.ULONG), ("StateMask", wintypes.ULONG)]

    class _BasicLimits(ctypes.Structure):       # JOBOBJECT_BASIC_LIMIT_INFORMATION
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64), ("LimitFlags", wintypes.DWORD),
                    ("MinimumWorkingSetSize", ctypes.c_size_t), ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]

    class _ExtendedLimits(ctypes.Structure):    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        _fields_ = [("Basic", _BasicLimits), ("Io", ctypes.c_uint64 * 6), ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

    _k32.CreateJobObjectW.restype = _H
    _k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    _k32.SetInformationJobObject.argtypes = [_H, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    _k32.AssignProcessToJobObject.argtypes = [_H, _H]
    _EXTENDED_LIMITS, _KILL_ON_JOB_CLOSE = 9, 0x2000    # JobObjectExtendedLimitInformation, and JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    _job = None     # the job this process and its children are of, its one handle this process's: the system closes it as the process ends


def full_speed():
    """Says of this process that Windows is never to throttle its execution speed, which it
    otherwise does to a process not in the foreground by moving its threads to the efficiency
    cores; whether it took. Elsewhere than Windows nothing is done and it is False."""
    if sys.platform != "win32":
        return False
    state = _Throttling(1, _EXECUTION_SPEED, 0)
    return bool(_k32.SetProcessInformation(_k32.GetCurrentProcess(), _POWER_THROTTLING, ctypes.byref(state), ctypes.sizeof(state)))


def children_end_with_this_process():
    """Has Windows end every process this one starts from here on when this one ends, however it
    ends, one killed among them; whether it took. Elsewhere than Windows nothing is done and it is False."""
    global _job
    if sys.platform != "win32":
        return False
    if _job is None:
        job = _k32.CreateJobObjectW(None, None)
        limits = _ExtendedLimits()
        limits.Basic.LimitFlags = _KILL_ON_JOB_CLOSE
        if job and _k32.SetInformationJobObject(job, _EXTENDED_LIMITS, ctypes.byref(limits), ctypes.sizeof(limits)) \
                and _k32.AssignProcessToJobObject(job, _k32.GetCurrentProcess()):
            _job = job
        elif job:
            _k32.CloseHandle(job)
    return _job is not None


def thread_cpu(ident, native):
    """The CPU seconds the thread of threading ident `ident` and native id `native` has used, as
    time.thread_time() reads them on it, read from any thread; None where the system gives none
    or the thread is gone."""
    if sys.platform == "win32":
        h = _k32.OpenThread(_QUERY_LIMITED, False, native)
        if not h:
            return None
        made, left, kernel, user = (wintypes.FILETIME() for _ in range(4))
        ok = _k32.GetThreadTimes(h, *(ctypes.byref(x) for x in (made, left, kernel, user)))
        _k32.CloseHandle(h)
        return sum((x.dwHighDateTime << 32 | x.dwLowDateTime) for x in (kernel, user)) / 1e7 if ok else None
    try:
        return time.clock_gettime(time.pthread_getcpuclockid(ident))
    except (AttributeError, OSError):
        return None


class _Counters:
    """The performance counters of _COUNTERS under one query; a counter the system refuses reads None."""

    def __init__(self):
        self._q, self._c = _H(), {}
        if _pdh.PdhOpenQueryW(None, 0, ctypes.byref(self._q)):
            self._q = None
            return
        for name, path in _COUNTERS.items():
            c = _H()
            if not _pdh.PdhAddEnglishCounterW(self._q, path, 0, ctypes.byref(c)):
                self._c[name] = c
        _pdh.PdhCollectQueryData(self._q)       # a rate is the change between two collections

    def read(self):
        """{"faults": a second, "idle": the disks' percent, "gpu": {instance: percent}}, each None where not read."""
        out = dict.fromkeys(_COUNTERS)
        if self._q is None or _pdh.PdhCollectQueryData(self._q):
            return out
        for name in ("faults", "idle"):
            v = _Value()
            if name in self._c and not _pdh.PdhGetFormattedCounterValue(self._c[name], _DOUBLE, None, ctypes.byref(v)):
                out[name] = v.value
        if "gpu" in self._c:
            size, n = wintypes.DWORD(0), wintypes.DWORD(0)
            _pdh.PdhGetFormattedCounterArrayW(self._c["gpu"], _DOUBLE, ctypes.byref(size), ctypes.byref(n), None)
            buf = ctypes.create_string_buffer(size.value)
            if size.value and not _pdh.PdhGetFormattedCounterArrayW(self._c["gpu"], _DOUBLE, ctypes.byref(size), ctypes.byref(n), buf):
                items = ctypes.cast(buf, ctypes.POINTER(_Item))
                out["gpu"] = {items[i].name: items[i].v.value for i in range(n.value)}
        return out

    def close(self):
        if self._q is not None:
            _pdh.PdhCloseQuery(self._q)
            self._q = None


class Machine:
    """`read()` is the machine since the read before, as plain values a dump and a saved history
    carry: "memory", [this process's resident bytes, everything else's in use, the machine's];
    "cores", [the cores this process kept busy, everything else kept busy, the machine's]; "disk",
    [the bytes a second this process read and wrote, everything else did, the share of the time the
    disks were busy]; "gpu", [this process's share of the busiest engine, everything else's of it];
    "faults", the disk reads a second that resolved hard page faults, anyone's. A process's bytes
    are every handle's, a socket's with a file's, so they are capped at the disks'. The busy share,
    "gpu" and "faults" are the performance counters' and None where there are none, off Windows or
    refused; the first read's rates are since the Machine was made."""

    def __init__(self):
        self._p, self._pid = psutil.Process(), f"pid_{os.getpid()}_"
        self._counters = _Counters() if sys.platform == "win32" else None
        self._was = self._now()

    def _now(self):
        cpu, disk, io, mine = psutil.cpu_times(), psutil.disk_io_counters(), self._p.io_counters(), self._p.cpu_times()
        return (time.perf_counter(), cpu.idle + getattr(cpu, "iowait", 0.0), mine.user + mine.system,
                disk.read_bytes + disk.write_bytes if disk else 0, io.read_bytes + io.write_bytes)

    def read(self):
        now, was = self._now(), self._was
        self._was = now
        dt = max(now[0] - was[0], 1e-6)
        n = psutil.cpu_count() or 1
        busy, mine = max(0.0, n - (now[1] - was[1]) / dt), (now[2] - was[2]) / dt
        disk = (now[3] - was[3]) / dt
        io = min((now[4] - was[4]) / dt, disk)
        mem, rss = psutil.virtual_memory(), self._p.memory_info().rss
        c = self._counters.read() if self._counters else dict.fromkeys(_COUNTERS)
        gpu = None
        if c["gpu"] is not None:
            engines = {}        # an engine of an adapter -> [this process's percent, everyone's]
            for name, v in c["gpu"].items():
                e = engines.setdefault(name.split("_luid_")[-1], [0.0, 0.0])
                e[0] += v * name.startswith(self._pid)
                e[1] += v
            ours, all_ = max(engines.values(), key=lambda e: e[1], default=[0.0, 0.0])
            gpu = [min(ours, 100.0) / 100, max(0.0, min(all_, 100.0) - ours) / 100]
        return {"memory": [rss, max(0, mem.total - mem.available - rss), mem.total],
                "cores": [min(mine, busy), max(0.0, busy - mine), n],
                "disk": [io, disk - io, None if c["idle"] is None else max(0.0, 100.0 - c["idle"]) / 100],
                "gpu": gpu, "faults": c["faults"]}

    def close(self):
        if self._counters:
            self._counters.close()


class Watch(threading.Thread):
    """Samples the machine every `period` seconds on its own thread into `sink("machine", value,
    t)`, t on the probe's clock, until `close()`. `still_out`, when given, is a stream's
    Emitter.still_out: what it says with `thread_cpu` goes into `sink("still_out", value, t)`
    before each of those, this thread being one a call that does not return leaves running."""

    def __init__(self, sink, period=1.0, still_out=None):
        super().__init__(name="machine", daemon=True)
        self._sink, self._period, self._still_out, self._stop_ = sink, period, still_out, threading.Event()
        self.start()

    def run(self):
        machine = Machine()
        while not self._stop_.wait(self._period):
            if self._still_out is not None:
                self._sink("still_out", self._still_out(thread_cpu), time.perf_counter())
            try:
                self._sink("machine", machine.read(), time.perf_counter())
            except Exception:       # said once, and the sampling ends: a walk then reads as not sampled
                print(f"SIEVE {time.strftime('%H:%M:%S')}: machine: a sample raised and no more are taken\n{traceback.format_exc()}", file=sys.stderr)
                break
        machine.close()

    def close(self):
        self._stop_.set()
        self.join()
