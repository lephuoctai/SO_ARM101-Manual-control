"""Read modifiers from the same Windows console event as the key."""
import ctypes as c
from ctypes import wintypes as w
import msvcrt
import sys


class Event(c.Structure):
    # INPUT_RECORD with the 16-byte KEY_EVENT_RECORD union member.
    _fields_ = [('kind', w.WORD), ('down', w.BOOL), ('repeat', w.WORD),
                ('vk', w.WORD), ('scan', w.WORD), ('char', w.WCHAR),
                ('flags', w.DWORD)]


KEYS = {37:'left', 38:'up', 39:'right', 40:'down', 13:'enter', 27:'esc',
        32:'space', 84:'t', 70:'f', 82:'r', 81:'q', 71:'g',
        **{i:str(i-48) for i in range(49,55)}}


class Keyboard:
    def __init__(self):
        self.handle = w.HANDLE(msvcrt.get_osfhandle(sys.stdin.fileno()))
        self.api = c.WinDLL('kernel32', use_last_error=True)
        self.held = set()

    def decode(self, event):
        if event.kind == 16 and not event.down:  # lost focus
            self.held.clear()
            return 'esc'
        if event.kind != 1:
            return
        vk = event.vk
        if not event.down:
            self.held.discard(vk)
            return
        if vk in self.held:
            return
        self.held.add(vk)
        if event.flags & 0x0f:  # Ctrl / Alt
            return
        if vk == 32 and event.flags & 16:
            return 'release'
        return KEYS.get(vk)

    def poll(self):
        count = w.DWORD()
        if not self.api.GetNumberOfConsoleInputEvents(self.handle, c.byref(count)):
            raise c.WinError(c.get_last_error())
        if not count.value:
            return
        buffer = (Event * min(count.value, 256))()
        if not self.api.ReadConsoleInputW(self.handle, buffer, len(buffer), c.byref(count)):
            raise c.WinError(c.get_last_error())
        # Never replay a backlog of movements after a slow bus transaction.
        keys = [k for e in buffer[:count.value] if (k := self.decode(e))]
        if 'q' in keys:
            return 'q'
        if 'esc' in keys or len(keys) > 1:
            return 'esc'
        return keys[0] if keys else None
