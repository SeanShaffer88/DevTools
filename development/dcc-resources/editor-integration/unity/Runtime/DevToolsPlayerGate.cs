// Original MIT. Own scene only; real lifecycle and graphics smoke, no user data.
using System;
using System.IO;
using UnityEngine;
using UnityEngine.Audio;
using Unity.Collections;
using System.Runtime.InteropServices;
public sealed class DevToolsPlayerGate : MonoBehaviour
{
    [Serializable] public sealed class GateResult { public bool valid; public string status; public string nonce; public float rotationDegrees; public int coloredPixels; public float gainRatio; public double baselineAudio;public double doubledAudio;public int audioChannels;public string[] checks; }
    [DllImport("AudioPluginDevToolsGain")] private static extern int UnityGetAudioEffectDefinitions(out IntPtr definitions);
    public static bool LoadNativeDefinition() { return UnityGetAudioEffectDefinitions(out var definitions) == 1 && definitions != IntPtr.Zero; }
    public static bool Passed { get; private set; }
    public static string Failure { get; private set; }
    private Quaternion initial;
    private int steps;
    private AudioMixer mixer;
    private AudioSource audioSource;
    private AudioClip clip;
    private bool audioCapture;
    private int capturedFrames,phaseFrames,phase;
    private double phaseTotal,baseline,doubled;
    private float ratio;
    private int channels;
    private void Start() {
        Passed = false; Failure=null; initial = transform.rotation;
        if (!LoadNativeDefinition()) throw new Exception("Native SDK export missing");
        mixer=Resources.Load<AudioMixer>("DevToolsGain");
        if (!mixer || !mixer.SetFloat("DevToolsGain",1f) || !mixer.GetFloat("DevToolsGain",out var actual) || Mathf.Abs(actual-1f)>.001f) throw new Exception("Native Mixer Gain not recognized");
        Time.captureFramerate=60;
        if (!AudioRenderer.Start()) throw new Exception("Offline audio capture unavailable");
        audioCapture=true;
        channels=AudioSettings.speakerMode==AudioSpeakerMode.Mono?1:AudioSettings.speakerMode==AudioSpeakerMode.Stereo?2:0;
        if(channels==0)throw new Exception("Only mono/stereo offline Mixer gates qualified");
        if (!FindFirstObjectByType<AudioListener>()) gameObject.AddComponent<AudioListener>();
        clip=AudioClip.Create("Original bounded constant fixture",48000,1,48000,false);var samples=new float[48000];Array.Fill(samples,.125f);clip.SetData(samples,0);
        audioSource=gameObject.AddComponent<AudioSource>();audioSource.clip=clip;audioSource.loop=true;audioSource.spatialBlend=0;audioSource.outputAudioMixerGroup=mixer.FindMatchingGroups("Master")[0];audioSource.Play();
    }
    // Render every Update including zero-sample frames, exactly as the 6000.6 API requires.
    // https://docs.unity3d.com/6000.6/Documentation/ScriptReference/AudioRenderer.Render.html
    private void Update() {
        if(!audioCapture || Failure!=null || Passed)return;
        try {
            int frames=AudioRenderer.GetSampleCountForCaptureFrame();
            if(frames<0 || frames>65536)throw new Exception("Offline audio frame bounds");
            using(var buffer=new NativeArray<float>(frames*channels,Allocator.Temp)) {
                if(!AudioRenderer.Render(buffer))throw new Exception("Offline audio render failed");
                if(frames==0)return;
                capturedFrames++;phaseFrames++;double mean=0;
                for(int i=0;i<buffer.Length;i++){float v=buffer[i];if(float.IsNaN(v)||float.IsInfinity(v))throw new Exception("Nonfinite audio");mean+=Math.Abs(v);}
                mean/=buffer.Length;
                if(phaseFrames>8)phaseTotal+=mean;
                if(phaseFrames==16){
                    if(phase==0){baseline=phaseTotal/8;if(!mixer.SetFloat("DevToolsGain",2f))throw new Exception("Mixer Gain setter failed");phase=1;phaseFrames=0;phaseTotal=0;}
                    else if(phase==1){doubled=phaseTotal/8;ratio=(float)(doubled/baseline);if(baseline<.001 || float.IsNaN(ratio)||float.IsInfinity(ratio)||ratio<1.9f||ratio>2.1f)throw new Exception("Native Mixer DSP gain ratio invalid: "+ratio+" baseline="+baseline);phase=2;}
                }
            }
        }catch(Exception error){Fail(error);}
    }
    private void OnDestroy(){if(audioSource)audioSource.Stop();if(audioCapture)AudioRenderer.Stop();Time.captureFramerate=0;if(clip)Destroy(clip);}
    private void FixedUpdate()
    {
        if (++steps < 15 || Passed || Failure!=null || phase!=2) return;
        try
        {
            if (Quaternion.Angle(initial, transform.rotation) < 1f) throw new Exception("FixedRotation lifecycle did not rotate object");
            var output = Application.isEditor ? Path.Combine(Directory.GetParent(Application.dataPath).FullName, "evidence", "playmode.json") : OutputArgument();
            var camera = FindFirstObjectByType<Camera>();
            var target = new RenderTexture(32, 32, 24); var image = new Texture2D(32, 32, TextureFormat.RGB24, false);
            var prior = RenderTexture.active;
            int colored = 0;
            try {
                camera.targetTexture = target; camera.Render(); RenderTexture.active = target;
                image.ReadPixels(new Rect(0, 0, 32, 32), 0, 0); image.Apply();
                foreach (var pixel in image.GetPixels()) if (pixel.b > .2f && pixel.b > pixel.r * 2 && pixel.g > .1f) colored++;
                if (colored < 20) throw new Exception("FlatColor shader produced no expected pixels");
                File.WriteAllBytes(Path.ChangeExtension(output, ".png"), image.EncodeToPNG());
            } finally { camera.targetTexture = null; RenderTexture.active = prior; target.Release(); Destroy(target); Destroy(image); }
            File.WriteAllText(output, JsonUtility.ToJson(new GateResult { valid=true, status="passed", nonce=Environment.GetEnvironmentVariable("DEVTOOLS_EDITOR_NONCE"), rotationDegrees=Quaternion.Angle(initial, transform.rotation), coloredPixels=colored, gainRatio=ratio,baselineAudio=baseline,doubledAudio=doubled,audioChannels=channels,checks=new[]{"real FixedUpdate rotation", "real Built-in shader rendered expected pixels", "real native Mixer DSP doubled offline audio"} }, true));
            Passed = true;
            if (!Application.isEditor) Application.Quit(0);
        }
        catch (Exception error) { Fail(error); }
    }
    private void Fail(Exception error){Failure=error.ToString();if(audioCapture){AudioRenderer.Stop();audioCapture=false;}if(audioSource)audioSource.Stop();Debug.LogError(error);if(!Application.isEditor)Application.Quit(2);}
    private static string OutputArgument()
    {
        var arguments = Environment.GetCommandLineArgs();
        for (int i = 0; i + 1 < arguments.Length; ++i) if (arguments[i] == "--devtools-result") return arguments[i + 1];
        throw new Exception("Missing owned result argument");
    }
}
