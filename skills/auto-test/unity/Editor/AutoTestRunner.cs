#if UNITY_EDITOR
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

// Managed by the tapbi-unity auto-test skill: overwritten on the next install, do not edit by hand.
/// <summary>
/// Chạy các AutoTestScenario theo task id. Gọi từ Unity MCP:
///   AutoTestRunner.Start("SPEC-001")  /  Start("SPEC-001-T04,SPEC-001-T05")  /  Status()  /  Stop()
/// Một lần chạy: bật AutoTestSwitch, sao lưu save của máy, chạy từng kịch bản (Play mode: mỗi kịch bản một phiên
/// Play mới, save trống hoặc bản sao), rồi khôi phục save và tắt AutoTestSwitch. Kết quả: Library/AutoTest/result.txt
/// (dòng cuối "DONE ..."). Editor bị tắt giữa chừng → lần mở sau tự tắt công tắc và khôi phục save.
/// </summary>
[InitializeOnLoad]
public static class AutoTestRunner
{
    public const string ROOT = "Library/AutoTest";
    public const string RESULT_FILE = ROOT + "/result.txt";
    public const string SHOT_DIR = ROOT + "/Shots";

    private const string BACKUP_DIR = ROOT + "/SaveBackup";
    private const string BACKUP_MARK = BACKUP_DIR + "/.complete";
    private const string SAVE_FILE_PATTERN = "SaveGame.bin*";
    private const int MAX_ERRLOG_LINES = 10;

    private const string KEY_ACTIVE = "AutoTest.Active";
    private const string KEY_MANUAL = "AutoTest.Manual";
    private const string KEY_PENDING = "AutoTest.Pending";
    private const string KEY_CURRENT = "AutoTest.Current";
    private const string KEY_PLAY_FOR = "AutoTest.PlayFor";
    private const string KEY_START_SCENE = "AutoTest.StartSceneSet";
    private const string KEY_SCENARIOS = "AutoTest.Scenarios";
    private const string KEY_PASS = "AutoTest.Pass";
    private const string KEY_FAIL = "AutoTest.Fail";

    private static readonly Stack<IEnumerator> Steps = new();
    private static readonly HashSet<string> ErrLogSeen = new();
    private static int ErrLogTotal;
    private static AutoTestScenario Current;
    private static AutoTestContext Context;
    private static double Deadline;

    public static bool IsActive => SessionState.GetBool(KEY_ACTIVE, false);

    static AutoTestRunner()
    {
        EditorApplication.update += Tick;
        EditorApplication.playModeStateChanged += OnPlayModeStateChanged;
        EditorApplication.delayCall += RecoverIfInterrupted;
    }

    // ---------- API (Unity MCP / menu) ----------

    /// <summary>ids: task ids hoặc spec id, cách nhau bởi dấu phẩy / khoảng trắng. Trả "STARTED ..." hoặc lý do không chạy.</summary>
    public static string Start(string ids)
    {
        if (IsActive)
            return "BUSY: " + Status();
        if (EditorApplication.isCompiling || EditorApplication.isUpdating)
            return "FAIL: Unity is compiling / importing, try again";
        if (EditorApplication.isPlayingOrWillChangePlaymode)
            return "FAIL: Play mode is on, stop it first";

        var prefixes = (ids ?? "").Split(new[] { ',', ' ', ';' }, StringSplitOptions.RemoveEmptyEntries);
        var scenarios = TypeCache.GetTypesDerivedFrom<AutoTestScenario>()
            .Where(t => !t.IsAbstract)
            .Select(t => (Type: t, Scenario: Create(t)))
            .Where(x => x.Scenario != null && prefixes.Any(p => IsMatch(x.Type, x.Scenario.TaskId, p)))
            .OrderBy(x => x.Scenario.IsPlayMode)
            .ThenBy(x => x.Scenario.TaskId, StringComparer.Ordinal)
            .ThenBy(x => x.Type.Name, StringComparer.Ordinal)
            .ToList();
        if (scenarios.Count == 0)
            return $"NO SCENARIO for '{ids}'";

        Directory.CreateDirectory(ROOT);
        if (Directory.Exists(SHOT_DIR))
            Directory.Delete(SHOT_DIR, true);
        File.WriteAllText(RESULT_FILE, $"RUN {ids} {DateTime.Now:yyyy-MM-dd HH:mm:ss}\n");

        try
        {
            BackupSave();
        }
        catch (Exception ex)
        {
            return $"FAIL: cannot back up save ({ex.Message})";
        }

        AutoTestSwitch.Enabled = true;
        SessionState.SetBool(KEY_MANUAL, false);
        SessionState.SetString(KEY_PENDING, string.Join("|", scenarios.Select(x => x.Type.FullName)));
        SessionState.SetInt(KEY_SCENARIOS, scenarios.Count);
        SessionState.SetInt(KEY_PASS, 0);
        SessionState.SetInt(KEY_FAIL, 0);
        SessionState.EraseString(KEY_CURRENT);
        SessionState.EraseString(KEY_PLAY_FOR);
        SetStartScene();
        SessionState.SetBool(KEY_ACTIVE, true);
        return $"STARTED {scenarios.Count} scenario(s): " + string.Join(", ", scenarios.Select(x => $"{x.Scenario.TaskId}/{x.Type.Name}"));
    }

