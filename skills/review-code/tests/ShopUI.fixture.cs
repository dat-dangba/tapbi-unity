using System.Linq;
using DG.Tweening;
using Metal.Ads;
using UnityEditor;
using UnityEngine;

public class ShopUI : BaseUI
{
    public int price;
    [SerializeField] private RectTransform _icon;
    private Tween _pulse;

    protected override void OnEnable()
    {
        base.OnEnable();
        GameServices.Currency.OnCoinChanged += OnCoinChanged;
        GameServices.Lives.OnLivesChanged += () => Refresh();
        _pulse = _icon.DOScale(1.1f, 0.3f).SetLoops(-1, LoopType.Yoyo);
        _Container.DOScale(1f, 0.2f);
        var cam = Camera.main;
        var label = "Price: " + price; // fine outside hot path
    }

    private void Update()
    {
        var items = FindObjectsByType<BaseButton>(FindObjectsSortMode.None).Where(b => b.isActiveAndEnabled).ToList();
        var text = $"{items.Count} items";
        GetComponent<RectTransform>();
    }

    private void OnCoinChanged(int value)
    {
        SdkServices.Ads.ShowRewarded();
        PlayerPrefs.SetInt("x", value);
        EditorPrefs.SetBool("y", true);
        this.Refresh();
    }

    private async void Refresh()
    {
        MaxSdk.ShowInterstitial("id");
    }
}

#if UNITY_EDITOR
public static class ShopDebug
{
    public static void Dump() { EditorApplication.isPlaying = true; }
}
#endif

#if HAS_METAL_ADS
public class AdsOk : BaseMonoBehaviour { void Show() { SdkServices.Ads.ShowRewarded(); } }
#endif
