/* Original MIT canonical helpers shared by isolated and original-only host tests. */
#ifndef DEVTOOLS_HARNESS_COMMON_H
#define DEVTOOLS_HARNESS_COMMON_H
#include "nsis_abi.h"
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

static unsigned assertions, failures;
static exec_flags_t test_flags;
static int __stdcall test_callback(HMODULE module, NSISPLUGINCALLBACK callback) { (void)module; (void)callback; return 0; }
static void test_check(int condition,const char *label) { ++assertions; if(!condition){++failures;printf("FAIL %s error=%lu\n",label,(unsigned long)GetLastError());} }
static int test_pop(plugin_stack **top,wchar_t output[1024]) { plugin_call call={1024,top,NULL};return plugin_pop(&call,output); }
static void test_drain(plugin_stack **top) { while(*top){plugin_stack *node=*top;*top=node->next;GlobalFree(node);} }
typedef void (__cdecl *plugin_function)(HWND,int,wchar_t*,plugin_stack**,void*);
static plugin_stack *test_call(HMODULE module,const char *name,const wchar_t **arguments,size_t count) {
    plugin_stack *stack=NULL;plugin_call call={1024,&stack,NULL};
    for(size_t index=count;index>0;--index)test_check(plugin_push(&call,arguments[index-1]),"harness argument fits NSIS capacity");
    plugin_function function=(plugin_function)(void*)GetProcAddress(module,name);
    if(!function){test_check(0,"required plugin export exists");test_drain(&stack);return NULL;}
    wchar_t variables[32*1024]={0};memset(&test_flags,0,sizeof(test_flags));test_flags.plugin_api_version=NSISPIAPIVER_CURR;
    extra_parameters extra={&test_flags,NULL,NULL,test_callback};function(NULL,1024,variables,&stack,&extra);return stack;
}

#endif
