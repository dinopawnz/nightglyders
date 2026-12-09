import sys; sys.path.insert(0,'/home/claude/ng/scripts')
import sim, numpy as np, math
from sim import COL, VIS, first_hit
from own_common import wall
print("lodge wall radius at floor level (ray inward at y 240.3 and 241.5):")
for az in range(30,181,10):
    a=math.radians(az); u=np.array([math.cos(a),0,math.sin(a)])
    out=[]
    for yy in (239.6,240.5,242.0):
        h=first_hit([COL,VIS],u*45+[0,yy,0],-u,45)
        out.append("--" if h is None else "%.1f %s"%(45-h[3],h[-1][:8]))
    print(az, out)
print("wall W(az,y):")
for az in range(60,131,10):
    print(az," ".join("%d:%.1f"%(y,wall(az,y)) for y in range(176,240,4)))
