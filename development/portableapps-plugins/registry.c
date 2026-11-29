/* Copyright 2026 Sean Shaffer. Original MIT implementation of PAL's registry API.
 * Independent Win32 implementation; no legacy Registry plug-in source is used.
 * Target: Unicode x86 PAL 2.2.9 calls, Windows 10/11, 32-bit registry view.
 */
#define _WIN32_WINNT 0x0601
#include "nsis_abi.h"
#include <stdlib.h>
#include <stdint.h>
#include <wctype.h>

#define MAX_VALUE (16u * 1024u * 1024u)
#define MAX_SNAPSHOT (64u * 1024u * 1024u)
#define MAX_NODES 10000u
#define MAX_DEPTH 64u
typedef struct { HKEY hive; const wchar_t *sub; } key_path;
typedef struct value_copy { struct value_copy *next; wchar_t *name; DWORD type, size; BYTE *data; } value_copy;
typedef struct tree_copy { struct tree_copy *next, *children; value_copy *values; wchar_t *name; } tree_copy;
typedef struct { size_t bytes; unsigned nodes; } budget;
static int ordinal_prefix(const wchar_t *a,const wchar_t *b,size_t length){return CompareStringOrdinal(a,(int)length,b,(int)length,TRUE)==CSTR_EQUAL;}
static int ordinal_equal(const wchar_t *a,const wchar_t *b){return CompareStringOrdinal(a,-1,b,-1,TRUE)==CSTR_EQUAL;}

static void result(plugin_call *call, int ok) { plugin_push(call, ok ? L"0" : L"-1"); }
static int args(plugin_call *call, wchar_t **a, unsigned count) {
    unsigned n;
    for(n=0;n<count;++n) if(!plugin_pop(call,a[n])) return 0;
    return 1;
}
static int parse_key(const wchar_t *text,key_path *path,int allow_root) {
    const struct { const wchar_t *name; HKEY hive; } roots[]={{L"HKEY_CURRENT_USER",HKEY_CURRENT_USER},{L"HKCU",HKEY_CURRENT_USER},{L"HKEY_LOCAL_MACHINE",HKEY_LOCAL_MACHINE},{L"HKLM",HKEY_LOCAL_MACHINE}};
    unsigned i; size_t j;
    for(j=0;text[j];++j) if(text[j]<32) return 0;
    for(i=0;i<sizeof(roots)/sizeof(roots[0]);++i){
        size_t n=wcslen(roots[i].name);
        if(wcslen(text)>=n&&ordinal_prefix(text,roots[i].name,n)&&(text[n]==L'\\'||text[n]==0)){
            const wchar_t *sub=text+n;size_t part=0;
            path->hive=roots[i].hive;
            if(!*sub){path->sub=sub;return allow_root;}
            ++sub;if(!*sub)return 0;
            /* Win32 accepts separator aliases. Reject them before ancestor/self
             * comparisons so a move cannot put its destination inside its source. */
            for(j=0;sub[j];++j){if(sub[j]==L'\\'){if(!part)return 0;part=0;}else if(++part>255)return 0;}
            if(!part)return 0;path->sub=sub;return 1;
        }
    }
    return 0;
}
static int is_registry_link(HKEY key){DWORD type=0;return RegQueryValueExW(key,L"SymbolicLinkValue",NULL,&type,NULL,NULL)==ERROR_SUCCESS&&type==REG_LINK;}
/* OPEN_LINK affects only the last component. Inspect every component separately
 * so an intermediate symbolic link cannot redirect a later mutation. */
