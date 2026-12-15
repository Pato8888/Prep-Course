import json, subprocess, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=1080,1920; S='/mnt/user-data/uploads/Downloads/VAES-trabajo/'
FD='/home/user/Prep-Course/vaes-reels/marca/tipografia/ClarityCity-'
LOGO_W='/home/user/Prep-Course/vaes-reels/marca/logo/vaes-logo-blanco.png'
RED=(207,16,45); BLK=(35,31,31); OFF=0.5
def F(w,s): return ImageFont.truetype(FD+w+'.ttf',s)
def run(c): subprocess.run(c,check=True)
os.makedirs('ov',exist_ok=True)
def shadowed(lines,y,name,size=92):
    im=Image.new('RGBA',(W,H)); sh=Image.new('RGBA',(W,H)); sd=ImageDraw.Draw(sh); d=ImageDraw.Draw(im); yy=y
    for t in lines: sd.text((W/2+3,yy+5),t,font=F('ExtraBold',size),fill=(0,0,0,200),anchor='mm'); yy+=size*1.15
    im=Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)),im); d=ImageDraw.Draw(im); yy=y
    for t in lines: d.text((W/2,yy),t,font=F('ExtraBold',size),fill='white',anchor='mm'); yy+=size*1.15
    p=f'ov/{name}.png'; im.save(p); return p
# --- placas full screen
def placa_rango():
    im=Image.new('RGB',(W,H),(247,247,247)); d=ImageDraw.Draw(im)
    d.text((110,560),'Además del precio,',font=F('Regular',62),fill=RED)
    d.text((110,640),'sumá en gastos',font=F('ExtraBold',62),fill=RED)
    d.rectangle((110,740,200,748),fill=BLK)
    d.text((110,820),'6 % a 9 %',font=F('ExtraBold',170),fill=BLK)
    d.text((110,1040),'del valor de la propiedad',font=F('SemiBold',50),fill=BLK)
    d.text((110,1210),'Estimación general. Consultá tu caso.',font=F('Regular',34),fill=(84,75,62))
    lg=Image.open('/home/user/Prep-Course/vaes-reels/marca/logo/vaes-logo-rojo.png'); lg=lg.resize((190,round(190*lg.height/lg.width)))
    im.paste(lg,(80,270),lg); im.save('ov/placa1.png'); return 'ov/placa1.png'
def placa_usd():
    im=Image.new('RGB',(W,H),(35,31,31)); d=ImageDraw.Draw(im)
    d.text((110,520),'Si comprás a',font=F('Regular',62),fill='white')
    d.text((110,610),'USD 100.000',font=F('ExtraBold',130),fill='white')
    d.rectangle((110,790,200,798),fill=RED)
    d.text((110,860),'pagás además',font=F('Regular',62),fill='white')
    d.rounded_rectangle((100,950,980,1160),radius=26,fill=RED)
    d.text((540,1055),'USD 6.000 a 9.000',font=F('ExtraBold',80),fill='white',anchor='mm')
    d.text((110,1230),'Estimación general. Consultá tu caso.',font=F('Regular',34),fill=(223,223,223))
    lg=Image.open(LOGO_W); lg=lg.resize((190,round(190*lg.height/lg.width)))
    im.paste(lg,(80,270),lg); im.save('ov/placa2.png'); return 'ov/placa2.png'
def card(n,t1,t2,name):
    im=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(im)
    x0,y0,x1,y1=90,1170,990,1380
    d.rounded_rectangle((x0+4,y0+8,x1+4,y1+8),radius=28,fill=(0,0,0,70))
    d.rounded_rectangle((x0,y0,x1,y1),radius=28,fill=(255,255,255,245))
    d.rounded_rectangle((x0+40,y0+45,x0+160,y0+165),radius=22,fill=RED)
    d.text((x0+100,y0+105),n,font=F('ExtraBold',78),fill='white',anchor='mm')
    d.text((x0+200,y0+92),t1,font=F('ExtraBold',64),fill=BLK,anchor='lm')
    d.text((x0+200,y0+150),t2,font=F('Regular',38),fill=(84,75,62),anchor='lm')
    p=f'ov/{name}.png'; im.save(p); return p
def logo_wm():
    im=Image.new('RGBA',(W,H)); lg=Image.open(LOGO_W); lg=lg.resize((190,round(190*lg.height/lg.width)))
    im.paste(lg,(80,270),lg); im.save('ov/wm.png'); return 'ov/wm.png'
WEAK={'de','la','que','en','el','los','las','un','una','y','del','a','con','por','para','tu','te','lo','se','es','no'}
def chunks(words):
    out=[];cur=[]
    for w in words:
        cur.append(w); txt=w[0]
        if txt[-1] in '.,:': out.append(cur); cur=[]; continue
        if len(cur)==3:
            carry=[]
            while len(cur)>1 and cur[-1][0].lower() in WEAK: carry.insert(0,cur.pop())
            out.append(cur); cur=carry
    if cur: out.append(cur)
    res=[]
    for c in out:
        while len(c)>3: res.append(c[:2]); c=c[2:]
        res.append(c)
    return res
