/* Original MIT actual Win32 conversion checks; the OS locale is never changed. */
#include "textreplace.c"
int main(void){
    size_t size=0;int error=0;unsigned char *data=encode_codepage(L"caf\u00e9",1252,&size,&error);
    if(!data||error||size!=4||memcmp(data,"caf\xe9",4))return 1;HeapFree(GetProcessHeap(),0,data);
    data=encode_codepage(L"caf\u00e9",65001,&size,&error);
    if(!data||error||size!=5||memcmp(data,"caf\xc3\xa9",5))return 2;HeapFree(GetProcessHeap(),0,data);
    data=encode_codepage(L"\u4e16\u754c",1252,&size,&error);
    if(data||!error)return 3;
    data=encode_codepage(L"\u4e16\u754c",65001,&size,&error);
    if(!data||error||size!=6)return 4;HeapFree(GetProcessHeap(),0,data);
    options mode={0,0,1,1,0};wchar_t scratch[8];size_t span=0;
    const unsigned char latin[]={0xc9};if(!match_at(latin,1,(const unsigned char*)"\xe9",1,L"\u00e9",1,scratch,&mode,1252,&span)||span!=1)return 5;
    const unsigned char long_s[]={0xc5,0xbf};int long_s_expected=CompareStringOrdinal(L"\u017f",1,L"S",1,TRUE)==CSTR_EQUAL;
    int long_s_actual=match_at(long_s,2,(const unsigned char*)"S",1,L"S",1,scratch,&mode,65001,&span);if(long_s_actual!=long_s_expected||(long_s_actual&&span!=2))return 6;
    int units=0;const unsigned char dbcs[]={0x81,0x58};if(ansi_unit(dbcs,2,932,&units)!=2||match_at(dbcs,2,(const unsigned char*)"X",1,L"X",1,scratch,&mode,932,&span))return 7;
    const unsigned char gb[]={0x81,0x30,0x81,0x30};if(ansi_unit(gb,4,54936,&units)!=4||units!=1)return 8;
    const unsigned char latin_var[]={0xe2,0xb1,0xa5};int expected=CompareStringOrdinal(L"\u2c65",1,L"\u023a",1,TRUE)==CSTR_EQUAL;
    int actual=match_at(latin_var,3,(const unsigned char*)"\xc8\xba",2,L"\u023a",1,scratch,&mode,65001,&span);if(actual!=expected||(actual&&span!=3))return 9;
    printf("TEXT_CODEPAGES_OK cases=9 variableOrdinalMatch=%d\n",actual);return 0;
}
