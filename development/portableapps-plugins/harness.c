/* Original MIT native child harness. Loads only reviewed freshly built owned DLLs.
 * Optional legacy TextReplace baseline is separately hash-checked by the broker.
 */
#define COBJMACROS
#define _WIN32_WINNT 0x0601
#include "nsis_abi.h"
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <limits.h>

#include "harness_common.h"

#ifndef DEVTOOLS_TEXT_ONLY
#include "registry_tests.h"
#include "splash_tests.h"
#endif

static void join(wchar_t output[1024],const wchar_t *directory,const wchar_t *name){int n=_snwprintf(output,1024,L"%ls\\%ls",directory,name);test_check(n>0&&n<1024,"owned fixture path fits");}
static int store(const wchar_t *path,const void *bytes,DWORD count) {
    HANDLE file=CreateFileW(path,GENERIC_WRITE,0,NULL,CREATE_ALWAYS,FILE_ATTRIBUTE_NORMAL,NULL);if(file==INVALID_HANDLE_VALUE)return 0;
    DWORD done=0;int ok=WriteFile(file,bytes,count,&done,NULL)&&done==count;CloseHandle(file);return ok;
}
static int content(const wchar_t *path,const void *bytes,DWORD count) {
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);if(file==INVALID_HANDLE_VALUE)return 0;
    BYTE actual[8192];DWORD done=0;LARGE_INTEGER size;int ok=count<=sizeof(actual)&&GetFileSizeEx(file,&size)&&size.QuadPart==count&&ReadFile(file,actual,count,&done,NULL)&&done==count&&!memcmp(bytes,actual,count);CloseHandle(file);return ok;
}
static void string_result(HMODULE module,const char *name,const wchar_t **arguments,size_t count,const wchar_t *expected,const char *label){
    plugin_stack *stack=test_call(module,name,arguments,count);wchar_t value[1024];test_check(test_pop(&stack,value)&&!wcscmp(value,expected)&&!stack,label);test_drain(&stack);
}
static void test_moreinfo(HMODULE module,const wchar_t *fixture,const wchar_t *directory) {
    const wchar_t *args[]={fixture};string_result(module,"GetProductName",args,1,L"Offline Unicode \x03a9 Fixture","MoreInfo Unicode product property");
    string_result(module,"GetCompanyName",args,1,L"DevTools Unicode \x03a9","MoreInfo Unicode company property");
    wchar_t missing[1024];join(missing,directory,L"missing.exe");args[0]=missing;
    plugin_stack *stack=test_call(module,"GetProductName",args,1);wchar_t value[1024];test_check(test_pop(&stack,value)&&!wcsncmp(value,L"Error:",6)&&!stack,"MoreInfo missing file explicit error");test_drain(&stack);
    wchar_t plain[1024];join(plain,directory,L"plain.txt");test_check(store(plain,"plain",5),"MoreInfo non-PE fixture");args[0]=plain;
    stack=test_call(module,"GetCompanyName",args,1);test_check(test_pop(&stack,value)&&!wcsncmp(value,L"Error:",6)&&!stack,"MoreInfo non-PE file explicit error");test_drain(&stack);
}
static void text_case(HMODULE module,const wchar_t *directory,const wchar_t *name,const BYTE *input,DWORD input_size,const wchar_t *search,const wchar_t *replacement,const wchar_t *options,const BYTE *expected,DWORD expected_size,const wchar_t *result) {
    wchar_t from[1024],to[1024],outname[160];join(from,directory,name);_snwprintf(outname,160,L"out-%ls",name);join(to,directory,outname);
    test_check(store(from,input,input_size),"TextReplace private input");
    const wchar_t *args[]={from,to,search,replacement,options};string_result(module,"_ReplaceInFile",args,5,result,"TextReplace replacement count and balanced stack");
    test_check(content(to,expected,expected_size),"TextReplace exact output bytes");
}
static void test_text(HMODULE module,const wchar_t *directory) {
    const BYTE ascii[]="Alpha ALPHA alpha";const BYTE insensitive[]="X X X",sensitive[]="X ALPHA alpha";
    text_case(module,directory,L"ascii-case.txt",ascii,sizeof(ascii)-1,L"Alpha",L"X",L"/S=0 /C=0",insensitive,sizeof(insensitive)-1,L"3");
    text_case(module,directory,L"ascii-sensitive.txt",ascii,sizeof(ascii)-1,L"Alpha",L"X",L"/S=1 /C=0",sensitive,sizeof(sensitive)-1,L"1");
    const BYTE utf8[]={0xef,0xbb,0xbf,'A','l','p','h','a',0,'t','a','i','l'};
    const BYTE changed[]={0xef,0xbb,0xbf,'X',0,'t','a','i','l'};
    text_case(module,directory,L"unicode-\x03a9-utf8.txt",utf8,sizeof(utf8),L"Alpha",L"X",L"/U=0 /S=1 /C=0",changed,sizeof(changed),L"1");
    const wchar_t utf16[]=L"\xfeff" L"Alpha ALPHA \x03a9",utf16out[]=L"\xfeff" L"X X \x03a9";
    text_case(module,directory,L"utf16.txt",(const BYTE*)utf16,sizeof(utf16)-2,L"Alpha",L"X",L"/U=1 /S=0 /C=0",(const BYTE*)utf16out,sizeof(utf16out)-2,L"2");
    wchar_t from[1024],to[1024];join(from,directory,L"no-match.txt");join(to,directory,L"no-match-output.txt");test_check(store(from,"Alpha",5)&&store(to,"keep",4),"TextReplace no-match fixtures");
    const wchar_t *args[]={from,to,L"missing",L"X",L"/C=0"};string_result(module,"_ReplaceInFile",args,5,L"0","TextReplace no-match count");test_check(content(to,"keep",4),"TextReplace no-match output untouched");
    args[2]=L"";string_result(module,"_ReplaceInFile",args,5,L"-3","TextReplace empty search rejected");
    args[2]=L"Alpha";args[1]=from;args[3]=L"changed";string_result(module,"_ReplaceInFile",args,5,L"1","TextReplace same-file replacement");test_check(content(from,"changed",7),"TextReplace same-file atomic output");
    args[0]=L"missing-text-input.txt";args[1]=to;string_result(module,"_ReplaceInFile",args,5,L"-4","TextReplace missing source rejected");
}
static void test_text_rejections(HMODULE module,const wchar_t *directory) {
    wchar_t from[1024],to[1024];join(from,directory,L"pointer-mode.txt");join(to,directory,L"pointer-mode-output.txt");test_check(store(from,"test",4),"TextReplace pointer-rejection fixture");
    const wchar_t *args[]={from,to,L"1",L"replacement",L"/PI=1"};string_result(module,"_ReplaceInFile",args,5,L"-1","TextReplace unsafe input pointer mode refused");
    args[4]=L"/PO=1";string_result(module,"_ReplaceInFile",args,5,L"-2","TextReplace unsafe replacement pointer mode refused");
    args[4]=L"/U=7";string_result(module,"_ReplaceInFile",args,5,L"-12","TextReplace malformed options refused");
    test_check(GetFileAttributesW(to)==INVALID_FILE_ATTRIBUTES,"TextReplace rejected options do not create output");
    args[2]=L"test";args[3]=L"X";args[4]=L"/AI=1 /S=1";
    test_check(SetFileAttributesW(from,FILE_ATTRIBUTE_READONLY|FILE_ATTRIBUTE_ARCHIVE),"TextReplace owned readonly input attributes");
    string_result(module,"_ReplaceInFile",args,5,L"1","TextReplace readonly source stages attributes before commit");
    test_check(content(to,"X",1)&&(GetFileAttributesW(to)&FILE_ATTRIBUTE_READONLY),"TextReplace source attributes preserved");
    args[3]=L"Y";string_result(module,"_ReplaceInFile",args,5,L"-9","TextReplace readonly destination rejected without overwrite option");
    test_check(content(to,"X",1),"TextReplace refused readonly output keeps original bytes");
    args[4]=L"/AI=1 /AO=1 /S=1";string_result(module,"_ReplaceInFile",args,5,L"1","TextReplace explicit overwrite normalizes destination");
    test_check(content(to,"Y",1),"TextReplace explicit overwrite commits replacement");
    SetFileAttributesW(from,FILE_ATTRIBUTE_NORMAL);SetFileAttributesW(to,FILE_ATTRIBUTE_NORMAL);
    const wchar_t unicode_case[]=L"\xfeff" L"\u00c4\u03a3",unicode_result[]=L"\xfeff" L"Z";
    text_case(module,directory,L"unicode-ordinal.txt",(const BYTE*)unicode_case,sizeof(unicode_case)-2,L"\u00e4\u03c3",L"Z",L"/U=1 /S=0 /C=0",(const BYTE*)unicode_result,sizeof(unicode_result)-2,L"1");
    plugin_stack *stack=test_call(module,"_Unload",NULL,0);test_check(!stack,"TextReplace unload leaves balanced stack");test_drain(&stack);
}
static void observe_ansi(HMODULE module,const wchar_t *directory,const char *label) {
    wchar_t from[1024],to[1024];join(from,directory,L"encoding-input.txt");join(to,directory,L"encoding-output.txt");
    BYTE bytes[32];int count=WideCharToMultiByte(CP_ACP,0,L"caf\u00e9",-1,(char*)bytes,sizeof(bytes),NULL,NULL);test_check(count>0,"ANSI observation fixture encoded");if(count<=0)return;
    test_check(store(from,bytes,count-1),"ANSI observation fixture stored");const wchar_t *args[]={from,to,L"\u00e9",L"\u00e0",L"/U=0 /S=1 /C=1"};plugin_stack*stack=test_call(module,"_ReplaceInFile",args,5);wchar_t result[1024];int popped=test_pop(&stack,result);test_check(popped&&!stack,"ANSI observation stack balanced");test_drain(&stack);
    BYTE expected[32];int expected_size=WideCharToMultiByte(CP_ACP,0,L"caf\u00e0",-1,(char*)expected,sizeof(expected),NULL,NULL);
    test_check(popped&&!wcscmp(result,L"1")&&expected_size>0&&content(to,expected,expected_size-1),"ANSI non-ASCII replacement uses actual Windows codepage");
    printf("ENCODING_OBSERVATION label=%s ACP=%u result=%ls input=",label,GetACP(),popped?result:L"MISSING");for(int i=0;i<count-1;i++)printf("%02x",bytes[i]);
    HANDLE file=CreateFileW(to,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);BYTE actual[64];DWORD read=0;printf(" output=");if(file!=INVALID_HANDLE_VALUE){ReadFile(file,actual,sizeof(actual),&read,NULL);CloseHandle(file);for(DWORD i=0;i<read;i++)printf("%02x",actual[i]);}puts("");
}
static void test_execdos(HMODULE module,const wchar_t *fixture) {
    plugin_function function=(plugin_function)(void*)GetProcAddress(module,"exec");plugin_stack *empty=NULL;exec_flags_t flags={0};extra_parameters extra={&flags,NULL,NULL,test_callback};
    if(function){function(NULL,INT_MAX,NULL,&empty,&extra);test_check(flags.exec_error&&!empty,"ExecDos invalid Unicode capacity fails before allocation");}
    wchar_t command[1024];int n=_snwprintf(command,1024,L"\"%ls\" ",fixture);test_check(n>0&&n<300,"ExecDos fixture command bounded");
    while(n<920)command[n++]=L'\x03a9';command[n]=0;const wchar_t *args[]={L"/TOSTACK",command};
    string_result(module,"exec",args,2,L"0","ExecDos Unicode near-capacity command executes owned inert child");
}
static void test_abi_boundaries(void){
    plugin_stack *stack=NULL;exec_flags_t flags={0};extra_parameters extra={&flags,NULL,NULL,test_callback};plugin_call call={4,&stack,&extra};
    test_check(!plugin_push(&call,L"oversized")&&!stack&&flags.exec_error,"ABI refuses oversized result without truncation or residual node");
    flags.exec_error=0;test_check(plugin_push(&call,L"ok"),"ABI valid node prepared");plugin_stack *valid=stack;
    plugin_stack *bad=GlobalAlloc(GPTR,offsetof(plugin_stack,text)+4*sizeof(wchar_t));test_check(bad!=NULL,"ABI malformed-node fixture allocated");
    if(bad){bad->next=valid;for(size_t i=0;i<4;i++)bad->text[i]=L'x';stack=bad;wchar_t text[4];test_check(!plugin_pop(&call,text)&&stack==valid&&flags.exec_error,"ABI consumes malformed node and preserves remaining stack");test_check(plugin_pop(&call,text)&&!wcscmp(text,L"ok")&&!stack,"ABI remaining node is balanced");}
    test_drain(&stack);
}
static HMODULE load(const wchar_t *directory,const wchar_t *name) { wchar_t file[1024];join(file,directory,name);HMODULE module=LoadLibraryExW(file,NULL,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_SYSTEM32);test_check(module!=NULL,"built owned DLL loads");return module; }

