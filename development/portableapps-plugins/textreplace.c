/* Original MIT, bounded Unicode NSIS file-replacement implementation.
 * Implements the PAL FileWrite contract, not legacy pointer-buffer APIs.
 */
#include "nsis_abi.h"
#include <stdint.h>
#include <stdio.h>
#include <limits.h>

#define INPUT_LIMIT (64u * 1024u * 1024u)
#define OUTPUT_LIMIT (128u * 1024u * 1024u)
typedef struct { int unicode, sensitive, copy, attributes, overwrite_attributes; } options;
static volatile LONG sequence;

static int parse_options(const wchar_t *text, options *result) {
    *result = (options){0, 0, 1, 1, 0};
    while (*text) {
        while (*text == L' ' || *text == L'\t') ++text;
        if (!*text) break;
        if (*text++ != L'/') return -12;
        wchar_t name[3] = {0}; size_t length = 0;
        while (*text && *text != L'=' && length < 2) name[length++] = *text++;
        if (*text++ != L'=' || (*text != L'0' && *text != L'1')) return -12;
        int value = *text++ - L'0';
        if (*text && *text != L' ' && *text != L'\t') return -12;
        if (!wcscmp(name, L"U")) result->unicode = value;
        else if (!wcscmp(name, L"S")) result->sensitive = value;
        else if (!wcscmp(name, L"C")) result->copy = value;
        else if (!wcscmp(name, L"AI")) result->attributes = value;
        else if (!wcscmp(name, L"AO")) result->overwrite_attributes = value;
        else if (!wcscmp(name, L"PI")) { if (value) return -1; }
        else if (!wcscmp(name, L"PO")) { if (value) return -2; }
        else return -12;
    }
    return 0;
}

static size_t ansi_unit(const unsigned char *data,size_t size,UINT codepage,int *wide_units) {
    *wide_units=1;if(!size)return 0;
    if(codepage==CP_UTF8){
        unsigned first=data[0];size_t count=first<0x80?1:first>=0xc2&&first<=0xdf?2:first>=0xe0&&first<=0xef?3:first>=0xf0&&first<=0xf4?4:1;
        if(count>size)return 1;for(size_t i=1;i<count;i++)if((data[i]&0xc0)!=0x80)return 1;
        *wide_units=count==4?2:1;return count;
    }
    if(codepage==54936&&size>=2&&data[0]>=0x81&&data[0]<=0xfe){if(data[1]>=0x30&&data[1]<=0x39&&size>=4){wchar_t decoded[2];int units=MultiByteToWideChar(codepage,MB_ERR_INVALID_CHARS,(const char*)data,4,decoded,2);if(!units)return 1;*wide_units=units;return 4;}return 2;}
    return size>=2&&IsDBCSLeadByteEx(codepage,data[0])?2:1;
}

static int match_at(const unsigned char *data,size_t size,const unsigned char *encoded,size_t encoded_size,const wchar_t *search,int wide_size,wchar_t *scratch,const options *mode,UINT codepage,size_t *span) {
    *span=encoded_size;
    if(mode->sensitive)return encoded_size<=size&&!memcmp(data,encoded,encoded_size);
    if(mode->unicode)return encoded_size<=size&&CompareStringOrdinal((const wchar_t*)data,wide_size,search,wide_size,TRUE)==CSTR_EQUAL;
    size_t bytes=0;int units=0;
    while(bytes<size&&units<wide_size){int added=0;size_t step=ansi_unit(data+bytes,size-bytes,codepage,&added);bytes+=step;units+=added;}
    if(units!=wide_size||bytes>INT_MAX)return 0;
    int converted=MultiByteToWideChar(codepage,MB_ERR_INVALID_CHARS,(const char*)data,(int)bytes,scratch,wide_size);
    if(converted!=wide_size)return 0;
    *span=bytes;return CompareStringOrdinal(scratch,wide_size,search,wide_size,TRUE)==CSTR_EQUAL;
}