    public static string Status()
    {
        if (IsActive)
        {
            var pending = GetPending();
            return $"RUNNING {Current?.TaskId ?? "-"} pending={pending.Count} pass={SessionState.GetInt(KEY_PASS, 0)} fail={SessionState.GetInt(KEY_FAIL, 0)}";
        }

        var last = File.Exists(RESULT_FILE) ? File.ReadAllLines(RESULT_FILE).LastOrDefault(l => l.Length > 0) : null;
        return $"IDLE switch={(AutoTestSwitch.Enabled ? "ON" : "off")} backup={(File.Exists(BACKUP_MARK) ? "PENDING" : "none")} last={last ?? "-"}";
    }

    /// <summary>Dừng lần chạy (nếu có), khôi phục save, tắt công tắc. Luôn an toàn để gọi.</summary>
    public static string Stop()
    {
        if (IsActive)
        {
            if (Context != null)
            {
                Context.Abort("stopped");
                End();
            }

            SessionState.SetString(KEY_PENDING, "");
            if (EditorApplication.isPlaying)
                EditorApplication.isPlaying = false;
            return "STOPPING: " + Status();
        }

        if (!EditorApplication.isPlayingOrWillChangePlaymode)
            RestoreSave();
        SetManual(false);
        return Status();
    }

    /// <summary>Bật / tắt tay (menu Tools > Auto Test > Enabled), không đụng tới save.</summary>
    public static void SetManual(bool isEnabled)
    {
        if (IsActive)
            return;

        AutoTestSwitch.Enabled = isEnabled;
        SessionState.SetBool(KEY_MANUAL, isEnabled);
    }

    public static void Write(string line)
    {
        Directory.CreateDirectory(ROOT);
        File.AppendAllText(RESULT_FILE, line + "\n");
        if (line.StartsWith("FAIL") || line.StartsWith("ERRLOG"))
            Debug.LogWarning("[AutoTest] " + line);
        else
            Debug.Log("[AutoTest] " + line);
    }

    // ---------- Loop ----------

    private static void Tick()
    {
        if (!IsActive || EditorApplication.isCompiling)
            return;

        if (!AutoTestSwitch.Enabled && (Current != null || GetPending().Count > 0))
        {
            Write("INFO switch turned off during the run: stopping");
            Stop();
            return;
        }

        if (Current != null)
        {
            Step();
            return;
        }

        var interrupted = SessionState.GetString(KEY_CURRENT, "");
        if (interrupted.Length > 0)
        {
            Write($"FAIL {interrupted} | interrupted (domain reload / recompile during the scenario) | aborted");
            AddCount(KEY_FAIL, 1);
            SessionState.EraseString(KEY_CURRENT);
            PopPending();
        }

        var pending = GetPending();
        if (pending.Count == 0)
        {
            Finish();
            return;
        }

        var type = TypeCache.GetTypesDerivedFrom<AutoTestScenario>().FirstOrDefault(t => t.FullName == pending[0]);
        var scenario = type != null ? Create(type) : null;
        if (scenario == null)
        {
            Write($"FAIL {pending[0]} | scenario class not found | aborted");
            AddCount(KEY_FAIL, 1);
            PopPending();
            return;
        }

        var isInPlay = EditorApplication.isPlaying && EditorApplication.isPlayingOrWillChangePlaymode;
        if (scenario.IsPlayMode)
        {
            if (isInPlay && SessionState.GetString(KEY_PLAY_FOR, "") == type.FullName)
            {
                // Play mode pauses while Unity is not focused (Run In Background off): keep it running for this
                // session only. Runtime value, Project Settings are not changed; it resets when Play mode ends.
                Application.runInBackground = true;
                Begin(scenario, type);
                return;
            }

            if (EditorApplication.isPlaying)
            {
                EditorApplication.isPlaying = false;
                return;
            }

            if (EditorApplication.isPlayingOrWillChangePlaymode)
                return;

            PrepareSave(scenario.IsCleanSave);
            SessionState.SetString(KEY_PLAY_FOR, type.FullName);
            EditorApplication.isPlaying = true;
            return;
        }

        if (EditorApplication.isPlayingOrWillChangePlaymode)
        {
            if (EditorApplication.isPlaying)
                EditorApplication.isPlaying = false;
            return;
        }

        Begin(scenario, type);
    }

