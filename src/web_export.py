"""霞ヶ浦.blend から Three.js 用の GLB(Draco 圧縮) を書き出す"""
import bpy,os,numpy as np,shutil
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));B=R+'/data/build/';W=R+'/web/data/'
def simple(m,img=None):
    nt=m.node_tree;nt.nodes.clear();o=nt.nodes.new('ShaderNodeOutputMaterial');b=nt.nodes.new('ShaderNodeBsdfPrincipled');b.inputs['Roughness'].default_value=.8;nt.links.new(b.outputs[0],o.inputs[0])
    if img: t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(img,check_existing=True);nt.links.new(t.outputs[0],b.inputs[0])
for m in bpy.data.materials: simple(m)
EN={'地形_中心':'terrain','地形_周辺':'mid','地形_遠景':'far','建物_屋根':'roofs','建物_屋根色':'roofcol','建物_壁':'walls'}
def out(names,f,**k):
    bpy.ops.object.select_all(action='DESELECT')
    for n in names: bpy.data.objects[n].select_set(True)
    bpy.ops.export_scene.gltf(filepath=W+f,use_selection=True,export_format='GLB',export_yup=True,export_apply=False,export_animations=False,export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,export_draco_position_quantization=16,export_draco_texcoord_quantization=16,export_draco_normal_quantization=10,**k)
for a,b in EN.items(): bpy.data.objects[a].name=b
out(list(EN.values()),'city.glb',export_normals=False,export_vertex_color='ACTIVE')
# 樹冠: 近景320面・遠景80面
c=bpy.data.collections['樹木の型'];c.hide_viewport=False;names=[]
for k in range(3):
    s=bpy.data.objects[f'樹冠_{k}']
    for tag,r in(('near',.36),('far',.0625)):
        o=s.copy();o.data=s.data.copy();o.name=f'crown_{tag}_{k}';bpy.context.scene.collection.objects.link(o);sm=o.modifiers.new('s','SMOOTH');sm.factor=.5;sm.iterations=7;d=o.modifiers.new('d','DECIMATE');d.ratio=r;names.append(o.name)
bpy.context.view_layer.update();bpy.ops.object.select_all(action='DESELECT')
for n in names: bpy.data.objects[n].select_set(True)
bpy.ops.export_scene.gltf(filepath=W+'crowns.glb',use_selection=True,export_format='GLB',export_apply=True,export_materials='NONE',export_animations=False)
t=np.load(B+'trees.npy').astype('<f4');t.tofile(W+'trees.bin')
for f in('core.jpg','mid.jpg','far.jpg','water_core.png','water_mid.png','water_far.png','night.png','lamps.bin'): shutil.copy(B+f,W+f)
print('EXPORT_OK')
