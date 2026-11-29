// Original MIT. Actual optional DLL export/lifecycle/overflow contract checks.
#include <windows.h>
#include <cstdio>
#include <vector>
#include <thread>
#include <atomic>
#include "AudioPluginInterface.h"
#include "telemetry_api.h"
static int assertions=0, failures=0;
#define CHECK(x) do { ++assertions; if (!(x)) { ++failures; std::printf("FAIL line=%d %s\n",__LINE__,#x); } } while(0)
int main(int argc,char**argv) {
    if(argc!=2&&argc!=3)return 2;
    HMODULE dll=LoadLibraryExA(argv[1],nullptr,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_SYSTEM32);
    CHECK(dll);if(!dll)return 1;
    using Entry=int(AUDIO_CALLING_CONVENTION*)(UnityAudioEffectDefinition***);
    using Begin=int(AUDIO_CALLING_CONVENTION*)(unsigned);
    using Stop=int(AUDIO_CALLING_CONVENTION*)();
    using Read=int(AUDIO_CALLING_CONVENTION*)(devtools_telemetry::Row*,unsigned,devtools_telemetry::Summary*,unsigned);
    auto entry=reinterpret_cast<Entry>(GetProcAddress(dll,"UnityGetAudioEffectDefinitions"));
    auto begin=reinterpret_cast<Begin>(GetProcAddress(dll,"DevToolsTelemetryBegin"));
    auto stop=reinterpret_cast<Stop>(GetProcAddress(dll,"DevToolsTelemetryStop"));
    auto read=reinterpret_cast<Read>(GetProcAddress(dll,"DevToolsTelemetryRead"));
    if(argc==3){CHECK(!begin&&!stop&&!read);CHECK(entry!=nullptr);CHECK(FreeLibrary(dll)!=0);std::printf("DCC_NORMAL_TELEMETRY_ABSENT assertions=%d failures=%d\n",assertions,failures);return failures?1:0;}
    CHECK(entry&&begin&&stop&&read);if(!entry||!begin||!stop||!read){FreeLibrary(dll);return 1;}
    UnityAudioEffectDefinition** defs=nullptr;CHECK(entry(&defs)==1);auto &d=*defs[0];
    CHECK(begin(sizeof(devtools_telemetry::Row))==0); // no effect instance
    UnityAudioEffectState state{};state.structsize=sizeof(state);state.hostapiversion=0x010402;state.samplerate=48000;
    CHECK(d.create(&state)==0);
    CHECK(begin(1)==0);CHECK(begin(sizeof(devtools_telemetry::Row))==1);CHECK(begin(sizeof(devtools_telemetry::Row))==0);
    devtools_telemetry::Summary info{};std::vector<devtools_telemetry::Row> rows(8192);
    CHECK(read(rows.data(),8192,&info,sizeof(info))==-1); // disable is mandatory
    float input[128]{},output[128]{};input[0]=.25f;
    for(unsigned i=0;i<300;i++)CHECK(d.process(&state,input,output,64,2,2)==0);
    CHECK(stop()==1);CHECK(stop()==1);
    CHECK(read(rows.data(),8192,nullptr,sizeof(info))==-1);
    CHECK(read(rows.data(),8192,&info,1)==-1);
    CHECK(read(nullptr,8192,&info,sizeof(info))==-1);
    CHECK(read(rows.data(),1,&info,sizeof(info))==-1);
    CHECK(read(rows.data(),8192,&info,sizeof(info))==300);
    CHECK(info.count==300&&info.dropped==0&&info.frequency>0&&info.instances==1&&info.writers==0&&!info.enabled);
    CHECK(rows[0].frames==64&&rows[0].channels==2&&rows[0].rate==48000&&rows[0].threadId!=0);
    CHECK(rows[0].end>=rows[0].begin&&rows[0].result==0&&output[0]==.25f);
    CHECK(d.process(&state,input,output,64,2,2)==0);
    CHECK(read(rows.data(),8192,&info,sizeof(info))==300); // disabled callback cannot append
    CHECK(begin(sizeof(devtools_telemetry::Row))==1);
    for(unsigned i=0;i<8195;i++)d.process(&state,input,output,64,2,2);
    CHECK(stop()==1);CHECK(read(rows.data(),8192,&info,sizeof(info))==8192);
    CHECK(info.dropped==3);
    UnityAudioEffectState second{};second.structsize=sizeof(second);second.hostapiversion=0x010402;second.samplerate=48000;
    CHECK(d.create(&second)==0);CHECK(begin(sizeof(devtools_telemetry::Row))==0);CHECK(d.release(&second)==0);
    CHECK(begin(sizeof(devtools_telemetry::Row))==1);
    CHECK(d.process(&state,nullptr,output,64,2,2)!=0);
    CHECK(stop()==1);CHECK(read(rows.data(),8192,&info,sizeof(info))==1&&rows[0].result!=0);
    // Real callback/control concurrency: stop must quiesce before copying rows.
    CHECK(begin(sizeof(devtools_telemetry::Row))==1);
    std::atomic<bool> run{true};
    std::thread producer([&]{float out[128]{};while(run.load(std::memory_order_acquire))d.process(&state,input,out,64,2,2);});
    Sleep(2);int stopped=stop();for(int i=0;i<100&&!stopped;i++){Sleep(1);stopped=stop();}
    CHECK(stopped==1);int snapshot=-1;
    // A callback that observed enabled just before Stop may briefly enter the
    // writer counter and then reject recording. Read must conservatively refuse
    // it, not copy a moving buffer or require the host callback to disappear.
    for(int i=0;i<100&&snapshot<0;i++){snapshot=read(rows.data(),8192,&info,sizeof(info));if(snapshot<0)Sleep(1);}
    CHECK(snapshot>=0&&info.writers==0&&!info.enabled);
    run.store(false,std::memory_order_release);producer.join();
    // Deliberately violate the one-writer measurement contract; invalidate it.
    CHECK(begin(sizeof(devtools_telemetry::Row))==1);
    std::vector<float> longInput(65536*2,.01f),outA(longInput.size()),outB(longInput.size());
    std::atomic<unsigned> ready{0};std::atomic<bool> go{false};
    auto simultaneous=[&](float* out){ready.fetch_add(1,std::memory_order_release);while(!go.load(std::memory_order_acquire))std::this_thread::yield();for(int i=0;i<50;i++)d.process(&state,longInput.data(),out,65536,2,2);};
    std::thread a(simultaneous,outA.data()),b(simultaneous,outB.data());
    while(ready.load(std::memory_order_acquire)!=2)std::this_thread::yield();go.store(true,std::memory_order_release);a.join();b.join();
    CHECK(stop()==1);CHECK(read(rows.data(),8192,&info,sizeof(info))>=0&&info.dropped>0);
    CHECK(d.release(&state)==0);CHECK(begin(sizeof(devtools_telemetry::Row))==0);
    CHECK(FreeLibrary(dll)!=0);
    std::printf("DCC_TELEMETRY_RESULT assertions=%d failures=%d\n",assertions,failures);
    return failures?1:0;
}
