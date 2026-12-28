import sys, numpy as np
from cineweave.animation.character import cast
from cineweave.animation.core import char, gpkit as gk
cid=sys.argv[1]; out=sys.argv[2]
F=dict(turn=0.0,yaw=0.0,far_mid=1.0,near_mid=1.0)
P=[dict(F,arm_f=(-66,-80),arm_n=(-114,-100)), dict(F,arm_f=(-66,-80),arm_n=(168,132)), dict(F,arm_f=(28,48),arm_n=(152,132)), dict(F,arm_f=(-55,-118),arm_n=(-114,-100))]
gk.setup_scene(2400,1300,frames=(1,1),frame_width=12.0,bg="#f3ead8",samples=8)
d=gk.frame(gk.layer(gk.gp_object("c"),"c"),1)
ch=cast.load(cid,"daily")
for i,kw in enumerate(P):
    x=-4.5+3*i
    ch.draw(ch.pen(d,char.Light(1.0),lambda q,x=x: np.asarray(q,float)+np.array([x,-2.3]),boil_amp=0.0),ch.pose(emotion="happy",**kw))
gk.render_still(out)
