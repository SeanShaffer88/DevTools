// Original MIT. Included after the small native MMDevice/COM adapters.
// Process loopback API: https://learn.microsoft.com/en-us/samples/microsoft/windows-classic-samples/applicationloopbackaudio-sample/
// This ABI is absent from the saved MinGW header. Values/layout match documented SDK declarations.
enum AudioActivationType {ActivationDefault=0,ActivationProcessLoopback=1};
struct ProcessLoopbackParams {DWORD targetProcessId; int includeTargetProcessTree;};
struct ActivationParams {AudioActivationType activationType; union {ProcessLoopbackParams processLoopback;};};
static_assert(sizeof(ActivationParams)==12,"Documented activation ABI");

struct ActivationCompletion : IActivateAudioInterfaceCompletionHandler {
    LONG refs=1;
    HANDLE done=CreateEventW(nullptr,TRUE,FALSE,nullptr);
    HRESULT status=E_PENDING;
    IAudioClient* client=nullptr;
    ~ActivationCompletion(){if(client)client->Release();if(done)CloseHandle(done);}
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID iid,void** result)override {
        if(!result)return E_POINTER;
        *result=nullptr;
        if(IsEqualIID(iid,IID_IUnknown)||IsEqualIID(iid,__uuidof(IActivateAudioInterfaceCompletionHandler))||IsEqualIID(iid,IID_IAgileObject)){
            *result=static_cast<IActivateAudioInterfaceCompletionHandler*>(this);AddRef();return S_OK;
        }
        return E_NOINTERFACE;
    }
    ULONG STDMETHODCALLTYPE AddRef()override{return InterlockedIncrement(&refs);}
    ULONG STDMETHODCALLTYPE Release()override{ULONG n=InterlockedDecrement(&refs);if(!n)delete this;return n;}
    HRESULT STDMETHODCALLTYPE ActivateCompleted(IActivateAudioInterfaceAsyncOperation* operation)override {
        IUnknown* activated=nullptr;HRESULT activation=E_FAIL;
        status=operation->GetActivateResult(&activation,&activated);
        if(SUCCEEDED(status))status=activation;
        if(SUCCEEDED(status)&&activated)status=activated->QueryInterface(__uuidof(IAudioClient),reinterpret_cast<void**>(&client));
        if(activated)activated->Release();
        SetEvent(done);return S_OK;
    }
};
double qpcSeconds(){LARGE_INTEGER now,frequency;if(!QueryPerformanceCounter(&now)||!QueryPerformanceFrequency(&frequency))throw std::runtime_error("QPC unavailable");return double(now.QuadPart)/frequency.QuadPart;}
uint64_t fileTime(const FILETIME& value){return uint64_t(value.dwLowDateTime)|(uint64_t(value.dwHighDateTime)<<32);}
void plainPath(const std::wstring& path) {
    if(path.size()<3||path[1]!=L':'||(path[2]!=L'\\'&&path[2]!=L'/'))throw std::runtime_error("Use absolute local file paths");
    std::wstring cursor=path;
    while(cursor.size()>3){
        DWORD attributes=GetFileAttributesW(cursor.c_str());
        if(attributes!=INVALID_FILE_ATTRIBUTES&&(attributes&FILE_ATTRIBUTE_REPARSE_POINT))throw std::runtime_error("Reparse paths unsupported");
        auto pos=cursor.find_last_of(L"\\/");if(pos==std::wstring::npos)break;cursor.resize(pos);
    }
}
std::wstring normalizedPath(const std::wstring& path) {
    plainPath(path);
    std::wstring normalized(32768,L'\0');
    DWORD size=GetFullPathNameW(path.c_str(),DWORD(normalized.size()),normalized.data(),nullptr);
    if(!size||size>=normalized.size())throw std::runtime_error("Path normalization failed");
    normalized.resize(size);
    std::replace(normalized.begin(),normalized.end(),L'/',L'\\');
    plainPath(normalized);
    return normalized;
}
void requireNew(const std::wstring& path){plainPath(path);if(GetFileAttributesW(path.c_str())!=INVALID_FILE_ATTRIBUTES)throw std::runtime_error("Result/marker file already exists");}
std::string readSmall(const std::wstring& path){Handle h;h.value=CreateFileW(path.c_str(),GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);if(h.value==INVALID_HANDLE_VALUE)throw std::runtime_error("Start marker missing");LARGE_INTEGER length;if(!GetFileSizeEx(h,&length)||length.QuadPart<=0||length.QuadPart>16384)throw std::runtime_error("Start marker length");std::string text(size_t(length.QuadPart),0);DWORD read=0;if(!ReadFile(h,text.data(),DWORD(text.size()),&read,nullptr)||read!=text.size())throw std::runtime_error("Start marker read");return text;}
uint64_t jsonInteger(const std::string& text,const std::string& key){std::regex expression("\\\""+key+"\\\"\\s*:\\s*([0-9]+)");std::smatch match;if(!std::regex_search(text,match,expression))throw std::runtime_error("Start marker numeric field missing");return std::stoull(match[1].str());}
std::string jsonString(const std::string& text,const std::string& key){std::regex expression("\\\""+key+"\\\"\\s*:\\s*\\\"([a-zA-Z0-9-]+)\\\"");std::smatch match;if(!std::regex_search(text,match,expression))throw std::runtime_error("Start marker string missing");return match[1].str();}
std::string phaseJson(const SignalPhase& p){std::ostringstream o;o<<std::setprecision(12)<<"{\"samples\":"<<p.samples<<",\"rms\":"<<p.rms<<",\"peak\":"<<p.peak<<",\"toneAmplitude\":"<<p.toneAmplitude<<",\"otherAmplitude\":"<<p.otherAmplitude<<"}";return o.str();}
void writeAtomicNew(const std::wstring& path,const std::string& text){
    GUID id;need(CoCreateGuid(&id),"Marker identity");wchar_t suffix[64];StringFromGUID2(id,suffix,64);
    auto temporary=path+L".tmp"+suffix;
    writeNew(temporary,text);
    if(!MoveFileExW(temporary.c_str(),path.c_str(),MOVEFILE_WRITE_THROUGH)){
        DeleteFileW(temporary.c_str());throw std::runtime_error("Atomic marker publish failed");
    }
}

