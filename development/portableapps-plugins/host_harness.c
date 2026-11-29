/* Original MIT host-only child. The parent validates hashes and creates the
 * nonce-owned registry root before launch. No legacy/third-party plugin loads.
 * This is NOT a sandbox or a network-denied execution proof.
 */
#define COBJMACROS
#define _WIN32_WINNT 0x0601
#include "harness_common.h"
#include "registry_tests.h"
#include "splash_tests.h"

static int directory_without_reparse(const wchar_t *path){
    wchar_t full[1024],part[1024];DWORD length=GetFullPathNameW(path,1024,full,NULL);size_t i;
    if(!length||length>=1024||CompareStringOrdinal(path,-1,full,-1,TRUE)!=CSTR_EQUAL||full[1]!=L':'||full[2]!=L'\\')return 0;
    for(i=3;full[i];++i)if(full[i]==L':'||full[i]==L'/'||full[i]<32)return 0;
    wcscpy(part,full);
    for(i=3;;++i)if(part[i]==L'\\'||part[i]==0){wchar_t saved=part[i];DWORD attributes;part[i]=0;attributes=GetFileAttributesW(part);part[i]=saved;if(attributes==INVALID_FILE_ATTRIBUTES||!(attributes&FILE_ATTRIBUTE_DIRECTORY)||(attributes&FILE_ATTRIBUTE_REPARSE_POINT))return 0;if(!saved)break;}
    return 1;
}
static int fixtures_empty(const wchar_t *directory){
    wchar_t search[1024];WIN32_FIND_DATAW entry;HANDLE find;int empty=1;
    if(_snwprintf(search,1024,L"%ls\\*",directory)<0)return 0;
    find=FindFirstFileW(search,&entry);if(find==INVALID_HANDLE_VALUE)return GetLastError()==ERROR_FILE_NOT_FOUND;
    do{if(wcscmp(entry.cFileName,L".")&&wcscmp(entry.cFileName,L"..")){empty=0;break;}}while(FindNextFileW(find,&entry));FindClose(find);return empty;
}
static int owned_directories(const wchar_t *artifacts,const wchar_t *fixtures,const wchar_t *nonce){
    wchar_t root[1024],expected[1024],marker[1024];size_t n=wcslen(artifacts);HANDLE file;BYTE bytes[37];DWORD read=0,size;unsigned i;int ok;
    if(n<11||n>=900||wcscmp(artifacts+n-10,L"\\artifacts"))return 0;
    memcpy(root,artifacts,(n-10)*sizeof(wchar_t));root[n-10]=0;
    _snwprintf(expected,1024,L"%ls\\fixtures",root);if(CompareStringOrdinal(fixtures,-1,expected,-1,TRUE)!=CSTR_EQUAL||!directory_without_reparse(artifacts)||!directory_without_reparse(fixtures)||!fixtures_empty(fixtures))return 0;
    _snwprintf(marker,1024,L"%ls\\.devtools-original-runtime-owned",root);
    DWORD attributes=GetFileAttributesW(marker);if(attributes==INVALID_FILE_ATTRIBUTES||(attributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)))return 0;
    file=CreateFileW(marker,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);if(file==INVALID_HANDLE_VALUE)return 0;
    size=GetFileSize(file,NULL);ok=size==36&&ReadFile(file,bytes,sizeof(bytes),&read,NULL)&&read==36;CloseHandle(file);
    if(!ok)return 0;for(i=0;i<36;++i)if(bytes[i]!=(BYTE)nonce[i])return 0;return 1;
}
static HMODULE original_dll(const wchar_t *directory,const wchar_t *name){
    wchar_t path[1024];DWORD attributes;
    if(_snwprintf(path,1024,L"%ls\\%ls",directory,name)<0)return NULL;
    attributes=GetFileAttributesW(path);if(attributes==INVALID_FILE_ATTRIBUTES||(attributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)))return NULL;
    return LoadLibraryExW(path,NULL,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_SYSTEM32);
}
int wmain(int argc,wchar_t **argv){
    int window=0,registry_live=0,splash_live=0;HMODULE registry=NULL,splash=NULL;setvbuf(stdout,NULL,_IONBF,0);
    /* Parse mode, strict parent nonce/root/owner and explicit flags BEFORE any
     * selected plugin DLL is loaded. This executable has no legacy load path. */
    if((argc!=8&&argc!=9)||wcscmp(argv[1],L"--original-runtime")||wcscmp(argv[7],L"--allow-owned-registry")||(argc==9&&wcscmp(argv[8],L"--allow-owned-window"))||!registry_host_configure(argv[5],argv[4],argv[6])||!owned_directories(argv[2],argv[3],argv[4])||!registry_host_open(NULL)){
        fprintf(stderr,"Original runtime mode requires a valid parent-owned nonce/root and explicit action flags.\n");return 125;
    }
    window=argc==9;SetEnvironmentVariableW(L"DEVTOOLS_ALLOW_SPLASH_WINDOW",window?L"1":L"0");
    printf("ORIGINAL_HOST_MODE nonce=%ls registrySubkey=%ls windowSelected=%d networkDenied=0\n",argv[4],argv[5],window);
    registry=original_dll(argv[2],L"registry.dll");splash=original_dll(argv[2],L"newadvsplash.dll");
    test_check(registry!=NULL,"trusted original registry loads");test_check(splash!=NULL,"trusted original splash loads");
    if(registry)registry_live=test_registry(registry,argv[3]);
    if(splash)splash_live=test_splash(splash,argv[3]);
    if(registry)FreeLibrary(registry);if(splash)FreeLibrary(splash);
    test_check(registry_live==1,"real parent-owned registry gate executed");if(window)test_check(splash_live==1,"real selected owned-window gate executed");
    test_check(registry_host_open(NULL),"parent nonce and owner survive child tests");
    printf("ORIGINAL_HOST_%s assertions=%u failures=%u registryLive=%d splashLive=%d networkDenied=0\n",failures?"FAIL":"OK",assertions,failures,registry_live,splash_live);
    return failures?1:0;
}
