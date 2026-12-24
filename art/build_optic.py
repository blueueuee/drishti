"""Run with Blender's Python. Build a separate scene and export vertex data."""
import bpy, math, struct
from math import sin,cos,pi
from pathlib import Path
base=Path(__file__).resolve().parents[1]
scene=bpy.data.scenes.new("Drishti | Objective")
colors=[(.23,.24,.26),(.82,.84,.87),(.06,.066,.08),(.27,.51,.83),(.05,.12,.26),(.5,.54,.61)]
mats=[]
for name,col in zip(['Titanium','Polished edge','Carbon','Sapphire','Optical glass','Brushed alloy'],colors):
    m=bpy.data.materials.new('Drishti / '+name)
    m.diffuse_color=(*col,1)
    m.metallic=.85
    m.roughness=.23
    mats.append(m)
data=bytearray()
def lathe(name,profile,material,stage,n=192,reps=1,width=1,shift=0):
    vertices=[];faces=[]
    for j in range(reps):
        start=len(vertices)
        for i in range(n+1):
            a=shift+2*pi*(j+width*i/n)/reps
            for r,z in profile:vertices.append((r*cos(a),r*sin(a),z))
        k=len(profile)
        for i in range(n):
            a=start+i*k
            for l in range(k):
                b=a+l;c=a+(l+1)%k
                faces.append((b,b+k,c+k,c))
        if width<1:
            faces.extend([tuple(range(start,start+k)),tuple(reversed(range(start+k*n,start+k*(n+1))))])
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mats[material])
    obj['assembly']=stage
    mesh.calc_loop_triangles()
    for t in mesh.loop_triangles:
        for idx in t.vertices:
            data.extend(struct.pack('<8f',*mesh.vertices[idx].co,*t.normal,material,stage))
def ring(name,r,hole,z,d,mat,stage,b=.014,**kw):
    b=min(b,d*.4,(r-hole)*.4)
    lathe(name,[(r-b,z),(r,z+b),(r,z+d-b),(r-b,z+d),(hole+b,z+d),(hole,z+d-b),(hole,z+b),(hole+b,z)],mat,stage,**kw)
ring('Sensor housing',1.23,.66,-.72,.29,0,-2,.055)
ring('Bayonet',1.17,.7,-.81,.09,1,-2)
ring('Back grip',1.25,1.22,-.68,.18,5,-2,n=1,reps=144,width=.58)
ring('Sensor face',1.16,.67,-.43,.045,1,-2)
ring('Depth scale',1.31,.73,-.32,.18,5,-1,.03)
ring('Depth ridges',1.325,1.30,-.298,.12,2,-1,n=1,reps=200,width=.32)
ring('Scale bevel',1.31,.75,-.14,.036,1,-1)
ring('Blue spacer',1.19,.72,-.098,.045,3,-1)
ring('Barrel',1.35,.78,.058,.29,2,0,.045)
ring('Focus grip',1.38,1.338,.09,.215,0,0,n=1,reps=160,width=.72)
ring('Retainer',1.38,.81,.321,.085,1,0,.02)
ring('Focus lip',1.32,.79,.407,.046,0,0)
ring('Aperture',1.285,.85,.56,.12,0,1,.025)
ring('Aperture rim',1.29,1.245,.679,.027,1,1)
ring('Aperture inner',1.006,.858,.681,.032,1,1)
ring('Aperture markings',1.223,1.115,.684,.012,1,1,n=1,reps=60,width=.12)
ring('Front shell',1.23,.83,.793,.18,5,2,.04)
ring('Front knurl',1.239,1.222,.837,.089,2,2,n=1,reps=170,width=.43)
ring('Front bezel',1.218,.815,.971,.066,2,2,.019)
ring('Front chrome',1.221,1.18,1.023,.033,1,2)
ring('Index',1.14,1.078,1.038,.006,5,2,n=1,reps=120,width=.135)
ring('Long index',1.15,1.015,1.039,.007,1,2,n=1,reps=12,width=.044)
ring('Blue pointer',1.16,1.002,1.044,.01,3,2,n=3,reps=1,width=.013,shift=1.53)
for i in range(6):ring('Baffle '+str(i),1.002-.031*i,.959-.031*i,1.04-.018*i,.022,0 if i%2 else 5,2)
ring('Gasket',.822,.756,.937,.057,3,2)
lathe('Aspheric glass',[(0,.89),(.78,.89)]+[(.78*cos(i*pi/48),.94+.21*sin(i*pi/48)) for i in range(25)],4,2)
(base/'studio'/'optic.bin').write_bytes(data)
bpy.data.libraries.write(str(base/'art'/'Objective.blend'),{scene},compress=True)
result=dict(parts=len(scene.objects),triangles=len(data)//96,bytes=len(data))

