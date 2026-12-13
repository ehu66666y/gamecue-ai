"""Launch one Windows x64 benchmark process tree under a private CPU budget."""
from contextlib import ExitStack
import ctypes as c
import math
import os
import struct
import subprocess
import tempfile
import time

DWORD, HANDLE, SIZE = c.c_uint32, c.c_void_p, c.c_size_t
ACCOUNTING, EXTENDED_LIMITS, CPU_RATE = 1, 9, 15  # JOBOBJECTINFOCLASS
AFFINITY, KILL_ON_CLOSE = 0x10, 0x2000
ENABLE, HARD_CAP = 1, 4
CREATE_SUSPENDED = 4


class _BasicLimits(c.Structure):
    _fields_ = [("processTime", c.c_int64), ("jobTime", c.c_int64), ("flags", DWORD),
                ("minWorkingSet", SIZE), ("maxWorkingSet", SIZE), ("activeLimit", DWORD),
                ("affinity", SIZE), ("priority", DWORD), ("scheduling", DWORD)]


class _Limits(c.Structure):
    _fields_ = [("basic", _BasicLimits), ("ioCounters", c.c_uint64 * 6), ("memoryLimitsAndPeaks", SIZE * 4)]


class _Rate(c.Structure):
    _fields_ = [("flags", DWORD), ("rate", DWORD)]


class _Accounting(c.Structure):
    _fields_ = [("user", c.c_int64), ("kernel", c.c_int64), ("periodTimes", c.c_int64 * 2),
                ("faults", DWORD), ("total", DWORD), ("active", DWORD), ("terminated", DWORD)]


if os.name == "nt":
    import _winapi as win
    import msvcrt

    kernel = c.WinDLL("kernel32", use_last_error=True)
    kernel.GetActiveProcessorGroupCount.restype = c.c_uint16
    kernel.GetActiveProcessorCount.argtypes = [c.c_uint16]
    kernel.GetLogicalProcessorInformationEx.argtypes = [DWORD, c.c_void_p, c.POINTER(DWORD)]
    kernel.GetProcessAffinityMask.argtypes = [HANDLE, c.POINTER(SIZE), c.POINTER(SIZE)]
    kernel.IsProcessInJob.argtypes = [HANDLE, HANDLE, c.POINTER(c.c_int)]
    kernel.CreateJobObjectW.argtypes = [c.c_void_p, c.c_wchar_p]
    kernel.CreateJobObjectW.restype = HANDLE
    kernel.SetInformationJobObject.argtypes = [HANDLE, DWORD, c.c_void_p, DWORD]
    kernel.QueryInformationJobObject.argtypes = [HANDLE, DWORD, c.c_void_p, DWORD, c.POINTER(DWORD)]
    kernel.AssignProcessToJobObject.argtypes = [HANDLE, HANDLE]
    kernel.TerminateJobObject.argtypes = [HANDLE, DWORD]
    kernel.ResumeThread.argtypes = [HANDLE]
    kernel.ResumeThread.restype = DWORD


def _checked(value):
    if not value:
        raise c.WinError(c.get_last_error())
    return value


def _affinity(process):
    allowed, system = SIZE(), SIZE()
    _checked(kernel.GetProcessAffinityMask(process, c.byref(allowed), c.byref(system)))
    return allowed.value


def _topology():
    # A single GROUP_AFFINITY cannot represent processors in another group.
    if c.sizeof(SIZE) != 8 or kernel.GetActiveProcessorGroupCount() != 1:
        raise RuntimeError("This benchmark requires 64-bit Python and a single Windows processor group.")
    n = DWORD()
    if kernel.GetLogicalProcessorInformationEx(0, None, c.byref(n)) or c.get_last_error() != 122:
        raise c.WinError(c.get_last_error())
    data = c.create_string_buffer(n.value)
    _checked(kernel.GetLogicalProcessorInformationEx(0, data, c.byref(n)))
    # RelationProcessorCore records have a variable length. The x64 header
    # precedes PROCESSOR_RELATIONSHIP and its array of GROUP_AFFINITY masks.
    record = struct.Struct("<II22xHQH6x")
    offset = seen = 0
    masks = []
    while offset < n.value:
        relation, size, groups, mask, group = record.unpack_from(data, offset)
        if (relation or size < record.size or offset + size > n.value or groups != 1 or group
                or not mask or mask & seen):
            raise RuntimeError("Invalid physical core topology.")
        masks.append(mask)
        seen |= mask
        offset += size
    logical = _checked(kernel.GetActiveProcessorCount(0xffff))
    if seen.bit_count() != logical:
        raise RuntimeError("Processor topology changed during enumeration.")
    return sorted(masks), logical


def _query(job, kind, layout):
    data = layout()
    _checked(kernel.QueryInformationJobObject(job, kind, c.byref(data), c.sizeof(data), None))
    return data


def _in_job(process, job):
    member = c.c_int()
    _checked(kernel.IsProcessInJob(process, job, c.byref(member)))
    return bool(member.value)