def sub_png(i,text,box,keys):
    im=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(im); y=1520
    words=text.split(); fonts=[F('ExtraBold',64) if w.strip('.,:').upper() in keys or w.isupper() else F('SemiBold',64) for w in words]
    widths=[d.textlength(w+' ',font=f) for w,f in zip(words,fonts)]; tw=sum(widths)-d.textlength(' ',font=fonts[-1])
    x=(W-tw)/2
    if box:
        d.rounded_rectangle((x-30,y-52,x+tw+30,y+50),radius=14,fill=RED)
    else:
        sh=Image.new('RGBA',(W,H)); sd=ImageDraw.Draw(sh); xx=x
        for w,f,ww in zip(words,fonts,widths): sd.text((xx+3,y+4),w,font=f,fill=(0,0,0,220),anchor='lm'); xx+=ww
        im=Image.alpha_composite(im,sh.filter(ImageFilter.GaussianBlur(6))); d=ImageDraw.Draw(im)
    for w,f,ww in zip(words,fonts,widths): d.text((x,y),w,font=f,fill='white',anchor='lm'); x+=ww
    p=f'ov/s{i:02d}.png'; im.save(p); return p
words=json.load(open('words.json'))
T=lambda i: words[i][1]+OFF
# timeline (segments: kind, src, start, end)
cuts=[0,T(12)-0.1,T(28)-0.1,T(38)-0.1,T(46)-0.1,T(53)-0.1,T(68)-0.1,T(73)-0.1, words[-1][2]+OFF+0.4]
END_V=cuts[-1]; LOGO=3.0; END=END_V+LOGO
segs=[('v','c0036.mp4',0),('i',placa_rango(),0),('v','c9403.mp4',0),('v','c9387.mp4',0),('v','c0010.mp4',0),('i',placa_usd(),0),('v','c0036.mp4',4.7),('v','c9378.mp4',0)]
parts=[]
for k,(kind,src,ss) in enumerate(segs):
    d=cuts[k+1]-cuts[k]; o=f'ov/seg{k}.mp4'; parts.append(o)
    if kind=='v':
        z=f"scale=1080*1.06:-2,zoompan=z='1':d=1:s=1080x1920" 
        run(['ffmpeg','-v','error','-y','-ss',str(ss),'-i',S+src,'-t',f'{d:.3f}','-an','-vf',"scale=1160:-2,crop=1080:1920:'(iw-1080)/2+t*8':'(ih-1920)/2',fps=30,format=yuv420p,eq=contrast=1.03",'-c:v','libx264','-crf','18','-preset','fast',o])
    else:
        run(['ffmpeg','-v','error','-y','-loop','1','-i',src,'-t',f'{d:.3f}','-vf',"scale=1080:1920,zoompan=z='min(1+0.0006*on,1.05)':d=1:s=1080x1920:fps=30,format=yuv420p",'-c:v','libx264','-crf','18','-preset','fast',o])
run(['ffmpeg','-v','error','-y','-i',S+'logo.mp4','-t',str(LOGO),'-vf','fps=30,format=yuv420p','-c:v','libx264','-crf','18','-an','ov/seglogo.mp4']); parts.append('ov/seglogo.mp4')
open('list.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','list.txt','-c','copy','base.mp4'])
# overlays
full=[(cuts[1],cuts[2]),(cuts[5],cuts[6])]
ov=[]
h1=shadowed(['EL PRECIO'],1080,'h1',110); h2=shadowed(['NO ES TODO'],1210,'h2',110)
ov.append((h1,0,T(11)+0.3,"if(lt(t,0.35),-W+t/0.35*W,0)"))
ov.append((h2,0.25,T(11)+0.3,"if(lt(t,0.6),W-(t-0.25)/0.35*W,0)"))
ov.append((card('1','Escritura','escribano y aportes','c1'),cuts[2]+0.2,cuts[3],None))
ov.append((card('2','Sellos','impuesto provincial','c2'),cuts[3]+0.2,cuts[4],None))
ov.append((card('3','Honorarios','de la inmobiliaria','c3'),cuts[4]+0.2,cuts[5],None))
wm=logo_wm()
for a,b in [(cuts[0],cuts[1]),(cuts[2],cuts[5]),(cuts[6],cuts[8])]: ov.append((wm,a,b,None))
keys={'GASTOS','PRECIO','ESCRITURA','SELLOS','HONORARIOS','SEIS','NUEVE','CIEN','MIL','DÓLARES'}
for i,c in enumerate(chunks(words[12:]) ,start=0):
    a=c[0][1]+OFF; b=c[-1][2]+OFF+0.08; txt=' '.join(w[0] for w in c).rstrip('.,:').replace(',','').replace(':','')
    infull=any(x<=a<y for x,y in full)
    ov.append((sub_png(i,txt,box=(i%2==0) or infull,keys=keys),a,b,None))
inp=['-i','base.mp4']; fc=''; last='0:v'
for i,(p,a,b,xe) in enumerate(ov):
    inp+=['-i',p]; x=f"x='{xe.replace('t','(t-'+str(a)+')') if False else xe}'" if xe else 'x=0'
    if xe: x="x='"+xe+"'" 
    fc+=f"[{last}][{i+1}:v]overlay={x}:y=0:enable='between(t,{a:.3f},{b:.3f})'[v{i}];"; last=f'v{i}'
inp+=['-i','voz.mp3']; n=len(ov)+1
fc+=f"[{n}:a]adelay={int(OFF*1000)}|{int(OFF*1000)},apad,atrim=0:{END:.3f},loudnorm=I=-14:TP=-1.5:LRA=11[a]"
run(['ffmpeg','-v','error','-y',*inp,'-filter_complex',fc,'-map',f'[{last}]','-map','[a]','-t',f'{END:.3f}','-c:v','libx264','-crf','19','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart','vaes-L1-B1-gastos.mp4'])
print('END',END, cuts)
