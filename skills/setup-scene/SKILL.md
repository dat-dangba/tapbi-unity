---
name: setup-scene
description: 'Creates BootstrapScene and GameScene in Assets/_Project/Scenes (only if missing), puts them at Build Settings index 0 and 1, adds a Main Camera matching the project (2D/3D, URP) where a scene has no camera, adds Canvas + EventSystem like the Workflow scenes where missing, runs the Metal/Bootstrap setup menus in each scene and saves, then enables Play From Bootstrap Scene on BootstrapScene. Idempotent, one Unity MCP call. Use when the user runs /setup-scene or asks to set up the Bootstrap/Game scenes.'
allowed-tools: mcp__unity-mcp__Unity_RunCommand, ToolSearch
---

# Setup scenes (BootstrapScene + GameScene)

**Language rule (plugin-wide):** always reply to the user in Vietnamese. Code, menu paths, scene paths and tool errors stay as they are.

Goal: do everything in ONE call to the unity-mcp tool `Unity_RunCommand` (Roslyn in-memory compile, no domain reload, no script written into the project). Do not split into ManageScene / ManageMenuItem / ManageEditor calls, do not read the hierarchy or console, do not open the template files of other skills.

What the script does (all steps skip what is already done, so re-running never duplicates anything):
1. Stops if Play Mode is on or an open scene has unsaved changes (avoids the "Save scene?" dialog that would hang MCP).
2. `Assets/_Project/Scenes/BootstrapScene.unity` and `GameScene.unity`: created only if the file does not exist, with `EditorSceneManager.NewScene(DefaultGameObjects)` + save (same default objects as menu `Assets/Create/Scene/Scene`: 2D → Main Camera; 3D → Main Camera + Directional Light). The menu itself is not called: it opens a rename field in the Project window and would hang MCP; `Unity_RunCommand` also blocks `System.Reflection`, so the internal `CreateSceneAsset` is not used.
3. Build Settings: BootstrapScene = index 0, GameScene = index 1, both enabled; other scenes kept after them.
3a. Each scene: adds `Main Camera` only if the scene still has no Camera at all (normally the step above already made one, so this is a safety net for old or empty scenes). Configured like Unity's own new-scene camera for this project: tag `MainCamera`, `AudioListener`, Editor mode 2D (Project Settings > Editor > Default Behaviour Mode) = orthographic size 5 at (0,0,-10), 3D = perspective FOV 60 at (0,1,-10); clip 0.3–1000, depth -1; `UniversalAdditionalCameraData` added when a URP asset is active.
3b. Each scene: adds `Canvas` only if the scene has no Canvas, same setup as the Workflow scenes: layer UI, render mode by Editor mode (Project Settings > Editor > Default Behaviour Mode): 2D = Screen Space - Camera on the scene's Main Camera (plane distance 100), 3D = Screen Space - Overlay; sorting 0, CanvasScaler Scale With Screen Size 1080x1920, Match Width Or Height = 1 (height), GraphicRaycaster.
   - BootstrapScene children: `LoadingUI` (stretched, Background sprite sliced, white alpha 0.392, script `LoadingUI` if the project has it, `_progress` = Progress) > `LoadingBar` (center, pos (0,-485), size 675.68x100, white Image) > `Progress` (stretched, red Image Filled Horizontal, fill 0).
   - GameScene children: `UICanvas` and `Toast` (empty, stretched).
3c. Each scene: adds `EventSystem` only if the scene has none, with `InputSystemUIInputModule` + default actions (new Input System), else `StandaloneInputModule`.
4. BootstrapScene: `Metal/Bootstrap/Setup Sdk Bootstrap In BootstrapScene` (skipped if root `SdkBootstrap` exists) and `Metal/Bootstrap/Setup Game Bootstrap In BootstrapScene` (skipped if root `GameBootstrap` exists), then save.
5. GameScene: `Metal/Bootstrap/Setup Game Bootstrap In GameScene` (skipped if root `GameBootstrap` exists), then save.
5a. Play From Bootstrap Scene: same result as `Metal/Bootstrap/Play From Bootstrap Scene/Enable` with `BootstrapScene.unity` picked. The menu is not called (its file dialog would hang MCP): the script sets the same EditorPrefs as `PlayModeSceneLoader` (`Metal_ForcePlayModeScene` = true, `Metal_PlayModeScenePath` = BootstrapScene path) and `EditorSceneManager.playModeStartScene`. Skipped when already set.
6. Checks each created service object has its component (the Metal menu silently adds nothing when a type is missing) and reopens the scene that was open before.