static unsigned char *encode_codepage(const wchar_t *text, UINT codepage, size_t *length, int *encoding_error) {
    *encoding_error = 0;
    int unicode_page=codepage==CP_UTF8||codepage==54936;BOOL substituted = FALSE;DWORD flags=unicode_page?WC_ERR_INVALID_CHARS:WC_NO_BEST_FIT_CHARS;
    int required = WideCharToMultiByte(codepage, flags, text, -1, NULL, 0, NULL, unicode_page?NULL:&substituted);
    if (!required || substituted) { *encoding_error=1;return NULL; }
    unsigned char *result = HeapAlloc(GetProcessHeap(), 0, required);
    if (!result) return NULL;
    if (!WideCharToMultiByte(codepage, flags, text, -1, (char *)result, required, NULL, unicode_page?NULL:&substituted) || substituted) {
        *encoding_error=1;
        HeapFree(GetProcessHeap(), 0, result); return NULL;
    }
    *length = (size_t)required - 1;
    return result;
}

static unsigned char *encode(const wchar_t *text, int unicode, size_t *length, int *encoding_error) {
    if (!unicode) return encode_codepage(text,GetACP(),length,encoding_error);
    *encoding_error=0;*length=wcslen(text)*sizeof(wchar_t);
    unsigned char *result=HeapAlloc(GetProcessHeap(),0,*length?*length:1);
    if(result&&*length)memcpy(result,text,*length);return result;
}