static int path_without_links(key_path path,int allow_missing){
    const wchar_t *part=path.sub;HKEY current=path.hive,next=NULL;unsigned depth=0;int ok=1;
    while(*part){wchar_t name[256];size_t length=0;LSTATUS status;
        while(part[length]&&part[length]!=L'\\')++length;
        if(!length||length>255||++depth>MAX_DEPTH){ok=0;break;}
        memcpy(name,part,length*sizeof(wchar_t));name[length]=0;
        status=RegOpenKeyExW(current,name,REG_OPTION_OPEN_LINK,KEY_READ|KEY_WOW64_32KEY,&next);
        if(status==ERROR_FILE_NOT_FOUND&&allow_missing)break;
        if(status!=ERROR_SUCCESS){ok=0;break;}
        if(current!=path.hive)RegCloseKey(current);current=next;next=NULL;
        if(is_registry_link(current)){ok=0;break;}
        part+=length;if(*part==L'\\')++part;
    }
    if(current!=path.hive)RegCloseKey(current);return ok;
}
static LSTATUS open_key(key_path path, REGSAM access, HKEY *out) { if(!path_without_links(path,0))return ERROR_ACCESS_DENIED;return RegOpenKeyExW(path.hive,path.sub,REG_OPTION_OPEN_LINK,access|KEY_WOW64_32KEY,out); }
static LSTATUS create_key(key_path path,HKEY *out,DWORD *disposition){ if(!path_without_links(path,1))return ERROR_ACCESS_DENIED;return RegCreateKeyExW(path.hive,path.sub,0,NULL,0,KEY_READ|KEY_WRITE|KEY_WOW64_32KEY,NULL,out,disposition); }
static void free_tree(tree_copy *tree){
    while(tree){tree_copy *next=tree->next;value_copy *v=tree->values;free_tree(tree->children);
        while(v){value_copy *vn=v->next;free(v->name);free(v->data);free(v);v=vn;}free(tree->name);free(tree);tree=next;}
}
static int reserve(budget *b,size_t amount){ if(amount>MAX_SNAPSHOT-b->bytes)return 0;b->bytes+=amount;return 1; }
/* Snapshot and permissions are completed before any destination mutation. */
static tree_copy *snapshot(HKEY key,unsigned depth,budget *b,int needs_delete){
    tree_copy *tree=NULL;DWORD subkeys=0,max_name=0,values=0,max_value_name=0,max_data=0,index;
    if(depth>MAX_DEPTH||++b->nodes>MAX_NODES||RegQueryInfoKeyW(key,NULL,NULL,NULL,&subkeys,&max_name,NULL,&values,&max_value_name,&max_data,NULL,NULL)!=ERROR_SUCCESS||max_data>MAX_VALUE||max_name>32767||max_value_name>16383||subkeys>MAX_NODES||values>100000) return NULL;
    if(!reserve(b,sizeof(tree_copy)))return NULL;
    tree=(tree_copy*)calloc(1,sizeof(*tree));if(!tree)return NULL;
    for(index=0;index<values;++index){
        value_copy *v;DWORD nc=max_value_name+1,dc=max_data,type;size_t name_bytes=((size_t)nc+1)*sizeof(wchar_t);
        if(!reserve(b,sizeof(value_copy)+name_bytes+(dc?dc:1)))goto bad;
        v=(value_copy*)calloc(1,sizeof(*v));if(!v)goto bad;
        v->name=(wchar_t*)calloc(nc+1,sizeof(wchar_t));v->data=(BYTE*)malloc(dc?dc:1);
        if(!v->name||!v->data){free(v->name);free(v->data);free(v);goto bad;}
        if(RegEnumValueW(key,index,v->name,&nc,NULL,&type,v->data,&dc)!=ERROR_SUCCESS){free(v->name);free(v->data);free(v);goto bad;}
        v->type=type;v->size=dc;v->next=tree->values;tree->values=v;
    }
    for(index=0;index<subkeys;++index){
        wchar_t *name;DWORD length=max_name+1;HKEY child=NULL;tree_copy *saved;
        if(!reserve(b,((size_t)length+1)*sizeof(wchar_t)))goto bad;
        name=(wchar_t*)calloc(length+1,sizeof(wchar_t));if(!name)goto bad;
        if(RegEnumKeyExW(key,index,name,&length,NULL,NULL,NULL,NULL)!=ERROR_SUCCESS||RegOpenKeyExW(key,name,REG_OPTION_OPEN_LINK,KEY_READ|(needs_delete?(DELETE|KEY_SET_VALUE|KEY_CREATE_SUB_KEY):0)|KEY_WOW64_32KEY,&child)!=ERROR_SUCCESS){free(name);goto bad;}
        if(is_registry_link(child)){RegCloseKey(child);free(name);goto bad;}
        saved=snapshot(child,depth+1,b,needs_delete);RegCloseKey(child);
        if(!saved){free(name);goto bad;}saved->name=name;saved->next=tree->children;tree->children=saved;
    }
    return tree;
bad: free_tree(tree);return NULL;
}
static int restore_tree(HKEY key,const tree_copy *tree){
    const value_copy *v;const tree_copy *c;
    for(v=tree->values;v;v=v->next)if(RegSetValueExW(key,v->name,0,v->type,v->data,v->size)!=ERROR_SUCCESS)return 0;
    for(c=tree->children;c;c=c->next){HKEY child;int ok;
        if(RegCreateKeyExW(key,c->name,0,NULL,0,KEY_READ|KEY_WRITE|KEY_WOW64_32KEY,NULL,&child,NULL)!=ERROR_SUCCESS)return 0;
        ok=restore_tree(child,c);RegCloseKey(child);if(!ok)return 0;}
    return 1;
}
static int remove_key(key_path path){
    HKEY key;LSTATUS status;
    if(!*path.sub||open_key(path,DELETE|KEY_READ|KEY_WRITE,&key)!=ERROR_SUCCESS)return 0;
    status=RegDeleteTreeW(key,NULL);RegCloseKey(key);
    if(status!=ERROR_SUCCESS)return 0;
    return RegDeleteKeyExW(path.hive,path.sub,KEY_WOW64_32KEY,0)==ERROR_SUCCESS;
}
static int query_value(HKEY key,const wchar_t *name,DWORD *type,BYTE **data,DWORD *size){
    LSTATUS status=RegQueryValueExW(key,name,NULL,type,NULL,size);
    if(status!=ERROR_SUCCESS||*size>MAX_VALUE)return 0;
    *data=(BYTE*)malloc(*size?*size:1);if(!*data)return 0;
    if(RegQueryValueExW(key,name,NULL,type,*data,size)!=ERROR_SUCCESS){free(*data);*data=NULL;return 0;}return 1;
}
static const struct { const wchar_t *name; DWORD code; } types[]={
    {L"REG_NONE",REG_NONE},{L"REG_SZ",REG_SZ},{L"REG_EXPAND_SZ",REG_EXPAND_SZ},{L"REG_BINARY",REG_BINARY},{L"REG_DWORD",REG_DWORD},{L"REG_DWORD_BIG_ENDIAN",REG_DWORD_BIG_ENDIAN},{L"REG_LINK",REG_LINK},{L"REG_MULTI_SZ",REG_MULTI_SZ},{L"REG_RESOURCE_LIST",REG_RESOURCE_LIST},{L"REG_FULL_RESOURCE_DESCRIPTOR",REG_FULL_RESOURCE_DESCRIPTOR},{L"REG_RESOURCE_REQUIREMENTS_LIST",REG_RESOURCE_REQUIREMENTS_LIST},{L"REG_QWORD",REG_QWORD}};
