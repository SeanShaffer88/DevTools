/* Original MIT subset of the documented Unicode NSIS plug-in calling contract. */
#ifndef DEVTOOLS_NSIS_ABI_H
#define DEVTOOLS_NSIS_ABI_H
#include <windows.h>
#include <stddef.h>
#include <wchar.h>
#include "api.h" /* Exact licensed NSIS SDK, supplied from the pinned source archive. */

typedef struct plugin_stack { struct plugin_stack *next; wchar_t text[1]; } plugin_stack;
typedef struct { int size; plugin_stack **top; extra_parameters *extra; } plugin_call;
#define PLUGIN_EXPORT(name) __declspec(dllexport) void __cdecl name(HWND parent, int string_size, wchar_t *variables, plugin_stack **stacktop, void *extra)
#define PLUGIN_CALL plugin_call call = {string_size, stacktop, (extra_parameters *)extra}; (void)parent; (void)variables; if (string_size < 2 || string_size > 32768 || !stacktop) return

static void plugin_error(plugin_call *call) { if (call->extra && call->extra->exec_flags) call->extra->exec_flags->exec_error = 1; }

static int plugin_pop(plugin_call *call, wchar_t *output) {
    plugin_stack *node = *call->top;
    output[0] = 0;
    if (!node) return 0;
    size_t count = 0;
    while (count < (size_t)call->size && node->text[count]) ++count;
    if (count == (size_t)call->size) { *call->top = node->next; GlobalFree(node); plugin_error(call); return 0; }
    memcpy(output, node->text, (count + 1) * sizeof(wchar_t));
    *call->top = node->next;
    GlobalFree(node);
    return 1;
}

static int plugin_push(plugin_call *call, const wchar_t *text) {
    size_t count = wcslen(text);
    if (count >= (size_t)call->size) { plugin_error(call); return 0; }
    plugin_stack *node = (plugin_stack *)GlobalAlloc(GPTR, offsetof(plugin_stack, text) + (size_t)call->size * sizeof(wchar_t));
    if (!node) { plugin_error(call); return 0; }
    memcpy(node->text, text, count * sizeof(wchar_t));
    node->text[count] = 0;
    node->next = *call->top;
    *call->top = node;
    return 1;
}
#endif
