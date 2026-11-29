// Original MIT. Real Unity 6000.6 gate; executed only in a new disposable project.
// https://docs.unity3d.com/6000.6/Documentation/ScriptReference/EditorApplication.EnterPlaymode.html
// https://docs.unity3d.com/6000.6/Documentation/ScriptReference/BuildPipeline.BuildPlayer.html
using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEditor.Build.Reporting;
using UnityEngine.SceneManagement;
using DevTools.Samples;
using UnityEngine.Audio;

[InitializeOnLoad]
public static class DevToolsEditorGate
{
    [Serializable] private sealed class Result
    {
        public bool valid;
        public string status;
        public string version;
        public string error;
        public string nonce;
        public string[] checks;
        public string[] limitations = { "No audio-device or realtime performance measurement", "Original Mixer serialization is qualified on Unity 6000.6 only", "Built-in render pipeline and Windows x64 only" };
    }
    static readonly List<string> Checks = new List<string>();
    static string Root => Directory.GetParent(Application.dataPath).FullName;
    static string Output => Path.Combine(Root, "evidence");
    static DevToolsEditorGate()
    {
        EditorApplication.playModeStateChanged += PlayState;
        if (SessionState.GetBool("DevTools.Pending", false)) EditorApplication.update += Tick;
    }
    static void Need(bool condition, string message) { if (!condition) throw new Exception(message); Checks.Add(message); }
    public static void Configure()
    {
        try {
            var plugin=AssetImporter.GetAtPath("Assets/Plugins/x86_64/AudioPluginDevToolsGain.dll") as PluginImporter;
            if(plugin==null)throw new Exception("Native plugin importer absent");
            plugin.SetCompatibleWithAnyPlatform(false); plugin.SetCompatibleWithEditor(true);plugin.isPreloaded=true;
            plugin.SetEditorData("CPU","x86_64");plugin.SetEditorData("OS","Windows");
            plugin.SetCompatibleWithPlatform(BuildTarget.StandaloneWindows64,true);plugin.SetPlatformData(BuildTarget.StandaloneWindows64,"CPU","x86_64");plugin.SaveAndReimport();
            EditorApplication.Exit(0);
        }catch(Exception error){Debug.LogError(error);EditorApplication.Exit(2);}
    }
    public static void Run()
    {
        try
        {
            Directory.CreateDirectory(Output);
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            Need(typeof(FixedRotation).Assembly.GetName().Name == "DevTools.Samples", "real sample assembly compiled");
            var shader = AssetDatabase.LoadAssetAtPath<Shader>("Assets/DevTools/Shaders/FlatColor.shader");
            Need(shader != null, "shader imported");
            foreach (var message in ShaderUtil.GetShaderMessages(shader))
                if (message.severity == UnityEditor.Rendering.ShaderCompilerMessageSeverity.Error) throw new Exception(message.message);
            Need(!ShaderUtil.ShaderHasError(shader), "shader has no compiler errors");
            var plugin = AssetImporter.GetAtPath("Assets/Plugins/x86_64/AudioPluginDevToolsGain.dll") as PluginImporter;
            Need(plugin != null, "packed native audio plugin imported");
            Need(plugin.GetCompatibleWithEditor() && plugin.GetCompatibleWithPlatform(BuildTarget.StandaloneWindows64), "native plugin Windows x64 importer configured");
            Need(DevToolsPlayerGate.LoadNativeDefinition(), "real native DSP export loaded in Editor");
            Need(EditorApplication.ExecuteMenuItem("Window/Audio/Audio Mixer"), "Audio Mixer Editor initialized");
            AssetDatabase.ImportAsset("Assets/Resources/DevToolsGain.mixer", ImportAssetOptions.ForceSynchronousImport);
            Need(AssetDatabase.LoadAssetAtPath<AudioMixer>("Assets/Resources/DevToolsGain.mixer") != null, "original Gain Mixer fixture imported");
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var cube = GameObject.CreatePrimitive(PrimitiveType.Cube); cube.name = "DevTools Rotating Cube";
            cube.AddComponent<FixedRotation>(); cube.AddComponent<DevToolsPlayerGate>();
            var material = new Material(shader); material.SetColor("_Color", new Color(.1f, .5f, .9f));
            AssetDatabase.CreateAsset(material, "Assets/DevTools/FlatColor.mat");
            cube.GetComponent<Renderer>().sharedMaterial = material;
            var camera = new GameObject("DevTools Camera").AddComponent<Camera>();
            camera.transform.position = new Vector3(0, 0, -4); camera.clearFlags = CameraClearFlags.SolidColor; camera.backgroundColor = Color.black;
            Need(EditorSceneManager.SaveScene(scene, "Assets/DevTools/Sample.unity"), "sample scene saved");
            EditorSceneManager.OpenScene("Assets/DevTools/Sample.unity");
            Need(GameObject.Find("DevTools Rotating Cube").GetComponent<FixedRotation>() != null, "scene reload retained sample component");
            SessionState.SetString("DevTools.Checks", string.Join("\n", Checks));
            SessionState.SetBool("DevTools.Pending", true);
            SessionState.SetFloat("DevTools.Deadline", (float)EditorApplication.timeSinceStartup + 90);
            EditorApplication.update -= Tick; EditorApplication.update += Tick;
            EditorApplication.EnterPlaymode();
        }
        catch (Exception error) { Finish(false, error.ToString()); }
    }
    static void Tick()
    {
        if (!SessionState.GetBool("DevTools.Pending", false)) return;
        if(EditorApplication.isPlaying && DevToolsPlayerGate.Failure!=null){Finish(false,DevToolsPlayerGate.Failure);return;}
        if (EditorApplication.timeSinceStartup > SessionState.GetFloat("DevTools.Deadline", 0)) { Finish(false, "PlayMode timeout"); return; }
        if (EditorApplication.isPlaying && DevToolsPlayerGate.Passed) EditorApplication.ExitPlaymode();
    }
    static void PlayState(PlayModeStateChange state)
    {
        if (state != PlayModeStateChange.EnteredEditMode || !SessionState.GetBool("DevTools.Pending", false)) return;
        SessionState.SetBool("DevTools.Pending", false);
        Checks.Clear(); Checks.AddRange(SessionState.GetString("DevTools.Checks", "").Split('\n'));
        try
        {
            var play = JsonUtility.FromJson<DevToolsPlayerGate.GateResult>(File.ReadAllText(Path.Combine(Output, "playmode.json")));
            Need(play.valid && play.nonce == Environment.GetEnvironmentVariable("DEVTOOLS_EDITOR_NONCE") && play.rotationDegrees > 1f && play.coloredPixels > 20, "actual PlayMode rotation and shader pixels verified");
            Need(play.gainRatio > 1.9f && play.gainRatio < 2.1f, "real native Mixer DSP doubled offline audio");
            PlayerSettings.companyName = "DevTools"; PlayerSettings.productName = "DevTools Editor Sample";
            PlayerSettings.SetScriptingBackend(UnityEditor.Build.NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x);
            var build = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { "Assets/DevTools/Sample.unity" }, locationPathName = Path.Combine(Output, "player", "DevToolsSample.exe"), target = BuildTarget.StandaloneWindows64, options = BuildOptions.Development });
            Need(build.summary.result == BuildResult.Succeeded && build.summary.totalErrors == 0, "Windows x64 player built");
            Finish(true, null);
        }
        catch (Exception error) { Finish(false, error.ToString()); }
    }
    static void Finish(bool valid, string error)
    {
        SessionState.SetBool("DevTools.Pending", false);
        Directory.CreateDirectory(Output);
        File.WriteAllText(Path.Combine(Output, "result.json"), JsonUtility.ToJson(new Result { valid = valid, status = valid ? "passed" : "failed", nonce = Environment.GetEnvironmentVariable("DEVTOOLS_EDITOR_NONCE"), version = Application.unityVersion, error = error, checks = Checks.ToArray() }, true));
        if (!valid) Debug.LogError(error);
        EditorApplication.Exit(valid ? 0 : 2);
    }
}