int capture(int argc,wchar_t**argv,IMMDeviceEnumerator* enumerator) {
    const auto resultPath=arg(argc,argv,L"--result");
    const auto readyPath=arg(argc,argv,L"--ready");
    const auto startPath=arg(argc,argv,L"--start");
    const auto image=normalizedPath(arg(argc,argv,L"--image"));
    const auto endpoint=arg(argc,argv,L"--endpoint");
    const auto nonce=arg(argc,argv,L"--nonce");
    requireNew(resultPath);requireNew(readyPath);requireNew(startPath);plainPath(image);
    if(nonce.empty()||nonce.size()>64||nonce.find_first_not_of(L"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-")!=std::wstring::npos)throw std::runtime_error("Nonce format");
    unsigned long long rawPid=std::stoull(arg(argc,argv,L"--pid"));
    if(rawPid<8||rawPid>MAXDWORD||rawPid==GetCurrentProcessId())throw std::runtime_error("Invalid target PID");
    DWORD pid=DWORD(rawPid);
    int seconds=std::stoi(arg(argc,argv,L"--seconds"));if(seconds<12||seconds>20)throw std::runtime_error("Capture seconds must be 12..20");
    Handle process;process.value=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION|SYNCHRONIZE,FALSE,pid);
    if(!process.value)throw std::runtime_error("Owned process unavailable");
    wchar_t fullImage[32768];DWORD imageChars=32768;
    if(!QueryFullProcessImageNameW(process,0,fullImage,&imageChars)||CompareStringOrdinal(fullImage,int(imageChars),image.c_str(),int(image.size()),TRUE)!=CSTR_EQUAL)throw std::runtime_error("Target image identity mismatch");
    FILETIME created,exited,kernel,user;
    if(!GetProcessTimes(process,&created,&exited,&kernel,&user)||fileTime(created)!=std::stoull(arg(argc,argv,L"--created"))||WaitForSingleObject(process,0)!=WAIT_TIMEOUT)throw std::runtime_error("Target creation identity mismatch");
    Com<IMMDevice> device;need(enumerator->GetDevice(endpoint.c_str(),device.out()),"Selected endpoint");
    const Endpoint before=inspect(device.value);const auto defaultBefore=defaultId(enumerator);
    if(before.state!=DEVICE_STATE_ACTIVE||!before.hardware||before.mute||before.volume<=0)throw std::runtime_error("Selected hardware endpoint unavailable or muted; no settings changed");
    auto completion=new ActivationCompletion;
    if(!completion->done){completion->Release();throw std::runtime_error("Completion event unavailable");}
    struct CompletionOwner{ActivationCompletion* p;~CompletionOwner(){p->Release();}} completionOwner{completion};
    ActivationParams activation{};activation.activationType=ActivationProcessLoopback;activation.processLoopback={pid,0};
    PROPVARIANT parameters;PropVariantInit(&parameters);parameters.vt=VT_BLOB;parameters.blob.cbSize=sizeof(activation);parameters.blob.pBlobData=reinterpret_cast<BYTE*>(&activation);
    Com<IActivateAudioInterfaceAsyncOperation> operation;
    need(ActivateAudioInterfaceAsync(L"VAD\\Process_Loopback",__uuidof(IAudioClient),&parameters,completion,operation.out()),"Process-only audio activation");
    if(WaitForSingleObject(completion->done,5000)!=WAIT_OBJECT_0)throw std::runtime_error("Process activation timed out");
    need(completion->status,"Process activation result");if(!completion->client)throw std::runtime_error("Missing process capture client");
    IAudioClient* client=completion->client;
    WAVEFORMATEX format{};format.wFormatTag=WAVE_FORMAT_IEEE_FLOAT;format.nChannels=2;format.nSamplesPerSec=48000;format.wBitsPerSample=32;format.nBlockAlign=8;format.nAvgBytesPerSec=384000;
    need(client->Initialize(AUDCLNT_SHAREMODE_SHARED,AUDCLNT_STREAMFLAGS_LOOPBACK|AUDCLNT_STREAMFLAGS_EVENTCALLBACK,200000,0,&format,nullptr),"Initialize process capture");
    Handle audioEvent;audioEvent.value=CreateEventW(nullptr,FALSE,FALSE,nullptr);if(!audioEvent.value)throw std::runtime_error("Audio event unavailable");
    need(client->SetEventHandle(audioEvent),"Set audio event");
    Com<IAudioCaptureClient> packets;need(client->GetService(__uuidof(IAudioCaptureClient),reinterpret_cast<void**>(packets.out())),"Capture service");
    struct Started{IAudioClient* c;bool active=false;~Started(){if(active)c->Stop();}} started{client};
    need(client->Start(),"Start process capture");started.active=true;
    const double captureStart=qpcSeconds();
    writeAtomicNew(readyPath,utf8(nonce));
    SignalMetrics signal;uint64_t framesCaptured=0,packetCount=0,discontinuities=0,timestampErrors=0,silentFrames=0;
    SessionObservation observed;bool anyActive=false,audibleActive=false;float maxSessionPeak=0;
    double nextSession=0;
    constexpr double pi=3.14159265358979323846;
    while(qpcSeconds()-captureStart<seconds){
        DWORD wait=WaitForSingleObject(audioEvent,200);if(wait!=WAIT_OBJECT_0&&wait!=WAIT_TIMEOUT)throw std::runtime_error("Capture event wait failed");
        UINT32 available=0;need(packets->GetNextPacketSize(&available),"Next packet");
        while(available){
            BYTE* data=nullptr;UINT32 frames=0;DWORD flags=0;UINT64 position=0,timestamp=0;
            need(packets->GetBuffer(&data,&frames,&flags,&position,&timestamp),"Capture buffer");
            struct PacketOwner{IAudioCaptureClient* p;UINT32 n;~PacketOwner(){if(n)p->ReleaseBuffer(n);}} packetOwner{packets.value,frames};
            if(frames>48000*2||framesCaptured>48000ull*22)throw std::runtime_error("Capture frame bound");
            if(flags&AUDCLNT_BUFFERFLAGS_DATA_DISCONTINUITY){if(packetCount>2)discontinuities++;}
            bool badTimestamp=(flags&AUDCLNT_BUFFERFLAGS_TIMESTAMP_ERROR)||timestamp==0;
            if(badTimestamp)timestampErrors++;
            // WASAPI's QPC position is already in 100ns units, not raw QPC ticks.
            // https://learn.microsoft.com/windows/win32/api/audioclient/nf-audioclient-iaudiocaptureclient-getbuffer
            double packetStart=badTimestamp?qpcSeconds()-double(frames)/48000.0:double(timestamp)/1e7;
            double c=std::cos(2*pi*997*packetStart),s=std::sin(2*pi*997*packetStart);
            double oc=std::cos(2*pi*1499*packetStart),os=std::sin(2*pi*1499*packetStart);
            const double stepC=std::cos(2*pi*997/48000),stepS=std::sin(2*pi*997/48000);
            const double otherC=std::cos(2*pi*1499/48000),otherS=std::sin(2*pi*1499/48000);
            const float zeros[2]={0,0};
            if(!data&&!(flags&AUDCLNT_BUFFERFLAGS_SILENT))throw std::runtime_error("Null nonsilent capture data");
            for(UINT32 i=0;i<frames;i++){
                const float* frame=(flags&AUDCLNT_BUFFERFLAGS_SILENT)?zeros:reinterpret_cast<const float*>(data)+i*2;
                if(!frame)throw std::runtime_error("Null nonsilent capture data");
                signal.add(packetStart+double(i)/48000-captureStart,frame,2,s,c,os,oc);
                double newC=c*stepC-s*stepS;s=s*stepC+c*stepS;c=newC;
                double newOtherC=oc*otherC-os*otherS;os=os*otherC+oc*otherS;oc=newOtherC;
            }
            if(flags&AUDCLNT_BUFFERFLAGS_SILENT)silentFrames+=frames;
            framesCaptured+=frames;packetCount++;
            // Release this packet before asking for the next one.
            HRESULT releaseResult=packets->ReleaseBuffer(frames);packetOwner.n=0;
            need(releaseResult,"Release packet");
            need(packets->GetNextPacketSize(&available),"Next packet");
        }
        double elapsed=qpcSeconds()-captureStart;
        if(elapsed>=nextSession){observed=session(device.value,pid);anyActive|=observed.active;audibleActive|=observed.audible;maxSessionPeak=std::max(maxSessionPeak,observed.peak);nextSession=elapsed+.2;}
    }
    need(client->Stop(),"Stop capture");started.active=false;
    bool processExited=WaitForSingleObject(process,2000)==WAIT_OBJECT_0;
    auto finalSession=session(device.value,pid);
    auto after=inspect(device.value);auto defaultAfter=defaultId(enumerator);
    auto startText=readSmall(startPath);
    if(jsonString(startText,"nonce")!=utf8(nonce))throw std::runtime_error("Start nonce mismatch");
    LARGE_INTEGER frequency;QueryPerformanceFrequency(&frequency);
    auto startFrequency=jsonInteger(startText,"qpcFrequency");if(startFrequency!=uint64_t(frequency.QuadPart))throw std::runtime_error("Start QPC frequency mismatch");
    double playerStart=double(jsonInteger(startText,"qpcTicks"))/startFrequency;
    double offset=playerStart-captureStart;
    auto baseline=signal.phase(offset+1.8,offset+4.8);auto doubled=signal.phase(offset+6.8,offset+9.8);
    auto quiet=signal.phase(offset+.3,offset+.8);
    bool quietValid=validQuiet(quiet,baseline,48000,2);
    bool unchanged=before.id==after.id&&before.state==after.state&&before.volume==after.volume&&before.mute==after.mute&&defaultBefore==defaultAfter;
    bool valid=offset>=0&&offset<1&&validSignal(baseline,doubled,48000,2,signal.nonfinite)&&
        quietValid&&signal.maximumPeak()<.05&&anyActive&&audibleActive&&unchanged&&processExited&&!finalSession.active&&timestampErrors==0;
    std::ostringstream out;out<<std::setprecision(12)<<"{\"schemaVersion\":1,\"valid\":"<<(valid?"true":"false")<<",\"status\":\""<<(valid?"passed":"failed")<<"\",\"nonce\":"<<q(nonce)<<",\"captureScope\":\"include-owned-process-tree-only\",\"pid\":"<<pid<<",\"createdFileTime\":"<<fileTime(created)<<",\"image\":"<<q(image)<<",\"endpointBefore\":"<<endpointJson(before)<<",\"endpointAfter\":"<<endpointJson(after)<<",\"defaultEndpointBefore\":"<<q(defaultBefore)<<",\"defaultEndpointAfter\":"<<q(defaultAfter)<<",\"endpointUnchanged\":"<<(unchanged?"true":"false")<<",\"sessionActiveObserved\":"<<(anyActive?"true":"false")<<",\"sessionPeak\":"<<maxSessionPeak<<",\"sessionInactiveAfterExit\":"<<(!finalSession.active?"true":"false")<<",\"processExited\":"<<(processExited?"true":"false")<<",\"sampleRate\":48000,\"channels\":2,\"packetCount\":"<<packetCount<<",\"framesCaptured\":"<<framesCaptured<<",\"silentFrames\":"<<silentFrames<<",\"nonfinite\":"<<signal.nonfinite<<",\"outOfBoundsFrames\":"<<signal.outside<<",\"postStartupDiscontinuities\":"<<discontinuities<<",\"timestampErrors\":"<<timestampErrors<<",\"playerStartDelaySeconds\":"<<offset<<",\"quiet\":"<<phaseJson(quiet)<<",\"quietVerified\":"<<(quietValid?"true":"false")<<",\"baseline\":"<<phaseJson(baseline)<<",\"doubled\":"<<phaseJson(doubled)<<",\"gainRatio\":"<<(baseline.rms?doubled.rms/baseline.rms:0)<<",\"rawAudioStored\":false,\"physicalAudibilityVerified\":false}";
    writeAtomicNew(resultPath,out.str());return valid?0:2;
}
