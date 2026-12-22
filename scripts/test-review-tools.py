"""Smoke-test both offline review builders with disposable local media."""
import ast
import base64
from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SKILLS = Path(__file__).resolve().parents[1] / 'skills'
LABEL = "Track A & B </script> 🎵"


def render(*args):
    subprocess.run(
        ['ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', *args],
        stdin=subprocess.DEVNULL,
        timeout=120,
        check=True,
    )


class Players(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='review tools ')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def build(self, skill, *args, reject=False):
        command = [sys.executable, SKILLS / skill / 'scripts/build.py', '--title', LABEL, *args]
        p = subprocess.run(
            command,
            cwd=self.root,
            stdin=subprocess.DEVNULL,
            timeout=120,
            text=True,
            capture_output=True,
        )
        self.assertEqual(p.returncode, 2 if reject else 0, p.stderr)
        if reject:
            self.assertNotIn('Traceback', p.stderr)

    def page(self, folder):
        text = (self.root / folder / 'Compare.html').read_text(encoding='utf-8')
        self.assertNotIn(str(self.root), text)
        self.assertNotIn(LABEL, text)
        return text

    def test_mastering_room(self):
        for name, level, length in [('mix', '0.5', 2), ('candidate', '1', 2), ('short', '1', 1)]:
            render('-i', f'sine=frequency=330:sample_rate=48000:duration={length}',
                   '-af', f'volume={level}', '-ac', '2', self.root / f'{name}.wav')
        args = ['mastering-room', '--original', 'mix.wav', '--master', 'candidate.wav']
        self.build(*args, '--section', '0=Intro', '--section', '1=' + LABEL, '--output', 'audio')
        data = json.loads((self.root / 'audio/measurements.json').read_text())
        self.assertEqual(data['sections'][-1]['label'], LABEL)
        self.assertEqual(data['original']['gain_db'], 0)
        self.assertAlmostEqual(data['master']['gain_db'], -6.02, delta=.12)
        self.assertAlmostEqual(data['original']['matched_lufs'], data['master']['matched_lufs'], delta=.1)
        payloads = re.findall(r"'(ZkxhQ[A-Za-z0-9+/=]+)'", self.page('audio'))
        self.assertEqual(len(payloads), 2)
        for encoded in payloads:
            decoded = subprocess.check_output(
                ['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-f', 's16le', 'pipe:1'],
                input=base64.b64decode(encoded, validate=True))
            self.assertEqual(len(decoded), 48000 * 2 * 2 * 2)
        self.build(*args, '--output', 'audio', reject=True)
        self.build(*args, '--section', '2=End', '--output', 'bad', reject=True)
        self.build('mastering-room', '--original', 'mix.wav', '--master', 'short.wav',
                   '--output', 'bad', reject=True)
        # Crafted ffconcat playlist masquerading as .wav must be rejected by format whitelist
        evil = self.root / 'evil.wav'
        evil.write_text("ffconcat version 1.0\nfile 'mix.wav'\n", encoding='utf-8')
        self.build('mastering-room', '--original', evil.name, '--master', 'candidate.wav',
                   '--output', 'bad', reject=True)
        # Leading-dash filenames must not be interpreted as FFmpeg/FFprobe options
        dash = self.root / '-dash.wav'
        dash.write_bytes((self.root / 'mix.wav').read_bytes())
        self.build('mastering-room', '--original=' + dash.name, '--master', 'candidate.wav',
                   '--output', 'audio-dash')
        self.assertTrue((self.root / 'audio-dash' / 'Compare.html').is_file())
        # Hot float sources (> 0 dBFS, e.g. loud Suno/Udio MP3 decodes) must auto-trim equally without clipping
        render('-i', 'aevalsrc=1.15*sin(2*PI*330*t)|1.15*sin(2*PI*330*t):s=48000:d=2',
               '-c:a', 'pcm_f32le', self.root / 'hot_orig.wav')
        render('-i', 'aevalsrc=1.30*sin(2*PI*330*t)|1.30*sin(2*PI*330*t):s=48000:d=2',
               '-c:a', 'pcm_f32le', self.root / 'hot_master.wav')
        self.build('mastering-room', '--original', 'hot_orig.wav', '--master', 'hot_master.wav',
                   '--output', 'audio-hot')
        hot_data = json.loads((self.root / 'audio-hot/measurements.json').read_text())
        self.assertLess(hot_data['headroom_trim_db'], -1.2)
        self.assertLess(hot_data['original']['gain_db'], -1.2)
        self.assertLess(hot_data['master']['gain_db'], hot_data['original']['gain_db'])
        self.assertAlmostEqual(
            hot_data['original']['matched_lufs'], hot_data['master']['matched_lufs'], delta=.1
        )
        self.assertLessEqual(hot_data['original']['matched_dbtp'], 0.0)
        self.assertLessEqual(hot_data['master']['matched_dbtp'], 0.0)
        self.assertFalse((self.root / 'bad').exists())

    def test_video_comparison(self):
        wide, tall = self.root / 'wide edit.mp4', self.root / 'tall.mp4'
        render('-i', 'color=blue:size=160x90:rate=24:duration=2', '-f', 'lavfi',
               '-i', 'sine=duration=2', '-c:v', 'libx264', '-c:a', 'aac', wide)
        render('-i', 'color=red:size=90x160:rate=30:duration=1', '-c:v', 'libx264', tall)
        args = ['video-comparison', '--left', wide.name, '--right', tall.name]
        self.build(*args, '--output', 'video', '--loop', '.25-.75=Detail')
        page = self.page('video')
        config = json.loads(page.split('id="config">')[1].split('</script>')[0])
        self.assertEqual(config['title'], LABEL)
        self.assertEqual(config['end'], 1)
        self.assertTrue(config['clips']['left']['audio'])
        self.assertFalse(config['clips']['right']['audio'])
        self.assertEqual(config['loops'][0], dict(start=.25, end=.75, name='Detail'))
        for side, source in [('left', wide), ('right', tall)]:
            self.assertEqual((self.root / 'video' / (side + '.mp4')).read_bytes(), source.read_bytes())
        self.build(*args, '--output', 'video', reject=True)
        self.build(*args, '--output', 'bad', '--loop', '0-2=Long', reject=True)
        self.build(*args, '--output', 'bad', '--left-alt', wide.name, reject=True)
        self.assertFalse((self.root / 'bad').exists())
        self.build(*args, '--output', 'all', '--left-alt', tall.name, '--right-alt', wide.name)
        self.assertEqual(len(list((self.root / 'all').glob('*.mp4'))), 4)
        # Unicode line-separator and DEL control characters must be rejected cleanly
        self.build(*args, '--output', 'bad-lbl', '--left-label', 'A\u2028B', reject=True)
        self.build(*args, '--output', 'bad-lbl', '--right-label', 'A\x7fB', reject=True)
        # Leading-dash MP4 filenames must not be interpreted as FFprobe options
        dash_mp4 = self.root / '-dash.mp4'
        dash_mp4.write_bytes(wide.read_bytes())
        self.build('video-comparison', '--left=' + dash_mp4.name, '--right', tall.name,
                   '--output', 'video-dash')
        self.assertTrue((self.root / 'video-dash' / 'Compare.html').is_file())
        # Unspecified / zero sample_aspect_ratio ('0:1', 'N/A', '0:0', None) must normalize to 1:1
        spec = importlib.util.spec_from_file_location(
            'video_comparison_build', SKILLS / 'video-comparison' / 'scripts' / 'build.py'
        )
        vc_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(vc_mod)
        for bad_sar in ('0:1', 'N/A', '0:0', '', None, '-1:1'):
            self.assertEqual(vc_mod.parse_sar(bad_sar), Fraction(1, 1))
        self.assertEqual(vc_mod.parse_sar('4:3'), Fraction(4, 3))
        for bad_sar, rot in (('0:1', 0), ('0:1', 90), ('N/A', 0)):
            fake_payload = {
                'streams': [{
                    'codec_type': 'video',
                    'codec_name': 'h264',
                    'width': 1920,
                    'height': 1080,
                    'sample_aspect_ratio': bad_sar,
                    'avg_frame_rate': '24/1',
                    'r_frame_rate': '24/1',
                    'duration': '5.0',
                    'side_data_list': [{'rotation': rot}] if rot else [],
                }],
                'format': {'duration': '5.0'},
            }
            fake_proc = subprocess.CompletedProcess(
                args=['ffprobe'], returncode=0,
                stdout=json.dumps(fake_payload).encode('utf-8'), stderr=b''
            )
            with mock.patch.object(vc_mod.subprocess, 'run', return_value=fake_proc):
                probed = vc_mod.probe(wide, 'left')
            expected_ratio = (1080 / 1920) if rot == 90 else (1920 / 1080)
            self.assertAlmostEqual(probed['ratio'], expected_ratio, places=4)
        self.assertFalse((self.root / 'bad-lbl').exists())

    def test_supply_chain_and_csp_invariants(self):
        stdlib = sys.stdlib_module_names
        for skill in ('mastering-room', 'video-comparison'):
            script = SKILLS / skill / 'scripts' / 'build.py'
            tree = ast.parse(script.read_text(encoding='utf-8'), filename=str(script))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split('.')[0]
                        self.assertIn(top, stdlib, f'Non-stdlib import {top} in {script}')
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split('.')[0]
                    self.assertIn(top, stdlib, f'Non-stdlib import {top} in {script}')
            player = (SKILLS / skill / 'assets' / 'player.html').read_text(encoding='utf-8')
            self.assertIn('name="referrer" content="no-referrer"', player)
            self.assertIn("default-src 'none'", player)
            self.assertIn("base-uri 'none'", player)
            self.assertIn("form-action 'none'", player)


if __name__ == '__main__':
    unittest.main()
