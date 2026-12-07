#if UNITY_EDITOR
using System.Collections;

// Managed by the tapbi-unity auto-test skill: overwritten on the next install, do not edit by hand.
/// <summary>
/// Một kịch bản auto test cho một task. AutoTestRunner tìm mọi lớp con, chạy theo TaskId.
/// </summary>
public abstract class AutoTestScenario
{
    /// <summary>Task được kiểm, ví dụ "SPEC-001-T04" (nhiều kịch bản có thể chung một task).</summary>
    public abstract string TaskId { get; }

    /// <summary>true: chạy trong Play mode (vào từ scene đầu Build Settings), false: chạy trong Edit mode.</summary>
    public virtual bool IsPlayMode => true;

    /// <summary>true: chạy với save trống (người chơi mới); false: với bản sao save hiện tại của máy.</summary>
    public virtual bool IsCleanSave => true;

    /// <summary>true: chờ GameScene và mọi service sẵn sàng trước khi gọi Run.</summary>
    public virtual bool IsWaitGameReady => true;

    public virtual float TimeoutSeconds => 120f;

    public abstract IEnumerator Run(AutoTestContext ctx);
}
#endif
