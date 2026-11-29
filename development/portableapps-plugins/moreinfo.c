/* Original MIT implementation of the two MoreInfo getters used by PAL/Installer.
 * Win32 VERSIONINFO is queried directly; no legacy plug-in implementation copied.
 */
#include "nsis_abi.h"
#include <stdint.h>
#include <stdio.h>

static int in_block(const void *base, size_t size, const void *data, size_t length) {
    uintptr_t start = (uintptr_t)base, point = (uintptr_t)data;
    return point >= start && point - start <= size && length <= size - (point - start);
}

static int valid_wide_result(const void *block, size_t size, const wchar_t *value, UINT count) {
    return count && count <= size / sizeof(wchar_t) &&
        in_block(block, size, value, (size_t)count * sizeof(wchar_t)) && value[count - 1] == 0;
}

static void property(plugin_call *call, const wchar_t *name) {
    wchar_t *filename = (wchar_t *)HeapAlloc(GetProcessHeap(), 0, (size_t)call->size * sizeof(wchar_t));
    if (!filename) { plugin_push(call, L"Error:Unable to allocate memory"); return; }
    if (!plugin_pop(call, filename)) { HeapFree(GetProcessHeap(), 0, filename); plugin_push(call, L"Error:Missing filename"); return; }
    DWORD ignored = 0, size = GetFileVersionInfoSizeW(filename, &ignored);
    if (!size || size > 16 * 1024 * 1024) {
        HeapFree(GetProcessHeap(), 0, filename); plugin_push(call, L"Error:Version information unavailable"); return;
    }
    void *block = HeapAlloc(GetProcessHeap(), 0, size);
    if (!block || !GetFileVersionInfoW(filename, 0, size, block)) {
        if (block) HeapFree(GetProcessHeap(), 0, block);
        HeapFree(GetProcessHeap(), 0, filename); plugin_push(call, L"Error:Version information unavailable"); return;
    }
    typedef struct { WORD language, codepage; } translation;
    translation *items = NULL; UINT bytes = 0;
    if (!VerQueryValueW(block, L"\\VarFileInfo\\Translation", (void **)&items, &bytes) ||
        bytes % sizeof(translation) || !in_block(block, size, items, bytes)) { items = NULL; bytes = 0; }
    const wchar_t *found = L"";
    for (size_t index = 0; index <= bytes / sizeof(translation); ++index) {
        WORD language = index < bytes / sizeof(translation) ? items[index].language : 0x0409;
        WORD codepage = index < bytes / sizeof(translation) ? items[index].codepage : 0x04b0;
        wchar_t query[128]; wchar_t *value = NULL; UINT count = 0;
        _snwprintf(query, 128, L"\\StringFileInfo\\%04x%04x\\%ls", language, codepage, name);
        if (VerQueryValueW(block, query, (void **)&value, &count) && valid_wide_result(block, size, value, count)) { found = value; break; }
    }
    if (!plugin_push(call, found) && !plugin_push(call, L"Error:Result exceeds NSIS capacity")) plugin_push(call, L"");
    HeapFree(GetProcessHeap(), 0, block); HeapFree(GetProcessHeap(), 0, filename);
}

PLUGIN_EXPORT(GetProductName) { PLUGIN_CALL; property(&call, L"ProductName"); }
PLUGIN_EXPORT(GetCompanyName) { PLUGIN_CALL; property(&call, L"CompanyName"); }
