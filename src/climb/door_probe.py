import sys; sys.path.insert(0,'/home/claude/ng/scripts')
import sim, numpy as np, math
from sim import COL, VIS, first_hit
from own_common import wall, polar
for k,(az,y) in enumerate([(202.8554314879859,79.759),(325.2596770475098,159.519)]):
    r1=wall(az,y+3)-0.05; a=math.radians(az); u=np.array([math.cos(a),0,math.sin(a)]); s=np.array([-math.sin(a),0,math.cos(a)])
    print("bridge",k+1,"r1 %.2f"%r1)
    for along in (-6,-4,-2,0,1,2):
        row=[]
        for side in (-8,-6,-5,-4,-3,-2,2,3,4,5,6,8):
            p=u*(r1+along)+s*side
            dn=first_hit([COL],p+[0,y+4,0],np.array([0,-1,0]),12); up=first_hit([COL],p+[0,y+0.3,0],np.array([0,1,0]),12)
            row.append("%s|%s"%("--" if dn is None else "%.1f"%(dn[0][1]-y),"--" if up is None else "%.1f"%(up[0][1]-y)))
        print(" along %+d:"%along," ".join(row))
    # wall face distance sideways at y+1
    for side in (-9,-7,-5,-3,3,5,7,9):
        p=s*side+[0,y+1.0,0]; h=first_hit([COL],p+u*5,u,80); print("   side %+d wall at r %.1f %s"%(side,(h[3]+5) if h else -1,h[-1] if h else ""))
