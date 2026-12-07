# Writing a scenario

A scenario is one C# class per task (more when a task needs both Edit mode and Play mode, or a clean save and an
existing one). The framework (`Assets/_Project/Editor/AutoTest/Framework/`) finds every subclass of
`AutoTestScenario` and runs those whose `TaskId` matches the run.

File: `Assets/_Project/Editor/AutoTest/Scenarios/SPEC-<NNN>_<Feature>/Spec<NNN>T<NN><ShortName>Test.cs`, class name
= file name (e.g. `Spec001T04ClaimLogicTest`). The whole file is inside `#if UNITY_EDITOR`. Project code style
applies (Allman braces, `var`, block-bodied methods). Global namespace, like the rest of the project.

## Template

Feature names below (`DailyQuestEvent`, `IsUnlocked`, `ClaimButton`) are only an example: use the real API,
screen and object names of the feature being tested.

```csharp
#if UNITY_EDITOR
using System.Collections;

// SPEC-001-T04 – <tên task>: tiêu chí #1, #2, #4 (task) · Spec #3 (spec mục 12).
public class Spec001T04ClaimLogicTest : AutoTestScenario
{
    public override string TaskId => "SPEC-001-T04";

    public override IEnumerator Run(AutoTestContext ctx)
    {
        // Arrange: put the game in the state the criterion starts from (public API, cheats, save data).
        GameServices.Data.Level = 12;
        yield return ctx.Wait(0.2f);

        // Act + assert: one Check per criterion, labelled with its number.
        var quest = GameServices.Event.GetEvent<DailyQuestEvent>();
        ctx.CheckEqual("#1 Mở khóa ở level 12", true, quest.IsUnlocked);

        GameServices.UI.Show<DailyQuestUI>();
        yield return ctx.WaitUntil(() => GameServices.UI.IsUIDisplayed<DailyQuestUI>(), 5f, "DailyQuestUI hiện");
        yield return ctx.Screenshot("daily_quest_open");
        ctx.Check("#2 Nút Claim khóa khi chưa đủ điểm", ctx.Find<UnityEngine.UI.Button>("ClaimButton")?.interactable == false);
    }
}
#endif
```

## Base class options (`AutoTestScenario`)

| Member | Default | Use |
|---|---|---|
| `TaskId` | (required) | `"SPEC-<NNN>-T<NN>"`: the task the checks belong to |
| `IsPlayMode` | `true` | `false` for checks that need no running game: config assets, numbers vs the spec, prefab structure |
| `IsCleanSave` | `true` | `false` to start from a copy of the machine's current save instead of a new player |
| `IsWaitGameReady` | `true` | `false` only to test the loading flow itself |
| `TimeoutSeconds` | `120` | raise for long flows; the scenario is aborted (FAIL) past it |

Each Play mode scenario gets its own Play session: entered from the first Build Settings scene, with the save
prepared as above, and left at the end. Order inside a run: Edit mode scenarios first, then by task id.

## Context (`AutoTestContext ctx`)

| Member | Does |
|---|---|
| `Check(criterion, bool, detail)` | records PASS/FAIL; returns the bool |
| `CheckEqual(criterion, expected, actual)` | same, detail = expected/actual |
| `Log(message)` | INFO line (state worth knowing when reading a failure) |
| `Abort(reason)` | FAIL + stop the scenario |
| `yield return ctx.Wait(seconds)` | real-time wait (Play mode keeps running) |
| `yield return ctx.WaitUntil(() => cond, timeout, what)` | waits; on timeout FAIL "timeout: what" and stop |
| `yield return ctx.WaitForGame()` | GameScene active + every bootstrap ready (done automatically before `Run`) |
| `ctx.Find<T>(name)` | active component by GameObject name (scene + DontDestroyOnLoad), or null |
| `ctx.GetText(name)` | text of a TMP_Text by GameObject name, or null |
| `ctx.Click(name)` | clicks an active, interactable Button through the EventSystem like a player; missing / not interactable → FAIL + stop (`isAbortOnFail: false` to only log) |
| `yield return ctx.Screenshot(name)` | Game view → `Library/AutoTest/Shots/<task>_<n>_<name>.png` (SHOT line) |
| `ctx.GetProbe(key)` | last value game code sent with `AutoTestSwitch.Probe(key, value)` |

Yield only `null`, an `IEnumerator` (the ctx waits, or your own helper methods) or nothing else: Unity yield
instructions (`WaitForSeconds`) are not understood by the runner and only skip one frame.

## Criterion labels

Every `Check` label starts with the criterion number so results map back to the task file:
- `#<n> …` = the n-th item of the task's "Tiêu chí hoàn thành" (1-based, counting every `- [ ]`/`- [x]` line);
- `Spec #<n> …` = the n-th acceptance criterion of spec mục 12.
One criterion may take several Checks (same label prefix): it passes only if all of them pass.

## Rules

- Read the game through what already exists: `GameServices.*` / `SdkServices.*`, public API of the feature, save
  data (`GameServices.Data.*`), the feature's cheats, UI state (`GameServices.UI.IsUIDisplayed<T>()`, `GetUI<T>()`).
  `Find*` and `GetComponent` are allowed in scenario code (Editor only), never in game code.
- Drive time-based features through their cheats or time API, never by waiting real hours.
- Do not call SDK APIs (ads, IAP, Firebase) for real: in the Editor they are stubs. A criterion that needs a real
  ad or purchase stays manual, or is tested through the success callback path the feature exposes.
- **Probe** (only when a value cannot be read from any public API): one line in game code,
  ```csharp
  #if UNITY_EDITOR
          if (AutoTestSwitch.Enabled) AutoTestSwitch.Probe("DailyQuest.PointsAdded", amount.ToString()); // AutoTest probe
  #endif
  ```
  Never change game logic to make a test pass, never add anything outside `#if UNITY_EDITOR`.
- A scenario never touches the real save: the runner backs it up before the run and restores it after.