def _spawn(command, cwd, env, stdout, stderr):
    # Only the three explicitly duplicated handles can reach the child.
    with ExitStack() as stack:
        stdin = stack.enter_context(open(os.devnull, "rb"))
        parent = win.GetCurrentProcess()
        handles = []
        for file in (stdin, stdout, stderr):
            handle = win.DuplicateHandle(parent, msvcrt.get_osfhandle(file.fileno()), parent,
                                         0, True, win.DUPLICATE_SAME_ACCESS)
            stack.callback(win.CloseHandle, handle)
            handles.append(handle)
        startup = subprocess.STARTUPINFO(dwFlags=win.STARTF_USESTDHANDLES, lpAttributeList={"handle_list": handles},
                                         hStdInput=handles[0], hStdOutput=handles[1], hStdError=handles[2])
        return win.CreateProcess(None, subprocess.list2cmdline(command), None, None, True,
                                 CREATE_SUSPENDED | win.CREATE_NO_WINDOW, env, os.fspath(cwd), startup)


def _read(stream):
    stream.seek(0)
    return stream.read().decode("utf-8", errors="replace").replace("\r\n", "\n")


def run(command, *, cwd, env, cores, share=1.0, timeout=120):
    """Return (CompletedProcess, measurements). CPU times cover the entire job, including console launchers."""
    if os.name != "nt":
        raise OSError("Windows job objects are required.")
    if not command or isinstance(command, (str, bytes)):
        raise ValueError("Pass an argument list, not a shell command.")
    if type(cores) is not int or cores not in (1, 2, 4) or not 0 < share <= 1 or not 0 < timeout < 4294967:
        raise ValueError("Expected 1, 2 or 4 cores, share in (0, 1] and a positive finite timeout.")
    masks, logical = _topology()
    allowed = _affinity(win.GetCurrentProcess())
    # Pick the lowest available logical processor on each distinct physical core.
    ids = [(m & allowed & -(m & allowed)).bit_length() - 1 for m in masks if m & allowed][:cores]
    mask = sum(1 << i for i in ids)
    rate = int(10000 * cores * share / logical)
    if len(ids) != cores or not rate:
        raise ValueError("The requested CPU budget cannot be represented on this machine.")

    with ExitStack() as stack:
        # Files prevent a full stdout/stderr pipe from stalling a throttled child.
        stdout = stack.enter_context(tempfile.TemporaryFile())
        stderr = stack.enter_context(tempfile.TemporaryFile())
        job = _checked(kernel.CreateJobObjectW(None, None))
        stack.callback(win.CloseHandle, job)
        limits = _Limits()
        limits.basic.flags = AFFINITY | KILL_ON_CLOSE
        limits.basic.affinity = mask
        for kind, data in ((EXTENDED_LIMITS, limits), (CPU_RATE, _Rate(ENABLE | HARD_CAP, rate))):
            _checked(kernel.SetInformationJobObject(job, kind, c.byref(data), c.sizeof(data)))

        process, thread, _, _ = _spawn(command, cwd, env, stdout, stderr)
        stack.callback(win.CloseHandle, process)
        stack.callback(win.CloseHandle, thread)
        assigned = False
        try:
            nested = _in_job(process, None)
            if nested and _query(None, CPU_RATE, _Rate).flags & ENABLE:
                raise RuntimeError("Inherited CPU rate would make the nested budget relative to another job.")
            _checked(kernel.AssignProcessToJobObject(job, process))
            assigned = True
            actual = _affinity(process)
            applied = _query(job, EXTENDED_LIMITS, _Limits).basic
            cap = _query(job, CPU_RATE, _Rate)
            if (not _in_job(process, job) or actual != mask or applied.affinity != mask
                    or applied.flags & limits.basic.flags != limits.basic.flags
                    or cap.flags != ENABLE | HARD_CAP or cap.rate != rate):
                raise RuntimeError("Windows did not apply the requested CPU limits.")

            start = time.perf_counter_ns()
            suspended = kernel.ResumeThread(thread)
            if suspended == 0xffffffff:
                raise c.WinError(c.get_last_error())
            if suspended != 1:
                raise RuntimeError("Unexpected thread suspend count.")
            if win.WaitForSingleObject(process, math.ceil(timeout * 1000)) == win.WAIT_TIMEOUT:
                raise subprocess.TimeoutExpired(command, timeout)
            # A launcher can exit before its descendants. Wait for all CPU accounting.
            stats = _query(job, ACCOUNTING, _Accounting)
            while stats.active:
                if time.perf_counter_ns() - start >= timeout * 1e9:
                    raise subprocess.TimeoutExpired(command, timeout)
                time.sleep(.002)
                stats = _query(job, ACCOUNTING, _Accounting)
            wall = max(1, (time.perf_counter_ns() - start) // 1000)
        except BaseException:
            if assigned:
                _checked(kernel.TerminateJobObject(job, 1))
            else:
                win.TerminateProcess(process, 1)
            win.WaitForSingleObject(process, 5000)
            raise
        user, system = stats.user // 10, stats.kernel // 10
        info = {"cores": cores, "share": share, "logicalCpus": logical, "physicalCores": len(masks),
                "logicalIds": ids, "coreMasks": masks, "affinityMask": actual, "jobAffinityMask": applied.affinity,
                "cpuRate": cap.rate, "capCores": cap.rate * logical / 10000, "nestedJob": nested,
                "jobProcesses": stats.total, "wallUs": wall, "userUs": user, "kernelUs": system,
                "cpuUs": user + system, "dutyCores": round((user + system) / wall, 6)}
        return subprocess.CompletedProcess(command, win.GetExitCodeProcess(process), _read(stdout), _read(stderr)), info
