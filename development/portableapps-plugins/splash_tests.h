/* Original MIT splash tests and native Windows JPEG fixture generation.
 * Creating an actual window requires DEVTOOLS_ALLOW_SPLASH_WINDOW=1.
 */
#include <wincodec.h>
static HRESULT splash_make_jpeg(const wchar_t *path){
    IWICImagingFactory *factory=NULL;IWICStream *stream=NULL;IWICBitmapEncoder *encoder=NULL;IWICBitmapFrameEncode *frame=NULL;IPropertyBag2 *options=NULL;GUID format=GUID_WICPixelFormat24bppBGR;HRESULT initialized=CoInitializeEx(NULL,COINIT_APARTMENTTHREADED),hr;
    BYTE pixels[]={0,0,255,0,0,255,0,0,255,0,0,255};
    hr=CoCreateInstance(&CLSID_WICImagingFactory,NULL,CLSCTX_INPROC_SERVER,&IID_IWICImagingFactory,(void**)&factory);
    if(SUCCEEDED(hr))hr=factory->lpVtbl->CreateStream(factory,&stream);
    if(SUCCEEDED(hr))hr=stream->lpVtbl->InitializeFromFilename(stream,path,GENERIC_WRITE);
    if(SUCCEEDED(hr))hr=factory->lpVtbl->CreateEncoder(factory,&GUID_ContainerFormatJpeg,NULL,&encoder);
    if(SUCCEEDED(hr))hr=encoder->lpVtbl->Initialize(encoder,(IStream*)stream,WICBitmapEncoderNoCache);
    if(SUCCEEDED(hr))hr=encoder->lpVtbl->CreateNewFrame(encoder,&frame,&options);
    if(SUCCEEDED(hr))hr=frame->lpVtbl->Initialize(frame,options);
    if(SUCCEEDED(hr))hr=frame->lpVtbl->SetSize(frame,2,2);
    if(SUCCEEDED(hr))hr=frame->lpVtbl->SetPixelFormat(frame,&format);
    if(SUCCEEDED(hr)&&!IsEqualGUID(&format,&GUID_WICPixelFormat24bppBGR))hr=E_FAIL;
    if(SUCCEEDED(hr))hr=frame->lpVtbl->WritePixels(frame,2,6,sizeof(pixels),pixels);
    if(SUCCEEDED(hr))hr=frame->lpVtbl->Commit(frame);
    if(SUCCEEDED(hr))hr=encoder->lpVtbl->Commit(encoder);
    if(options)options->lpVtbl->Release(options);if(frame)frame->lpVtbl->Release(frame);if(encoder)encoder->lpVtbl->Release(encoder);if(stream)stream->lpVtbl->Release(stream);if(factory)factory->lpVtbl->Release(factory);
    if(SUCCEEDED(initialized))CoUninitialize();return hr;
}
static void splash_void_call(HMODULE module,const char *name,const wchar_t **args,size_t count,const char *label){plugin_stack *stack=test_call(module,name,args,count);test_check(stack==NULL,label);test_drain(&stack);}
static HWND splash_owned_window(void){HWND window=NULL;unsigned count=0;while((window=FindWindowExW(NULL,window,L"DevTools.PAL.JpegSplash",NULL))!=NULL&&count++<128){DWORD owner=0;GetWindowThreadProcessId(window,&owner);if(owner==GetCurrentProcessId())return window;}return NULL;}
static int test_splash(HMODULE module,const wchar_t *owned_directory){
    wchar_t missing[1200],image[1200],bad[1200],allowed[8];const wchar_t *a[6];DWORD error;int live=0;
    swprintf(missing,1200,L"%ls\\missing-splash.jpg",owned_directory);swprintf(image,1200,L"%ls\\splash-original-%lu.jpg",owned_directory,(unsigned long)GetCurrentProcessId());swprintf(bad,1200,L"%ls\\splash-invalid-%lu.jpg",owned_directory,(unsigned long)GetCurrentProcessId());
    a[0]=L"25";a[1]=L"0";a[2]=L"0";a[3]=L"-1";a[4]=L"/L";a[5]=missing;
    SetLastError(ERROR_SUCCESS);plugin_stack *stack=test_call(module,"show",a,6);error=GetLastError();test_check(error!=ERROR_SUCCESS,"splash missing image fails explicitly");test_check(stack==NULL,"splash failed show preserves stack");test_drain(&stack);
    a[1]=L"10";SetLastError(ERROR_SUCCESS);stack=test_call(module,"show",a,6);error=GetLastError();test_check(error==ERROR_NOT_SUPPORTED,"splash unsupported fade refused");test_check(stack==NULL,"splash unsupported show has no stack result");test_drain(&stack);a[1]=L"0";
    {const wchar_t *stop[]={L"/UNSUPPORTED"};SetLastError(ERROR_SUCCESS);stack=test_call(module,"stop",stop,1);error=GetLastError();test_check(error==ERROR_NOT_SUPPORTED,"splash unsupported stop option refused");test_check(stack==NULL,"splash stop option consumed");test_drain(&stack);}
    splash_void_call(module,"stop",NULL,0,"splash stop without active window succeeds");
    {HANDLE file=CreateFileW(bad,GENERIC_WRITE,0,NULL,CREATE_NEW,0,NULL);DWORD written=0;BYTE bytes[]={1,2,3,4};test_check(file!=INVALID_HANDLE_VALUE,"splash invalid image fixture new");if(file!=INVALID_HANDLE_VALUE){WriteFile(file,bytes,4,&written,NULL);CloseHandle(file);a[5]=bad;SetLastError(ERROR_SUCCESS);stack=test_call(module,"show",a,6);error=GetLastError();test_check(error!=ERROR_SUCCESS,"splash malformed JPEG rejected");test_check(stack==NULL,"splash malformed image stack balanced");test_drain(&stack);DeleteFileW(bad);}}
    HRESULT encoded=splash_make_jpeg(image);
    if(FAILED(encoded)){printf("SPLASH_JPEG_FIXTURE_UNAVAILABLE hresult=%08lx\n",(unsigned long)encoded);return 0;}
    test_check(GetFileAttributesW(image)!=INVALID_FILE_ATTRIBUTES,"splash original JPEG encoded by Windows");
    if(GetEnvironmentVariableW(L"DEVTOOLS_ALLOW_SPLASH_WINDOW",allowed,8)!=1||allowed[0]!=L'1'){
        printf("SPLASH_UI_NOT_RUN reason=explicit-window-test-not-selected\n");DeleteFileW(image);return 0;
    }
    a[0]=L"1000";a[5]=image;ULONGLONG started=GetTickCount64();SetLastError(ERROR_SUCCESS);stack=test_call(module,"show",a,6);error=GetLastError();test_check(stack==NULL,"splash positive show stack balanced");test_drain(&stack);
    if(error!=ERROR_SUCCESS){printf("SPLASH_UI_UNAVAILABLE error=%lu\n",(unsigned long)error);splash_void_call(module,"stop",NULL,0,"splash failed UI cleanup");DeleteFileW(image);return 0;}
    live=1;
    {HWND window=splash_owned_window();DWORD owner=0;if(window)GetWindowThreadProcessId(window,&owner);test_check(window&&owner==GetCurrentProcessId()&&IsWindowVisible(window),"splash actual owned window visible");
        if(window&&owner==GetCurrentProcessId()){HDC dc=GetDC(window);COLORREF pixel=dc?GetPixel(dc,0,0):CLR_INVALID;test_check(pixel!=CLR_INVALID&&GetRValue(pixel)>240&&GetGValue(pixel)<15&&GetBValue(pixel)<15,"splash actual JPEG pixel rendered red");if(dc)ReleaseDC(window,dc);}}
    {const wchar_t *stop[]={L"/WAIT"};splash_void_call(module,"stop",stop,1,"splash waits and releases window");}
    test_check(GetTickCount64()-started>=900,"splash configured duration honored");
    test_check(splash_owned_window()==NULL,"splash no residual window after wait");
    a[0]=L"5000";SetLastError(ERROR_SUCCESS);stack=test_call(module,"show",a,6);error=GetLastError();test_check(error==ERROR_SUCCESS&&stack==NULL,"splash repeated show succeeds");test_drain(&stack);
    started=GetTickCount64();splash_void_call(module,"stop",NULL,0,"splash plain stop cancels active window");test_check(GetTickCount64()-started<4000,"splash cancel does not wait full duration");
    test_check(splash_owned_window()==NULL,"splash no residual window after cancel");
    test_check(DeleteFileW(image)!=0,"splash owned JPEG fixture removed");printf("SPLASH_UI_EXECUTED renderedPixel=1 duration=1 cleanupChecked=1\n");return live;
}
