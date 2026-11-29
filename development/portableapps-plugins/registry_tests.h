/* Original MIT tests; included after the owned ABI harness helpers. */
#include <sddl.h>
typedef struct { const wchar_t *subkey,*nonce,*owner;int selected; } registry_host_configuration;
static registry_host_configuration registry_host={0};
static int registry_host_configure(const wchar_t *subkey,const wchar_t *nonce,const wchar_t *owner){
    static const wchar_t prefix[]=L"Software\\DevToolsPluginTest-";size_t i;
    if(!subkey||!nonce||!owner||wcslen(nonce)!=36||wcslen(subkey)!=wcslen(prefix)+36||wcsncmp(subkey,prefix,wcslen(prefix))||wcscmp(subkey+wcslen(prefix),nonce)||wcslen(owner)>184||wcsncmp(owner,L"S-1-",4))return 0;
    for(i=0;i<36;++i){if(i==8||i==13||i==18||i==23){if(nonce[i]!=L'-')return 0;}else if(!((nonce[i]>=L'0'&&nonce[i]<=L'9')||(nonce[i]>=L'a'&&nonce[i]<=L'f')))return 0;}
    for(i=0;owner[i];++i)if(owner[i]!=L'S'&&owner[i]!=L'-'&&(owner[i]<L'0'||owner[i]>L'9'))return 0;
    registry_host.subkey=subkey;registry_host.nonce=nonce;registry_host.owner=owner;registry_host.selected=1;return 1;
}
/* This read-only ownership handshake is also performed before any host DLL load. */
static int registry_host_open(HKEY *output){
    HKEY key=NULL;DWORD type=0,size;wchar_t marker[200];PSECURITY_DESCRIPTOR descriptor=NULL;PSID owner=NULL;BOOL defaulted=FALSE;LPWSTR sid=NULL;int ok=0;
    if(!registry_host.selected||RegOpenKeyExW(HKEY_CURRENT_USER,registry_host.subkey,0,KEY_READ|KEY_CREATE_SUB_KEY|KEY_WOW64_32KEY,&key)!=ERROR_SUCCESS)return 0;
    size=sizeof(marker);if(RegQueryValueExW(key,L"DevToolsOwnerNonce",NULL,&type,(BYTE*)marker,&size)!=ERROR_SUCCESS||type!=REG_SZ||size!=(wcslen(registry_host.nonce)+1)*2||marker[size/2-1]!=0||wcscmp(marker,registry_host.nonce))goto done;
    size=sizeof(marker);if(RegQueryValueExW(key,L"DevToolsOwnerSid",NULL,&type,(BYTE*)marker,&size)!=ERROR_SUCCESS||type!=REG_SZ||size!=(wcslen(registry_host.owner)+1)*2||marker[size/2-1]!=0||wcscmp(marker,registry_host.owner))goto done;
    size=0;RegGetKeySecurity(key,OWNER_SECURITY_INFORMATION,NULL,&size);if(!size||size>65536)goto done;descriptor=(PSECURITY_DESCRIPTOR)malloc(size);
    if(!descriptor||RegGetKeySecurity(key,OWNER_SECURITY_INFORMATION,descriptor,&size)!=ERROR_SUCCESS||!GetSecurityDescriptorOwner(descriptor,&owner,&defaulted)||!owner||!ConvertSidToStringSidW(owner,&sid)||wcscmp(sid,registry_host.owner))goto done;
    ok=1;
done:if(sid)LocalFree(sid);free(descriptor);if(ok&&output){*output=key;key=NULL;}if(key)RegCloseKey(key);return ok;
}
static int registry_status(HMODULE module,const char *name,const wchar_t **args,size_t count,const wchar_t *expected,const char *label){
    plugin_stack *stack=test_call(module,name,args,count);wchar_t value[1024];int ok=test_pop(&stack,value)&&!wcscmp(value,expected)&&stack==NULL;test_check(ok,label);test_drain(&stack);return ok;
}
static void registry_raw_check(HKEY key,const wchar_t *name,DWORD expected_type,const void *expected,DWORD expected_size,const char *label){
    BYTE data[2048];DWORD type=0,size=sizeof(data);LSTATUS status=RegQueryValueExW(key,name,NULL,&type,data,&size);test_check(status==ERROR_SUCCESS&&type==expected_type&&size==expected_size&&!memcmp(data,expected,size),label);
}
static void registry_seed(HKEY key){
    const wchar_t text[]=L"h\u00e9llo \u4e16\u754c",expand[]=L"%TEMP%\\\u4e16\u754c",multi[]=L"one\0\u4e16\u754c\0";DWORD dw=0xffffffffu;BYTE binary[]={0,1,255,128},qword[]={0x88,0x77,0x66,0x55,0x44,0x33,0x22,0x11};
    test_check(RegSetValueExW(key,L"",0,REG_SZ,(const BYTE*)text,sizeof(text))==ERROR_SUCCESS,"registry seed default");
    test_check(RegSetValueExW(key,L"Expand",0,REG_EXPAND_SZ,(const BYTE*)expand,sizeof(expand))==ERROR_SUCCESS,"registry seed unexpanded value");
    test_check(RegSetValueExW(key,L"Multi",0,REG_MULTI_SZ,(const BYTE*)multi,sizeof(multi))==ERROR_SUCCESS,"registry seed multistring");
    test_check(RegSetValueExW(key,L"Dword",0,REG_DWORD,(const BYTE*)&dw,sizeof(dw))==ERROR_SUCCESS,"registry seed dword");
    test_check(RegSetValueExW(key,L"Binary",0,REG_BINARY,binary,sizeof(binary))==ERROR_SUCCESS,"registry seed binary");
    test_check(RegSetValueExW(key,L"Qword",0,REG_QWORD,qword,sizeof(qword))==ERROR_SUCCESS,"registry seed qword");
}
static void registry_seed_check(HKEY key){
    const wchar_t text[]=L"h\u00e9llo \u4e16\u754c",expand[]=L"%TEMP%\\\u4e16\u754c",multi[]=L"one\0\u4e16\u754c\0";DWORD dw=0xffffffffu;BYTE binary[]={0,1,255,128},qword[]={0x88,0x77,0x66,0x55,0x44,0x33,0x22,0x11};
    registry_raw_check(key,L"",REG_SZ,text,sizeof(text),"registry default Unicode bytes preserved");registry_raw_check(key,L"Expand",REG_EXPAND_SZ,expand,sizeof(expand),"registry expansion bytes preserved");registry_raw_check(key,L"Multi",REG_MULTI_SZ,multi,sizeof(multi),"registry multistring bytes preserved");registry_raw_check(key,L"Dword",REG_DWORD,&dw,sizeof(dw),"registry DWORD bytes preserved");registry_raw_check(key,L"Binary",REG_BINARY,binary,sizeof(binary),"registry binary bytes preserved");registry_raw_check(key,L"Qword",REG_QWORD,qword,sizeof(qword),"registry QWORD bytes preserved");
}
static BYTE *registry_read_file(const wchar_t *path,DWORD *size){
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);BYTE *data=NULL;DWORD read=0;
    if(file==INVALID_HANDLE_VALUE)return NULL;*size=GetFileSize(file,NULL);
    if(*size<=1024*1024){data=(BYTE*)malloc(*size?*size:1);if(!data||!ReadFile(file,data,*size,&read,NULL)||read!=*size){free(data);data=NULL;}}
    CloseHandle(file);return data;
}
static int test_registry(HMODULE module,const wchar_t *owned_directory){
    wchar_t sub[512],root[600],source[700],target[700],nested[700],file[1200],missing[1200];HKEY owned=NULL,key=NULL;DWORD disposition=0;LSTATUS status;int live=0;const wchar_t *a[4];
    if(registry_host.selected){HKEY parent=NULL;
        if(!registry_host_open(&parent)){test_check(0,"registry parent nonce/owner handshake valid");return 0;}
        RegCloseKey(parent);swprintf(sub,512,L"%ls\\Fixture",registry_host.subkey);
    }else swprintf(sub,512,L"Software\\DevToolsPluginTest-%lu-%llu",(unsigned long)GetCurrentProcessId(),(unsigned long long)GetTickCount64());
    swprintf(root,600,L"HKEY_CURRENT_USER\\%ls",sub);
    status=RegCreateKeyExW(HKEY_CURRENT_USER,sub,0,NULL,0,KEY_ALL_ACCESS|KEY_WOW64_32KEY,NULL,&owned,&disposition);
    if(status!=ERROR_SUCCESS){printf("REGISTRY_LIVE_UNAVAILABLE error=%lu\n",(unsigned long)status);return 0;}
    if(disposition!=REG_CREATED_NEW_KEY){RegCloseKey(owned);test_check(0,"registry live root must be new");return 0;}
    live=1;
    printf("REGISTRY_FIXTURE_CLAIMED root=%ls parentNonce=%ls\n",root,registry_host.selected?registry_host.nonce:L"isolated-child-owned");fflush(stdout);
    /* Even negative inputs stay inside this just-created fixture. No live call
     * tests deletion of an actual HKCU/HKLM hive or a fixed global key. */
    swprintf(source,700,L"%ls\\InvalidInput",root);a[0]=source;a[1]=L"bad";a[2]=L"xyz";a[3]=L"REG_BINARY";registry_status(module,"_Write",a,4,L"-1","registry rejects malformed hex before mutation");
    a[2]=L"1";a[3]=L"UNKNOWN";registry_status(module,"_Write",a,4,L"-1","registry rejects unsupported value type");
    a[0]=root;registry_status(module,"_KeyExists",a,1,L"0","registry owned root exists");
    a[0]=root;a[1]=L"\u540d\u524d";a[2]=L"h\u00e9llo \u4e16\u754c";a[3]=L"REG_SZ";registry_status(module,"_Write",a,4,L"0","registry writes Unicode name and value");
    {const wchar_t expected[]=L"h\u00e9llo \u4e16\u754c";registry_raw_check(owned,L"\u540d\u524d",REG_SZ,expected,sizeof(expected),"registry Unicode actual bytes");}
    {plugin_stack *stack=test_call(module,"_Read",a,2);wchar_t value[1024],type[1024];test_check(test_pop(&stack,value)&&test_pop(&stack,type)&&!wcscmp(value,L"h\u00e9llo \u4e16\u754c")&&!wcscmp(type,L"REG_SZ")&&!stack,"registry read stack order");test_drain(&stack);}
    a[1]=L"QwordWrite";a[2]=L"8877665544332211";a[3]=L"REG_QWORD";registry_status(module,"_Write",a,4,L"0","registry writes contiguous QWORD hex");
    {BYTE expected[]={0x88,0x77,0x66,0x55,0x44,0x33,0x22,0x11};registry_raw_check(owned,L"QwordWrite",REG_QWORD,expected,sizeof(expected),"registry QWORD write bytes");}
    a[1]=L"DwordWrite";a[2]=L"4294967295";a[3]=L"REG_DWORD";registry_status(module,"_Write",a,4,L"0","registry writes maximum DWORD");
    a[2]=L"4294967296";registry_status(module,"_Write",a,4,L"-1","registry rejects overflowing DWORD");
    {DWORD expected=0xffffffffu;registry_raw_check(owned,L"DwordWrite",REG_DWORD,&expected,4,"registry failure preserves old DWORD");}
    a[1]=L"MultiWrite";a[2]=L"one\n\u4e16\u754c";a[3]=L"REG_MULTI_SZ";registry_status(module,"_Write",a,4,L"0","registry writes multistring");
    {const wchar_t expected[]=L"one\0\u4e16\u754c\0";registry_raw_check(owned,L"MultiWrite",REG_MULTI_SZ,expected,sizeof(expected),"registry multistring actual bytes");}
    a[1]=L"ExpandWrite";a[2]=L"%TEMP%\\\u4e16\u754c";a[3]=L"REG_EXPAND_SZ";registry_status(module,"_Write",a,4,L"0","registry writes expansion string without expansion");
    {const wchar_t expected[]=L"%TEMP%\\\u4e16\u754c";registry_raw_check(owned,L"ExpandWrite",REG_EXPAND_SZ,expected,sizeof(expected),"registry expansion write bytes");}
    a[1]=L"BinaryWrite";a[2]=L"00ff80aa";a[3]=L"REG_BINARY";registry_status(module,"_Write",a,4,L"0","registry writes raw binary");
    {BYTE expected[]={0,255,128,170};registry_raw_check(owned,L"BinaryWrite",REG_BINARY,expected,sizeof(expected),"registry binary write bytes");}
    a[1]=L"BigEndian";a[2]=L"305419896";a[3]=L"REG_DWORD_BIG_ENDIAN";registry_status(module,"_Write",a,4,L"0","registry writes big endian DWORD");
    {BYTE expected[]={0x12,0x34,0x56,0x78};registry_raw_check(owned,L"BigEndian",REG_DWORD_BIG_ENDIAN,expected,sizeof(expected),"registry big endian bytes");}
    a[0]=root;registry_status(module,"_DeleteKeyEmpty",a,1,L"-1","registry refuses nonempty key deletion");
    a[0]=root;a[1]=L"\u540d\u524d";a[2]=root;a[3]=L"MovedValue";registry_status(module,"_MoveValue",a,4,L"0","registry moves value");
    test_check(RegQueryValueExW(owned,L"\u540d\u524d",NULL,NULL,NULL,NULL)==ERROR_FILE_NOT_FOUND,"registry moved source value absent");
    a[1]=L"DwordWrite";registry_status(module,"_MoveValue",a,4,L"-1","registry value collision fails");
    {DWORD expected=0xffffffffu;registry_raw_check(owned,L"DwordWrite",REG_DWORD,&expected,4,"registry value collision preserves source");}
    a[0]=root;a[1]=L"MovedValue";registry_status(module,"_DeleteValue",a,2,L"0","registry deletes value");registry_status(module,"_DeleteValue",a,2,L"-1","registry absent value deletion fails");
    if(RegCreateKeyExW(owned,L"Empty",0,NULL,0,KEY_ALL_ACCESS|KEY_WOW64_32KEY,NULL,&key,NULL)==ERROR_SUCCESS){RegCloseKey(key);key=NULL;swprintf(source,700,L"%ls\\Empty",root);a[0]=source;registry_status(module,"_DeleteKeyEmpty",a,1,L"0","registry deletes truly empty key");}else test_check(0,"registry empty fixture created");
    test_check(RegCreateKeyExW(owned,L"Source\\Nested\u4e16\u754c",0,NULL,0,KEY_ALL_ACCESS|KEY_WOW64_32KEY,NULL,&key,NULL)==ERROR_SUCCESS,"registry nested seed key created");
    if(key){registry_seed(key);RegCloseKey(key);key=NULL;}
    swprintf(source,700,L"%ls\\Source",root);swprintf(target,700,L"%ls\\Moved",root);a[0]=source;a[1]=target;registry_status(module,"_MoveKey",a,2,L"0","registry recursive key move");
    test_check(RegOpenKeyExW(owned,L"Source",0,KEY_READ|KEY_WOW64_32KEY,&key)==ERROR_FILE_NOT_FOUND,"registry moved source subtree absent");if(key){RegCloseKey(key);key=NULL;}
    if(RegOpenKeyExW(owned,L"Moved\\Nested\u4e16\u754c",0,KEY_READ|KEY_WOW64_32KEY,&key)==ERROR_SUCCESS){registry_seed_check(key);RegCloseKey(key);key=NULL;}else test_check(0,"registry moved nested data available");
    a[0]=target;a[1]=target;registry_status(module,"_MoveKey",a,2,L"-1","registry self move refused");
    swprintf(nested,700,L"%ls\\Moved\\Nested\u4e16\u754c",root);a[1]=nested;registry_status(module,"_MoveKey",a,2,L"-1","registry descendant move refused");
    swprintf(nested,700,L"%ls\\",target);a[1]=nested;registry_status(module,"_MoveKey",a,2,L"-1","registry trailing-separator self alias refused");
    swprintf(nested,700,L"%ls\\\\Moved",root);a[1]=nested;registry_status(module,"_MoveKey",a,2,L"-1","registry repeated-separator self alias refused");
    swprintf(nested,700,L"%ls\\\\Child",target);a[1]=nested;registry_status(module,"_MoveKey",a,2,L"-1","registry repeated-separator descendant alias refused");
    if(RegOpenKeyExW(owned,L"Moved\\Nested\u4e16\u754c",0,KEY_READ|KEY_WOW64_32KEY,&key)==ERROR_SUCCESS){registry_seed_check(key);RegCloseKey(key);key=NULL;}else test_check(0,"registry alias failures preserve complete source tree");
    if(RegCreateKeyExW(owned,L"Case\u00c4",0,NULL,0,KEY_ALL_ACCESS|KEY_WOW64_32KEY,NULL,&key,NULL)==ERROR_SUCCESS){
        const wchar_t keep[]=L"Unicode alias stays";RegSetValueExW(key,L"",0,REG_SZ,(const BYTE*)keep,sizeof(keep));
        swprintf(source,700,L"%ls\\Case\u00c4",root);swprintf(nested,700,L"%ls\\case\u00e4\\Child",root);a[0]=source;a[1]=nested;
        registry_status(module,"_MoveKey",a,2,L"-1","registry Unicode case-folded descendant alias refused");
        registry_raw_check(key,L"",REG_SZ,keep,sizeof(keep),"registry Unicode case alias preserves source");
        {HKEY alias_child=NULL;LSTATUS alias_status=RegOpenKeyExW(key,L"Child",0,KEY_READ|KEY_WOW64_32KEY,&alias_child);test_check(alias_status==ERROR_FILE_NOT_FOUND,"registry alias failure creates no descendant");if(alias_status==ERROR_SUCCESS)RegCloseKey(alias_child);}
        RegCloseKey(key);key=NULL;
    }else test_check(0,"registry Unicode alias fixture created");
    if(RegCreateKeyExW(owned,L"CollisionSource",0,NULL,0,KEY_ALL_ACCESS|KEY_WOW64_32KEY,NULL,&key,NULL)==ERROR_SUCCESS){const wchar_t keep[]=L"keep";RegSetValueExW(key,L"",0,REG_SZ,(const BYTE*)keep,sizeof(keep));swprintf(source,700,L"%ls\\CollisionSource",root);a[0]=source;a[1]=target;registry_status(module,"_MoveKey",a,2,L"-1","registry target collision refuses move");registry_raw_check(key,L"",REG_SZ,keep,sizeof(keep),"registry key collision preserves source");RegCloseKey(key);key=NULL;}else test_check(0,"registry collision fixture created");
    swprintf(file,1200,L"%ls\\registry-roundtrip-%lu.reg",owned_directory,(unsigned long)GetCurrentProcessId());swprintf(missing,1200,L"%ls\\registry-missing-parent-%lu\\x.reg",owned_directory,(unsigned long)GetCurrentProcessId());
    a[0]=target;a[1]=file;a[2]=L"/UNSUPPORTED";registry_status(module,"_SaveKey",a,3,L"-1","registry save unsupported options refused");
    a[2]=L"";registry_status(module,"_SaveKey",a,3,L"0","registry native Unicode export");
    {HANDLE f=CreateFileW(file,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);BYTE bom[2]={0};DWORD bytes=0;test_check(f!=INVALID_HANDLE_VALUE&&ReadFile(f,bom,2,&bytes,NULL)&&bytes==2&&bom[0]==0xff&&bom[1]==0xfe,"registry export is UTF16LE");if(f!=INVALID_HANDLE_VALUE)CloseHandle(f);}
    {DWORD before_size=0,after_size=0,attributes=GetFileAttributesW(file);BYTE *before=registry_read_file(file,&before_size),*after;
        test_check(SetFileAttributesW(file,FILE_ATTRIBUTE_READONLY)!=0,"registry marks owned backup read-only");
        registry_status(module,"_SaveKey",a,3,L"-1","registry failed atomic replacement refuses read-only backup");
        after=registry_read_file(file,&after_size);test_check(before&&after&&before_size==after_size&&!memcmp(before,after,before_size),"registry failed export preserves original backup bytes");
        test_check(SetFileAttributesW(file,attributes)!=0,"registry restores owned backup attributes");free(before);free(after);}
    a[1]=missing;registry_status(module,"_SaveKey",a,3,L"-1","registry save inaccessible parent fails");
    a[0]=target;registry_status(module,"_DeleteKey",a,1,L"0","registry deletes saved subtree");
    a[0]=file;registry_status(module,"_RestoreKey",a,1,L"0","registry native Unicode import");
    if(RegOpenKeyExW(owned,L"Moved\\Nested\u4e16\u754c",0,KEY_READ|KEY_WOW64_32KEY,&key)==ERROR_SUCCESS){registry_seed_check(key);RegCloseKey(key);key=NULL;}else test_check(0,"registry restored nested data available");
    a[0]=missing;registry_status(module,"_RestoreKey",a,1,L"-1","registry missing import fails");
    /* This ACL change is confined to a key created above in this invocation. */
    if(registry_host.selected){printf("REGISTRY_ACL_FIXTURE_NOT_RUN reason=host-mode-never-modifies-ACLs\n");}
    else if(RegCreateKeyExW(owned,L"Denied",0,NULL,0,KEY_ALL_ACCESS|KEY_WOW64_32KEY,NULL,&key,NULL)==ERROR_SUCCESS){
        PSECURITY_DESCRIPTOR original=NULL,deny=NULL;DWORD bytes=0;RegGetKeySecurity(key,DACL_SECURITY_INFORMATION,NULL,&bytes);original=(PSECURITY_DESCRIPTOR)malloc(bytes);
        if(original&&RegGetKeySecurity(key,DACL_SECURITY_INFORMATION,original,&bytes)==ERROR_SUCCESS&&ConvertStringSecurityDescriptorToSecurityDescriptorW(L"D:(D;;SD;;;WD)(A;;KA;;;OW)",SDDL_REVISION_1,&deny,NULL)&&RegSetKeySecurity(key,DACL_SECURITY_INFORMATION,deny)==ERROR_SUCCESS){
            swprintf(source,700,L"%ls\\Denied",root);swprintf(nested,700,L"%ls\\DeniedDestination",root);a[0]=source;a[1]=nested;registry_status(module,"_MoveKey",a,2,L"-1","registry permission failure refuses move");
            test_check(RegSetKeySecurity(key,DACL_SECURITY_INFORMATION,original)==ERROR_SUCCESS,"registry restores owned test ACL");
        }else test_check(0,"registry owned deny-delete fixture configured");
        if(deny)LocalFree(deny);free(original);RegCloseKey(key);key=NULL;
    }else test_check(0,"registry owned ACL fixture key created");
    DeleteFileW(file);test_check(GetFileAttributesW(file)==INVALID_FILE_ATTRIBUTES,"registry export fixture removed");
    test_check(RegDeleteTreeW(owned,NULL)==ERROR_SUCCESS,"registry owned subtree cleaned");RegCloseKey(owned);owned=NULL;
    test_check(RegDeleteKeyExW(HKEY_CURRENT_USER,sub,KEY_WOW64_32KEY,0)==ERROR_SUCCESS,"registry owned root removed");
    status=RegOpenKeyExW(HKEY_CURRENT_USER,sub,0,KEY_READ|KEY_WOW64_32KEY,&key);test_check(status==ERROR_FILE_NOT_FOUND,"registry no residual owned key");if(status==ERROR_SUCCESS)RegCloseKey(key);
    printf("REGISTRY_LIVE_EXECUTED root=%ls cleanupChecked=1\n",root);return live;
}
