import subprocess, os, json, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=1080,1920; FPS=30
V='/tmp/claude-0/-home-user-Prep-Course/b6f0f4eb-f511-5f0d-b969-417055985b66/scratchpad/videos/IMG_'
V2='/tmp/claude-0/-home-user-Prep-Course/b6f0f4eb-f511-5f0d-b969-417055985b66/scratchpad/videos2/'
V3='/tmp/claude-0/-home-user-Prep-Course/b6f0f4eb-f511-5f0d-b969-417055985b66/scratchpad/videos3/N'
HF='/home/user/Prep-Course/duo0-audio/higgsfield/kling25-'
MU='/home/user/Prep-Course/duo0-audio/musica/'
F='/usr/local/share/fonts/montserrat/Montserrat-'; LOGO_W='/home/user/Prep-Course/duo0-audio/logo-duo0-blanco.png'
OUTD='/home/user/Prep-Course/Videos con Claude/exportados/'
def run(c): subprocess.run(c,check=True)
def font(w,s): return ImageFont.truetype(F+w+'.ttf',s)
FT={'EB80':font('ExtraBold',84),'EB68':font('ExtraBold',68),'EB60':font('ExtraBold',62),'B56':font('Bold',56)}
def card(path, lines, y, emoji=None):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); sh=Image.new('RGBA',(W,H),(0,0,0,0)); sd=ImageDraw.Draw(sh); yy=y
    for txt,f in lines: sd.text((W/2+3,yy+4),txt,font=FT[f],fill=(0,0,0,235),anchor='mm'); yy+=FT[f].size*1.25
    shb=sh.filter(ImageFilter.GaussianBlur(7)); im=Image.alpha_composite(Image.alpha_composite(im,shb),shb); d=ImageDraw.Draw(im); yy=y
    for txt,f in lines:
        d.text((W/2,yy),txt,font=FT[f],fill='white',anchor='mm'); last=(txt,FT[f],yy); yy+=FT[f].size*1.25
        assert d.textbbox((W/2,0),txt,font=FT[f],anchor='mm')[2]-d.textbbox((W/2,0),txt,font=FT[f],anchor='mm')[0] <= 960, ('too wide',txt)
    if emoji:
        txt,fnt,ly=last; bb=d.textbbox((W/2,ly),txt,font=fnt,anchor='mm')
        e=Image.new('RGBA',(160,160),(0,0,0,0)); ImageDraw.Draw(e).text((0,0),emoji,font=ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf',109),embedded_color=True)
        e=e.crop(e.getbbox()); sz=int(fnt.size*1.05); e=e.resize((sz,sz)); im.alpha_composite(e,(int(bb[2]+14),int(ly-sz/2)))
    im.save(path); return path
def src(s): return {'V':V,'V2':V2,'V3':V3,'HF':HF}[s[0]]+s[1]
def build(spec):
    T=f"/tmp/claude-0/{spec.get('prefix','L1')}/{spec['slug']}/"; os.makedirs(T,exist_ok=True)
    c=spec['closer']; shots=spec['shots']+[(c[0],c[1],c[2],3.0) if len(c)==3 else ('HF',c[0],c[1],3.0)]
    parts=[]
    for i,(k,f,ss,d) in enumerate(shots):
        o=f'{T}s{i:02d}.mp4'; parts.append(o)
        run(['ffmpeg','-v','error','-y','-ss',str(ss),'-i',src((k,f)),'-t',str(d),'-an','-vf',f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},format=yuv420p,eq=brightness=0.01:contrast=1.03','-c:v','libx264','-crf','18','-preset','fast',o])
    open(T+'list.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
    run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',T+'list.txt','-c','copy',T+'base.mp4'])
    END=round(sum(s[3] for s in shots),2); A=spec.get('t_hook',3.0); B=END-3.0
    wm=Image.new('RGBA',(W,H),(0,0,0,0)); lg=Image.open(LOGO_W); lg=lg.resize((170,round(170*lg.height/lg.width))); lg.putalpha(lg.split()[3].point(lambda v:int(v*0.4))); wm.paste(lg,(70,250),lg); wm.save(T+'wm.png')
    ov=[(card(T+'hook.png',spec['hook'],spec.get('y_hook',380)),0,A),
        (card(T+'mid.png',spec['mid'],420,emoji=spec.get('mid_emoji')),A,B),
        (card(T+'rem.png',spec['remate'],spec.get('y_remate',1130)),B,END),(T+'wm.png',0,END)]
    inp=['-i',T+'base.mp4']; fc=''; last='0:v'
    for i,(p,a,b) in enumerate(ov):
        inp+=['-i',p]; fc+=f"[{last}][{i+1}:v]overlay=0:0:enable='between(t,{a},{b})'[v{i}];"; last=f'v{i}'
    inp+=['-i',MU+spec['music']]; n=len(ov)+1
    fc+=f"[{n}:a]atrim=0:{END},afade=t=out:st={END-1.5}:d=1.5,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    tmp=T+'tmp.mp4'
    run(['ffmpeg','-v','error','-y',*inp,'-filter_complex',fc,'-map',f'[{last}]','-map','[a]','-t',str(END),'-c:v','libx264','-crf','19','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',tmp])
    m=subprocess.run(['ffmpeg','-nostats','-i',tmp,'-af','loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True).stderr
    d=json.loads(m[m.rindex('{'):m.rindex('}')+1])
    P=f"measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}"
    out=OUTD+f"duo0-{spec.get('prefix','L1')}-{spec['slug']}.mp4"
    run(['ffmpeg','-v','error','-y','-i',tmp,'-c:v','copy','-af',f'loudnorm=I=-14:TP=-1.5:LRA=11:{P}:linear=true','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',out])
    for t in (1.5,4.5,END-1.5):
        run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',out,'-frames:v','1','-vf','scale=180:-2',f'{T}k{t}.png'])
    print('ok',spec['slug'],END)
if __name__=='__main__':
    specs=json.load(open(sys.argv[1])); only=sys.argv[2:] 
    for s in specs:
        if not only or s['slug'] in only: build(s)