static const wchar_t *type_name(DWORD code){unsigned i;for(i=0;i<sizeof(types)/sizeof(types[0]);++i)if(types[i].code==code)return types[i].name;return NULL;}
static int type_code(const wchar_t *name,DWORD *code){unsigned i;for(i=0;i<sizeof(types)/sizeof(types[0]);++i)if(!wcscmp(types[i].name,name)){*code=types[i].code;return 1;}return 0;}
static int hex_digit(wchar_t c){if(c>=L'0'&&c<=L'9')return c-L'0';if(c>=L'a'&&c<=L'f')return c-L'a'+10;if(c>=L'A'&&c<=L'F')return c-L'A'+10;return -1;}
static int encode_value(const wchar_t *text,DWORD type,BYTE **data,DWORD *size){
    size_t n=wcslen(text),i,j;BYTE *p;
    if(type==REG_SZ||type==REG_EXPAND_SZ){*size=(DWORD)((n+1)*2);p=(BYTE*)malloc(*size);if(p)memcpy(p,text,*size);*data=p;return p!=NULL;}
    if(type==REG_MULTI_SZ){wchar_t *w=(wchar_t*)calloc(n+2,sizeof(wchar_t));if(!w)return 0;for(i=0;i<n;++i)w[i]=text[i]==L'\n'?0:text[i];*data=(BYTE*)w;*size=(DWORD)((n+2)*2);return 1;}
    if(type==REG_DWORD||type==REG_DWORD_BIG_ENDIAN){unsigned long long value=0;
        if(!n)return 0;for(i=0;i<n;++i){if(text[i]<L'0'||text[i]>L'9')return 0;value=value*10+(text[i]-L'0');if(value>0xffffffffULL)return 0;}
        p=(BYTE*)malloc(4);if(!p)return 0;for(i=0;i<4;++i)p[type==REG_DWORD?i:3-i]=(BYTE)(value>>(8*i));*data=p;*size=4;return 1;}
    /* Raw data accepts contiguous hex (the documented REG_QWORD interface),
     * or two-digit bytes separated by spaces/commas. */
    p=(BYTE*)malloc(n/2+1);if(!p)return 0;i=j=0;
    while(i<n){int a,b;while(i<n&&(text[i]==L' '||text[i]==L','))++i;if(i==n)break;
        if(i+1>=n||(a=hex_digit(text[i]))<0||(b=hex_digit(text[i+1]))<0){free(p);return 0;}p[j++]=(BYTE)((a<<4)|b);i+=2;
        if(i<n&&text[i]!=L' '&&text[i]!=L','&&hex_digit(text[i])<0){free(p);return 0;}}
    if(type==REG_QWORD&&j!=8){free(p);return 0;}*data=p;*size=(DWORD)j;return 1;
}
static int decode_value(const BYTE *data,DWORD size,DWORD type,wchar_t *out,size_t capacity){
    size_t i,j=0;static const wchar_t hex[]=L"0123456789abcdef";
    if(type==REG_SZ||type==REG_EXPAND_SZ){const wchar_t *w=(const wchar_t*)data;size_t count=size/2;if(size%2||!count||w[count-1]||count>capacity)return 0;for(i=0;i+1<count;++i)if(!w[i])return 0;memcpy(out,w,size);return 1;}
    if(type==REG_MULTI_SZ){const wchar_t *w=(const wchar_t*)data;size_t count=size/2;if(size%2||count<2||w[count-1]||w[count-2]||count>capacity+1)return 0;
        for(i=0;i+2<count;++i){if(j+1>=capacity)return 0;out[j++]=w[i]?w[i]:L'\n';}out[j]=0;return 1;}
    if(type==REG_DWORD||type==REG_DWORD_BIG_ENDIAN){DWORD value=0;if(size!=4)return 0;for(i=0;i<4;++i)value|=(DWORD)data[type==REG_DWORD?i:3-i]<<(i*8);return swprintf(out,capacity,L"%lu",(unsigned long)value)>0;}
    if(!type_name(type)||(size&&size>(capacity-1)/2))return 0;
    for(i=0;i<size;++i){out[j++]=hex[data[i]>>4];out[j++]=hex[data[i]&15];}out[j]=0;return 1;
}

