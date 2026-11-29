// Original MIT. Read-only Windows audio endpoints and process-only capture.
// https://learn.microsoft.com/windows/win32/coreaudio/mmdevice-api
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0A00
#endif
#include <windows.h>
#include <initguid.h>
#include <mmdeviceapi.h>
#include <endpointvolume.h>
#include <audiopolicy.h>
#include <audioclient.h>
#include <functiondiscoverykeys_devpkey.h>
#include <propsys.h>
#include <propvarutil.h>
#include <ksmedia.h>
#include <string>
#include <vector>
#include <fstream>
#include <sstream>
#include <iomanip>
#include <stdexcept>
#include <cmath>
#include <algorithm>
#include <memory>
#include <regex>
#include "signal_metrics.h"

// The bundled MinGW header forward-declares but omits this documented COM ABI.
// https://learn.microsoft.com/windows/win32/api/endpointvolume/nn-endpointvolume-iaudiometerinformation
struct SessionMeter : IUnknown {
    virtual HRESULT STDMETHODCALLTYPE GetPeakValue(float*)=0;
    virtual HRESULT STDMETHODCALLTYPE GetMeteringChannelCount(UINT*)=0;
    virtual HRESULT STDMETHODCALLTYPE GetChannelsPeakValues(UINT,float*)=0;
    virtual HRESULT STDMETHODCALLTYPE QueryHardwareSupport(DWORD*)=0;
};
static const GUID sessionMeterIid={0xc02216f6,0x8c67,0x4b5b,{0x9d,0x00,0xd0,0x08,0xe7,0x3e,0x00,0x64}};

template<class T> struct Com {
    T* value=nullptr;
    ~Com(){if(value)value->Release();}
    T** out(){return &value;}
    T* operator->() const{return value;}
    explicit operator bool()const{return value!=nullptr;}
    Com()=default;Com(const Com&)=delete;Com&operator=(const Com&)=delete;
};
struct Handle{HANDLE value=nullptr;~Handle(){if(value&&value!=INVALID_HANDLE_VALUE)CloseHandle(value);} operator HANDLE()const{return value;}};
void need(HRESULT hr,const char* action){if(FAILED(hr)){std::ostringstream s;s<<action<<" HRESULT=0x"<<std::hex<<static_cast<unsigned>(hr);throw std::runtime_error(s.str());}}
std::string utf8(const std::wstring& s){if(s.empty())return {};int n=WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,s.data(),int(s.size()),nullptr,0,nullptr,nullptr);if(!n)throw std::runtime_error("UTF8 conversion");std::string o(n,0);WideCharToMultiByte(CP_UTF8,0,s.data(),int(s.size()),o.data(),n,nullptr,nullptr);return o;}
std::string quote(const std::string& s){std::ostringstream o;o<<'"';for(unsigned char c:s){if(c=='"'||c=='\\')o<<'\\'<<c;else if(c<32)o<<"\\u"<<std::hex<<std::setw(4)<<std::setfill('0')<<int(c)<<std::dec;else o<<c;}o<<'"';return o.str();}
std::string q(const std::wstring& s){return quote(utf8(s));}
void writeNew(const std::wstring& path,const std::string& text){Handle h;h.value=CreateFileW(path.c_str(),GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);if(h.value==INVALID_HANDLE_VALUE)throw std::runtime_error("Output must be a new writable file");DWORD written=0;if(text.size()>1024*1024||!WriteFile(h,text.data(),DWORD(text.size()),&written,nullptr)||written!=text.size())throw std::runtime_error("Output write failed");}
std::wstring property(IMMDevice* device,const PROPERTYKEY& key){Com<IPropertyStore> p;need(device->OpenPropertyStore(STGM_READ,p.out()),"OpenPropertyStore");PROPVARIANT v;PropVariantInit(&v);HRESULT hr=p->GetValue(key,&v);std::wstring s;if(SUCCEEDED(hr)&&v.vt==VT_LPWSTR&&v.pwszVal)s=v.pwszVal;PropVariantClear(&v);return s;}
std::wstring endpointId(IMMDevice* d){LPWSTR id=nullptr;need(d->GetId(&id),"GetId");std::wstring s(id);CoTaskMemFree(id);return s;}
struct Endpoint {std::wstring id,name,interfaceName;UINT form=~0u;float volume=0;BOOL mute=FALSE;DWORD state=0;bool hardware=false;};
Endpoint inspect(IMMDevice* d){Endpoint e;e.id=endpointId(d);need(d->GetState(&e.state),"GetState");e.name=property(d,PKEY_Device_FriendlyName);e.interfaceName=property(d,PKEY_DeviceInterface_FriendlyName);Com<IPropertyStore> p;need(d->OpenPropertyStore(STGM_READ,p.out()),"Properties");PROPVARIANT v;PropVariantInit(&v);if(SUCCEEDED(p->GetValue(PKEY_AudioEndpoint_FormFactor,&v))&&v.vt==VT_UI4)e.form=v.ulVal;PropVariantClear(&v);Com<IAudioEndpointVolume> volume;need(d->Activate(__uuidof(IAudioEndpointVolume),CLSCTX_ALL,nullptr,reinterpret_cast<void**>(volume.out())),"EndpointVolume");need(volume->GetMasterVolumeLevelScalar(&e.volume),"GetVolume");need(volume->GetMute(&e.mute),"GetMute");auto label=e.name+L" "+e.interfaceName;std::transform(label.begin(),label.end(),label.begin(),towlower);bool virtualName=label.find(L"virtual")!=std::wstring::npos||label.find(L"broadcast")!=std::wstring::npos||label.find(L"cable")!=std::wstring::npos||label.find(L"remote")!=std::wstring::npos;e.hardware=!virtualName&&!e.interfaceName.empty()&&(e.form==Speakers||e.form==Headphones||e.form==Headset||e.form==SPDIF||e.form==DigitalAudioDisplayDevice||e.form==LineLevel);return e;}
std::string endpointJson(const Endpoint& e){std::ostringstream o;o<<"{\"id\":"<<q(e.id)<<",\"name\":"<<q(e.name)<<",\"interfaceName\":"<<q(e.interfaceName)<<",\"formFactor\":"<<e.form<<",\"state\":"<<e.state<<",\"volume\":"<<std::setprecision(9)<<e.volume<<",\"muted\":"<<(e.mute?"true":"false")<<",\"hardwareCandidate\":"<<(e.hardware?"true":"false")<<"}";return o.str();}
struct SessionObservation {bool present=false,active=false,audible=false;float peak=0;};
SessionObservation session(IMMDevice* d,DWORD pid){
    Com<IAudioSessionManager2> manager;
    need(d->Activate(__uuidof(IAudioSessionManager2),CLSCTX_ALL,nullptr,reinterpret_cast<void**>(manager.out())),"SessionManager");
    Com<IAudioSessionEnumerator> sessions;
    need(manager->GetSessionEnumerator(sessions.out()),"SessionEnumerator");
    int count=0;need(sessions->GetCount(&count),"SessionCount");
    if(count<0||count>256)throw std::runtime_error("Session count outside bound");
    SessionObservation result;
    for(int i=0;i<count;i++){
        Com<IAudioSessionControl> base;
        need(sessions->GetSession(i,base.out()),"GetSession");
        Com<IAudioSessionControl2> control;
        need(base->QueryInterface(__uuidof(IAudioSessionControl2),reinterpret_cast<void**>(control.out())),"SessionControl2");
        DWORD actual=0;
        if(FAILED(control->GetProcessId(&actual))||actual!=pid)continue;
        result.present=true;
        AudioSessionState state;
        need(control->GetState(&state),"SessionState");
        const bool active=state==AudioSessionStateActive;
        result.active|=active;
        Com<SessionMeter> meter;
        need(base->QueryInterface(sessionMeterIid,reinterpret_cast<void**>(meter.out())),"SessionMeter");
        float peak=0;need(meter->GetPeakValue(&peak),"SessionPeak");
        Com<ISimpleAudioVolume> volume;
        need(base->QueryInterface(__uuidof(ISimpleAudioVolume),reinterpret_cast<void**>(volume.out())),"SessionVolume");
        float scalar=0;BOOL mute=FALSE;
        need(volume->GetMasterVolume(&scalar),"SessionVolumeRead");
        need(volume->GetMute(&mute),"SessionMuteRead");
        if(!std::isfinite(peak)||!std::isfinite(scalar))throw std::runtime_error("Nonfinite session meter/volume");
        result.peak=std::max(result.peak,peak);
        result.audible|=active&&!mute&&scalar>0&&peak>.00001f;
    }
    return result;
}
std::wstring defaultId(IMMDeviceEnumerator* en){Com<IMMDevice> d;need(en->GetDefaultAudioEndpoint(eRender,eMultimedia,d.out()),"Default render endpoint");return endpointId(d.value);}
std::wstring arg(int argc,wchar_t**argv,const wchar_t* key,bool required=true){for(int i=1;i+1<argc;i++)if(std::wstring(argv[i])==key)return argv[i+1];if(required)throw std::runtime_error("Missing required argument");return {};}
#include "capture.inc"

