// Original MIT. Bounded in-memory metrics; no audio samples are retained.
#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <stdexcept>

struct SignalBin {
    uint64_t samples=0;
    double squares=0, peak=0, sine=0, cosine=0, otherSine=0, otherCosine=0;
    uint64_t toneSamples=0;
};
struct SignalPhase {uint64_t samples=0; double rms=0, peak=0, toneAmplitude=0, otherAmplitude=0;};
struct SignalMetrics {
    static constexpr double binSeconds=.05;
    std::array<SignalBin,420> bins{};
    uint64_t nonfinite=0, outside=0;
    double allPeak=0;
    void add(double relativeSeconds,const float* frame,unsigned channels,double sine,double cosine,double otherSine,double otherCosine) {
        if(!frame||channels<1||channels>32)throw std::invalid_argument("Signal frame/channel bounds");
        // Safety checks cover every captured sample, including startup/out-of-window packets.
        for(unsigned c=0;c<channels;c++){
            if(!std::isfinite(frame[c]))nonfinite++;
            else allPeak=std::max(allPeak,std::abs(double(frame[c])));
        }
        if(!std::isfinite(relativeSeconds)||relativeSeconds<0||relativeSeconds>=bins.size()*binSeconds){outside++;return;}
        auto& b=bins[size_t(relativeSeconds/binSeconds)];
        for(unsigned c=0;c<channels;c++){
            double x=frame[c];
            if(!std::isfinite(x))continue;
            b.samples++; b.squares+=x*x; b.peak=std::max(b.peak,std::abs(x));
        }
        if(std::isfinite(frame[0])){
            b.toneSamples++;
            b.sine+=frame[0]*sine;b.cosine+=frame[0]*cosine;
            b.otherSine+=frame[0]*otherSine;b.otherCosine+=frame[0]*otherCosine;
        }
    }
    SignalPhase phase(double start,double end)const {
        SignalPhase result;double squares=0,s=0,c=0,os=0,oc=0;uint64_t tone=0;
        for(size_t i=0;i<bins.size();i++){
            // Whole bins only; excludes transition frames and rounding boundaries.
            if(i*binSeconds<start||(i+1)*binSeconds>end)continue;
            const auto& b=bins[i];result.samples+=b.samples;squares+=b.squares;result.peak=std::max(result.peak,b.peak);
            s+=b.sine;c+=b.cosine;os+=b.otherSine;oc+=b.otherCosine;tone+=b.toneSamples;
        }
        if(result.samples)result.rms=std::sqrt(squares/result.samples);
        if(tone){result.toneAmplitude=2*std::sqrt(s*s+c*c)/tone;result.otherAmplitude=2*std::sqrt(os*os+oc*oc)/tone;}
        return result;
    }
    double maximumPeak()const {return allPeak;}
};
inline bool validSignal(const SignalPhase& a,const SignalPhase& b,unsigned rate,unsigned channels,uint64_t nonfinite) {
    double ratio=b.rms/a.rms;
    return nonfinite==0&&a.samples>=uint64_t(rate)*channels*2&&b.samples>=uint64_t(rate)*channels*2&&
        std::isfinite(ratio)&&ratio>=1.85&&ratio<=2.15&&a.rms>.0001&&a.peak<.05&&b.peak<.05&&
        a.toneAmplitude>a.rms&&b.toneAmplitude>b.rms&&
        a.otherAmplitude<a.toneAmplitude*.1&&b.otherAmplitude<b.toneAmplitude*.1;
}
inline bool validQuiet(const SignalPhase& quiet,const SignalPhase& baseline,unsigned rate,unsigned channels) {
    return quiet.samples>=double(rate)*channels*.3&&quiet.rms<baseline.rms*.1+1e-7&&quiet.peak<.05;
}
