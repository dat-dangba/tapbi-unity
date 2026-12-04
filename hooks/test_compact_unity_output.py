"""Tests for compact_unity_output.py. Run: python3 -I -B hooks/test_compact_unity_output.py"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compact_unity_output as c  # noqa: E402

CODE = ("using UnityEngine;\r\nusing UnityEditor;\r\n\r\nnamespace Unity.AI.Assistant.Agent.Dynamic.Extension.Editor\r\n{"
        "\r\n    internal class CommandScript : IRunCommand\r\n    {\r\n        public void Execute(ExecutionResult result)"
        "\r\n        {\r\n            result.Log(DatdbUI.UIBuilder.Build(\"/tmp/build_X/spec.json\"));\r\n        }\r\n    }\r\n}")
REPORT = {"ok": True, "prefab": "Assets/_Project/Prefabs/UI/XUI.prefab", "errors": [], "warnings": ["w1"],
          "texts": [{"path": "Container/TitleText", "design": 69.23300170898438, "rect": [299.63763427734377, 475.7290344238281, 482.0, 99.0]}]}


def answer(logs, compiled=True, executed=True):
    return json.dumps({"success": executed, "message": "Command executed successfully.",
                       "data": {"isCompilationSuccessful": compiled, "isExecutionSuccessful": executed, "executionId": 1,
                                "compilationLogs": "" if compiled else "- Error Error CS0103: The name 'DatdbUI' does not exist (Line: 10)\n",
                                "executionLogs": logs, "localFixedCode": CODE, "result": "Command executed successfully."}})


class CompactTests(unittest.TestCase):
    def test_json_report_one_line_rounded(self):
        out = c.compact(answer("[Log] " + json.dumps(REPORT, indent=4)))
        self.assertTrue(out.startswith("OK\n{"))
        self.assertNotIn("localFixedCode", out)
        self.assertIn('"design":69.2', out)
        self.assertIn("[299.6,475.7,482.0,99.0]", out)
        self.assertEqual(json.loads(out[3:])["prefab"], REPORT["prefab"])

    def test_plain_log(self):
        out = c.compact(answer("[Log] OK RoundedMplus1c-Black -> Assets/_Project/Fonts/A SDF.asset\nOK B"))
        self.assertEqual(out, "OK\nOK RoundedMplus1c-Black -> Assets/_Project/Fonts/A SDF.asset\nOK B")

    def test_several_entries_keep_prefixes(self):
        logs = "[Log] a\n[Warning] b"
        self.assertEqual(c.compact(answer(logs)), "OK\n" + logs)

    def test_compile_error(self):
        out = c.compact("<error>" + answer("", compiled=False, executed=False) + "</error>")
        self.assertEqual(out, "COMPILATION_FAILED\n- Error Error CS0103: The name 'DatdbUI' does not exist (Line: 10)")

    def test_execution_error(self):
        out = c.compact(answer("[Error] boom", executed=False))
        self.assertTrue(out.startswith("EXECUTION_FAILED\n[Error] boom"))

    def test_unknown_text_left_alone(self):
        self.assertIsNone(c.compact("hello"))
        self.assertIsNone(c.compact(json.dumps({"success": True, "data": {"logs": []}})))

    def test_shapes(self):
        a = answer("[Log] x")
        self.assertEqual(c.rewrite(a), "OK\nx")
        self.assertEqual(c.rewrite([{"type": "text", "text": a}]), [{"type": "text", "text": "OK\nx"}])
        self.assertEqual(c.rewrite({"content": [{"type": "text", "text": a}], "isError": False}),
                         {"content": [{"type": "text", "text": "OK\nx"}], "isError": False})
        self.assertIsNone(c.rewrite([{"type": "text", "text": a}, {"type": "text", "text": a}]))
        self.assertIsNone(c.rewrite(42))

    def test_hook_process(self):
        inp = {"hook_event_name": "PostToolUse", "tool_name": "mcp__unity-mcp__Unity_RunCommand",
               "tool_response": [{"type": "text", "text": answer("[Log] " + json.dumps(REPORT, indent=4))}]}
        p = subprocess.run(["bash", os.path.join(HERE, "compact-unity-output.sh")], input=json.dumps(inp),
                           capture_output=True, text=True, check=True)
        out = json.loads(p.stdout)["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "PostToolUse")
        new = out["updatedMCPToolOutput"][0]["text"]
        old = inp["tool_response"][0]["text"]
        print("\nBuild answer: %d -> %d chars" % (len(old), len(new)))
        self.assertLess(len(new), len(old) // 2)

    def test_hook_silent_on_other_output(self):
        p = subprocess.run(["bash", os.path.join(HERE, "compact-unity-output.sh")],
                           input=json.dumps({"tool_response": "plain"}), capture_output=True, text=True, check=True)
        self.assertEqual(p.stdout, "")


if __name__ == "__main__":
    unittest.main()
