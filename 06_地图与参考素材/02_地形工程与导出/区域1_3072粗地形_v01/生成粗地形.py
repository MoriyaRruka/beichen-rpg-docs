"""在 Gaea 实装底图上局部整坡。控制点沿用旧图 X/Z，输出坐标乘 1.5。"""
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt, map_coordinates
from PIL import Image, ImageDraw, ImageFont

out = Path(__file__).parent
src = out.parent / '区域1_MC实装地形' / '一区_MC实装_2048_16bit.png'
scale = 1.5
size = 3072
raw = np.asarray(Image.open(src), dtype=np.float32) / 257
h = np.array(Image.fromarray(raw).resize((size,size),Image.Resampling.BICUBIC))
def smooth(t):
    t = np.clip(t,0,1)
    return t*t*(3-2*t)
def curve(points):
    p = np.array(points,dtype=float)
    p[:,:2] *= scale
    s = np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1))]
    return PchipInterpolator(s,p)(np.linspace(0,s[-1],int(s[-1]*3)+1))
def sculpt(c, width, edge, cut=False):
    margin = int(width+edge+3)
    x,z = np.rint(c[:,:2]).astype(int).T
    x0,z0 = max(0,x.min()-margin),max(0,z.min()-margin)
    sub = h[z0:z.max()+margin+1,x0:x.max()+margin+1]
    mask = np.ones(sub.shape,bool)
    values = np.zeros(sub.shape,np.float32)
    mask[z-z0,x-x0] = False
    values[z-z0,x-x0] = c[:,2]
    dist,idx = distance_transform_edt(mask,return_indices=True)
    y = values[tuple(idx)]
    w = 1-smooth((dist-width)/edge)
    sub += w*((np.minimum(sub,y) if cut else y)-sub)

river=curve([(495,1300,61),(558,1320,59),(660,1368,57),(763,1355,56),(860,1403,56),(845,1485,55),(775,1565,55),(711,1653,54),(660,1740,53),(636,1820,52)])
sculpt(river,6,78,True)
routes = {
'海岸进镇':[(184,1520,89),(238,1500,93),(278,1470,98),(318,1462,99)],
'官道至驿站':[(318,1462,99),(371,1478,102),(413,1417,107),(432,1330,110),(456,1284,112)],
'上坡入王城':[(456,1284,112),(488,1240,118),(503,1175,124),(552,1112,138),(603,1030,139)],
'河岸往矿区':[(456,1284,112),(500,1275,101),(536,1287,88),(605,1306,84),(678,1332,81),(747,1319,83),(819,1335,88),(893,1350,99),(954,1328,113)],
'运矿道回城':[(954,1328,113),(899,1273,118),(802,1215,124),(725,1162,130),(677,1102,139),(603,1030,139)]}
colors=['#ffcc67','#ffcc67','#ffcc67','#55ede1','#f7957f']
tracks={k:curve(v) for k,v in routes.items()}
for c in tracks.values(): sculpt(c,5,17)
pads={'魔女之家':(184,1520),'边境镇':(318,1462),'中途驿站':(456,1284),'王城':(603,1030),'礼拜堂预留':(747,1301),'王室矿区':(954,1328),'苍白裂谷':(1093,1422),'初代遗迹':(812,928),'二区前哨':(1266,1003)}
cx,cz=np.rint(np.array(pads['礼拜堂预留'])*scale).astype(int)
z,x=np.mgrid[-40:41,-40:41]
sl=h[cz-40:cz+41,cx-40:cx+41]
sl+=(84-sl)*(1-smooth((np.maximum(abs(x),abs(z))-18)/19))
file=out/'一区_3072_16bit.png'
Image.fromarray(np.uint16(np.clip(h*257,0,65535).round())).save(file)
check=np.array(Image.open(file))
assert check.shape==(3072,3072) and check.dtype==np.uint16
y=check.astype(np.float32)/257
g=np.gradient(y)
shade=np.clip(.90+.46*(-g[0]-.65*g[1])/np.sqrt(1+g[0]**2+g[1]**2),.42,1.35)
stops=[0,42,61.99,62,72,100,135,160,185,215,255]
palette=np.array([(22,53,74),(40,85,104),(95,165,162),(178,178,131),(154,169,112),(122,149,96),(159,155,112),(158,146,118),(156,154,144),(210,213,207),(247,247,241)])
rgb=np.stack([np.interp(y,stops,palette[:,i])*shade for i in range(3)],axis=2)
full=Image.fromarray(rgb.clip(0,255).astype('uint8'))
# 预览聚焦首发活动区，导入文件始终保留整图
box=(100,1160,2110,2550)
im=full.crop(box).resize((1100,760),Image.Resampling.LANCZOS)
d=ImageDraw.Draw(im)
def xy(x,z): return ((x-box[0])*1100/(box[2]-box[0]),(z-box[1])*760/(box[3]-box[1]))
for c,color in zip(tracks.values(),colors):
    d.line([xy(*p[:2]) for p in c[::3]],fill=color,width=3)
font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',17)
for name,(x,z) in pads.items():
    u,v=xy(x*scale,z*scale)
    d.ellipse((u-4,v-4,u+4,v+4),fill='white',outline='#284438')
    d.text((u+6,v-24),name,font=font,fill='white',stroke_width=2,stroke_fill='#273a31')
d.rectangle((0,0,1100,45),fill='#263b35')
d.text((15,9),'一区粗地形  /  中南部局部     黄 · 主路      青 · 河岸岔路      橙 · 运矿回程',font=font,fill='white')
im.save(out/'一区_路线预览.jpg',quality=93)
lines=['# 一区 3072 粗地形 v01','','基于现存 2048 Gaea 实装高度图放大后局部重塑河谷和道路。保留北部山脉、死海和原地标大致位置；本轮没有重新做 Gaea 侵蚀。河道为与海相通的低地水道，海平面统一 Y=62。预览彩线表示地面中心线，路面材质留待后续。','','WorldPainter 高度图比例 100%，左上 X=0、Z=0，北为 −Z。16 位值 0–65535 映射至 Y=0–255，水面 Y=62。','','|预留位置|X|地面 Y|Z|','|---|---:|---:|---:|']
for name,(x,z) in pads.items():
    x,z=np.rint(np.array([x,z])*scale).astype(int)
    lines.append(f'|{name}|{x}|{y[z,x]:.0f}|{z}|')
lines+=['','## 从落盘高度图回读的中心线路测','','|路段|水平路长（格）|每 8 格最大平均坡度|最低地面 Y|','|---|---:|---:|---:|']
for k,c in tracks.items():
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c[:,:2],axis=0),axis=1))]
    t=np.arange(0,s[-1],1)
    vals=map_coordinates(y,[np.interp(t,s,c[:,1]),np.interp(t,s,c[:,0])],order=1)
    assert vals.min()>62
    lines.append(f'|{k}|{s[-1]:.0f}|{abs(vals[8:]-vals[:-8]).max()/8:.0%}|{vals.min():.1f}|')
rx,rz=np.rint(river[:,:2]).astype(int).T
assert y[rz,rx].max()<62
lines+=['','河槽中心全线低于水面，五段道路中心全线高于水面。只验高度图；进服步行、视距、建筑占地待实测。','', '调整时复制本目录，在副本中改生成脚本的路线控制点并运行；旧地形可直接重新使用。']
(out/'导入与核对.md').write_text('\n'.join(lines),encoding='utf-8')
print('\n'.join(lines[-11:]))

