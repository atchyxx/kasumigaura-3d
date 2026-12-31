"""光・カメラ・レンダリング設定。 blender -b 霞ヶ浦.blend -P src/shot.py -- 視点 幅 サンプル 出力 [save]"""
import bpy,sys,math,os
from mathutils import Vector
S=bpy.context.scene;R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name,wid,spp,out=sys.argv[sys.argv.index('--')+1:][:4];wid=int(wid);spp=int(spp)
V={ # 位置, 注視点, 焦点距離, 太陽の方位, 高さ
'hero':((-1750,520,330),(700,-60,20),28,262,24),
'tsukuba':((1290,-880,62),(-420,1180,52),36,104,27),
'port':((420,-260,120),(-420,330,25),30,235,30),
'windmill':((905,-1530,34),(610,-1080,14),30,262,24)}
p,t,fl,SUN_AZ,SUN_EL=V[name];c=bpy.data.objects.get('カメラ') or bpy.data.objects.new('カメラ',bpy.data.cameras.new('カメラ'))
if not c.users_collection: S.collection.objects.link(c)
c.location=p;c.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler();c.data.lens=fl;c.data.clip_end=400000;c.data.clip_start=1;S.camera=c
l=bpy.data.objects.get('太陽') or bpy.data.objects.new('太陽',bpy.data.lights.new('太陽','SUN'))
if not l.users_collection: S.collection.objects.link(l)
a,e=math.radians(SUN_AZ),math.radians(SUN_EL);d=Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)));l.rotation_euler=d.to_track_quat('Z','Y').to_euler();l.data.energy=5.4;l.data.color=(1,.84,.65);l.data.angle=math.radians(.6)
w=S.world or bpy.data.worlds.new('空');S.world=w;w.use_nodes=True;N=w.node_tree.nodes;N.clear();L=w.node_tree.links
sk=N.new('ShaderNodeTexSky');sk.sky_type='MULTIPLE_SCATTERING';sk.sun_disc=False;sk.sun_elevation=e;sk.sun_rotation=a;sk.altitude=100;bg=N.new('ShaderNodeBackground');bg.inputs[1].default_value=.10;o=N.new('ShaderNodeOutputWorld');L.new(sk.outputs[0],bg.inputs[0]);L.new(bg.outputs[0],o.inputs[0])
h=bpy.data.node_groups['かすみ'].nodes;h['濃さ'].inputs[1].default_value=-26000;h['空気の色'].inputs[0].default_value=(.58,.66,.76,1);h['空気の色'].inputs[1].default_value=1.05
S.render.engine='CYCLES';S.cycles.samples=spp;S.cycles.use_denoising=True;S.cycles.denoiser='OPENIMAGEDENOISE';S.cycles.max_bounces=5;S.cycles.diffuse_bounces=3;S.cycles.use_adaptive_sampling=True;S.cycles.sample_clamp_indirect=4
pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='METAL';pr.get_devices();[setattr(q,'use',q.type=='METAL') for q in pr.devices];S.cycles.device='GPU'
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - High Contrast';S.view_settings.exposure=.06
S.render.resolution_x=wid;S.render.resolution_y=wid*9//16;S.render.resolution_percentage=100;S.render.image_settings.file_format='JPEG' if out.endswith('jpg') else 'PNG';S.render.filepath=os.path.join(R,out)
if 'save' in sys.argv: bpy.ops.wm.save_mainfile()
bpy.ops.render.render(write_still=True);print('RENDER_OK',out)
