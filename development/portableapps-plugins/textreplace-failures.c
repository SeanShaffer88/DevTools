/* Original MIT actual private-file fault-injection regression for atomic commit. */
#include "nsis_abi.h"
#include <stdio.h>
static int fail_attributes;
static BOOL WINAPI fixture_attributes(LPCWSTR file,DWORD attributes) {
    if(fail_attributes && wcsstr(file,L".devtools-") && attributes != FILE_ATTRIBUTE_NORMAL) { SetLastError(ERROR_ACCESS_DENIED);return FALSE; }
    return SetFileAttributesW(file,attributes);
}
#define SetFileAttributesW fixture_attributes
#include "textreplace.c"
#undef SetFileAttributesW
static int put(const wchar_t *file,const char *data,DWORD size) { HANDLE h=CreateFileW(file,GENERIC_WRITE,0,NULL,CREATE_NEW,0,NULL);if(h==INVALID_HANDLE_VALUE)return 0;DWORD done=0;int ok=WriteFile(h,data,size,&done,NULL)&&done==size;CloseHandle(h);return ok; }
int wmain(int argc,wchar_t **argv) {
    if(argc!=2||!CreateDirectoryW(argv[1],NULL))return 2;
    wchar_t input[1024],output[1024];_snwprintf(input,1024,L"%ls\\input.txt",argv[1]);_snwprintf(output,1024,L"%ls\\output.txt",argv[1]);
    if(!put(input,"alpha",5)||!put(output,"keep",4)||!SetFileAttributesW(input,FILE_ATTRIBUTE_ARCHIVE))return 3;
    wchar_t *arguments[]={input,output,L"alpha",L"changed",L"/S=1 /AI=1"};fail_attributes=1;
    if(replace_file(arguments)!=-11)return 4;
    HANDLE h=CreateFileW(output,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);char bytes[4];DWORD got=0;
    if(h==INVALID_HANDLE_VALUE)return 5;int ok=ReadFile(h,bytes,4,&got,NULL)&&got==4&&!memcmp(bytes,"keep",4);CloseHandle(h);if(!ok)return 6;
    wchar_t pattern[1024];_snwprintf(pattern,1024,L"%ls\\*.devtools-*.tmp",argv[1]);WIN32_FIND_DATAW data;h=FindFirstFileW(pattern,&data);if(h!=INVALID_HANDLE_VALUE){FindClose(h);return 7;}
    puts("TEXT_ATOMIC_FAILURE_OK cases=3");return 0;
}
