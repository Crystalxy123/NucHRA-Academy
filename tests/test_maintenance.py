"""Exercise a complete offline edit in a disposable copy of the library."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Maintenance(unittest.TestCase):
    def test_scan_review_sync_and_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for folder in ["scripts","metadata","assets","subtitles"]:
                shutil.copytree(ROOT/folder,work/folder)
            for name in ["CITATION.cff","CONTRIBUTING.md","CHANGELOG.md","DISCLAIMER.md"]:
                shutil.copyfile(ROOT/name,work/name)
            cli = [sys.executable,"scripts/academy.py"]

            def run(*args, ok=True):
                result=subprocess.run(cli+list(args), cwd=work, capture_output=True, text=True)
                self.assertEqual(result.returncode==0, ok, result.stdout+result.stderr)
                return result.stdout

            inbox=work/"inbox"/"02_IDHEAS-G_General-Methodology"
            inbox.mkdir(parents=True)
            clip=inbox/"sample.mp4"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=s=320x240:d=3",
                            "-f","lavfi","-i","anullsrc=r=44100:cl=mono","-shortest",
                            "-c:v","mpeg4","-c:a","aac",clip],check=True)
            shutil.copyfile(clip,inbox/"duplicate.mp4")
            for name in ("sample","duplicate"):
                (inbox/(name+".zh-CN.vtt")).write_text("WEBVTT\n\n00:00:00.000 --> 00:00:01.000\n测试\n")
            self.assertIn("Duplicate",run("scan","inbox","--dry-run"))
            sheet=work/"build/review.json"
            self.assertFalse(sheet.exists())
            run("scan","inbox")
            rows=json.loads(sheet.read_text())
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]["course"],"02")
            self.assertEqual(rows[0]["source"],"n2198")
            self.assertIn("0 eligible",run("sync"))
            rows[0].update(approved=True,slug="Test-Lesson",title_en="Test",title_zh="测试",
                           summary_en="Example",summary_zh="示例")
            sheet.write_text(json.dumps(rows))
            before=(work/"metadata/lessons.json").read_bytes()
            run("sync","--dry-run")
            self.assertEqual(before,(work/"metadata/lessons.json").read_bytes())
            run("sync")
            run("check")
            self.assertIn("0 eligible",run("sync"))
            self.assertEqual(len(list((work/"build/videos").glob("*.mp4"))),1)
            self.assertEqual(clip.read_bytes(),next((work/"build/videos").glob("*.mp4")).read_bytes())
            self.assertIn("Duplicate",run("scan","inbox","--dry-run"))
            sub=next((work/"subtitles").glob("*_Test-Lesson.zh-CN.vtt"))
            sub.write_text("WEBVTT\n\n00:00:01.000 --> 00:10:00.000\n测试\n")
            run("check",ok=False)


if __name__=="__main__":
    unittest.main()
