"""Render trusted local job files. Requires Python 3.10+, Node and FFmpeg."""
import argparse, json, re, subprocess as sp, tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent

def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(path)]))

def render():
    ap=argparse.ArgumentParser()
    ap.add_argument('job',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--preview',action='store_true')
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
    target=opt.output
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
    audio=opt.job.parent/j['audio'] if j.get('audio') else None
    if audio:
        meta=probe(audio)
        length=float(next(st for st in meta['streams'] if st['codec_type']=='audio').get('duration',meta['format']['duration']))
        if abs(length-j['duration'])>.15:raise ValueError('Align narration and timeline')
    if media and not media.get('still') and float(probe(source)['format']['duration'])+.05<j['duration']:raise ValueError('Source is short')
    (target/'timeline.json').write_text(json.dumps(beats,ensure_ascii=False,indent=2),encoding='utf8')
    with tempfile.TemporaryDirectory() as work:
        tmp=Path(work)
        if source:
            filters=['fps='+str(fps)] if not media.get('still') else []
            if 'crop' in media:
                vals=media['crop']
                if len(vals)!=4 or any(type(v)!=int or v<0 for v in vals):raise ValueError('Bad crop')
                filters.append('crop='+':'.join(map(str,vals)))
            filters.append('scale=960:-2')
            sp.run(['ffmpeg','-loglevel','error','-i',str(source),'-vf',','.join(filters),'-frames:v',str(1 if media.get('still') else count),'-q:v','2',str(tmp/'%05d.jpg')],check=True)
        (tmp/'job.json').write_text(json.dumps(j),encoding='utf8')
        run=['node',str(HERE/'frames.cjs'),str(tmp),str(target.resolve())]
        if opt.preview:
            sp.run(run+['preview'],check=True)
            return
        cmd=['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate',str(fps),'-c:v','mjpeg','-i','-']
        if audio:cmd+=['-i',str(audio),'-map','0:v','-map','1:a:0','-c:a','aac','-b:a','160k','-t',str(count/fps)]
        cmd+=['-c:v','libx264','-threads','4','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',str(target/'reel.mp4')]
        with sp.Popen(run,stdout=sp.PIPE) as frames:
            try:
                sp.run(cmd,stdin=frames.stdout,check=True)
            finally:
                frames.stdout.close()
            if frames.wait():raise RuntimeError('Frame generation failed')
    report=probe(target/'reel.mp4')
    v=report['streams'][0]
    if int(v['nb_frames'])!=count or v['width']!=1080 or v['height']!=1920:raise RuntimeError('Export check failed')
    if audio and len(report['streams'])<2:raise RuntimeError('No audio')
    log.parent.mkdir(exist_ok=True)
    log.write_text(json.dumps((history+[dict(opening=beats[0]['mode'],cards=[x['card'] for x in beats])])[-5:]))
    print('Checked',count,'frames')
if __name__=='__main__':render()