int wmain(int argc,wchar_t**argv){bool initialized=false;try{need(CoInitializeEx(nullptr,COINIT_MULTITHREADED),"CoInitializeEx");initialized=true;int code=0;{
Com<IMMDeviceEnumerator> en;need(CoCreateInstance(__uuidof(MMDeviceEnumerator),nullptr,CLSCTX_ALL,__uuidof(IMMDeviceEnumerator),reinterpret_cast<void**>(en.out())),"MMDeviceEnumerator");
if(argc>1&&std::wstring(argv[1])==L"--probe"){auto output=arg(argc,argv,L"--result");requireNew(output);auto def=defaultId(en.value);Com<IMMDeviceCollection> devices;need(en->EnumAudioEndpoints(eRender,DEVICE_STATE_ACTIVE,devices.out()),"Enumerate active render endpoints");UINT count=0;need(devices->GetCount(&count),"EndpointCount");if(count>64)throw std::runtime_error("Endpoint bound");std::ostringstream o;o<<"{\"schemaVersion\":1,\"valid\":true,\"defaultEndpoint\":"<<q(def)<<",\"endpoints\":[";for(UINT i=0;i<count;i++){Com<IMMDevice>d;need(devices->Item(i,d.out()),"EndpointItem");if(i)o<<',';o<<endpointJson(inspect(d.value));}o<<"],\"readOnly\":true,\"captureScope\":\"none\"}";writeAtomicNew(output,o.str());}
else if(argc>1&&std::wstring(argv[1])==L"--capture")code=capture(argc,argv,en.value);
else throw std::runtime_error("Expected --probe or --capture");
}CoUninitialize();return code;}catch(const std::exception&e){if(initialized)CoUninitialize();fprintf(stderr,"audio-platform: %s\n",e.what());return 1;}}