PLUGIN_EXPORT(_KeyExists){PLUGIN_CALL;wchar_t key[32768];key_path path;HKEY h;int ok=plugin_pop(&call,key)&&parse_key(key,&path,1)&&open_key(path,KEY_READ,&h)==ERROR_SUCCESS;if(ok)RegCloseKey(h);result(&call,ok);}
PLUGIN_EXPORT(_Read){PLUGIN_CALL;wchar_t key[32768],name[32768],text[32768];wchar_t *a[]={key,name};key_path path;HKEY h=NULL;DWORD type=0,size=0;BYTE *data=NULL;const wchar_t *tn=NULL;
    if(args(&call,a,2)&&parse_key(key,&path,1)&&open_key(path,KEY_QUERY_VALUE,&h)==ERROR_SUCCESS){
        LSTATUS status=RegQueryValueExW(h,name,NULL,NULL,NULL,NULL);
        if(status==ERROR_FILE_NOT_FOUND){RegCloseKey(h);plugin_push(&call,L"");plugin_push(&call,L"");return;}
        if(query_value(h,name,&type,&data,&size)&&(tn=type_name(type))&&decode_value(data,size,type,text,(size_t)call.size)){free(data);RegCloseKey(h);plugin_push(&call,tn);plugin_push(&call,text);return;}}
    free(data);if(h)RegCloseKey(h);plugin_push(&call,L"ERROR");plugin_push(&call,L"Error: registry value unavailable or outside supported stack format");
}
PLUGIN_EXPORT(_Write){PLUGIN_CALL;wchar_t key[32768],name[32768],text[32768],tn[32768];wchar_t *a[]={key,name,text,tn};key_path path;HKEY h=NULL;DWORD type,size,disposition=0;BYTE *data=NULL;int ok=0;
    if(args(&call,a,4)&&parse_key(key,&path,0)&&type_code(tn,&type)&&encode_value(text,type,&data,&size)&&create_key(path,&h,&disposition)==ERROR_SUCCESS)ok=RegSetValueExW(h,name,0,type,data,size)==ERROR_SUCCESS;
    if(h)RegCloseKey(h);free(data);if(!ok&&disposition==REG_CREATED_NEW_KEY)RegDeleteKeyExW(path.hive,path.sub,KEY_WOW64_32KEY,0);result(&call,ok);
}
PLUGIN_EXPORT(_DeleteValue){PLUGIN_CALL;wchar_t key[32768],name[32768];wchar_t *a[]={key,name};key_path path;HKEY h=NULL;int ok=0;if(args(&call,a,2)&&parse_key(key,&path,0)&&open_key(path,KEY_SET_VALUE,&h)==ERROR_SUCCESS)ok=RegDeleteValueW(h,name)==ERROR_SUCCESS;if(h)RegCloseKey(h);result(&call,ok);}
PLUGIN_EXPORT(_DeleteKey){PLUGIN_CALL;wchar_t key[32768];key_path path;HKEY h=NULL;tree_copy *checked=NULL;budget b={0,0};int ok=0;
    if(plugin_pop(&call,key)&&parse_key(key,&path,0)&&open_key(path,KEY_READ|KEY_WRITE|DELETE,&h)==ERROR_SUCCESS&&(checked=snapshot(h,0,&b,1))!=NULL){free_tree(checked);checked=NULL;RegCloseKey(h);h=NULL;ok=remove_key(path);}
    if(h)RegCloseKey(h);free_tree(checked);result(&call,ok);
}
PLUGIN_EXPORT(_DeleteKeyEmpty){PLUGIN_CALL;wchar_t key[32768];key_path path;HKEY h=NULL;DWORD sub=1,values=1;int ok=0;
    if(plugin_pop(&call,key)&&parse_key(key,&path,0)&&open_key(path,KEY_READ|DELETE,&h)==ERROR_SUCCESS){if(RegQueryInfoKeyW(h,NULL,NULL,NULL,&sub,NULL,NULL,&values,NULL,NULL,NULL,NULL)==ERROR_SUCCESS&&!sub&&!values){RegCloseKey(h);h=NULL;ok=RegDeleteKeyExW(path.hive,path.sub,KEY_WOW64_32KEY,0)==ERROR_SUCCESS;}}
    if(h)RegCloseKey(h);result(&call,ok);
}
PLUGIN_EXPORT(_MoveValue){PLUGIN_CALL;wchar_t sk[32768],sv[32768],dk[32768],dv[32768];wchar_t *a[]={sk,sv,dk,dv};key_path src,dst;HKEY sh=NULL,dh=NULL;DWORD type=0,size=0,disposition=0;BYTE *data=NULL;int ok=0,written=0;
    if(!args(&call,a,4)||!parse_key(sk,&src,0)||!parse_key(dk,&dst,0)||(src.hive==dst.hive&&ordinal_equal(src.sub,dst.sub)&&ordinal_equal(sv,dv)))goto done;
    if(open_key(src,KEY_QUERY_VALUE|KEY_SET_VALUE,&sh)!=ERROR_SUCCESS||!query_value(sh,sv,&type,&data,&size)||create_key(dst,&dh,&disposition)!=ERROR_SUCCESS)goto done;
    if(RegQueryValueExW(dh,dv,NULL,NULL,NULL,NULL)!=ERROR_FILE_NOT_FOUND)goto done;
    if(RegSetValueExW(dh,dv,0,type,data,size)!=ERROR_SUCCESS)goto done;written=1;
    if(RegDeleteValueW(sh,sv)!=ERROR_SUCCESS){RegDeleteValueW(dh,dv);written=0;goto done;}ok=1;
done:if(sh)RegCloseKey(sh);if(dh)RegCloseKey(dh);free(data);if(!ok&&!written&&disposition==REG_CREATED_NEW_KEY)RegDeleteKeyExW(dst.hive,dst.sub,KEY_WOW64_32KEY,0);result(&call,ok);
}
PLUGIN_EXPORT(_MoveKey){PLUGIN_CALL;wchar_t sk[32768],dk[32768];wchar_t *a[]={sk,dk};key_path src,dst;HKEY sh=NULL,dh=NULL,probe=NULL;tree_copy *saved=NULL;budget b={0,0};DWORD disposition=0;int ok=0,destination_new=0;
    if(!args(&call,a,2)||!parse_key(sk,&src,0)||!parse_key(dk,&dst,0))goto done;
    /* Ancestor/descendant moves are unsafe and have no PAL backup use. */
    if(src.hive==dst.hive){size_t sn=wcslen(src.sub),dn=wcslen(dst.sub);if((sn<=dn&&ordinal_prefix(src.sub,dst.sub,sn)&&(dst.sub[sn]==0||dst.sub[sn]==L'\\'))||(dn<=sn&&ordinal_prefix(src.sub,dst.sub,dn)&&(src.sub[dn]==0||src.sub[dn]==L'\\')))goto done;}
    if(open_key(dst,KEY_READ,&probe)==ERROR_SUCCESS){RegCloseKey(probe);goto done;}
    if(open_key(src,KEY_READ|KEY_WRITE|DELETE,&sh)!=ERROR_SUCCESS||(saved=snapshot(sh,0,&b,1))==NULL)goto done;
    if(create_key(dst,&dh,&disposition)!=ERROR_SUCCESS||disposition!=REG_CREATED_NEW_KEY)goto done;destination_new=1;
    if(!restore_tree(dh,saved))goto done;
    RegCloseKey(dh);dh=NULL;RegCloseKey(sh);sh=NULL;
    if(!remove_key(src)){
        /* A stable owned subtree preflight should make deletion succeed. If the OS
         * reports a later failure, reconstruct it before discarding the new copy. */
        if(create_key(src,&sh,NULL)==ERROR_SUCCESS&&restore_tree(sh,saved)){RegCloseKey(sh);sh=NULL;remove_key(dst);destination_new=0;}
        else destination_new=0; /* Keep the destination as recovery data, never lose the only copy. */
        goto done;
    }ok=1;
done:if(sh)RegCloseKey(sh);if(dh)RegCloseKey(dh);if(!ok&&destination_new)remove_key(dst);free_tree(saved);result(&call,ok);
}