    private static void Begin(AutoTestScenario scenario, Type type)
    {
        Current = scenario;
        Context = new AutoTestContext(scenario.TaskId);
        Deadline = EditorApplication.timeSinceStartup + scenario.TimeoutSeconds;
        Steps.Clear();
        ErrLogSeen.Clear();
        ErrLogTotal = 0;
        Steps.Push(Body(scenario, Context));
        SessionState.SetString(KEY_CURRENT, type.FullName);
        Application.logMessageReceived += OnLog;
        Write($"BEGIN {scenario.TaskId} {type.Name}");
    }

    private static IEnumerator Body(AutoTestScenario scenario, AutoTestContext ctx)
    {
        if (scenario.IsPlayMode && scenario.IsWaitGameReady)
            yield return ctx.WaitForGame();
        if (ctx.IsAborted)
            yield break;

        yield return scenario.Run(ctx);
    }

    private static void Step()
    {
        if (EditorApplication.timeSinceStartup > Deadline)
        {
            Context.Abort($"timeout {Current.TimeoutSeconds}s");
            End();
            return;
        }

        if (Current.IsPlayMode && !(EditorApplication.isPlaying && EditorApplication.isPlayingOrWillChangePlaymode))
        {
            Context.Abort("Play mode stopped during the scenario");
            End();
            return;
        }

        try
        {
            var top = Steps.Peek();
            if (top.MoveNext())
            {
                if (top.Current is IEnumerator nested)
                    Steps.Push(nested);
            }
            else
            {
                Steps.Pop();
            }
        }
        catch (Exception ex)
        {
            Context.Abort($"exception {ex.GetType().Name}: {ex.Message}");
        }

        if (Context.IsAborted || Steps.Count == 0)
            End();
    }

    private static void End()
    {
        Application.logMessageReceived -= OnLog;
        if (ErrLogTotal > 0)
            Write($"INFO {Current.TaskId} | game errors logged: {ErrLogTotal} total, {ErrLogSeen.Count} distinct" +
                  (ErrLogSeen.Count > MAX_ERRLOG_LINES ? $" (first {MAX_ERRLOG_LINES} written)" : ""));
        if (Context.PassCount + Context.FailCount == 0)
            Write($"INFO {Current.TaskId} | no Check in this scenario");
        Write($"END {Current.TaskId} pass={Context.PassCount} fail={Context.FailCount}");
        AddCount(KEY_PASS, Context.PassCount);
        AddCount(KEY_FAIL, Context.FailCount);
        Context.Dispose();
        Context = null;
        Current = null;
        Steps.Clear();
        SessionState.EraseString(KEY_CURRENT);
        PopPending();
        if (EditorApplication.isPlaying)
            EditorApplication.isPlaying = false;
    }

    private static void Finish()
    {
        if (EditorApplication.isPlaying)
        {
            EditorApplication.isPlaying = false;
            return;
        }

        if (EditorApplication.isPlayingOrWillChangePlaymode)
            return;

        var save = RestoreSave();
        AutoTestSwitch.Enabled = false;
        RestoreStartScene();
        SessionState.SetBool(KEY_ACTIVE, false);
        SessionState.EraseString(KEY_PENDING);
        SessionState.EraseString(KEY_PLAY_FOR);
        Write($"DONE scenarios={SessionState.GetInt(KEY_SCENARIOS, 0)} pass={SessionState.GetInt(KEY_PASS, 0)} " +
              $"fail={SessionState.GetInt(KEY_FAIL, 0)} save={save} switch={(AutoTestSwitch.Enabled ? "ON" : "off")}");
    }

    private static void OnLog(string condition, string stackTrace, LogType type)
    {
        if (type == LogType.Log || type == LogType.Warning || condition.StartsWith("[AutoTest]"))
            return;

        // One line per distinct error, at most MAX_ERRLOG_LINES per scenario: an error logged every frame must not
        // flood the result file. End() writes the totals.
        var line = condition.Split('\n')[0];
        if (line.Length > 300)
            line = line.Substring(0, 300);
        ErrLogTotal++;
        if (!ErrLogSeen.Add($"{type}: {line}") || ErrLogSeen.Count > MAX_ERRLOG_LINES)
            return;

        File.AppendAllText(RESULT_FILE, $"ERRLOG {Current?.TaskId ?? "-"} | {type}: {line}\n");
    }