## Steps

1. If the tool is deferred, load only it: ToolSearch `select:mcp__unity-mcp__Unity_RunCommand` (or the tool whose name ends in `Unity_RunCommand`).
2. Call `Unity_RunCommand` once with `title: "Setup BootstrapScene + GameScene"` and `code` = the C# block below, copied exactly.
3. Retry at most once, and only for `COMPILATION_IN_PROGRESS` (Unity was compiling). Any other error → report it, do not retry.
   - The script logs `WARN` lines with `result.Log` and mutes Unity warnings while the Metal menus run, so a normal run returns success. If the tool still answers `UNEXPECTED_ERROR: Command was executed partially` and the output has no `[Error]` line (only `[Log]` / `[Warning]`), the run succeeded: report it as done, not as an error, and do not retry.
4. Reply in Vietnamese, short: one line per log line `scene:` / `build:` / `camera:` / `canvas:` / `eventsystem:` / `menu:` / `playmode:` (created / exists / skipped / updated), plus every `WARN` and `FAIL`.

## Errors → what to tell the user

| Log / error | Fix |
|---|---|
| `FAIL: play mode` | Thoát Play Mode rồi chạy lại `/setup-scene`. |
| `FAIL: unsaved scene ...` | Save (Cmd+S) hoặc bỏ thay đổi scene đó rồi chạy lại. |
| `FAIL: menu not found ...` | Package `com.ddb.metal.basegame` chưa cài hoặc đang compile lỗi. Các bước scene/build vẫn đã xong; cài package rồi chạy lại. |
| `FAIL: playmode cannot load ...` | Không load được `BootstrapScene.unity` (file bị xoá/di chuyển trong lúc chạy). Chạy lại `/setup-scene`; hoặc bật tay qua menu `Metal/Bootstrap/Play From Bootstrap Scene/Enable`. |
| `WARN: missing component ...` | Type service chưa có trong project (SDK/package thiếu). Object đã tạo nhưng không có script; thêm package rồi xoá root đó và chạy lại. |
| `WARN: script LoadingUI not found` | Project chưa có script `LoadingUI` (copy từ sample Bootstrap của package Metal). Canvas vẫn tạo đủ; thêm script rồi gắn vào object `LoadingUI`. |
| Tool not found / permission denied | Cho phép tool `mcp__unity-mcp__Unity_RunCommand` (ví dụ thêm vào `permissions.allow` trong settings), kiểm tra kết nối bằng `/check-unity-mcp`. |

## C# code (pass as `code`)

