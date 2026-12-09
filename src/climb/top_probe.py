import sys; sys.path.insert(0,'/home/claude/ng/scripts')
import sim, numpy as np, math
from sim import COL, VIS, first_hit
for az in range(0,360,15):
    row=[]
    for r in (18,20,22,24,26,28,30):
        a=math.radians(az); x,z=r*math.cos(a),r*math.sin(a)
        dn=first_hit([COL,VIS],np.array([x,275,z]),np.array([0,-1,0]),40)
        up=first_hit([COL],np.array([x,200,z]),np.array([0,1,0]),60)
        row.append("%s/%s"%("--" if dn is None else "%.1f%s"%(dn[0][1],dn[-1][:2]),"--" if up is None else "%.1f"%up[0][1]))
    print("%3d"%az," ".join(row))
