/* Original MIT. Owned UIA test provider using standard Win32 controls only. */
#define UNICODE
#define _UNICODE
#include <windows.h>
static HWND edit, feedback;
static LRESULT CALLBACK procedure(HWND window, UINT message, WPARAM w, LPARAM l) {
    if (message == WM_CREATE) {
        feedback=CreateWindowW(L"STATIC",L"Unchanged",WS_CHILD|WS_VISIBLE,20,20,400,24,window,(HMENU)101,NULL,NULL);
        edit=CreateWindowW(L"EDIT",L"initial",WS_CHILD|WS_VISIBLE|WS_BORDER|WS_TABSTOP|ES_AUTOHSCROLL,20,55,400,28,window,(HMENU)102,NULL,NULL);
        CreateWindowW(L"BUTTON",L"Commit",WS_CHILD|WS_VISIBLE|WS_TABSTOP|BS_PUSHBUTTON,20,100,150,32,window,(HMENU)103,NULL,NULL);
        CreateWindowW(L"BUTTON",L"Option",WS_CHILD|WS_VISIBLE|WS_TABSTOP|BS_AUTOCHECKBOX,200,100,150,32,window,(HMENU)104,NULL,NULL);
        return 0;
    }
    if (message == WM_COMMAND && LOWORD(w)==103 && HIWORD(w)==BN_CLICKED) {
        wchar_t text[256];GetWindowTextW(edit,text,256);SetWindowTextW(feedback,text);return 0;
    }
    if (message == WM_DESTROY) {PostQuitMessage(0);return 0;}
    return DefWindowProcW(window,message,w,l);
}
int WINAPI wWinMain(HINSTANCE instance,HINSTANCE previous,PWSTR command,int show) {
    (void)previous;(void)command;
    WNDCLASSW type={0};type.lpfnWndProc=procedure;type.hInstance=instance;type.lpszClassName=L"DevToolsUiProbeOwnedFixture";
    type.hCursor=LoadCursorW(NULL,IDC_ARROW);type.hbrBackground=(HBRUSH)(COLOR_WINDOW+1);
    if(!RegisterClassW(&type))return 1;
    HWND window=CreateWindowW(type.lpszClassName,L"Owned UiProbe Fixture",WS_OVERLAPPEDWINDOW,CW_USEDEFAULT,CW_USEDEFAULT,470,205,NULL,NULL,instance,NULL);
    if(!window)return 2;ShowWindow(window,show);
    MSG message;int status;while((status=GetMessageW(&message,NULL,0,0))>0){if(!IsDialogMessageW(window,&message)){TranslateMessage(&message);DispatchMessageW(&message);}}
    return status<0?3:(int)message.wParam;
}
void WINAPI WinMainCRTStartup(void){ExitProcess((UINT)wWinMain(GetModuleHandleW(NULL),NULL,NULL,SW_SHOWDEFAULT));}
