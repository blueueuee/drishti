import bpy,math
from mathutils import Vector
from pathlib import Path
s=bpy.context.scene
for o in list(s.objects):
    o.location.z=o['assembly']*.22
    if o.name.startswith("Aspheric"):
        for f in o.data.polygons:f.use_smooth=True
for m in bpy.data.materials:
    if not m.name.startswith('Drishti'):continue
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=tuple(c**1.6 for c in m.diffuse_color[:3])+(1,)
    bs.inputs['Metallic'].default_value=.88
    bs.inputs['Roughness'].default_value=.195
    if 'glass' in m.name:
        bs.inputs['Roughness'].default_value=.115
        bs.inputs['Coat Weight'].default_value=.6
        bs.inputs['Base Color'].default_value=(.012,.043,.12,1)
def point(obj,pos):
    s.collection.objects.link(obj)
    obj.location=pos
    obj.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
c=bpy.data.cameras.new('Portrait')
c.type='ORTHO'
c.ortho_scale=4.22
s.camera=bpy.data.objects.new('Portrait',c)
point(s.camera,(-5,-3,5.8))
s.camera.rotation_euler.rotate_axis('Z',.98)
s.world=bpy.data.worlds.new('Studio')
s.world.color=(.14,.16,.21)
for pos,w,h,p,col in [((3,1,5),5,2,450,(.9,.94,1)),((-2,4,2),2,5,500,(1,1,1)),((0,-5,-3),4,1,640,(.66,.78,1)),((-5,0,-1),.6,5,280,(1,1,1)),((3,-4,3),.6,3,140,(.44,.65,1))]:
    l=bpy.data.lights.new('Strip','AREA');l.energy=p;l.shape='RECTANGLE';l.size=w;l.size_y=h;l.color=col
    point(bpy.data.objects.new('Strip',l),pos)
s.render.engine='CYCLES'
s.cycles.samples=6
s.cycles.use_denoising=True
s.render.resolution_x=s.render.resolution_y=960
s.render.resolution_percentage=100
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.filepath=str(Path(bpy.data.filepath).parents[1]/'studio'/'optic.png')
bpy.ops.render.render(write_still=True)
result={'image':s.render.filepath}
