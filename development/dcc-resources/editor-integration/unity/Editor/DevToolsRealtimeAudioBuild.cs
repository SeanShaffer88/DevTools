// Original MIT. Explicitly invoked in a new test project only.
using System;
using System.IO;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEditor.Build.Reporting;
public static class DevToolsRealtimeAudioBuild {
    public static void Configure(){
        try{
            var plugin=AssetImporter.GetAtPath("Assets/Plugins/x86_64/AudioPluginDevToolsGain.dll") as PluginImporter;
            if(plugin==null)throw new Exception("Instrumented plugin importer missing");
            plugin.SetCompatibleWithAnyPlatform(false);plugin.SetCompatibleWithEditor(true);plugin.isPreloaded=true;
            plugin.SetEditorData("CPU","x86_64");plugin.SetEditorData("OS","Windows");
            plugin.SetCompatibleWithPlatform(BuildTarget.StandaloneWindows64,true);plugin.SetPlatformData(BuildTarget.StandaloneWindows64,"CPU","x86_64");plugin.SaveAndReimport();EditorApplication.Exit(0);
        }catch(Exception e){UnityEngine.Debug.LogError(e);EditorApplication.Exit(2);}
    }
    public static void Build(){
        try{
            Contracts();
            if(!DevToolsRealtimeAudioGate.LoadDefinition())throw new Exception("Instrumented native export missing");
            if(!EditorApplication.ExecuteMenuItem("Window/Audio/Audio Mixer"))throw new Exception("Mixer Editor initialization failed");
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var root=new GameObject("Owned realtime audio gate");root.AddComponent<DevToolsRealtimeAudioGate>();
            var camera=new GameObject("Camera").AddComponent<Camera>();camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=Color.black;
            camera.transform.position=new Vector3(0,0,-4);
            var cube=GameObject.CreatePrimitive(PrimitiveType.Cube);cube.AddComponent<DevTools.Samples.FixedRotation>();
            var shader=AssetDatabase.LoadAssetAtPath<Shader>("Assets/DevTools/Shaders/FlatColor.shader");if(!shader||ShaderUtil.ShaderHasError(shader))throw new Exception("Original shader failed");
            var material=new Material(shader);material.SetColor("_Color",new Color(.1f,.5f,.9f));cube.GetComponent<Renderer>().sharedMaterial=material;
            AssetDatabase.CreateAsset(material,"Assets/DevTools/FlatColor.mat");
            if(!EditorSceneManager.SaveScene(scene,"Assets/RealtimeAudio.unity"))throw new Exception("Scene save failed");
            PlayerSettings.companyName="DevTools";PlayerSettings.productName="DevTools Audio Test";PlayerSettings.runInBackground=true;
            PlayerSettings.SetScriptingBackend(UnityEditor.Build.NamedBuildTarget.Standalone,ScriptingImplementation.Mono2x);
            PlayerSettings.defaultScreenWidth=320;PlayerSettings.defaultScreenHeight=200;PlayerSettings.fullScreenMode=FullScreenMode.Windowed;
            string output=Path.Combine(Directory.GetParent(Application.dataPath).FullName,"evidence/player/DevToolsAudio.exe");
            var report=BuildPipeline.BuildPlayer(new BuildPlayerOptions{scenes=new[]{"Assets/RealtimeAudio.unity"},locationPathName=output,target=BuildTarget.StandaloneWindows64,options=BuildOptions.None});
            if(report.summary.result!=BuildResult.Succeeded||report.summary.totalErrors!=0)throw new Exception("Player build failed");
            Directory.CreateDirectory(Path.GetDirectoryName(output));File.WriteAllText(Path.Combine(Directory.GetParent(Application.dataPath).FullName,"evidence/build.json"),"{\"valid\":true,\"version\":\""+Application.unityVersion+"\"}");
            EditorApplication.Exit(0);
        }catch(Exception e){UnityEngine.Debug.LogError(e);EditorApplication.Exit(2);}
    }
    static void Contracts(){
        var values=new System.Collections.Generic.List<double>();for(int i=1;i<=100;i++)values.Add(i);
        if(DevToolsRealtimeAudioGate.Percentile(values,.5)!=50||DevToolsRealtimeAudioGate.Percentile(values,.95)!=95||DevToolsRealtimeAudioGate.Percentile(values,.99)!=99)throw new Exception("Nearest-rank percentile contract");
        if(Math.Abs(DevToolsRealtimeAudioGate.BudgetFraction(100,1000000,480,48000)-.01)>1e-12||Math.Abs(DevToolsRealtimeAudioGate.BudgetFraction(100,1000000,960,48000)-.005)>1e-12)throw new Exception("Actual buffer period contract");
        if(!DevToolsRealtimeAudioGate.BudgetsPass(256,5,0,0,0,.01,.05)||DevToolsRealtimeAudioGate.BudgetsPass(255,5,0,0,0,.01,.05)||DevToolsRealtimeAudioGate.BudgetsPass(256,4.99,0,0,0,.01,.05)||DevToolsRealtimeAudioGate.BudgetsPass(256,5,1,0,0,.01,.05)||DevToolsRealtimeAudioGate.BudgetsPass(256,5,0,1,0,.01,.05)||DevToolsRealtimeAudioGate.BudgetsPass(256,5,0,0,1,.01,.05)||DevToolsRealtimeAudioGate.BudgetsPass(256,5,0,0,0,.10,.11)||DevToolsRealtimeAudioGate.BudgetsPass(256,5,0,0,0,.01,.50)||DevToolsRealtimeAudioGate.BudgetsPass(256,5,0,0,0,double.NaN,.05)||DevToolsRealtimeAudioGate.BudgetsPass(256,double.PositiveInfinity,0,0,0,.01,.05))throw new Exception("Predeclared budget rejection contract");
        if(DevToolsRealtimeAudioGate.Envelope(0,1,5.5)!=0||DevToolsRealtimeAudioGate.Envelope(5.5,1,5.5)!=0||Math.Abs(DevToolsRealtimeAudioGate.Envelope(1.05,1,5.5)-.5)>1e-10||DevToolsRealtimeAudioGate.Envelope(2,1,5.5)!=1)throw new Exception("Quiet fixture fade contract");
        string path=Path.Combine(Directory.GetParent(Application.dataPath).FullName,"evidence/contracts.json");Directory.CreateDirectory(Path.GetDirectoryName(path));File.WriteAllText(path,"{\"valid\":true,\"assertions\":19,\"failures\":0}");
    }
}