    private static void OnPlayModeStateChanged(PlayModeStateChange state)
    {
        if (state == PlayModeStateChange.EnteredEditMode)
            SessionState.EraseString(KEY_PLAY_FOR);

        if (state == PlayModeStateChange.ExitingEditMode && !IsActive && AutoTestSwitch.Enabled)
            Debug.LogWarning("[AutoTest] Auto test đang BẬT (Tools > Auto Test > Enabled): code auto test sẽ chạy trong lần Play này.");
    }

    /// <summary>Phiên Editor mới mà công tắc còn bật hoặc còn bản sao lưu save: tắt công tắc, khôi phục save.</summary>
    private static void RecoverIfInterrupted()
    {
        if (IsActive || SessionState.GetBool(KEY_MANUAL, false))
            return;

        var hasBackup = File.Exists(BACKUP_MARK);
        if (!AutoTestSwitch.Enabled && !hasBackup)
            return;

        AutoTestSwitch.Enabled = false;
        var save = EditorApplication.isPlayingOrWillChangePlaymode ? "kept (Play mode)" : RestoreSave();
        Debug.LogWarning($"[AutoTest] Auto test còn bật từ phiên Editor trước (lần chạy có thể đã bị dừng giữa chừng): đã tắt, save={save}.");
    }

    // ---------- Save ----------

    private static void BackupSave()
    {
        // A backup left by an interrupted run still holds the real save: never overwrite it.
        if (File.Exists(BACKUP_MARK))
            return;

        if (Directory.Exists(BACKUP_DIR))
            Directory.Delete(BACKUP_DIR, true);
        Directory.CreateDirectory(BACKUP_DIR);
        foreach (var file in GetSaveFiles())
        {
            File.Copy(file, Path.Combine(BACKUP_DIR, Path.GetFileName(file)));
        }

        File.WriteAllText(BACKUP_MARK, Application.persistentDataPath);
    }

    private static void PrepareSave(bool isClean)
    {
        foreach (var file in GetSaveFiles())
        {
            File.Delete(file);
        }

        if (isClean || !Directory.Exists(BACKUP_DIR))
            return;

        Directory.CreateDirectory(Application.persistentDataPath);
        foreach (var file in Directory.GetFiles(BACKUP_DIR, SAVE_FILE_PATTERN))
        {
            File.Copy(file, Path.Combine(Application.persistentDataPath, Path.GetFileName(file)), true);
        }
    }

    private static string RestoreSave()
    {
        if (!File.Exists(BACKUP_MARK))
            return "none";

        try
        {
            PrepareSave(false);
            Directory.Delete(BACKUP_DIR, true);
            return "restored";
        }
        catch (Exception ex)
        {
            Debug.LogError($"[AutoTest] Cannot restore save from {BACKUP_DIR}: {ex.Message}");
            return "RESTORE-FAILED";
        }
    }

    private static string[] GetSaveFiles()
    {
        var dir = Application.persistentDataPath;
        return Directory.Exists(dir) ? Directory.GetFiles(dir, SAVE_FILE_PATTERN) : Array.Empty<string>();
    }

    // ---------- Helpers ----------

    private static void SetStartScene()
    {
        if (EditorSceneManager.playModeStartScene != null || EditorBuildSettings.scenes.Length == 0)
            return;

        var scene = AssetDatabase.LoadAssetAtPath<SceneAsset>(EditorBuildSettings.scenes[0].path);
        if (scene == null)
            return;

        EditorSceneManager.playModeStartScene = scene;
        SessionState.SetBool(KEY_START_SCENE, true);
    }

    private static void RestoreStartScene()
    {
        if (!SessionState.GetBool(KEY_START_SCENE, false))
            return;

        EditorSceneManager.playModeStartScene = null;
        SessionState.EraseBool(KEY_START_SCENE);
    }

    private static bool IsMatch(Type type, string taskId, string id)
    {
        return taskId == id || taskId.StartsWith(id + "-", StringComparison.Ordinal) || type.Name == id;
    }

    private static AutoTestScenario Create(Type type)
    {
        try
        {
            return (AutoTestScenario)Activator.CreateInstance(type);
        }
        catch (Exception ex)
        {
            Debug.LogWarning($"[AutoTest] Cannot create {type.Name}: {ex.Message}");
            return null;
        }
    }

    private static List<string> GetPending()
    {
        return SessionState.GetString(KEY_PENDING, "").Split(new[] { '|' }, StringSplitOptions.RemoveEmptyEntries).ToList();
    }

    private static void PopPending()
    {
        var pending = GetPending();
        if (pending.Count > 0)
            pending.RemoveAt(0);
        SessionState.SetString(KEY_PENDING, string.Join("|", pending));
    }

    private static void AddCount(string key, int value)
    {
        SessionState.SetInt(key, SessionState.GetInt(key, 0) + value);
    }
}
#endif
