import random, math
from datetime import datetime,timedelta
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from src.db import ROOT,connect,init_db

def make_photo(path,kind,seed):
    rng=np.random.default_rng(seed); base=rng.normal(115,14,(220,320)).clip(0,255).astype("uint8")
    im=Image.fromarray(base,"L").convert("RGB").filter(ImageFilter.GaussianBlur(0.5))
    d=ImageDraw.Draw(im);x=160;y=110
    if kind=="Scratch":d.line((60,155,260,70),fill=(32,32,32),width=5)
    elif kind=="Particle":d.ellipse((x-13,y-13,x+13,y+13),fill=(38,38,38),outline="white",width=2)
    elif kind=="Pit":d.ellipse((x-20,y-20,x+20,y+20),fill=(45,45,45),outline=(190,190,190),width=4)
    elif kind=="Dent":d.ellipse((x-25,y-15,x+25,y+15),outline=(35,35,35),width=5)
    elif kind=="Contamination":
        for _ in range(90):
            a=int(rng.integers(130,190));b=int(rng.integers(85,135))
            d.ellipse((a,b,a+2,b+2),fill=(25,25,25))
    else:d.polygon([(135,100),(185,90),(165,135)],fill=(40,40,40))
    im.save(path,quality=85)

def main():
    init_db();rng=random.Random(23);np.random.seed(23)
    images=ROOT/"data"/"images";images.mkdir(parents=True,exist_ok=True)
    types=["Particle","Pit","Scratch","Dent","Contamination","Chipping"]
    with connect() as con:
        for table in ("defect_reviews","defect_images","defects","inspection_records","substrates","spc_specs"):
            con.execute("DELETE FROM "+table)
        for wi in range(1,19):
            sid=f"SUB-{wi:04d}";iid=f"INS-{wi:04d}";stype="Quartz" if wi%2 else "Wafer"
            size=[4,6,8][wi%3];shape="circle" if stype=="Wafer" else "square"
            side=size*2.54;area=math.pi*(side/2)**2 if shape=="circle" else side**2
            step=["Polishing","Cleaning","Grinding","Inspection"][wi%4]
            equip=["POL-01","POL-02","GRD-01","CLN-01"][wi%4]
            con.execute("INSERT INTO substrates VALUES (?,?,?,?,?,?,?,?,?,?,?)",
              (sid,f"LOT-{(wi-1)//3+1:03d}",["Fab-A","Fab-B"][wi%2],stype,shape,size,area,
               "Wafer-Polish" if stype=="Wafer" else "Quartz-Finish",step,equip,
               "Polisher" if "POL" in equip else "Grinder" if "GRD" in equip else "Cleaner"))
            dt=datetime(2026,10,1,8)-timedelta(days=18-wi)
            con.execute("INSERT INTO inspection_records VALUES (?,?,?,?,?)",
              (iid,sid,"INSPECT-01" if wi%2 else "INSPECT-02",
               "Recipe-Wafer-v3" if stype=="Wafer" else "Recipe-Quartz-v2",dt.isoformat()))
            for di in range(int(np.random.poisson(12)+5)):
                kind=rng.choice(types);theta=rng.random()*2*math.pi
                radius=(size*25.4/2)*.9*math.sqrt(rng.random())
                x=radius*math.cos(theta);y=radius*math.sin(theta)
                length=rng.uniform(.5,18);width=rng.uniform(.3,min(8,length))
                area_um=length*width*.72;diam=math.sqrt(4*area_um/math.pi)
                did=f"DEF-{wi:04d}-{di+1:03d}"
                con.execute("INSERT INTO defects VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                  (did,iid,kind,round(x,3),round(y,3),round(length,2),round(width,2),
                   round(area_um,2),round(diam,2),rng.choice(["Low","Medium","High"]),
                   round(rng.uniform(.72,.99),2),"Pending Review"))
                path=images/(did+".jpg");make_photo(path,kind,wi*1000+di)
                con.execute("INSERT INTO defect_images(defect_id,image_path,image_kind) VALUES (?,?,?)",
                  (did,"data/images/"+path.name,"Original"))
        con.execute("""INSERT INTO spc_specs
          (substrate_type,size_inch,process_step,metric,unit,lsl,target,usl,effective_from,version,active)
          VALUES ('Wafer',6,'Polishing','缺陷数量','个/片',0,18,45,'2026-01-01',1,1)""")
    print("Synthetic sample data generated.")

if __name__=="__main__":main()
