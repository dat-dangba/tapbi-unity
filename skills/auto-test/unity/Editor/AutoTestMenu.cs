#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;

// Managed by the tapbi-unity auto-test skill: overwritten on the next install, do not edit by hand.
public static class AutoTestMenu
{
    private const string MENU_ENABLED = "Tools/Auto Test/Enabled";

    [MenuItem(MENU_ENABLED, false, 1)]
    private static void ToggleEnabled()
    {
        AutoTestRunner.SetManual(!AutoTestSwitch.Enabled);
    }

    [MenuItem(MENU_ENABLED, true)]
    private static bool ToggleEnabledValidate()
    {
        Menu.SetChecked(MENU_ENABLED, AutoTestSwitch.Enabled);
        return !AutoTestRunner.IsActive;
    }

    [MenuItem("Tools/Auto Test/Stop Run", false, 2)]
    private static void StopRun()
    {
        Debug.Log("[AutoTest] " + AutoTestRunner.Stop());
    }

    [MenuItem("Tools/Auto Test/Show Results", false, 3)]
    private static void ShowResults()
    {
        EditorUtility.RevealInFinder(AutoTestRunner.RESULT_FILE);
    }
}
#endif
