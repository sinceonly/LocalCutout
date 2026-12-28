import sys
"""Admission budget for Photoshop jobs only, in bytes of available physical RAM."""
import ctypes
import os

# Conservative headroom for Photoshop, a cold Python worker and native imports.
# Pixel budget includes raw RGBA, copies, connected components and mask filters.
BASE = 512 * 1024**2
PER_PIXEL = 40
AI = 2 * 1024**3


class MemoryLimit(RuntimeError):
    pass


def available():
    if sys.platform=='darwin':
        import psutil
        try:
            return psutil.virtual_memory().available
        except (OSError,psutil.Error):
            return None
    if os.name != 'nt':
        return AI  # Preserve existing non-Windows behavior.
    buf = (ctypes.c_ulonglong * 8)()
    buf[0] = ctypes.sizeof(buf)
    try:
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(buf)):
            return buf[2]  # MEMORYSTATUSEX.ullAvailPhys
    except (OSError, AttributeError):
        pass
    return None


def quick_pixels(free):
    if free is None:
        return 0
    return max(0, (free - BASE) // PER_PIXEL)


def check(pixels, auto):
    free = available()
    if free is None:
        raise MemoryLimit('Cannot check available memory. Please retry.')
    if auto and pixels > quick_pixels(free):
        raise MemoryLimit('Not enough memory for this layer. Free RAM and retry.')
    if not auto and free < AI:
        raise MemoryLimit('AI needs 2 GB of available memory. Free RAM and retry.')
