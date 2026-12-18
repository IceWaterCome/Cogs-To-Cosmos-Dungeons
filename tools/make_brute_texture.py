"""Bake the original brute skin from the labelled cuboids in its rig."""
import random
import re
from pathlib import Path
from foundry import png

root = Path(__file__).resolve().parents[1]
rig = root / 'src/main/java/com/cogstocosmos/dungeons/client/IgnitionBruteRenderer.java'
atlas = [[(0,0,0,0)]*256 for _ in range(128)]
rng = random.Random(751)
colors = dict(skin='758252', vest='953e26', cloth='43505a', strap='633925',
              belt='432e27', iron='55595a', buckle='c3863e', boot='392f2b',
              pipe='674635', lamp='e6a347', guard='b2512d', cap='b1542a')
patterns = {
'face': ['..++..--....','..++...--...','....+...r...','-----..-r---',
         '++..--..r..+','-++..--...++','##--....--##','#AYY####YA##',
         '.---.++.-r-.','..--.##.-r..','--.######.--','..#T##T##T#.'],
'jaw': ['#T##T###T#','##T###TT##','..-....-r.','---..---r-'],
'lamp': ['######','#AYYA#','#YTTY#','######'],
'buckle':['A++++A','+####+','+#AA#+','+####+','A++++A']}
ink = dict(A='f99329',Y='ffe580',T='ebdec0',r='693b2d')
ink['#']='211e20'
seen = set()
for u,v,args,m in re.findall(r'texOffs\((\d+), (\d+)\).addBox\(([^)]+)\).*?// (\w+)',rig.read_text()):
    u,v = int(u),int(v)
    w,h,d = map(int,args.split(',')[-3:])
    if (u,v,w,h,d,m) in seen:
        continue
    seen.add((u,v,w,h,d,m))
    base = colors.get(m,colors['skin'])
    for a,b,W,H in [(d,0,w,d),(d+w,0,w,d),(0,d,d,h),(d,d,w,h),(d+w,d,d,h),(2*d+w,d,w,h)]:
        for y in range(H):
            for x in range(W):
                c = base
                edge = min(x,W-1-x,y,H-1-y)
                n = rng.randrange(-6,7) + (9 if y < H//2 else -5)
                if edge == 0:
                    n += 21 if y == 0 or x == 0 else -26
                if m in ('guard','cap','iron','boot','belt','pipe','strap'):
                    if y == H-1: c='282329'
                    if y in (1,H-2) and x in (1,W-2): c='d4ad6d'
                    if m=='guard' and 2<=y<=5 and (x+y)%7<3: c='e1c69a'
                    if rng.random()<.09: c=rng.choice(['524237','95826a'])
                if m=='vest':
                    if abs(2*x-W+1)<=1: c='423333'
                    if y in (9,10): c='c8ad82'
                    if 3<=y<=7 and 5<=abs(2*x-W+1)<=11:
                        c='552e23' if y in (3,7) else '793221'
                    if y>=H-1-rng.randrange(3): c=colors['cloth']
                if m=='cloth' and y%5==x//4: n-=17
                if m in ('muscle','skin','fist','face','jaw'):
                    if rng.random()<.12: n-=19
                    if m=='fist' and x in (2,5,7) and y>1: n-=44
                    if m in ('muscle','skin'):
                        if y == 5+abs(W//2-x)//2: n-=27
                        if 1<x<W-2 and 1<y<5: n+=16
                        if x==y//2+1 and 3<=y<=6: c='723e2d'
                if m in patterns and a==d and b==d:
                    k=patterns[m][y][x]
                    c=ink.get(k,c)
                    n += {'+':23,'-':-32}.get(k,0)
                row = atlas[v+b+y]
                assert not row[u+a+x][3], m
                row[u+a+x]=tuple(max(0,min(255,i+n)) for i in bytes.fromhex(c))+(255,)
assert len(seen)==21, len(seen)
png(root/'src/main/resources/assets/ctcdungeons/textures/entity/ignition_brute.png',atlas)

# Orthographic reference for reviewing the UV map outside the game.
if __name__ == '__main__':
    front = [[(35,39,43,255)]*56 for _ in range(64)]
    def panel(u,v,x,y):
        w,h,d = next((w,h,d) for U,V,w,h,d,m in seen if U==u and V==v)
        for j in range(h):
            front[y+j][28+x:28+x+w] = atlas[v+d+j][u+d:u+d+w]
    for s in (-1,1):
        panel(104,96,s*5-4,42)
        panel(144,96,s*5-4,51)
        panel(192,96,s*5-3,48)
    panel(64,32,3,14)
    panel(0,0,-11,18)
    panel(72,0,-8,32)
    panel(128,0,-9,37)
    panel(192,0,-3,36)
    for s in (-1,1):
        panel(0,32,s*7-1,19)
        panel(0,64,s*14-4,18)
        panel(40,64,s*14-5,31)
        panel(88,64,s*14-5,37)
        panel(136,64,s*14-5,41)
        panel(184,64,s*9-1,41)
    panel(0,96,9,16)
    panel(56,96,-18,24)
    panel(88,32,-6,6)
    panel(144,32,-5,15)
    panel(184,32,-7,5)
    panel(192,12,-3,6)
    png(root/'build/brute-front.png',[[p for p in row for _ in range(7)] for row in front for _ in range(7)])
