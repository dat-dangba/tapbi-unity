# Review checklist

What `scripts/scan.py` cannot judge. Read the changed code (the hunks, plus enough around them to understand
them) against each group that applies. The project's own guidelines (CLAUDE.md and the files it loads) are the
source of truth: where they differ from this list, follow them.

Severity: **error** = breaks the build, loses player data, gives a reward wrongly, crashes, or leaks every frame;
**warn** = breaks a project rule or will cause a bug later; **nit** = style.

## Correctness (always)

- Null / missing service: a facade used before its bootstrap is ready (BootstrapScene services using GameScene
  services in `Initialize`).
- Off-by-one and units: seconds vs minutes, level index vs `Level + 1`, inclusive / exclusive limits.
- State changed in two places, or read before it is set; a flag never reset.
- An `async` method without try/catch, a coroutine not stopped in `OnDisable`.
- Logic that contradicts the task / spec the change belongs to (when one is named).

## Architecture

- New class: inherits the Metal base that fits (`BaseMonoBehaviour`, `BaseUI`, `BaseButton`, `BaseText`,
  `BaseSpawner`, `Base<Xxx>Manager`) instead of re-implementing it; checked existing managers first.
- Services reached only through `GameServices.*` / `SdkServices.*`; no singletons, no mutable statics.
- New service: right bootstrap (SDK → SdkBootstrap; save / network / audio needed while loading →
  BootstrapScene GameBootstrap; gameplay / meta / UI → GameScene GameBootstrap) and a facade property.
- Screens opened with `GameServices.UI.Show<T>()`, never placed in scenes; prefab name == class name.
- One public type per file, file name == type name, no namespace, folders as the guidelines say.
- Serialized references wired with AutoReference attributes; asset fields with `[FindInAssets, Path("…")]`
  (full path with extension).

## Save data

- New feature data: own `[Serializable] partial class <Feature>Data`, registered in `DataSave`; fields
  `[SerializeField] private SaveValue<T>` / `SaveList<T>` with a default; no hand-written properties; logic in the
  manager, not in the data class.
- Renamed / removed / retyped saved field or class → `SaveManager.VERSION` + `Migrate` (error otherwise).
- Changing a value through `GameServices.Data…` (marks dirty); no manual save calls, no PlayerPrefs.

## SDK, ads, IAP, analytics

- Rewarded ad: the reward is given only in the success callback; not-ready and no-internet
  (`GameServices.Internet`) handled with feedback to the player. (error if the reward is given elsewhere)
- IAP: items granted only on purchase success; restore handled where the feature needs it.
- Core code compiles without `Scripts/Managers/Sdk/` and `Scripts/UI/_Common/`: it reaches SDKs through `partial`
  hooks implemented in `Managers/Sdk/`, module code there inside `#if HAS_METAL_*` (scan reports candidates as
  METAL_IF; `UI/_Common/` is exempt).
- Ads / IAP buttons and banner screens inherit the `UI/_Common/` bases instead of calling `SdkServices.Ads` / `IAP`.
- New ad placement: constant in `AdPlacement` + config field in `RemoteConfigData` (without it the ad never shows).
- `BaseBuildConfig` subclasses: public snake_case fields are expected (field name = config key); a renamed field
  needs its `GameConfig.GetConfig` readers updated; no secrets.
- Analytics events carry `LevelId = GameServices.Data.Level + 1`, `LevelAttempt`, `LevelProgress` when available.
- No keys, tokens, ad unit ids or receipts hard-coded or logged.
- Remote Config values read with a safe default.

## Performance (mobile, low/mid-end)

- Nothing allocating in `Update` / `Tick` (scan finds the obvious ones; also boxing, `foreach` over interfaces,
  closures capturing locals, `GetComponent` through helpers).
- Frequent spawns pooled with `BaseSpawner`.
- Events over polling; every `+=` has its `-=` (OnDisable / OnDestroy).
- UI: Raycast Target off on non-interactive graphics, no Layout Group on content that changes every frame,
  TMP only, static and dynamic content on separate canvases.

## DOTween

- `.SetLink(gameObject)` on scene-object tweens; `Tween` / `Sequence` fields killed before restarting and in
  `OnDisable`; repeated animations built once (`SetAutoKill(false).Pause()` + `Restart()`).
- Explicit ease; `.SetUpdate(true)` for UI shown while the game is paused; follow-up logic in `OnComplete`.
- Free version only: no `DOTweenAnimation`, no TMP shortcuts (`DOTween.To` / `DOVirtual` instead).
- `BaseUI._Container` is never tweened (BaseUI animates it).

## Editor-only and test code

- Anything using `UnityEditor` in a runtime folder inside `#if UNITY_EDITOR` (build breaks otherwise).
- Auto test probes: `#if UNITY_EDITOR` + `if (AutoTestSwitch.Enabled)`, no logic change.

## Style (nit unless it hides a bug)

`var`, Allman braces, no `this.`, `_camelCase` private fields, `_PascalCase` protected fields, `ALL_CAPS`
constants, `OnXxx` events, `//todo:` placeholders, no unused usings or variables, expression-bodied properties.
Do not report style the `.editorconfig` formatter fixes on its own when the user only asked for bugs.
