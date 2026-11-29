// Original MIT. Opt-in quiet realtime output, never AudioRenderer or microphone.
// https://docs.unity3d.com/6000.6/Documentation/ScriptReference/AudioSettings.GetDSPBufferSize.html
// https://docs.unity3d.com/6000.6/Documentation/ScriptReference/AudioSource.PlayScheduled.html
using System;
using System.IO;
using System.Diagnostics;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.Audio;

public sealed class DevToolsRealtimeAudioGate : MonoBehaviour
{
    [StructLayout(LayoutKind.Sequential)] public struct TimingRow { public long begin,end; public uint frames,channels,rate,result,threadId,reserved; }
    [StructLayout(LayoutKind.Sequential)] public struct TimingSummary { public uint size,rowSize,count,dropped;public long frequency;public uint instances,enabled,writers,reserved; }
    [Serializable] public sealed class Result {
        public bool valid;public string status,nonce,error,version;public string[] checks;
        public int sampleRate,bufferFrames,bufferCount,steadyCallbacks,processErrors,hardMisses;
        public uint dropped;public double steadySeconds,medianMicroseconds,p95Microseconds,p99Microseconds,maxMicroseconds,p99BudgetFraction,maxBudgetFraction,wallSeconds;
        public double cpuMilliseconds;public long peakWorkingSetBytes,privateBytes;
        public double p99Limit=.10,maxLimit=.50;public bool instrumentationIncludesObserverOverhead=true;
        public string measuredSpan="canonical-dsp-core-plus-QPC-observer";
        public string excludedCosts="entry enable/instance checks and metadata; post-span ring publication and writer decrement";
    }
    [DllImport("AudioPluginDevToolsGain")] static extern int UnityGetAudioEffectDefinitions(out IntPtr definitions);
    [DllImport("AudioPluginDevToolsGain")] static extern int DevToolsTelemetryBegin(uint rowSize);
    [DllImport("AudioPluginDevToolsGain")] static extern int DevToolsTelemetryStop();
    [DllImport("AudioPluginDevToolsGain")] static extern int DevToolsTelemetryRead([Out] TimingRow[] rows,uint capacity,out TimingSummary summary,uint summarySize);
    [DllImport("kernel32.dll")] static extern bool QueryPerformanceCounter(out long ticks);
    [DllImport("kernel32.dll")] static extern bool QueryPerformanceFrequency(out long frequency);
    [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();
    [DllImport("kernel32.dll")] static extern bool GetProcessTimes(IntPtr process,out long created,out long exited,out long kernel,out long user);
    [StructLayout(LayoutKind.Sequential)] struct MemoryCounters { public uint size,faults;public UIntPtr peakWorkingSet,workingSet,peakPaged,paged,peakNonPaged,nonPaged,pagefile,peakPagefile,privateUsage; }
    [DllImport("kernel32.dll")] static extern bool K32GetProcessMemoryInfo(IntPtr process,ref MemoryCounters counters,uint size);
    public static bool LoadDefinition(){return UnityGetAudioEffectDefinitions(out var definitions)==1&&definitions!=IntPtr.Zero;}
    AudioSource source;AudioClip clip;AudioMixer mixer;Stopwatch clock;double startTime,cpuStart;bool started,telemetryStarted,stopping,finished;string nonce,resultPath,readyPath,startPath;
    void Start() {
        Application.runInBackground=true;
        clock=Stopwatch.StartNew();nonce=Environment.GetEnvironmentVariable("DEVTOOLS_AUDIO_NONCE");
        try {
            if(string.IsNullOrEmpty(nonce)||!Guid.TryParse(nonce,out _))throw new Exception("Fresh audio nonce missing");
            resultPath=Argument("--devtools-result");readyPath=Argument("--devtools-ready");startPath=Argument("--devtools-start");
            cpuStart=CpuMilliseconds();
            string announced=Argument("--devtools-player-ready");
            if(File.Exists(resultPath)||File.Exists(startPath)||File.Exists(announced))throw new Exception("Results must be new");
            if(!LoadDefinition())throw new Exception("Native definition unavailable");
            if(Marshal.SizeOf<TimingRow>()!=40||Marshal.SizeOf<TimingSummary>()!=40)throw new Exception("Telemetry ABI size");
            mixer=Resources.Load<AudioMixer>("DevToolsGain");
            if(!mixer||!mixer.SetFloat("DevToolsGain",1)||!mixer.GetFloat("DevToolsGain",out var gain)||Math.Abs(gain-1)>.001)throw new Exception("Original Mixer parameter missing");
            if(!FindFirstObjectByType<AudioListener>())gameObject.AddComponent<AudioListener>();
            int rate=AudioSettings.outputSampleRate;
            if(rate<8000||rate>192000)throw new Exception("Unsupported output rate");
            // Whole fixture is original AC content. Max input .01; gain 2 stays <=.02.
            var samples=new float[rate*12];
            for(int i=0;i<samples.Length;i++){
                double t=(double)i/rate,envelope=Envelope(t,1,5.5)+Envelope(t,6,10.5);
                samples[i]=(float)(.01*envelope*Math.Sin(2*Math.PI*997*t));
            }
            clip=AudioClip.Create("Original quiet 997Hz two-phase fixture",samples.Length,1,rate,false);
            if(!clip||!clip.SetData(samples,0))throw new Exception("Quiet fixture PCM initialization failed");
            source=gameObject.AddComponent<AudioSource>();source.clip=clip;source.loop=false;source.playOnAwake=false;source.spatialBlend=0;
            var groups=mixer.FindMatchingGroups("Master");if(groups.Length!=1)throw new Exception("Original Mixer routing missing");source.outputAudioMixerGroup=groups[0];
            AtomicNew(announced,"{\"nonce\":\""+nonce+"\",\"pid\":"+Process.GetCurrentProcess().Id+"}");
        } catch(Exception e){Finish(false,e.ToString());}
    }
    public static double Envelope(double t,double a,double b){if(t<a||t>=b)return 0;double fade=Math.Min(Math.Min((t-a)/.1,(b-t)/.1),1);return .5-.5*Math.Cos(Math.PI*fade);}
    void Update(){
        if(finished)return;
        try{
            if(clock.Elapsed.TotalSeconds>40)throw new Exception("Realtime player watchdog");
            if(!started){
                if(clock.Elapsed.TotalSeconds>10)throw new Exception("Capture ready timeout");
                if(!File.Exists(readyPath))return;
                if(new FileInfo(readyPath).Length>128||File.ReadAllText(readyPath).Trim()!=nonce)throw new Exception("Stale capture marker");
                // Unity Mono Stopwatch timestamps can be process-relative. The
                // external WASAPI clock uses the raw cross-process Win32 QPC.
                if(!QueryPerformanceFrequency(out long frequency)||!QueryPerformanceCounter(out long ticks)||frequency<=0)throw new Exception("Native cross-process QPC unavailable");
                AtomicNew(startPath,"{\"nonce\":\""+nonce+"\",\"clockSource\":\"Win32QueryPerformanceCounter\",\"qpcFrequency\":"+frequency+",\"qpcTicks\":"+ticks+"}");
                source.PlayScheduled(AudioSettings.dspTime+.1);startTime=clock.Elapsed.TotalSeconds;started=true;return;
            }
            double elapsed=clock.Elapsed.TotalSeconds-startTime;
            if(!telemetryStarted&&elapsed>=1){if(DevToolsTelemetryBegin(40)!=1)throw new Exception("Telemetry requires one owned Mixer effect");telemetryStarted=true;}
            if(elapsed>=6&&!stopping){if(!mixer.SetFloat("DevToolsGain",2))throw new Exception("Gain2 failed");stopping=true;}
            if(elapsed>=11.2){source.Stop();if(DevToolsTelemetryStop()!=1)return;Analyze(elapsed);}
        }catch(Exception e){Finish(false,e.ToString());}
    }
    void Analyze(double elapsed){
        var rows=new TimingRow[8192];int n=DevToolsTelemetryRead(rows,8192,out var summary,40);
        // A delayed callback can briefly enter the counter after Stop and then
        // observe disabled recording. Conservatively rejected reads retry on a
        // later main-thread frame, within the existing watchdog.
        if(n<0)return;
        if(n<1||summary.count!=(uint)n||summary.dropped!=0||summary.frequency<=0||summary.instances!=1||summary.enabled!=0||summary.writers!=0)throw new Exception("Incomplete telemetry snapshot");
        // Discard one additional second of native warmup. Percentiles are nearest-rank.
        long cutoff=rows[0].begin+summary.frequency;var micros=new System.Collections.Generic.List<double>();var fractions=new System.Collections.Generic.List<double>();int errors=0,misses=0;long first=0,last=0;
        for(int i=0;i<n;i++){
            var r=rows[i];if(r.begin<cutoff)continue;
            if(r.end<r.begin||r.frames==0||r.rate<8000||r.channels<1||r.channels>32||r.threadId==0)throw new Exception("Invalid callback metadata");
            double seconds=(double)(r.end-r.begin)/summary.frequency,fraction=BudgetFraction(r.end-r.begin,summary.frequency,r.frames,r.rate);
            if(r.result!=0)errors++;if(fraction>=1)misses++;micros.Add(seconds*1e6);fractions.Add(fraction);if(first==0)first=r.begin;last=r.end;
        }
        micros.Sort();fractions.Sort();double steady=(double)(last-first)/summary.frequency;
        var result=new Result{valid=false,status="failed",nonce=nonce,version=Application.unityVersion,sampleRate=AudioSettings.outputSampleRate,steadyCallbacks=micros.Count,steadySeconds=steady,processErrors=errors,hardMisses=misses,dropped=summary.dropped,wallSeconds=elapsed};
        AudioSettings.GetDSPBufferSize(out result.bufferFrames,out result.bufferCount);
        result.cpuMilliseconds=CpuMilliseconds()-cpuStart;var memory=new MemoryCounters();memory.size=(uint)Marshal.SizeOf<MemoryCounters>();
        if(!K32GetProcessMemoryInfo(GetCurrentProcess(),ref memory,memory.size))throw new Exception("Native memory context unavailable");
        result.peakWorkingSetBytes=(long)memory.peakWorkingSet.ToUInt64();result.privateBytes=(long)memory.privateUsage.ToUInt64();
        if(micros.Count>0){result.medianMicroseconds=Percentile(micros,.5);result.p95Microseconds=Percentile(micros,.95);result.p99Microseconds=Percentile(micros,.99);result.maxMicroseconds=micros[micros.Count-1];result.p99BudgetFraction=Percentile(fractions,.99);result.maxBudgetFraction=fractions[fractions.Count-1];}
        result.valid=BudgetsPass(micros.Count,steady,errors,summary.dropped,misses,result.p99BudgetFraction,result.maxBudgetFraction);
        result.status=result.valid?"passed":"failed";result.error=result.valid?null:"Predeclared realtime budget failed";
        result.checks=new[]{"normal realtime playback without AudioRenderer","quiet AC fixture routed through original Mixer","native callback metadata and bounded snapshot","p99 below ten percent buffer period","max below fifty percent buffer period"};
        File.WriteAllText(resultPath,JsonUtility.ToJson(result,true));finished=true;Application.Quit(result.valid?0:2);
    }
    public static double Percentile(System.Collections.Generic.List<double> sorted,double p){if(sorted.Count==0||p<=0||p>1||double.IsNaN(p))throw new ArgumentException("Invalid percentile");return sorted[Math.Max(0,(int)Math.Ceiling(sorted.Count*p)-1)];}
    public static double BudgetFraction(long ticks,long frequency,uint frames,uint rate){if(ticks<0||frequency<=0||frames==0||rate==0)throw new ArgumentException("Invalid buffer period");return ((double)ticks/frequency)/((double)frames/rate);}
    public static bool BudgetsPass(int callbacks,double seconds,int errors,uint dropped,int misses,double p99,double max){return callbacks>=256&&double.IsFinite(seconds)&&seconds>=5&&errors==0&&dropped==0&&misses==0&&double.IsFinite(p99)&&double.IsFinite(max)&&p99>=0&&max>=p99&&p99<.10&&max<.50;}
    static string Argument(string name){var args=Environment.GetCommandLineArgs();for(int i=0;i+1<args.Length;i++)if(args[i]==name)return Path.GetFullPath(args[i+1]);throw new Exception("Missing "+name);}
    static void AtomicNew(string path,string content){string temporary=path+".tmp";File.WriteAllText(temporary,content);File.Move(temporary,path);}
    static double CpuMilliseconds(){if(!GetProcessTimes(GetCurrentProcess(),out _,out _,out long kernel,out long user))throw new Exception("Native CPU context unavailable");return (kernel+user)/10000.0;}
    void Finish(bool valid,string error){if(finished)return;finished=true;if(source)source.Stop();if(telemetryStarted)DevToolsTelemetryStop();if(!string.IsNullOrEmpty(resultPath))File.WriteAllText(resultPath,JsonUtility.ToJson(new Result{valid=valid,status="failed",nonce=nonce,error=error,version=Application.unityVersion},true));UnityEngine.Debug.LogError(error);Application.Quit(2);}
    void OnDestroy(){if(source)source.Stop();if(telemetryStarted)DevToolsTelemetryStop();if(clip)Destroy(clip);}
}
