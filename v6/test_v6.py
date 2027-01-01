import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from plan import plan, PLATFORMS, SKILLS

ROOT = Path(__file__).resolve().parent
demo = ROOT / 'demo'
job = json.loads((demo/'brief.json').read_text())
m, r = demo/'metrics.csv', demo/'retention.csv'


class Test(unittest.TestCase):
    def test_feedback(self):
        self.assertEqual(plan(job)['opening'], job['hooks'][0]['text'])
        out = plan(job,m,r)
        self.assertEqual(out['opening'],job['hooks'][1]['text'])
        self.assertEqual(out['review_interval']['lost_points'],25)
        self.assertEqual(out['motion'],'compare')

    def test_isolation(self):
        for field in ['account','cohort']:
            self.assertEqual(plan({**job,field:'other'},m,r)['history_count'],0)
        for platform in PLATFORMS:
            out = plan(dict(job,platform=platform),m,r)
            self.assertEqual(out['history_count'],6 if platform=='youtube' else 0)
            self.assertTrue(all((ROOT/g).is_file() for g in out['guides']))

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            plan(job,None,r)
        with self.assertRaises(ValueError):
            plan(dict(job,id='a'),m)
        with self.assertRaises(ValueError):
            plan(dict(job,hooks=job['hooks'][:3]))

    def test_missing_and_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'data'
            for val in ['', 'nan','-1','inf','63\n'+m.read_text().splitlines()[1]]:
                path.write_text(m.read_text().replace(',63\n',','+val+'\n'))
                if val:
                    with self.assertRaises(ValueError):
                        plan(job,path)
                else:
                    self.assertIsNone(plan(job,path)['tested_style_candidate'])

    def test_tools(self):
        self.assertEqual(len(SKILLS),11)
        self.assertEqual(len(json.loads((ROOT/'youtube/skills/yt-script/hooks.json').read_text())['hooks']),21)
        with tempfile.TemporaryDirectory() as d:
            srt = Path(d)/'demo.srt'
            srt.write_text(''.join(f'{i+1}\n00:00:{i*4:02},000 --> 00:00:{i*4+2:02},000\nPart {i}\n\n' for i in range(14)))
            csv = Path(d)/'r.csv'
            csv.write_text(''.join(f'{i},{100-i*3}\n' for i in range(10)))
            clips = Path(d)/'clips.json'
            clips.write_text(json.dumps([dict(channel='Demo',views=i,title='Demo',url='demo') for i in [2,3,4,50]]))
            def run(skill,tool,*args):
                return subprocess.check_output([sys.executable,ROOT/'youtube/skills'/('yt-'+skill)/(tool+'.py'),*args],text=True)
            run('script','hookscore','--hook','How did 5 orders go missing?')
            run('package','title','--title','Check your AI orders','--thumb','Who approved?')
            run('edit','deadair',srt)
            run('chapters','chapters',srt)
            run('viral','swipe',clips)
            result=json.loads(run('retention','retention',csv,'--axis','seconds','--duration','80','--json'))
            self.assertTrue(all(c['at_seconds']==c['from'] for c in result['cliffs']))

if __name__ == '__main__':
    unittest.main()
