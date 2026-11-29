// Original MIT. Meaningful signal-gate negative controls, independent of devices.
#include "signal_metrics.h"
#include <cstdio>
#include <limits>
int main(){
    int assertions=0,failures=0;
    auto check=[&](bool pass,const char* name){assertions++;if(!pass){failures++;fprintf(stderr,"FAIL %s\n",name);}};
    constexpr unsigned rate=48000;
    auto fixture=[](double secondGain,double frequency,bool nan=false){
        SignalMetrics metrics;
        constexpr double pi=3.14159265358979323846;
        for(unsigned i=0;i<48000*11;i++){
            double t=double(i)/48000;
            double gain=t>=6?secondGain:1;
            float v=float(.007*gain*std::sin(2*pi*frequency*t));
            float frame[2]={v,v};if(nan&&i==48000*2)frame[0]=std::numeric_limits<float>::quiet_NaN();
            metrics.add(t,frame,2,std::sin(2*pi*997*t),std::cos(2*pi*997*t),std::sin(2*pi*1499*t),std::cos(2*pi*1499*t));
        }
        return metrics;
    };
    auto good=fixture(2,997);
    auto a=good.phase(1.8,4.8),b=good.phase(6.8,9.8);
    check(validSignal(a,b,rate,2,good.nonfinite),"real 997Hz doubled fixture accepted");
    check(std::abs(b.rms/a.rms-2)<.002,"RMS ratio near 2");
    check(std::abs(a.toneAmplitude-.007)<.00001,"tone amplitude projects original signal");
    auto unity=fixture(1,997);check(!validSignal(unity.phase(1.8,4.8),unity.phase(6.8,9.8),rate,2,0),"unchanged gain rejected");
    auto wrong=fixture(2,1499);check(!validSignal(wrong.phase(1.8,4.8),wrong.phase(6.8,9.8),rate,2,0),"wrong frequency rejected");
    auto bad=fixture(2,997,true);check(!validSignal(bad.phase(1.8,4.8),bad.phase(6.8,9.8),rate,2,bad.nonfinite),"nonfinite input rejected");
    SignalMetrics silence;check(!validSignal(silence.phase(1.8,4.8),silence.phase(6.8,9.8),rate,2,0),"silence rejected");
    auto loud=b;loud.peak=.1;check(!validSignal(a,loud,rate,2,0),"excess amplitude rejected");
    auto loudBaseline=a;loudBaseline.peak=.1;check(!validSignal(loudBaseline,b,rate,2,0),"baseline peak rejected");
    auto shortPhase=a;shortPhase.samples=100;check(!validSignal(shortPhase,b,rate,2,0),"short windows rejected");
    auto quiet=a;quiet.rms=0;quiet.peak=0;check(validQuiet(quiet,a,rate,2),"bounded silent window accepted");
    check(!validQuiet(a,a,rate,2),"continuous tone during quiet window rejected");
    quiet.samples=0;check(!validQuiet(quiet,a,rate,2),"missing quiet frames rejected");
    check(good.maximumPeak()<.05,"all scenario samples below amplitude bound");
    SignalMetrics outside;
    float startupNan[2]={std::numeric_limits<float>::quiet_NaN(),0};
    outside.add(-1,startupNan,2,0,1,0,1);
    check(outside.nonfinite==1,"out-of-window nonfinite sample still rejected");
    float startupLoud[2]={.1f,0};outside.add(-1,startupLoud,2,0,1,0,1);
    check(outside.maximumPeak()>.05,"out-of-window excess peak still detected");
    bool rejected=false;try{outside.add(0,startupLoud,0,0,1,0,1);}catch(const std::invalid_argument&){rejected=true;}
    check(rejected,"invalid channel count rejected");
    rejected=false;try{outside.add(0,nullptr,2,0,1,0,1);}catch(const std::invalid_argument&){rejected=true;}
    check(rejected,"null frame rejected");
    printf("signal assertions=%d failures=%d\n",assertions,failures);
    return failures?1:0;
}
