"""Render trusted local job files. Requires Python 3.10+, Node and FFmpeg."""
import argparse, json, re, subprocess as sp, tempfile
from pathlib import Path

if __package__:
    from .render_checks import audio_path, check_export, check_source, probe
else:
    from render_checks import audio_path, check_export, check_source, probe

HERE=Path(__file__).resolve().parent

def render():
    ap=argparse.ArgumentParser()
    ap.add_argument('job',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--preview',action='store_true')
    ap.add_argument('--require-audio', action='store_true',
                    help='Reject missing narration even if the job requests silence')
    opt=ap.parse_args()
    j=json.loads(opt.job.read_text(encoding='utf8'))
    brand=j['brand']
    if not j.get('company') or brand['company']!=j['company'] or not brand.get('id'):
        raise ValueError('Company or brand mismatch')
    colors=brand['colors']
    for key in ['ink','background','card','primary','highlight']:
        if not re.fullmatch('#[0-9a-fA-F]{6}',colors[key]):raise ValueError(key)
    j['colors']=colors
    if 'scenes' not in j:
        lines=[x.strip() for x in j['script'].splitlines() if x.strip()]
        j['scenes']=[]
        start=0
        for line in lines:
            parts=line.split('|')
            j['scenes'].append(dict(start=start,head=parts[0],sub=parts[1] if len(parts)>1 else '',items=parts[2:]))
            start+=max(3,len(line.split())/2.7+1)
        j['duration']=start
    if not 0<j['duration']<=600:raise ValueError('Use a short positive duration')
    if not j.get('cover'):
        first=j['scenes'][0]
        j['cover']=dict(head=first['head'],sub=first.get('sub',''),items=first.get('items') or [j.get('series') or '01'])
    if not j['cover'].get('head'):raise ValueError('Supply cover headline')
    j['rtl']=j.get('rtl',bool(re.search('[ء-ي]',j['scenes'][0]['head'])))
    audio = audio_path(j, opt.job.parent, required=opt.require_audio, preview=opt.preview)
    target=opt.output
    if audio and audio in {(target/name).resolve() for name in ('cover.jpg','timeline.json','reel.mp4')}:
        raise ValueError('Keep the approved audio outside the delivery files')
    reference = check_source(audio, j['duration']) if audio else None
    target.mkdir(parents=True,exist_ok=True)
    log=target.parent/'.motion-history'/(''.join(str(len(t))+'_'+t for t in [j['company'],brand['id']])+'.json')
    if not all(re.fullmatch('[a-zA-Z0-9_-]{1,64}',k) for k in [j['company'],brand['id']]):raise ValueError('Invalid scope')
    history=json.loads(log.read_text()) if log.exists() else []
    beats=json.loads(sp.check_output(['node',str(HERE/'direct.mjs')],input=json.dumps(dict(job=j,history=history)).encode()))
    j['scenes']=beats
    for b in beats:
        if len(b['items'])>4:raise ValueError('Split into shorter scenes')
    media=j.get('media')
    fps=j.get('fps',30)
    if fps not in [24,25,30,60]:raise ValueError('Unsupported fps')
    count=int(fps*j["duration"]+.5)
    source=opt.job.parent/media['file'] if media else None
    if media and not media.get('still') and float(probe(source)['format']['duration'])+.05<j['duration']:raise ValueError('Source is short')
    with tempfile.TemporaryDirectory(dir=target, prefix='.render-') as work:
        tmp=Path(work).resolve()
        stage=tmp/'export'
        stage.mkdir()
        (stage/'timeline.json').write_text(json.dumps(beats,ensure_ascii=False,indent=2),encoding='utf8')
        if source:
            filters=['fps='+str(fps)] if not media.get('still') else []
            if 'crop' in media:
                vals=media['crop']
                if len(vals)!=4 or any(type(v)!=int or v<0 for v in vals):raise ValueError('Bad crop')
                filters.append('crop='+':'.join(map(str,vals)))
            filters.append('scale=960:-2')
            sp.run(['ffmpeg','-loglevel','error','-i',str(source),'-vf',','.join(filters),'-frames:v',str(1 if media.get('still') else count),'-q:v','2',str(tmp/'%05d.jpg')],check=True)
        (tmp/'job.json').write_text(json.dumps(j),encoding='utf8')
        run=['node',str(HERE/'frames.cjs'),str(tmp),str(stage)]
        if opt.preview:
            sp.run(run+['preview'],check=True)
            for file in stage.iterdir():
                file.replace(target/file.name)
            return
        reel = stage/'reel.mp4'
        cmd=['ffmpeg','-y','-loglevel','error','-xerror','-f','image2pipe','-framerate',str(fps),'-c:v','mjpeg','-i','-']
        if audio:
            cmd+=['-err_detect','explode','-i',str(audio),'-map','0:v:0','-map','1:a:0',
                  '-c:a','aac','-b:a','160k']
        else:
            cmd+=['-map','0:v:0','-an']
        # Convert full-range JPEG pixels explicitly instead of only retagging them.
        cmd+=['-vf','scale=out_range=tv,format=yuv420p','-color_range','tv',
              '-c:v','libx264','-threads','4','-crf','17','-preset','veryfast',
              '-pix_fmt','yuv420p','-movflags','+faststart',str(reel)]
        with sp.Popen(run,stdout=sp.PIPE) as frames:
            try:
                sp.run(cmd,stdin=frames.stdout,check=True)
            finally:
                frames.stdout.close()
            if frames.wait():raise RuntimeError('Frame generation failed')
        check_export(reel, fps, count, reference)
        # Same filesystem. Never expose a partial MP4 or advance history on QA failure.
        for file in ('cover.jpg', 'timeline.json', 'reel.mp4'):
            (stage/file).replace(target/file)
    log.parent.mkdir(exist_ok=True)
    log.write_text(json.dumps((history+[dict(opening=beats[0]['mode'],cards=[x['card'] for x in beats])])[-5:]))
    print('Checked',count,'frames')
if __name__=='__main__':render()
