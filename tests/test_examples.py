"""Run from the repository root with python -m unittest discover -s tests."""
import json
from pathlib import Path
import re
import sys
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_deck import speaker_cue


class PublicExamples(unittest.TestCase):
    def test_example_coverage(self):
        kinds, figures = set(), set()
        for folder in ("course", "defense"):
            src = ROOT / "examples" / folder / "outline.json"
            data = json.loads(src.read_text(encoding="utf-8"))
            self.assertEqual(len(data["slides"]), 9)
            cues = set()
            for slide in data["slides"]:
                kinds.add(slide["kind"])
                cue = slide["note"].strip()
                self.assertTrue(cue)
                self.assertNotIn(cue, cues)
                cues.add(cue)
                if "section" in slide:
                    self.assertRegex(slide["section"], r"^[1-9]\d?(?:\.\d{1,2}){0,2}$")
                    self.assertLessEqual(int(slide["section"].split(".")[0]), len(data["chapters"]))
            for ref in re.findall(r'"image"\s*:\s*"([^"]+)"', src.read_text(encoding="utf-8")):
                image = (src.parent / ref).resolve()
                self.assertEqual(image.parent, ROOT / "examples" / "diagrams")
                self.assertTrue(image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
                figures.add(image)
        self.assertEqual(len(kinds), 16)
        self.assertEqual(len(figures), 18)
        self.assertEqual(figures, set((ROOT / "examples" / "diagrams").glob("*.png")))

    def test_negative_values_and_source_boundary(self):
        notes = ET.fromstring("""
        <n xmlns="urn:test"><sp><ph type="body"/>
        <p><t>-10 ℃ 是本次测试的下限。</t></p>
        <p><t>Sources:</t></p><p><t>表 1</t></p>
        </sp></n>""")
        self.assertEqual(speaker_cue(notes), "-10 ℃ 是本次测试的下限。")


if __name__ == "__main__":
    unittest.main()
