import bpy, math, bmesh
from mathutils import Vector
from pathlib import Path
s=bpy.data.scenes.new("Drishti | Signal layer")
def mat(name,rgb,metal=.8,glow=0):
 m=bpy.data.materials.new(name);m.use_nodes=True
 n=m.node_tree.nodes.get('Principled BSDF')
 n.inputs['Base Color'].default_value=(*rgb,1)
 n.inputs['Metallic'].default_value=metal
 n.inputs['Roughness'].default_value=.23
 n.inputs['Emission Color'].default_value=(*rgb,1)
 n.inputs['Emission Strength'].default_value=glow
 return m
steel=mat('Titanium',(.32,.4,.51))
dark=mat('Graphite',(.026,.043,.067))
ice=mat('Sensor',(.25,.61,1),.36,2)
def part(name,p,size,m,bevel=0,round=False):
 mesh=bpy.data.meshes.new(name)
 b=bmesh.new()
 if round:bmesh.ops.create_cone(b,cap_ends=True,segments=96,radius1=.5,radius2=.5,depth=1)
 else:bmesh.ops.create_cube(b,size=1)
 for v in b.verts:v.co=Vector([v.co[i]*size[i] for i in range(3)])
 b.to_mesh(mesh);b.free()
 o=bpy.data.objects.new(name,mesh);s.collection.objects.link(o);o.location=p
 mesh.materials.append(m)
 if bevel:
  mod=o.modifiers.new("Chamfer","BEVEL");mod.width=bevel;mod.segments=6
  o.modifiers.new("Normals","WEIGHTED_NORMAL")
for i,(z,w,h,m) in enumerate([(0,3,.15,steel),(.09,2.93,.04,ice),(.17,3,.13,dark),(.234,2.83,.018,steel),(.245,2.79,.016,dark)]):
 part("Substrate",(0,0,z),(w,w,h),m,h*.44)
for i,(w,m) in enumerate([(1.85,steel),(1.74,dark),(1.35,ice),(1.31,steel),(1.23,dark),(.59,steel),(.44,ice)]):
 part("Sensor",(0,0,.259+.014*i),(w,w,.024),m,.009,True)
for a in [-1,1]:
 for b in [-1,1]:
  part("Bolt",(1.22*a,1.22*b,.265),(.12,.12,.03),steel,.01,True)
  for j in range(9):
   part('Trace',(a*(.16+j*.11),b*1.21,.26),(.033,.22,.012),ice if j==3 else steel)
   part('Bus',(a*1.2,b*(.12+j*.114),.26),(.27,.024,.012),steel)
def point(data,pos):
 o=bpy.data.objects.new(data.name,data);s.collection.objects.link(o);o.location=pos
 o.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
 return o
c=bpy.data.cameras.new('Signal');c.type='ORTHO';c.ortho_scale=4.45;s.camera=point(c,(5,-6,4.4))
s.world=bpy.data.worlds.new('Layer world');s.world.color=(.17,.19,.26)
for pos,power,size in [((3,-4,5),500,4),((-4,5,4),430,3),((-2,-5,1),300,2),((4,3,2),340,5)]:
 l=bpy.data.lights.new("Softbox","AREA");l.energy=power;l.size=size;point(l,pos)
s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.use_denoising=True
s.render.resolution_x=900;s.render.resolution_y=548;s.render.resolution_percentage=100
s.render.film_transparent=True;s.render.image_settings.file_format='PNG'
s.render.filepath=str(Path(__file__).resolve().parents[1]/'studio'/'layer.png')
bpy.ops.render.render(scene=s.name,write_still=True)
result={'path':s.render.filepath}
