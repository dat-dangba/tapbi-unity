#if UNITY_EDITOR
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using Metal;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using Object = UnityEngine.Object;

// Managed by the tapbi-unity auto-test skill: overwritten on the next install, do not edit by hand.
/// <summary>
/// Công cụ cho một kịch bản: ghi kết quả (Check), chờ (Wait / WaitUntil / WaitForGame), thao tác UI (Click),
/// đọc UI (Find / GetText), chụp Game view (Screenshot), đọc probe. Mọi kết quả ghi vào Library/AutoTest/result.txt.
/// </summary>
public class AutoTestContext : System.IDisposable
{
    private const string GAME_SCENE = "GameScene";

    private readonly string _taskId;
    private readonly Dictionary<string, string> _probes = new();
    private int _shotIndex;

    public int PassCount { get; private set; }
    public int FailCount { get; private set; }
    public bool IsAborted { get; private set; }

    public AutoTestContext(string taskId)
    {
        _taskId = taskId;
        AutoTestSwitch.OnProbe += OnProbe;
    }

    public void Dispose()
    {
        AutoTestSwitch.OnProbe -= OnProbe;
    }

    // ---------- Kết quả ----------

    /// <summary>Ghi một tiêu chí. criterion bắt đầu bằng số tiêu chí của task ("#2 ...") hoặc của spec ("Spec #5 ...").</summary>
    public bool Check(string criterion, bool isOk, string detail = "")
    {
        if (isOk)
            PassCount++;
        else
            FailCount++;

        AutoTestRunner.Write($"{(isOk ? "PASS" : "FAIL")} {_taskId} | {criterion} | {detail}");
        return isOk;
    }

    public bool CheckEqual<T>(string criterion, T expected, T actual)
    {
        var isOk = EqualityComparer<T>.Default.Equals(expected, actual);
        return Check(criterion, isOk, $"expected={expected} actual={actual}");
    }

    public void Log(string message)
    {
        AutoTestRunner.Write($"INFO {_taskId} | {message}");
    }

    /// <summary>Ghi FAIL và dừng kịch bản (runner dừng ở bước kế tiếp).</summary>
    public void Abort(string reason)
    {
        Check(reason, false, "aborted");
        IsAborted = true;
    }

    // ---------- Chờ ----------

    public IEnumerator Wait(float seconds)
    {
        var end = EditorApplication.timeSinceStartup + seconds;
        while (EditorApplication.timeSinceStartup < end)
        {
            yield return null;
        }
    }

    /// <summary>Chờ tới khi condition đúng; quá timeout thì Abort với mô tả what.</summary>
    public IEnumerator WaitUntil(Func<bool> condition, float timeout, string what)
    {
        var end = EditorApplication.timeSinceStartup + timeout;
        while (!Evaluate(condition))
        {
            if (EditorApplication.timeSinceStartup > end)
            {
                Abort($"timeout {timeout}s: {what}");
                yield break;
            }

            yield return null;
        }
    }

    /// <summary>Chờ GameScene là scene active, mọi bootstrap Ready và UIManager đã đăng ký.</summary>
    public IEnumerator WaitForGame(float timeout = 60f)
    {
        var end = EditorApplication.timeSinceStartup + timeout;
        while (!Evaluate(IsGameReady))
        {
            if (EditorApplication.timeSinceStartup > end)
            {
                Abort($"timeout {timeout}s: GameScene + services ready ({DescribeGame()})");
                yield break;
            }

            yield return null;
        }

        yield return Wait(0.5f);
    }

    // ---------- UI ----------

    /// <summary>Component active đầu tiên có tên GameObject = name (kể cả trong DontDestroyOnLoad), hoặc null.</summary>
    public T Find<T>(string name) where T : Component
    {
        var items = Object.FindObjectsByType<T>(FindObjectsInactive.Exclude, FindObjectsSortMode.None);
        foreach (var item in items)
        {
            if (item.gameObject.name == name)
                return item;
        }

        return null;
    }

    public string GetText(string name)
    {
        var text = Find<TMP_Text>(name);
        return text != null ? text.text : null;
    }

    /// <summary>Bấm Button theo tên GameObject (qua EventSystem như người chơi). Không thấy / không bấm được → Abort.</summary>
    public bool Click(string name, bool isAbortOnFail = true)
    {
        var button = Find<Button>(name);
        var reason = button == null ? "không thấy Button active" : !button.IsInteractable() ? "Button không interactable" : null;
        if (reason != null)
        {
            if (isAbortOnFail)
                Abort($"click {name}: {reason}");
            else
                Log($"click {name}: {reason}");
            return false;
        }

        if (EventSystem.current != null)
            ExecuteEvents.Execute(button.gameObject, new PointerEventData(EventSystem.current), ExecuteEvents.pointerClickHandler);
        else
            button.onClick.Invoke();

        Log($"click {name}");
        return true;
    }

    /// <summary>Chụp Game view vào Library/AutoTest/Shots (Game view phải đang mở).</summary>
    public IEnumerator Screenshot(string name)
    {
        Directory.CreateDirectory(AutoTestRunner.SHOT_DIR);
        _shotIndex++;
        var path = Path.GetFullPath($"{AutoTestRunner.SHOT_DIR}/{_taskId}_{_shotIndex:00}_{name}.png");
        ScreenCapture.CaptureScreenshot(path);
        var end = EditorApplication.timeSinceStartup + 3;
        while (!File.Exists(path) && EditorApplication.timeSinceStartup < end)
        {
            yield return null;
        }

        AutoTestRunner.Write(File.Exists(path) ? $"SHOT {_taskId} | {path}" : $"INFO {_taskId} | screenshot {name} không chụp được (Game view đang đóng?)");
    }

    // ---------- Probe ----------

    /// <summary>Giá trị cuối cùng code game gửi qua AutoTestSwitch.Probe(key, ...), hoặc null.</summary>
    public string GetProbe(string key)
    {
        return _probes.TryGetValue(key, out var value) ? value : null;
    }

    private void OnProbe(string key, string value)
    {
        _probes[key] = value;
    }

    private static bool IsGameReady()
    {
        if (SceneManager.GetActiveScene().name != GAME_SCENE)
            return false;

        if (ServiceLocator.Game == null || !ServiceLocator.Game.IsRegistered<UIManager>())
            return false;

        foreach (var bootstrap in Object.FindObjectsByType<BaseBootstrap>(FindObjectsSortMode.None))
        {
            if (!bootstrap.IsReady)
                return false;
        }

        return true;
    }

    private static string DescribeGame()
    {
        var text = $"activeScene={SceneManager.GetActiveScene().name} uiRegistered=";
        try
        {
            text += ServiceLocator.Game != null && ServiceLocator.Game.IsRegistered<UIManager>();
        }
        catch (Exception ex)
        {
            text += ex.GetType().Name;
        }

        foreach (var bootstrap in Object.FindObjectsByType<BaseBootstrap>(FindObjectsSortMode.None))
        {
            text += $" {bootstrap.GetType().Name}({bootstrap.gameObject.scene.name}).IsReady={bootstrap.IsReady}";
        }

        return text;
    }

    private static bool Evaluate(Func<bool> condition)
    {
        try
        {
            return condition();
        }
        catch (Exception)
        {
            return false;
        }
    }
}
#endif
