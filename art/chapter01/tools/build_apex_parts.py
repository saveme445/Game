"""Cut editable visible parts from the existing Apex concept sheet, not a redraw.
Input coordinates are measured on a 700x875 reference preview. Hidden surfaces
are not reconstructed; this is a registration and joint test, not final art.
Run from repo root: python art/chapter01/tools/build_apex_parts.py
"""
from pathlib import Path
import json
from PIL import Image,ImageDraw
import numpy as np
import cv2
ROOT=Path(__file__).resolve().parents[1]
PARTS=[
 ('cape_left','torso',(181,141),[(183,137),(166,138),(158,158),(143,178),(147,188),(128,205),(136,208),(115,231),(130,226),(110,250),(121,246),(101,268),(110,263),(85,288),(100,283),(80,311),(66,334),(86,324),(84,349),(97,337),(105,363),(105,384),(114,373),(123,394),(137,378),(150,400),(151,428),(160,419),(170,438),(182,409),(185,366),(184,318),(184,260)]),
 ('cape_right','torso',(257,138),[(247,125),(267,126),(282,139),(301,152),(294,158),(309,174),(306,184),(317,208),(316,236),(327,260),(323,279),(340,308),(354,324),(344,327),(353,341),(342,337),(332,351),(320,343),(315,363),(304,352),(302,389),(293,378),(288,405),(278,392),(271,412),(260,377),(250,280),(251,206)]),
 ('leg_left','torso',(190,285),[(163,264),(188,262),(214,287),(209,319),(203,346),(200,368),(202,389),(196,420),(190,441),(196,461),(202,482),(194,498),(177,506),(134,507),(135,499),(151,489),(166,477),(166,455),(165,435),(175,405),(173,383),(162,363),(160,338),(167,311)]),
 ('leg_right','torso',(231,286),[(218,264),(251,264),(269,294),(269,322),(274,349),(272,382),(279,410),(280,432),(285,456),(295,478),(309,496),(316,515),(315,524),(278,524),(274,513),(271,491),(267,474),(263,454),(252,433),(247,416),(241,403),(238,386),(230,364),(224,336),(220,309)]),
 ('torso',None,(216,285),[(187,126),(205,116),(229,119),(246,128),(265,149),(276,168),(272,188),(256,203),(255,224),(262,256),(251,276),(267,296),(252,314),(239,333),(224,312),(208,327),(192,314),(177,330),(168,310),(172,290),(166,274),(173,249),(178,221),(171,193),(175,157)]),
 ('head','torso',(219,127),[(185,91),(194,83),(190,77),(202,74),(199,68),(213,64),(228,65),(243,74),(248,83),(253,95),(245,92),(248,108),(239,115),(230,120),(229,130),(209,137),(198,128),(203,116),(194,106),(190,98)]),
 ('arm_left','torso',(173,169),[(166,151),(184,152),(191,164),(186,184),(181,199),(175,224),(168,246),(160,263),(154,278),(158,291),(150,300),(139,297),(131,284),(135,271),(137,256),(141,240),(148,221),(151,201),(155,181)]),
 ('sword','arm_left',(142,290),[(132,294),(141,295),(143,304),(149,310),(144,315),(136,315),(133,329),(122,361),(109,395),(96,427),(80,467),(63,515),(66,486),(77,450),(91,411),(104,375),(116,344),(122,316),(119,306),(124,301),(131,304)]),
 ('arm_right','torso',(277,172),[(260,151),(278,151),(292,163),(299,182),(296,202),(304,222),(301,247),(293,271),(288,289),(276,299),(266,292),(266,281),(274,264),(278,244),(273,223),(273,207),(263,191),(255,175)])
]
def main():
    src=ROOT/'concepts'/'apex.png';out=ROOT/'rigs'/'apex';out.mkdir(parents=True,exist_ok=True)
    source=Image.open(src).convert('RGB');sx=source.width/700;sy=source.height/875
    rows=[];whole=Image.new('RGBA',source.size)
    for name,parent,pivot,poly in PARTS:
        points=[(round(x*sx),round(y*sy)) for x,y in poly];mask=Image.new('L',source.size);ImageDraw.Draw(mask).polygon(points,fill=255)
        if name in ('cape_left','cape_right'):
            m=np.array(mask);pix=np.asarray(source).astype(np.int16)
            paper=(pix[:,:,0]>190)&(pix[:,:,1]>170)&(pix[:,:,2]>145)&(pix[:,:,0]-pix[:,:,2]>12)
            candidate=((m==0)|paper).astype(np.uint8)
            _,labels=cv2.connectedComponents(candidate,connectivity=8)
            edge=labels[0,0];m[(labels==edge)&paper]=0
            n,cc,stats,_=cv2.connectedComponentsWithStats((m>0).astype(np.uint8),connectivity=8)
            if n>1:
                largest=1+np.argmax(stats[1:,cv2.CC_STAT_AREA]);m[cc!=largest]=0
            mask=Image.fromarray(m)
        layer=source.copy();layer.putalpha(mask);box=mask.getbbox();crop=layer.crop(box);crop.save(out/(name+'.png'))
        whole.alpha_composite(layer);rows.append(dict(id=name,parent=parent,image=name+'.png',origin=list(box[:2]),pivot=[round(pivot[0]*sx),round(pivot[1]*sy)],local_pivot=[round(pivot[0]*sx)-box[0],round(pivot[1]*sy)-box[1]],size=list(crop.size)))
    rect=whole.getbbox();whole.crop(rect).save(out/'rest-pose.png')
    data=dict(schema=1,character='apex',status='rough cutout / visible surfaces only',source='../../concepts/apex.png',canvas=list(source.size),root=[round(216*sx),round(285*sy)],draw_order=[r['id'] for r in rows],parts=rows)
    (out/'rig.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print('APEX_PARTS_OK',len(rows),rect)
if __name__=='__main__':main()
