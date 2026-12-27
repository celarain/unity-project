"""Run a program on a desktop nobody sees, below normal priority, and close it if it hangs.

    python hidden.py [--seconds 600] <program> [arguments...]

Exits with the program's own code, 124 when it ran out of time and 75 when the user opened a game.
Only the process started here, and what it started, is ever closed.
"""
import argparse
import ctypes
from ctypes import wintypes as w
import msvcrt
import os
from pathlib import Path
import subprocess
import sys
import time

TIMEOUT, STOPPED = 124, 75
DESKTOP = "unity_project_hidden"
LANES = (0xFF, 0xFF00, 0xFF0)   # four physical cores each: two editors never share them, a third takes two from each


class Startup(ctypes.Structure):
    _fields_ = [("cb", w.DWORD), ("reserved", w.LPWSTR), ("desktop", w.LPWSTR), ("title", w.LPWSTR),
                *[(n, w.DWORD) for n in ("x", "y", "cx", "cy", "cols", "rows", "fill", "flags")],
                ("show", w.WORD), ("cb2", w.WORD), ("reserved2", ctypes.c_void_p),
                ("stdin", w.HANDLE), ("stdout", w.HANDLE), ("stderr", w.HANDLE)]


class Started(ctypes.Structure):
    _fields_ = [("process", w.HANDLE), ("thread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]


user, kernel = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("kernel32", use_last_error=True)
user.CreateDesktopW.argtypes = [w.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.c_void_p]
user.CreateDesktopW.restype = w.HANDLE
user.CloseDesktop.argtypes = [w.HANDLE]
kernel.CreateProcessW.argtypes = [w.LPCWSTR, w.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, w.BOOL, w.DWORD,
                                  ctypes.c_void_p, w.LPCWSTR, ctypes.POINTER(Startup), ctypes.POINTER(Started)]
kernel.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
kernel.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
kernel.SetProcessAffinityMask.argtypes = [w.HANDLE, ctypes.c_size_t]
kernel.ResumeThread.argtypes = kernel.CloseHandle.argtypes = [w.HANDLE]


def output():
    """Our own output, so the program can write in it. None when there is none to share."""
    try:
        handle = msvcrt.get_osfhandle(sys.__stdout__.fileno())
        os.set_handle_inheritable(handle, True)
        return handle
    except (AttributeError, OSError, ValueError):
        return None


def run(args, cwd=None, seconds=1800, log=None, quiet=600, lane=None, stop=lambda: ""):
    """`log` is a file that must keep growing. `stop` says why everything must close now, if it must."""
    why = stop()
    if why:
        print(f"Not opened: {why}", file=sys.stderr)
        return STOPPED
    desktop = user.CreateDesktopW(DESKTOP, None, None, 0, 0x10000000, None)
    if not desktop:
        raise ctypes.WinError(ctypes.get_last_error())
    start, made = Startup(cb=ctypes.sizeof(Startup), desktop="WinSta0\\"+DESKTOP), Started()
    out = output()
    if out:
        start.flags, start.stdout, start.stderr = 0x100, out, out
    try:
        # Suspended, below normal priority and without a console.
        if not kernel.CreateProcessW(None, subprocess.list2cmdline([str(a) for a in args]), None, None, bool(out),
                                     0x4 | 0x4000 | 0x08000000, None, str(cwd) if cwd else None,
                                     ctypes.byref(start), ctypes.byref(made)):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            if lane is not None and os.cpu_count() >= 16:
                kernel.SetProcessAffinityMask(made.process, LANES[lane])
            kernel.ResumeThread(made.thread)
            return wait(made, time.time(), seconds, log, quiet, stop)
        finally:
            kernel.CloseHandle(made.thread)
            kernel.CloseHandle(made.process)
    finally:
        user.CloseDesktop(desktop)


def wait(made, began, seconds, log, quiet, stop):
    code = None
    try:
        while kernel.WaitForSingleObject(made.process, 1000):
            now = time.time()
            why = stop()
            if why:
                print(f"Closed: {why}", file=sys.stderr)
                code = STOPPED
            elif now-began > seconds:
                print(f"Closed after {seconds} s", file=sys.stderr)
                code = TIMEOUT
            elif log and now-max(began, Path(log).stat().st_mtime if Path(log).exists() else 0) > quiet:
                print(f"Closed: nothing new in {log} for {quiet} s", file=sys.stderr)
                code = TIMEOUT
            if code is not None:
                return code
        result = w.DWORD()
        kernel.GetExitCodeProcess(made.process, ctypes.byref(result))
        code = result.value
        return code
    finally:
        # Also when this program is interrupted: nothing of ours stays behind.
        if code in (None, STOPPED, TIMEOUT) and kernel.WaitForSingleObject(made.process, 0):
            subprocess.run(["taskkill", "/PID", str(made.pid), "/T", "/F"], capture_output=True, creationflags=0x08000000)
            kernel.WaitForSingleObject(made.process, 20000)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seconds", type=int, default=600)
    parser.add_argument("program", nargs=argparse.REMAINDER)
    options = parser.parse_args()
    if not options.program:
        parser.error("Name a program")
    sys.exit(run(options.program, seconds=options.seconds))