int wmain(int argc,wchar_t **argv) {
    setvbuf(stdout,NULL,_IONBF,0);
    if(argc!=4){fputs("usage: harness BIN FIXTURE NEW_TEST_DIRECTORY\n",stderr);return 2;}
    if(!CreateDirectoryW(argv[3],NULL)){fputs("Test destination must be new\n",stderr);return 2;}
    test_abi_boundaries();
    HMODULE more=load(argv[1],L"MoreInfo.dll"),text=load(argv[1],L"newtextreplace.dll"),registry=NULL,splash=NULL,exec=NULL,uac=NULL,taskbar=NULL;
#ifndef DEVTOOLS_TEXT_ONLY
    registry=load(argv[1],L"registry.dll");splash=load(argv[1],L"newadvsplash.dll");exec=load(argv[1],L"execDos.dll");uac=load(argv[1],L"UAC.dll");taskbar=load(argv[1],L"w7tbp.dll");
#endif
    if(more)test_moreinfo(more,argv[2],argv[3]);if(text){test_text(text,argv[3]);test_text_rejections(text,argv[3]);}if(exec)test_execdos(exec,argv[2]);
    if(text)observe_ansi(text,argv[3],"original");
    int registry_live=0,splash_live=0,legacy=0;
#ifndef DEVTOOLS_TEXT_ONLY
    if(registry)registry_live=test_registry(registry,argv[3]);if(splash)splash_live=test_splash(splash,argv[3]);
#endif
    if(uac)test_check(GetProcAddress(uac,"_")!=NULL,"source-built UAC entry exists; elevation not invoked");
    if(taskbar)test_check(GetProcAddress(taskbar,"Start")!=NULL,"source-built taskbar entry exists; shell behavior not invoked");
    if(more)FreeLibrary(more);if(text)FreeLibrary(text);if(registry)FreeLibrary(registry);if(splash)FreeLibrary(splash);if(exec)FreeLibrary(exec);if(uac)FreeLibrary(uac);if(taskbar)FreeLibrary(taskbar);
    printf("PLUGIN_HARNESS_%s assertions=%u failures=%u registryLive=%d splashLive=%d legacyParity=%d\n",failures?"FAIL":"OK",assertions,failures,registry_live,splash_live,legacy);
    return failures?1:0;
}
