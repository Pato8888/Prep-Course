# Reels con audio real de las chicas hablando + subtitulos. Uso: build_habla.py specs.json [slug]
import subprocess, os, json, sys
sys.path.insert(0, os.path.dirname(__file__))
from build import W,H,FPS,src,card,run,MU,LOGO_W,OUTD
from PIL import Image
def build(spec):
    T=f"/tmp/claude-0/{spec['prefix']}/{spec['slug']}/"; os.makedirs(T,exist_ok=True); parts=[]; t=0; speech=[]
    for i,(k,f,ss,d,au) in enumerate(spec['segs']):
        o=f'{T}p{i:02d}.mp4'; parts.append(o)
        vf=f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},format=yuv420p,eq=brightness=0.01:contrast=1.03'
        if au:
            run(['ffmpeg','-v','error','-y','-ss',str(ss),'-i',src((k,f)),'-t',str(d),'-vf',vf,'-af','highpass=f=90,loudnorm=I=-16:TP=-1.5,aresample=48000','-ac','2','-c:v','libx264','-crf','18','-preset','fast','-c:a','aac','-b:a','192k',o]); speech.append((t,t+d))
        else:
            run(['ffmpeg','-v','error','-y','-ss',str(ss),'-i',src((k,f)),'-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t',str(d),'-vf',vf,'-map','0:v','-map','1:a','-c:v','libx264','-crf','18','-preset','fast','-c:a','aac','-b:a','192k','-shortest',o])
        t+=d
    END=round(t,2)
    open(T+'l.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
    run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',T+'l.txt','-c:v','copy','-c:a','aac','-b:a','192k',T+'base.mp4'])
    wm=Image.new('RGBA',(W,H),(0,0,0,0)); lg=Image.open(LOGO_W); lg=lg.resize((170,round(170*lg.height/lg.width))); lg.putalpha(lg.split()[3].point(lambda v:int(v*0.4))); wm.paste(lg,(70,250),lg); wm.save(T+'wm.png')
    ov=[(card(T+f's{i}.png',ln,y),a,b) for i,(ln,a,b,y) in enumerate(spec['subs'])]+[(T+'wm.png',0,END)]
    inp=['-i',T+'base.mp4']; fc=''; last='0:v'
    for i,(p,a,b) in enumerate(ov):
        inp+=['-i',p]; fc+=f"[{last}][{i+1}:v]overlay=0:0:enable='between(t,{a},{b})'[v{i}];"; last=f'v{i}'
    inp+=['-i',MU+spec['music']]; n=len(ov)+1
    dk='+'.join(f'between(t,{a},{b})' for a,b in speech) or '0'
    fc+=f"[{n}:a]atrim=0:{END},asetpts=N/SR/TB,volume='if({dk},{spec.get('mv_speech',0.08)},{spec.get('mv_free',0.9)})':eval=frame,afade=t=out:st={END-1.2}:d=1.2[m];[0:a][m]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    out=OUTD+f"duo0-{spec['prefix']}-{spec['slug']}.mp4"
    run(['ffmpeg','-v','error','-y',*inp,'-filter_complex',fc,'-map',f'[{last}]','-map','[a]','-t',str(END),'-c:v','libx264','-crf','19','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',out])
    for tt in (1.5,END/2,END-1.2):
        run(['ffmpeg','-v','error','-y','-ss',str(tt),'-i',out,'-frames:v','1','-vf','scale=180:-2',f'{T}k{round(tt,1)}.png'])
    print('ok',spec['slug'],END)
if __name__=='__main__':
    specs=json.load(open(sys.argv[1])); only=sys.argv[2:]
    for s in specs:
        if not only or s['slug'] in only: build(s)
