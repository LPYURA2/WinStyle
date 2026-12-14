"""Immutable name contract for the WS-09G laboratory API implementations.

This is import coverage, not an assertion of complete Win32 semantics.
The historical fixture's import contract is independently checked in tests.
"""
from types import MappingProxyType

PROFILE_NAME = 'WS-09G laboratory'
RUNTIME_EXPORTS = MappingProxyType({
    'kernel32.dll': frozenset((
        'CreateFileA', 'CreateFileW', 'ReadFile', 'WriteFile', 'CloseHandle',
        'FlushFileBuffers', 'SetFilePointerEx', 'GetLastError',
        'VirtualAlloc', 'VirtualProtect', 'VirtualFree', 'GetCurrentProcessId',
        'GetCommandLineW', 'GetModuleHandleW', 'GetModuleFileNameW', 'SetLastError',
        'CreateEventW', 'SetEvent', 'ResetEvent', 'WaitForSingleObject',
        'LoadLibraryA', 'GetProcAddress', 'FreeLibrary',
        'GetCurrentThreadId', 'TlsAlloc', 'TlsFree', 'TlsGetValue', 'TlsSetValue',
        'CreateThread', 'GetExitCodeThread',
    )),
    'advapi32.dll': frozenset((
        'RegCreateKeyExW', 'RegOpenKeyExW', 'RegSetValueExW',
        'RegQueryValueExW', 'RegDeleteValueW', 'RegCloseKey',
    )),
    'winmm.dll': frozenset((
        'waveOutOpen', 'waveOutPrepareHeader', 'waveOutWrite',
        'waveOutUnprepareHeader', 'waveOutReset', 'waveOutClose',
    )),
    'user32.dll': frozenset((
        'CreateWindowExW', 'ShowWindow', 'GetDC', 'ReleaseDC', 'PeekMessageW',
        'DestroyWindow', 'RegisterClassW', 'UnregisterClassW', 'DispatchMessageW',
        'DefWindowProcW', 'PostQuitMessage', 'SetTimer', 'KillTimer',
    )),
    'gdi32.dll': frozenset(('SetPixel',)),
})
