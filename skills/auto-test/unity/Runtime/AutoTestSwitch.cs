#if UNITY_EDITOR
using System;
using UnityEditor;
using UnityEngine;

// Managed by the tapbi-unity auto-test skill: overwritten on the next install, do not edit by hand.
/// <summary>
/// Công tắc auto test, chỉ có trong Editor (EditorPrefs, theo máy + project, không nằm trong project).
/// /auto-test bật khi chạy và tắt khi xong; khi tắt, mọi code auto test không làm gì.
/// Hook trong code game (chỉ khi không có cách đọc từ public API):
/// #if UNITY_EDITOR
///     if (AutoTestSwitch.Enabled) AutoTestSwitch.Probe("Feature.Key", value.ToString()); // AutoTest probe
/// #endif
/// </summary>
public static class AutoTestSwitch
{
    private static readonly string Key = "AutoTest.Enabled." + Application.dataPath;

    public static event Action<string, string> OnProbe;

    public static bool Enabled
    {
        get => EditorPrefs.GetBool(Key, false);
        set => EditorPrefs.SetBool(Key, value);
    }

    public static void Probe(string key, string value)
    {
        if (!Enabled)
            return;

        OnProbe?.Invoke(key, value);
    }
}
#endif
