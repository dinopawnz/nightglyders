"""Survey the trunk's hollow: wall radius per height+azimuth (collider), and everything solid inside (vertical rays)."""
import sys; sys.path.insert(0,'/home/claude/ng/scripts')
import sim, numpy as np, math, json
from sim import COL, VIS, first_hit
out={"wall":{}, "col_up":[], "vis_up":[]}
AZ=list(np.arange(0,360,5.0))
for y in range(-2, 246, 2):
    row=[]
    for az in AZ:
        a=math.radians(az); d=np.array([math.cos(a),0,math.sin(a)])
        h=first_hit([COL],np.array([0,y,0])+d*3.0,d,120)
        hv=first_hit([VIS],np.array([0,y,0])+d*3.0,d,120)
        row.append([None if h is None else round(float(h[3])+3,2), None if h is None else str(h[-1]),
                    None if hv is None else round(float(hv[3])+3,2), None if hv is None else str(hv[-1])])
    out["wall"][y]=row
# vertical: from roots floor upward, list all hits along each column (colliders)
for r in (5,8,12,16,20,24,28,32):
    for az in np.arange(0,360,10.0):
        a=math.radians(az); x,z=r*math.cos(a),r*math.sin(a)
        o=np.array([x,-1.0,z]); hits=[]
        while o[1]<250:
            h=first_hit([COL],o,np.array([0,1,0]),260)
            if h is None: break
            hits.append([round(float(h[0][1]),2),str(h[-1])]); o=np.array([x,float(h[0][1])+0.05,z])
            if len(hits)>40: break
        out["col_up"].append([r,float(az),hits])
json.dump(out,open('/home/claude/ng/climb/survey.json','w'))
print("done")
