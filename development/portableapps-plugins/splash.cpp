/* Copyright 2026 Sean Shaffer. Original MIT PAL JPEG splash implementation.
 * Only PAL 2.2.9's show(duration,0,0,-1,/L,JPEG), stop and stop(/WAIT).
 * Native WIC/GDI implementation; no legacy splash or GIF source is used.
 */
#define _WIN32_WINNT 0x0601
#include "nsis_abi.h"
#include <wincodec.h>
#include <stdint.h>

struct splash_state {
    volatile LONG refs;
    HANDLE ready, cancel, thread;
    HMODULE module;
    HWND window;
    DWORD duration, error;
    UINT width,height;
    BYTE *pixels;
    wchar_t filename[32768];
};
static SRWLOCK state_lock=SRWLOCK_INIT;
static SRWLOCK operation_lock=SRWLOCK_INIT;
struct operation_guard { operation_guard(){AcquireSRWLockExclusive(&operation_lock);} ~operation_guard(){ReleaseSRWLockExclusive(&operation_lock);} };
static splash_state *active=NULL;
static void release_state(splash_state *state){
    if(InterlockedDecrement(&state->refs)==0){if(state->thread)CloseHandle(state->thread);if(state->ready)CloseHandle(state->ready);if(state->cancel)CloseHandle(state->cancel);if(state->pixels)HeapFree(GetProcessHeap(),0,state->pixels);HeapFree(GetProcessHeap(),0,state);}
}
static void fail(plugin_call *call,DWORD error){plugin_error(call);SetLastError(error);}
/* The decoder is called only on the owning UI thread's COM apartment. */
static DWORD decode_jpeg(splash_state *state){
    IWICImagingFactory *factory=NULL;IWICBitmapDecoder *decoder=NULL;IWICBitmapFrameDecode *frame=NULL;IWICFormatConverter *converter=NULL;GUID container;HRESULT hr;
    WIN32_FILE_ATTRIBUTE_DATA info;ULONGLONG bytes;
    if(!GetFileAttributesExW(state->filename,GetFileExInfoStandard,&info))return GetLastError();
    bytes=((ULONGLONG)info.nFileSizeHigh<<32)|info.nFileSizeLow;
    if((info.dwFileAttributes&FILE_ATTRIBUTE_DIRECTORY)||!bytes||bytes>16u*1024u*1024u)return ERROR_FILE_TOO_LARGE;
    hr=CoCreateInstance(CLSID_WICImagingFactory,NULL,CLSCTX_INPROC_SERVER,IID_PPV_ARGS(&factory));
    if(SUCCEEDED(hr))hr=factory->CreateDecoderFromFilename(state->filename,NULL,GENERIC_READ,WICDecodeMetadataCacheOnDemand,&decoder);
    if(SUCCEEDED(hr))hr=decoder->GetContainerFormat(&container);
    if(SUCCEEDED(hr)&&!IsEqualGUID(container,GUID_ContainerFormatJpeg))hr=WINCODEC_ERR_BADIMAGE;
    if(SUCCEEDED(hr))hr=decoder->GetFrame(0,&frame);
    if(SUCCEEDED(hr))hr=frame->GetSize(&state->width,&state->height);
    if(SUCCEEDED(hr)&&(!state->width||!state->height||state->width>4096||state->height>4096))hr=WINCODEC_ERR_IMAGESIZEOUTOFRANGE;
    if(SUCCEEDED(hr))hr=factory->CreateFormatConverter(&converter);
    if(SUCCEEDED(hr))hr=converter->Initialize(frame,GUID_WICPixelFormat32bppBGRA,WICBitmapDitherTypeNone,NULL,0,WICBitmapPaletteTypeCustom);
    if(SUCCEEDED(hr)){
        UINT size=state->width*state->height*4;
        state->pixels=(BYTE*)HeapAlloc(GetProcessHeap(),0,size);
        if(!state->pixels)hr=E_OUTOFMEMORY;
        else hr=converter->CopyPixels(NULL,state->width*4,size,state->pixels);
    }
    if(converter)converter->Release();if(frame)frame->Release();if(decoder)decoder->Release();if(factory)factory->Release();
    return SUCCEEDED(hr)?ERROR_SUCCESS:(DWORD)hr;
}
static LRESULT CALLBACK splash_window(HWND window,UINT message,WPARAM wparam,LPARAM lparam){
    splash_state *state=(splash_state*)GetWindowLongPtrW(window,GWLP_USERDATA);
    if(message==WM_NCCREATE){state=(splash_state*)((CREATESTRUCTW*)lparam)->lpCreateParams;SetWindowLongPtrW(window,GWLP_USERDATA,(LONG_PTR)state);}
    if(message==WM_PAINT&&state){PAINTSTRUCT paint;HDC dc=BeginPaint(window,&paint);BITMAPINFO info;ZeroMemory(&info,sizeof(info));info.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);info.bmiHeader.biWidth=(LONG)state->width;info.bmiHeader.biHeight=-(LONG)state->height;info.bmiHeader.biPlanes=1;info.bmiHeader.biBitCount=32;info.bmiHeader.biCompression=BI_RGB;
        StretchDIBits(dc,0,0,state->width,state->height,0,0,state->width,state->height,state->pixels,&info,DIB_RGB_COLORS,SRCCOPY);EndPaint(window,&paint);return 0;}
    if(message==WM_CLOSE||message==WM_LBUTTONDOWN||message==WM_RBUTTONDOWN){if(state)SetEvent(state->cancel);return 0;}
    if(message==WM_ERASEBKGND)return 1;
    return DefWindowProcW(window,message,wparam,lparam);
}
static DWORD WINAPI splash_thread(void *argument){
    splash_state *state=(splash_state*)argument;HMODULE pin=state->module;HRESULT apartment=CoInitializeEx(NULL,COINIT_APARTMENTTHREADED);bool class_registered=false;
    state->error=SUCCEEDED(apartment)?decode_jpeg(state):(DWORD)apartment;
    if(!state->error){WNDCLASSW wc;ZeroMemory(&wc,sizeof(wc));wc.lpfnWndProc=splash_window;wc.hInstance=state->module;wc.lpszClassName=L"DevTools.PAL.JpegSplash";wc.hCursor=LoadCursorW(NULL,IDC_ARROW);
        ATOM atom=RegisterClassW(&wc);class_registered=atom!=0;
        if(!atom)state->error=GetLastError();
        else {int x=(GetSystemMetrics(SM_CXSCREEN)-(int)state->width)/2,y=(GetSystemMetrics(SM_CYSCREEN)-(int)state->height)/2;
            state->window=CreateWindowExW(WS_EX_TOOLWINDOW|WS_EX_TOPMOST|WS_EX_NOACTIVATE,wc.lpszClassName,L"",WS_POPUP,x,y,state->width,state->height,NULL,NULL,state->module,state);
            if(!state->window)state->error=GetLastError();else {ShowWindow(state->window,SW_SHOWNOACTIVATE);UpdateWindow(state->window);}}
    }
    SetEvent(state->ready);
    if(!state->error){ULONGLONG deadline=GetTickCount64()+state->duration;bool done=false;
        while(!done){ULONGLONG now=GetTickCount64();DWORD remaining=now>=deadline?0:(DWORD)(deadline-now);DWORD wait=MsgWaitForMultipleObjects(1,&state->cancel,FALSE,remaining,QS_ALLINPUT);
            if(wait==WAIT_OBJECT_0||wait==WAIT_TIMEOUT||wait==WAIT_FAILED)break;
            MSG message;while(PeekMessageW(&message,NULL,0,0,PM_REMOVE)){if(message.message==WM_QUIT){done=true;break;}TranslateMessage(&message);DispatchMessageW(&message);}}
    }
    if(state->window){DestroyWindow(state->window);state->window=NULL;}
    if(class_registered)UnregisterClassW(L"DevTools.PAL.JpegSplash",state->module);
    if(SUCCEEDED(apartment))CoUninitialize();
    AcquireSRWLockExclusive(&state_lock);if(active==state){active=NULL;release_state(state);}ReleaseSRWLockExclusive(&state_lock);
    release_state(state);
    /* The reference held for this thread prevents NSIS unloading executing code.
     * No thread wait or COM teardown is performed from DllMain. */
    FreeLibraryAndExitThread(pin,0);return 0;
}
static splash_state *take_active(){AcquireSRWLockExclusive(&state_lock);splash_state *state=active;if(state)InterlockedIncrement(&state->refs);ReleaseSRWLockExclusive(&state_lock);return state;}
static int stop_active(bool wait_for_duration){
    splash_state *state=take_active();if(!state)return 1;
    if(!wait_for_duration)SetEvent(state->cancel);
    DWORD wait=WaitForSingleObject(state->thread,wait_for_duration?state->duration+10000:10000);
    if(wait!=WAIT_OBJECT_0){SetEvent(state->cancel);wait=WaitForSingleObject(state->thread,10000);}
    release_state(state);return wait==WAIT_OBJECT_0;
}
extern "C" PLUGIN_EXPORT(show){PLUGIN_CALL;operation_guard operation;wchar_t duration[32768],fadein[32768],fadeout[32768],color[32768],option[32768],file[32768];wchar_t *inputs[]={duration,fadein,fadeout,color,option,file};unsigned n;DWORD delay=0;
    for(n=0;n<6;++n)if(!plugin_pop(&call,inputs[n])){fail(&call,ERROR_INVALID_PARAMETER);return;}
    if(!duration[0]){fail(&call,ERROR_INVALID_PARAMETER);return;}
    for(n=0;duration[n];++n){if(duration[n]<L'0'||duration[n]>L'9'||delay>600000/10){fail(&call,ERROR_INVALID_PARAMETER);return;}delay=delay*10+(duration[n]-L'0');if(delay>600000){fail(&call,ERROR_INVALID_PARAMETER);return;}}
    if(wcscmp(fadein,L"0")||wcscmp(fadeout,L"0")||wcscmp(color,L"-1")||wcscmp(option,L"/L")||!file[0]){fail(&call,ERROR_NOT_SUPPORTED);return;}
    if(!stop_active(false)){fail(&call,ERROR_TIMEOUT);return;}
    splash_state *state=(splash_state*)HeapAlloc(GetProcessHeap(),HEAP_ZERO_MEMORY,sizeof(splash_state));if(!state){fail(&call,ERROR_OUTOFMEMORY);return;}
    state->refs=1;state->duration=delay;wcscpy(state->filename,file);
    state->ready=CreateEventW(NULL,TRUE,FALSE,NULL);state->cancel=CreateEventW(NULL,TRUE,FALSE,NULL);
    if(!state->ready||!state->cancel||!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS,(LPCWSTR)&splash_thread,&state->module)){DWORD error=GetLastError();release_state(state);fail(&call,error);return;}
    InterlockedIncrement(&state->refs);state->thread=CreateThread(NULL,0,splash_thread,state,CREATE_SUSPENDED,NULL);
    if(!state->thread){DWORD error=GetLastError();FreeLibrary(state->module);release_state(state);release_state(state);fail(&call,error);return;}
    AcquireSRWLockExclusive(&state_lock);active=state;InterlockedIncrement(&state->refs);ReleaseSRWLockExclusive(&state_lock);
    if(ResumeThread(state->thread)==(DWORD)-1){DWORD error=GetLastError();AcquireSRWLockExclusive(&state_lock);active=NULL;release_state(state);ReleaseSRWLockExclusive(&state_lock);TerminateThread(state->thread,125);WaitForSingleObject(state->thread,5000);FreeLibrary(state->module);release_state(state);release_state(state);fail(&call,error);return;}
    DWORD wait=WaitForSingleObject(state->ready,10000);DWORD error=wait==WAIT_OBJECT_0?state->error:ERROR_TIMEOUT;
    if(error){SetEvent(state->cancel);WaitForSingleObject(state->thread,10000);plugin_error(&call);}
    release_state(state);SetLastError(error);
}
extern "C" PLUGIN_EXPORT(stop){PLUGIN_CALL;operation_guard operation;bool wait=false;
    /* A no-argument call must not consume an unrelated caller stack item. */
    if(*call.top&&(*call.top)->text[0]==L'/'){wchar_t option[32768];if(!plugin_pop(&call,option)||wcscmp(option,L"/WAIT")){fail(&call,ERROR_NOT_SUPPORTED);return;}wait=true;}
    if(!stop_active(wait))fail(&call,ERROR_TIMEOUT);else SetLastError(ERROR_SUCCESS);
}
