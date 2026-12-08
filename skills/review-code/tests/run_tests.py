"""Tests for scan.py. Run: python3 -I -B skills/review-code/tests/run_tests.py

Builds a throwaway Unity-like project with git (fixture ShopUI.fixture.cs has one or more violations of every
rule), scans its uncommitted changes and checks the rules found, and what must NOT be reported.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCAN = os.path.join(HERE, "..", "scripts", "scan.py")

DATA_OLD = """using System;
using Metal.BaseGame;
using UnityEngine;

[Serializable]
public partial class ShopData
{
    [SerializeField] private SaveValue<int> _gems = new(0);
    [SerializeField] private SaveValue<long> _lastBuy = new();
}
"""
DATA_NEW = DATA_OLD.replace("_gems", "_gemCount").replace("new();\n}", "new();\n    public int Bonus => 5;\n}")
PLAIN = """using UnityEngine;
namespace Game.Shop
{
    public class Plain : MonoBehaviour
    {
    }
}
"""
POCO = """using System;

[Serializable]
public class ShopConfigData
{
    public int Price = 10;
}
"""


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class ScanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.mkdtemp()
        r = cls.root
        git = lambda *a: subprocess.run(["git", *a], cwd=r, check=True, capture_output=True)
        git("init", "-q")
        git("config", "user.email", "t@t")
        git("config", "user.name", "t")
        data = "Assets/_Project/Scripts/Managers/Game/SaveManager/Data/ShopData.cs"
        write(r, data, DATA_OLD)
        write(r, "Assets/_Project/Scripts/Managers/Game/SaveManager/SaveManager.cs",
              "public class SaveManager\n{\n    private const int VERSION = 0;\n}\n")
        write(r, "Assets/_Project/Scripts/UI/Shop/ShopUI.cs", "public class ShopUI : BaseUI\n{\n}\n")
        git("add", "-A")
        git("commit", "-qm", "init")
        write(r, data, DATA_NEW)
        shutil.copy(os.path.join(HERE, "ShopUI.fixture.cs"), os.path.join(r, "Assets/_Project/Scripts/UI/Shop/ShopUI.cs"))
        write(r, "Assets/_Project/Scripts/UI/Shop/Plain.cs", PLAIN)
        write(r, "Assets/_Project/Scripts/UI/Shop/ShopConfigData.cs", POCO)
        p = subprocess.run([sys.executable, "-I", "-B", SCAN, "--git"], cwd=r, capture_output=True, text=True)
        cls.out = p.stdout
        cls.rows = [l.split(" ", 3) for l in p.stdout.splitlines() if l.split(" ")[0] in ("error", "warn", "nit")]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def found(self, rule, line=None):
        return [x for x in self.rows if x[1] == rule and (line is None or x[2].endswith(f":{line}"))]

    def test_every_rule_found(self):
        for sev, rule in [("error", "SAVE_RENAME"), ("error", "MONO"), ("error", "EDITOR_API"),
                          ("error", "TWEEN_CONTAINER"), ("error", "FIND"), ("error", "ALLOC"),
                          ("error", "GET_COMPONENT"), ("error", "PLAYERPREFS"), ("error", "SDK_DIRECT"),
                          ("warn", "METAL_IF"), ("warn", "SAVE_DATA"), ("warn", "NAMESPACE"), ("warn", "PUBLIC_FIELD"),
                          ("warn", "TWEEN_KILL"), ("warn", "EVENT_UNSUB"), ("warn", "EVENT_LAMBDA"),
                          ("warn", "TWEEN_LINK"), ("warn", "ASYNC_VOID"), ("nit", "THIS")]:
            hits = self.found(rule)
            self.assertTrue(hits, f"{rule} not reported\n{self.out}")
            self.assertTrue(any(h[0] == sev for h in hits), f"{rule} not {sev}")

    def test_hot_path_is_error_cold_is_warn(self):
        self.assertEqual(self.found("FIND", 20)[0][0], "warn")   # Camera.main in OnEnable
        self.assertEqual(self.found("FIND", 26)[0][0], "error")  # FindObjectsByType in Update

    def test_not_reported(self):
        shop = "Assets/_Project/Scripts/UI/Shop/ShopUI.cs"
        # string concat outside a hot path, code inside #if UNITY_EDITOR / #if HAS_METAL_ADS, a [Serializable] POCO
        self.assertFalse(self.found("ALLOC", 21))
        self.assertFalse([x for x in self.rows if x[2].startswith(shop + ":") and int(x[2].split(":")[1]) > 43])
        self.assertFalse([x for x in self.rows if "ShopConfigData" in x[2]])
        self.assertIn("SAVE_CHECK=done", self.out)


if __name__ == "__main__":
    unittest.main()