static int replace_file(wchar_t **arguments) {
    options mode; int error = parse_options(arguments[4], &mode);
    if (error) return error;
    if (!arguments[2][0]) return -3;
    DWORD attributes = GetFileAttributesW(arguments[0]);
    if (attributes == INVALID_FILE_ATTRIBUTES || attributes & FILE_ATTRIBUTE_DIRECTORY) return -4;
    HANDLE input = CreateFileW(arguments[0], GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (input == INVALID_HANDLE_VALUE) return -4;
    LARGE_INTEGER file_size;
    if (!GetFileSizeEx(input, &file_size) || file_size.QuadPart < 0 || file_size.QuadPart > INPUT_LIMIT) { CloseHandle(input); return -5; }
    size_t size = (size_t)file_size.QuadPart, search_size = 0, replacement_size = 0;
    unsigned char *data = HeapAlloc(GetProcessHeap(), 0, size ? size : 1);
    int search_encoding=0,replacement_encoding=0;
    unsigned char *search = encode(arguments[2], mode.unicode, &search_size, &search_encoding);
    unsigned char *replacement = encode(arguments[3], mode.unicode, &replacement_size, &replacement_encoding);
    unsigned char *output = NULL;
    wchar_t *scratch=NULL;int wide_size=(int)wcslen(arguments[2]);
    if (!data || !search || !replacement) { error = search_encoding||replacement_encoding?-13:-6; goto cleanup_input; }
    if(!mode.unicode&&!mode.sensitive){scratch=HeapAlloc(GetProcessHeap(),0,(size_t)wide_size*sizeof(wchar_t));if(!scratch){error=-6;goto cleanup_input;}}
    DWORD read = 0;
    if (!ReadFile(input, data, (DWORD)size, &read, NULL) || read != size) { error = -7; goto cleanup_input; }
    CloseHandle(input); input = INVALID_HANDLE_VALUE;
    size_t count = 0, output_size = 0;UINT codepage=GetACP();
    for (size_t offset = 0; offset < size;) {
        int unused=0;size_t step=mode.unicode?2:ansi_unit(data+offset,size-offset,codepage,&unused),span=0;
        int match = match_at(data+offset,size-offset,search,search_size,arguments[2],wide_size,scratch,&mode,codepage,&span);
        size_t append = match ? replacement_size : (size - offset < step ? size - offset : step);
        if (append > OUTPUT_LIMIT - output_size) { error = -10; goto cleanup_input; }
        output_size += append;
        offset += match ? span : append;
        if (match) ++count;
    }
    if (!count && !mode.copy) { error = 0; goto cleanup_input; }
    output = HeapAlloc(GetProcessHeap(), 0, output_size ? output_size : 1);
    if (!output) { error = -10; goto cleanup_input; }
    size_t written = 0;
    for (size_t offset = 0; offset < size;) {
        int unused=0;size_t step=mode.unicode?2:ansi_unit(data+offset,size-offset,codepage,&unused),span=0;
        int match = match_at(data+offset,size-offset,search,search_size,arguments[2],wide_size,scratch,&mode,codepage,&span);
        size_t append = match ? replacement_size : (size - offset < step ? size - offset : step);
        if (append) memcpy(output + written, match ? replacement : data + offset, append);
        written += append; offset += match ? span : append;
    }
    size_t path_size = wcslen(arguments[1]) + 96;
    wchar_t *temporary = HeapAlloc(GetProcessHeap(), 0, path_size * sizeof(wchar_t));
    if (!temporary) { error = -10; goto cleanup_input; }
    HANDLE target = INVALID_HANDLE_VALUE;
    for (unsigned attempt = 0; attempt < 64; ++attempt) {
        _snwprintf(temporary, path_size, L"%ls.devtools-%lu-%lu.tmp", arguments[1], GetCurrentProcessId(), (unsigned long)InterlockedIncrement(&sequence));
        target = CreateFileW(temporary, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
        if (target != INVALID_HANDLE_VALUE || GetLastError() != ERROR_FILE_EXISTS) break;
    }
    if (target == INVALID_HANDLE_VALUE) { HeapFree(GetProcessHeap(), 0, temporary); error = -9; goto cleanup_input; }
    DWORD output_written = 0;
    int stored = WriteFile(target, output, (DWORD)output_size, &output_written, NULL) && output_written == output_size && FlushFileBuffers(target);
    if (!CloseHandle(target)) stored = 0;
    if (!stored) { DeleteFileW(temporary); HeapFree(GetProcessHeap(), 0, temporary); error = -11; goto cleanup_input; }
    if (mode.attributes) {
        DWORD copy_attributes = attributes & (FILE_ATTRIBUTE_READONLY | FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM | FILE_ATTRIBUTE_ARCHIVE | FILE_ATTRIBUTE_NOT_CONTENT_INDEXED);
        if (!SetFileAttributesW(temporary, copy_attributes ? copy_attributes : FILE_ATTRIBUTE_NORMAL)) { SetFileAttributesW(temporary, FILE_ATTRIBUTE_NORMAL); DeleteFileW(temporary); HeapFree(GetProcessHeap(), 0, temporary); error = -11; goto cleanup_input; }
    }
    DWORD old_attributes = GetFileAttributesW(arguments[1]); int normalized = 0;
    if (mode.overwrite_attributes && old_attributes != INVALID_FILE_ATTRIBUTES) {
        if (!SetFileAttributesW(arguments[1], FILE_ATTRIBUTE_NORMAL)) { SetFileAttributesW(temporary, FILE_ATTRIBUTE_NORMAL); DeleteFileW(temporary); HeapFree(GetProcessHeap(), 0, temporary); error = -9; goto cleanup_input; }
        normalized = 1;
    }
    if (!MoveFileExW(temporary, arguments[1], MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) {
        if (normalized) SetFileAttributesW(arguments[1], old_attributes);
        SetFileAttributesW(temporary, FILE_ATTRIBUTE_NORMAL); DeleteFileW(temporary); HeapFree(GetProcessHeap(), 0, temporary); error = -9; goto cleanup_input;
    }
    HeapFree(GetProcessHeap(), 0, temporary);
    error = (int)count;
cleanup_input:
    if (input != INVALID_HANDLE_VALUE) CloseHandle(input);
    if (data) HeapFree(GetProcessHeap(), 0, data);
    if (search) HeapFree(GetProcessHeap(), 0, search);
    if (replacement) HeapFree(GetProcessHeap(), 0, replacement);
    if (output) HeapFree(GetProcessHeap(), 0, output);
    if (scratch) HeapFree(GetProcessHeap(),0,scratch);
    return error;
}

PLUGIN_EXPORT(_ReplaceInFile) {
    PLUGIN_CALL;
    wchar_t *arguments[5] = {0}; int result = -6;
    for (size_t index = 0; index < 5; ++index) {
        arguments[index] = HeapAlloc(GetProcessHeap(), 0, (size_t)call.size * sizeof(wchar_t));
        if (!arguments[index]) goto done;
        if (!plugin_pop(&call, arguments[index])) { result = -4; goto done; }
    }
    result = replace_file(arguments);
done:
    for (size_t index = 0; index < 5; ++index) if (arguments[index]) HeapFree(GetProcessHeap(), 0, arguments[index]);
    wchar_t value[32]; _snwprintf(value, 32, L"%d", result); plugin_push(&call, value);
}

PLUGIN_EXPORT(_Unload) { PLUGIN_CALL; /* Stateless: all handles and buffers close per call. */ }