```csharp
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.EventSystems;
using UnityEngine.UI;

internal class CommandScript : IRunCommand
{
    const string Dir = "Assets/_Project/Scenes";
    const string Boot = Dir + "/BootstrapScene.unity";
    const string Game = Dir + "/GameScene.unity";
    const string Menu = "Metal/Bootstrap/";

    public void Execute(ExecutionResult result)
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode) { result.LogError("FAIL: play mode"); return; }
        for (int i = 0; i < SceneManager.sceneCount; i++)
        {
            var s = SceneManager.GetSceneAt(i);
            if (s.isDirty) { result.LogError("FAIL: unsaved scene " + (string.IsNullOrEmpty(s.path) ? s.name : s.path)); return; }
        }
        string prev = SceneManager.GetActiveScene().path;

        if (!AssetDatabase.IsValidFolder(Dir))
        {
            Directory.CreateDirectory(Dir);
            AssetDatabase.ImportAsset(Dir);
        }
        EnsureScene(result, Boot);
        EnsureScene(result, Game);

        var cur = EditorBuildSettings.scenes;
        bool ok = cur.Length >= 2 && cur[0].path == Boot && cur[0].enabled && cur[1].path == Game && cur[1].enabled
                  && cur.Count(x => x.path == Boot || x.path == Game) == 2;
        if (ok) result.Log("build: ok (Bootstrap=0, Game=1)");
        else
        {
            var list = new List<EditorBuildSettingsScene> { new EditorBuildSettingsScene(Boot, true), new EditorBuildSettingsScene(Game, true) };
            list.AddRange(cur.Where(x => x.path != Boot && x.path != Game));
            EditorBuildSettings.scenes = list.ToArray();
            result.Log("build: updated (Bootstrap=0, Game=1, total " + list.Count + ")");
        }

        SetupScene(result, Boot, true, new[] { "SdkBootstrap", "Setup Sdk Bootstrap In BootstrapScene", "GameBootstrap", "Setup Game Bootstrap In BootstrapScene" });
        SetupScene(result, Game, false, new[] { "GameBootstrap", "Setup Game Bootstrap In GameScene" });
        EnsurePlayFromBoot(result);

        if (!string.IsNullOrEmpty(prev) && prev != SceneManager.GetActiveScene().path && File.Exists(prev))
            EditorSceneManager.OpenScene(prev, OpenSceneMode.Single);
        result.Log("DONE, active scene: " + SceneManager.GetActiveScene().path);
    }

    // Same as menu Metal/Bootstrap/Play From Bootstrap Scene/Enable with BootstrapScene picked, without its file dialog that would hang MCP.
    // Keys must match Metal.BaseGame.Editor.PlayModeSceneLoader (PREF_KEY, SCENE_PATH_KEY).
    static void EnsurePlayFromBoot(ExecutionResult result)
    {
        const string PrefKey = "Metal_ForcePlayModeScene";
        const string PathKey = "Metal_PlayModeScenePath";
        var asset = AssetDatabase.LoadAssetAtPath<SceneAsset>(Boot);
        if (asset == null) { result.LogError("FAIL: playmode cannot load " + Boot); return; }
        if (EditorPrefs.GetBool(PrefKey, false) && EditorPrefs.GetString(PathKey, "") == Boot && EditorSceneManager.playModeStartScene == asset)
        {
            result.Log("playmode: ok (Play From Bootstrap Scene = " + Boot + ")");
            return;
        }
        EditorPrefs.SetBool(PrefKey, true);
        EditorPrefs.SetString(PathKey, Boot);
        EditorSceneManager.playModeStartScene = asset;
        result.Log("playmode: enabled Play From Bootstrap Scene = " + Boot);
    }

    // Same default objects as menu Assets/Create/Scene/Scene, without the Project window rename step that would hang MCP.
    // (Unity_RunCommand blocks System.Reflection, so the internal CreateSceneAsset cannot be called.)
    static void EnsureScene(ExecutionResult result, string path)
    {
        if (File.Exists(path)) { result.Log("scene: exists " + path); return; }
        var scene = EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects, NewSceneMode.Single);
        EditorSceneManager.SaveScene(scene, path);
        result.Log("scene: created " + path + " (NewScene DefaultGameObjects)");
    }

    // pairs = rootName, menuName, rootName, menuName, ...
    static void SetupScene(ExecutionResult result, string path, bool isBoot, string[] pairs)
    {
        var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
        bool changed = EnsureCamera(result, scene);
        changed |= EnsureCanvas(result, scene, isBoot);
        changed |= EnsureEventSystem(result, scene);
        for (int i = 0; i < pairs.Length; i += 2)
        {
            string root = pairs[i], menu = Menu + pairs[i + 1];
            if (FindRoot(scene, root) != null) { result.Log("menu: skipped (" + root + " exists) " + menu); continue; }
            // Mute Debug.LogWarning from the Metal menu (e.g. "[SaveGame] Clear Data"): Unity_RunCommand turns any warning into an error result.
            var filter = Debug.unityLogger.filterLogType;
            Debug.unityLogger.filterLogType = LogType.Error;
            bool ran;
            try { ran = EditorApplication.ExecuteMenuItem(menu); }
            finally { Debug.unityLogger.filterLogType = filter; }
            if (!ran) { result.LogError("FAIL: menu not found " + menu); continue; }
            var go = FindRoot(scene, root);
            if (go == null) { result.LogError("FAIL: " + menu + " did not create " + root); continue; }
            changed = true;
            var missing = go.GetComponentsInChildren<Transform>(true)
                .Where(t => t.GetComponents<Component>().Length < 2).Select(t => t.name).ToList();
            result.Log("menu: ran " + menu + " (" + (go.transform.childCount) + " services)");
            if (missing.Count > 0) result.Log("WARN: missing component on " + string.Join(", ", missing));
        }
        if (changed) { EditorSceneManager.MarkSceneDirty(scene); EditorSceneManager.SaveScene(scene); result.Log("scene: saved " + path); }
    }

    // Main Camera like Unity's own new-scene camera for this project: 2D mode = orthographic, 3D = perspective; URP = UniversalAdditionalCameraData.
    static bool EnsureCamera(ExecutionResult result, Scene scene)
    {
        if (scene.GetRootGameObjects().Any(g => g.GetComponentInChildren<Camera>(true) != null)) { result.Log("camera: exists in " + scene.name); return false; }
        bool is2D = EditorSettings.defaultBehaviorMode == EditorBehaviorMode.Mode2D;
        var go = new GameObject("Main Camera");
        go.tag = "MainCamera";
        go.transform.position = is2D ? new Vector3(0f, 0f, -10f) : new Vector3(0f, 1f, -10f);
        var cam = go.AddComponent<Camera>();
        cam.clearFlags = is2D ? CameraClearFlags.SolidColor : CameraClearFlags.Skybox;
        cam.backgroundColor = new Color(0.19215687f, 0.3019608f, 0.4745098f, 0f);
        cam.orthographic = is2D;
        cam.orthographicSize = 5f;
        cam.fieldOfView = 60f;
        cam.nearClipPlane = 0.3f;
        cam.farClipPlane = 1000f;
        cam.depth = -1f;
        go.AddComponent<AudioListener>();
        bool urp = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline != null;
        var urpData = System.Type.GetType("UnityEngine.Rendering.Universal.UniversalAdditionalCameraData, Unity.RenderPipelines.Universal.Runtime");
        if (urp && urpData != null && go.GetComponent(urpData) == null) go.AddComponent(urpData);
        SceneManager.MoveGameObjectToScene(go, scene);
        result.Log("camera: created Main Camera in " + scene.name + " (" + (is2D ? "2D orthographic" : "3D perspective") + (urp && urpData != null ? ", URP" : "") + ")");
        return true;
    }

    // Canvas like the Workflow scenes: Scale With Screen Size 1080x1920, match height (1), GraphicRaycaster, layer UI.
    // Render mode: 2D project = Screen Space - Camera (Main Camera, plane 100); 3D project = Screen Space - Overlay.
    // BootstrapScene: LoadingUI > LoadingBar > Progress. GameScene: UICanvas + Toast (empty, stretched).
    static bool EnsureCanvas(ExecutionResult result, Scene scene, bool isBoot)
    {
        if (scene.GetRootGameObjects().Any(g => g.GetComponentInChildren<Canvas>(true) != null)) { result.Log("canvas: exists in " + scene.name); return false; }
        bool is2D = EditorSettings.defaultBehaviorMode == EditorBehaviorMode.Mode2D;
        var go = new GameObject("Canvas", typeof(RectTransform));
        go.layer = UiLayer();
        var canvas = go.AddComponent<Canvas>();
        if (is2D)
        {
            canvas.renderMode = RenderMode.ScreenSpaceCamera;
            canvas.worldCamera = SceneCamera(scene);
            canvas.planeDistance = 100f;
        }
        else canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvas.sortingOrder = 0;
        var scaler = go.AddComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1080f, 1920f);
        scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
        scaler.matchWidthOrHeight = 1f;
        scaler.referencePixelsPerUnit = 100f;
        go.AddComponent<GraphicRaycaster>();
        SceneManager.MoveGameObjectToScene(go, scene);
        var root = go.transform;
        if (isBoot)
        {
            var loading = MakeRect("LoadingUI", root, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            var bg = loading.gameObject.AddComponent<UnityEngine.UI.Image>();
            bg.sprite = AssetDatabase.GetBuiltinExtraResource<Sprite>("UI/Skin/Background.psd");
            bg.type = UnityEngine.UI.Image.Type.Sliced;
            bg.color = new Color(1f, 1f, 1f, 0.392f);
            var bar = MakeRect("LoadingBar", loading, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -485f), new Vector2(675.68f, 100f));
            bar.gameObject.AddComponent<UnityEngine.UI.Image>();
            var progress = MakeRect("Progress", bar, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            var fill = progress.gameObject.AddComponent<UnityEngine.UI.Image>();
            fill.sprite = AssetDatabase.GetBuiltinExtraResource<Sprite>("UI/Skin/UISprite.psd");
            fill.color = Color.red;
            fill.type = UnityEngine.UI.Image.Type.Filled;
            fill.fillMethod = UnityEngine.UI.Image.FillMethod.Horizontal;
            fill.fillAmount = 0f;
            var loadingType = FindType("LoadingUI");
            if (loadingType == null) result.Log("WARN: script LoadingUI not found, LoadingUI object has no script");
            else
            {
                var comp = loading.gameObject.AddComponent(loadingType);
                var so = new SerializedObject(comp);
                var prop = so.FindProperty("_progress");
                if (prop != null) { prop.objectReferenceValue = fill; so.ApplyModifiedPropertiesWithoutUndo(); }
            }
        }
        else
        {
            MakeRect("UICanvas", root, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            MakeRect("Toast", root, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
        }
        result.Log("canvas: created Canvas in " + scene.name + (is2D ? " (Screen Space - Camera, camera " + (canvas.worldCamera != null ? canvas.worldCamera.name : "NONE") + ")" : " (Screen Space - Overlay)"));
        if (is2D && canvas.worldCamera == null) result.Log("WARN: no camera for Canvas in " + scene.name);
        return true;
    }

    // EventSystem + InputSystemUIInputModule (new Input System) or StandaloneInputModule (old), only if the scene has none.
    static bool EnsureEventSystem(ExecutionResult result, Scene scene)
    {
        if (scene.GetRootGameObjects().Any(g => g.GetComponentInChildren<EventSystem>(true) != null)) { result.Log("eventsystem: exists in " + scene.name); return false; }
        var go = new GameObject("EventSystem");
        go.AddComponent<EventSystem>();
        var moduleType = System.Type.GetType("UnityEngine.InputSystem.UI.InputSystemUIInputModule, Unity.InputSystem");
        string module;
        if (moduleType != null)
        {
            var m = go.AddComponent(moduleType);
            var asset = moduleType.GetProperty("actionsAsset");
            var assign = moduleType.GetMethod("AssignDefaultActions");
            if (asset != null && assign != null && asset.GetValue(m) == null) assign.Invoke(m, null);
            module = "InputSystemUIInputModule";
        }
        else { go.AddComponent<StandaloneInputModule>(); module = "StandaloneInputModule"; }
        SceneManager.MoveGameObjectToScene(go, scene);
        result.Log("eventsystem: created in " + scene.name + " (" + module + ")");
        return true;
    }

    static RectTransform MakeRect(string name, Transform parent, Vector2 anchorMin, Vector2 anchorMax, Vector2 pos, Vector2 size)
    {
        var go = new GameObject(name, typeof(RectTransform));
        go.layer = UiLayer();
        var rt = (RectTransform)go.transform;
        rt.SetParent(parent, false);
        rt.anchorMin = anchorMin;
        rt.anchorMax = anchorMax;
        rt.pivot = new Vector2(0.5f, 0.5f);
        rt.anchoredPosition = pos;
        rt.sizeDelta = size;
        return rt;
    }

    static int UiLayer() { int l = LayerMask.NameToLayer("UI"); return l < 0 ? 5 : l; }

    static Camera SceneCamera(Scene scene)
    {
        var cams = scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<Camera>(true)).ToList();
        return cams.FirstOrDefault(c => c.CompareTag("MainCamera")) ?? cams.FirstOrDefault();
    }

    static System.Type FindType(string name)
    {
        foreach (var a in System.AppDomain.CurrentDomain.GetAssemblies())
        {
            System.Type[] types;
            try { types = a.GetTypes(); } catch { continue; }
            var t = types.FirstOrDefault(x => x.Name == name && typeof(MonoBehaviour).IsAssignableFrom(x));
            if (t != null) return t;
        }
        return null;
    }

    static GameObject FindRoot(Scene scene, string name)
    {
        return scene.GetRootGameObjects().FirstOrDefault(g => g.name == name);
    }
}
```