static int quote_arg(wchar_t *out,size_t cap,size_t *used,const wchar_t *arg){
    size_t i=0;if(*used+1>=cap)return 0;out[(*used)++]=L'"';
    while(arg[i]){size_t slashes=0;while(arg[i]==L'\\'){++slashes;++i;}
        if(!arg[i]||arg[i]==L'"')slashes*=2;
        while(slashes--){if(*used+1>=cap)return 0;out[(*used)++]=L'\\';}
        if(!arg[i])break;if(arg[i]==L'"'){if(*used+1>=cap)return 0;out[(*used)++]=L'\\';}
        if(*used+1>=cap)return 0;out[(*used)++]=arg[i++];}
    if(*used+2>=cap)return 0;out[(*used)++]=L'"';out[*used]=0;return 1;
}
static int run_reg(const wchar_t **arguments,unsigned count){
    wchar_t executable[MAX_PATH+16],command[32768];UINT length=GetSystemDirectoryW(executable,MAX_PATH);size_t used=0;unsigned i;HANDLE job=NULL;PROCESS_INFORMATION process;STARTUPINFOW startup;JOBOBJECT_EXTENDED_LIMIT_INFORMATION limits;DWORD code=1,wait;int ok=0;
    if(!length||length>=MAX_PATH-9)return 0;wcscat(executable,L"\\reg.exe");command[0]=0;
    if(!quote_arg(command,32768,&used,executable))return 0;
    for(i=0;i<count;++i){if(used+1>=32768)return 0;command[used++]=L' ';if(!quote_arg(command,32768,&used,arguments[i]))return 0;}
    job=CreateJobObjectW(NULL,NULL);if(!job)return 0;ZeroMemory(&limits,sizeof(limits));limits.BasicLimitInformation.LimitFlags=JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
    if(!SetInformationJobObject(job,JobObjectExtendedLimitInformation,&limits,sizeof(limits)))goto done;
    ZeroMemory(&startup,sizeof(startup));ZeroMemory(&process,sizeof(process));startup.cb=sizeof(startup);startup.dwFlags=STARTF_USESHOWWINDOW;startup.wShowWindow=SW_HIDE;
    if(!CreateProcessW(executable,command,NULL,NULL,FALSE,CREATE_SUSPENDED|CREATE_NO_WINDOW,NULL,NULL,&startup,&process))goto done;
    if(!AssignProcessToJobObject(job,process.hProcess)||ResumeThread(process.hThread)==(DWORD)-1){TerminateProcess(process.hProcess,125);WaitForSingleObject(process.hProcess,5000);CloseHandle(process.hThread);CloseHandle(process.hProcess);goto done;}
    wait=WaitForSingleObject(process.hProcess,30000);
    if(wait==WAIT_OBJECT_0&&GetExitCodeProcess(process.hProcess,&code)&&code==0)ok=1;
    else {TerminateJobObject(job,124);WaitForSingleObject(process.hProcess,5000);}
    CloseHandle(process.hThread);CloseHandle(process.hProcess);
done:CloseHandle(job);return ok;
}
PLUGIN_EXPORT(_SaveKey){PLUGIN_CALL;wchar_t key[32768],file[32768],options[32768],temporary[32768];wchar_t *a[]={key,file,options};key_path path;HKEY h=NULL;tree_copy *checked=NULL;budget b={0,0};HANDLE reservation=INVALID_HANDLE_VALUE;const wchar_t *argv[4];static LONG sequence=0;int ok=0;
    if(!args(&call,a,3)||!parse_key(key,&path,0)||*options||!file[0]||wcslen(file)>32000||open_key(path,KEY_READ,&h)!=ERROR_SUCCESS)goto done;
    checked=snapshot(h,0,&b,0);if(!checked)goto done;free_tree(checked);checked=NULL;RegCloseKey(h);h=NULL;
    if(swprintf(temporary,32768,L"%ls.devtools-%lu-%ld.reg",file,(unsigned long)GetCurrentProcessId(),InterlockedIncrement(&sequence))<0)goto done;
    reservation=CreateFileW(temporary,GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);if(reservation==INVALID_HANDLE_VALUE)goto done;CloseHandle(reservation);reservation=INVALID_HANDLE_VALUE;
    argv[0]=L"export";argv[1]=key;argv[2]=temporary;argv[3]=L"/y";
    if(run_reg(argv,4)&&MoveFileExW(temporary,file,MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH))ok=1;
    DeleteFileW(temporary);
done:if(h)RegCloseKey(h);free_tree(checked);result(&call,ok);
}
PLUGIN_EXPORT(_RestoreKey){PLUGIN_CALL;wchar_t file[32768];const wchar_t *argv[3];int ok=0;if(plugin_pop(&call,file)&&*file&&GetFileAttributesW(file)!=INVALID_FILE_ATTRIBUTES){argv[0]=L"import";argv[1]=file;argv[2]=L"/reg:32";ok=run_reg(argv,3);}result(&call,ok);}
PLUGIN_EXPORT(_Unload){PLUGIN_CALL;}
