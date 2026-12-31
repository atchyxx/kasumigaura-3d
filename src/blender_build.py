"""Blender: 地形・湖・橋・建物・樹木を組み立てて .blend を保存する"""
import bpy,numpy as np,json,os,math
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));B=R+'/data/build/'
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
col=lambda n:(lambda c:(S.collection.children.link(c),c)[1])(bpy.data.collections.new(n))
cT,cB,cV,cM=col('地形'),col('建物'),col('樹木'),col('樹木の型')
def mesh(name,v,f,c,uv=None,smooth=False,vcol=None,k=3):
    m=bpy.data.meshes.new(name);n=len(f);m.vertices.add(len(v));m.vertices.foreach_set('co',np.asarray(v,'f4').ravel());m.loops.add(n*k);m.loops.foreach_set('vertex_index',np.asarray(f,'i4').ravel())
    m.polygons.add(n);m.polygons.foreach_set('loop_start',np.arange(n,dtype='i4')*k);m.polygons.foreach_set('use_smooth',np.full(n,smooth))
    if uv is not None: m.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(uv,'f4').ravel())
    if vcol is not None: a=m.color_attributes.new('Col','BYTE_COLOR','CORNER');a.data.foreach_set('color',np.c_[vcol,np.ones(len(vcol))].astype('f4').ravel())
    m.update(calc_edges=True);o=bpy.data.objects.new(name,m);c.objects.link(o);return o
def weld(v,u):   # 重複頂点をまとめる(uv はループ側に残す)
    q=np.round(v.reshape(-1,3)*200).astype('i8');key=(q[:,0]+2**21)*2**40+(q[:,1]+2**21)*2**18+(q[:,2]+2**12);_,i,j=np.unique(key,return_index=True,return_inverse=True);f=j.reshape(-1,3)
    g=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2]);return v.reshape(-1,3)[i],f[g],g
BX={'core':((-1680,-1540,1680,1540),5),'mid':((-8000,-8000,8000,8000),25),'far':((-14400,-19200,34560,21120),80)}
def cuv(p,k='core'): b=BX[k][0];return np.stack([(p[...,0]-b[0])/(b[2]-b[0]),(p[...,1]-b[1])/(b[3]-b[1])],-1)
# ---- 材質
def mat(name,img=None,rough=.85,alpha=None):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;b=n['Principled BSDF'];b.inputs['Roughness'].default_value=rough;b.inputs['Specular IOR Level'].default_value=.25
    if img: t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(img,check_existing=True);t.name='写真';hs=n.new('ShaderNodeHueSaturation');hs.inputs['Value'].default_value=.66 if name[:2] in('建物','屋根') else .8;hs.inputs['Saturation'].default_value=1.12;m.node_tree.links.new(t.outputs[0],hs.inputs['Color']);m.node_tree.links.new(hs.outputs[0],b.inputs['Base Color'])
    return m
mG={k:mat(n,B+k+'.jpg',.95) for k,n in(('core','地形_中心'),('mid','地形_周辺'),('far','地形_遠景'))};mRoof,mWall,mCol=mat('屋根',B+'core.jpg',.7),mat('壁'),mat('屋根_色',None,.7)
nt=mCol.node_tree;a=nt.nodes.new('ShaderNodeVertexColor');a.layer_name='Col';nt.links.new(a.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
# 水面: 湖・川
for k,m in mG.items():
    nt=m.node_tree;N=nt.nodes;L=nt.links;b=N['Principled BSDF'];w=N.new('ShaderNodeTexImage');w.image=bpy.data.images.load(B+f'water_{k}.png');w.image.colorspace_settings.name='Non-Color';w.name='水面'
    wb=N.new('ShaderNodeBsdfPrincipled');wb.name='水';wb.inputs['Base Color'].default_value=(.020,.040,.036,1);wb.inputs['Roughness'].default_value=.10;wb.inputs['Specular IOR Level'].default_value=.5
    g=N.new('ShaderNodeNewGeometry');no=N.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=.35;no.inputs['Detail'].default_value=7;L.new(g.outputs['Position'],no.inputs['Vector']);n2=N.new('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=.006;n2.inputs['Detail'].default_value=3;L.new(g.outputs['Position'],n2.inputs['Vector'])
    bp=N.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.22;L.new(n2.outputs[0],bp.inputs['Strength']);L.new(no.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],wb.inputs['Normal'])
    mx=N.new('ShaderNodeMixShader');L.new(w.outputs[0],mx.inputs[0]);L.new(b.outputs[0],mx.inputs[1]);L.new(wb.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],N['Material Output'].inputs[0])
# 壁の窓
nt=mWall.node_tree;N=nt.nodes;L=nt.links;a=N.new('ShaderNodeVertexColor');a.layer_name='Col';u=N.new('ShaderNodeUVMap');br=N.new('ShaderNodeTexBrick');br.offset=0;L.new(u.outputs[0],br.inputs['Vector']);L.new(a.outputs[0],br.inputs['Mortar'])
for k,v in {'Color1':(.07,.085,.10,1),'Color2':(.20,.22,.24,1),'Scale':1,'Mortar Size':.62,'Mortar Smooth':.05,'Brick Width':2.6,'Row Height':3.1}.items(): br.inputs[k].default_value=v
L.new(br.outputs['Color'],N['Principled BSDF'].inputs['Base Color']);mr=N.new('ShaderNodeMapRange');mr.inputs[3].default_value=.15;mr.inputs[4].default_value=.85;L.new(br.outputs['Fac'],mr.inputs[0]);L.new(mr.outputs[0],N['Principled BSDF'].inputs['Roughness'])
# ---- 地形
def grid(H,b,st):
    h,w=H.shape;X,Y=np.meshgrid(b[0]+np.arange(w)*st,b[3]-np.arange(h)*st);i=np.arange(h*w).reshape(h,w);return np.stack([X,Y,H],-1).reshape(-1,3),np.stack([i[1:,:-1],i[1:,1:],i[:-1,1:],i[:-1,:-1]],-1),X,Y
prev=None
for k,n in(('core','地形_中心'),('mid','地形_周辺'),('far','地形_遠景')):
    H=np.load(B+f'h_{k}.npy');b,st=BX[k];v,f,X,Y=grid(H,b,st);h,w=H.shape;f=f.reshape(-1,4)
    if prev:   # 内側の地形と重なるマスは抜く(境目は1マス重ねて少し沈める)
        cx=X[:-1,:-1]+st/2;cy=Y[:-1,:-1]-st/2;f=f[~((cx>prev[0]+st*.5)&(cx<prev[2]-st*.5)&(cy>prev[1]+st*.5)&(cy<prev[3]-st*.5)).ravel()];e=np.minimum.reduce([v[:,0]-prev[0],prev[2]-v[:,0],v[:,1]-prev[1],prev[3]-v[:,1]]);v[:,2]-=np.where(e>=st-1,6 if k=='mid' else 14,np.where(e>1,np.where(v[:,2]<.21,.01,.12),0))
    i=np.arange(H.size).reshape(H.shape);ring=np.r_[i[0,:-1],i[:-1,-1],i[-1,:0:-1],i[:0:-1,0]];sk=v[ring]-np.c_[np.zeros((len(ring),2)),np.where(v[ring,2]<.21,.02,25 if k!='far' else 60)];n0=len(v);q=np.arange(len(ring));q2=(q+1)%len(ring);m_=len(ring);v=np.r_[v,v[ring],sk];f=np.r_[f,np.stack([n0+q,n0+q2,n0+m_+q2,n0+m_+q],1)]   # 縁の頂点は分け、水面の向きを傾けない
    o=mesh(n,v,f,cT,cuv(v,k)[f.ravel()],True,k=4);o.data.materials.append(mG[k]);prev=b
# 地平線の下を埋める大地
o=mesh('地形_果て',np.array([[-1.5e5,-1.5e5,-3],[1.5e5,-1.5e5,-3],[1.5e5,1.5e5,-3],[-1.5e5,1.5e5,-3]]),np.array([[0,1,2,3]]),cT,k=4);m=mat('大地',None,1);m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.10,.12,.09,1);o.data.materials.append(m)
# ---- 建物と橋
M_=np.load(B+'mesh.npz')
v,f,g=weld(M_['rv'],None);o=mesh('建物_屋根',v,f,cB,cuv(v)[f.ravel()]);o.data.materials.append(mRoof)
v,f,g=weld(M_['qv'],None);o=mesh('建物_屋根色',v,f,cB,vcol=np.repeat(M_['qc'][g]**2.2,3,0));o.data.materials.append(mCol)
v,f,g=weld(M_['wv'],None);o=mesh('建物_壁',v,f,cB,M_['wu'][g].reshape(-1,2),vcol=np.repeat(M_['wc'][g]**1.8*.8,3,0));o.data.materials.append(mWall)
# ---- 樹木の型(不規則な樹冠3種)
from mathutils import noise,Vector
mTree=mat('樹木',None,.9);nt=mTree.node_tree;N=nt.nodes;L=nt.links;a=N.new('ShaderNodeAttribute');a.attribute_type='INSTANCER';a.attribute_name='tint';ob=N.new('ShaderNodeTexCoord');no=N.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=7;no.inputs['Detail'].default_value=5;L.new(ob.outputs['Object'],no.inputs['Vector'])
mr=N.new('ShaderNodeMapRange');mr.inputs[1].default_value=.3;mr.inputs[2].default_value=.7;mr.inputs[3].default_value=.45;mr.inputs[4].default_value=1.35;L.new(no.outputs[0],mr.inputs[0]);vm=N.new('ShaderNodeVectorMath');vm.operation='SCALE';L.new(a.outputs['Color'],vm.inputs[0]);L.new(mr.outputs[0],vm.inputs['Scale']);L.new(vm.outputs[0],N['Principled BSDF'].inputs['Base Color'])
bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=1;bp.inputs['Distance'].default_value=.6;L.new(no.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],N['Principled BSDF'].inputs['Normal'])
for k in range(3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=1);o=bpy.context.object;o.name=f'樹冠_{k}';[c.objects.unlink(o) for c in list(o.users_collection)];cM.objects.link(o)
    for q in o.data.vertices:
        c=q.co.normalized();s=Vector((k*9.1,3,1));lob=1-noise.cell(c*0) *0-min(noise.voronoi(c*1.9+s)[0][0],1)*.55;d=lob*1.12+.16*noise.noise(c*4+s)+.09*noise.noise(c*9+s);q.co=Vector((c.x*d,c.y*d,.62+c.z*d*(.42 if c.z>0 else .30)))
    o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons));o.data.materials.append(mTree)
t=np.load(B+'trees.npy');m=bpy.data.meshes.new('樹木の位置');m.vertices.add(len(t));m.vertices.foreach_set('co',t[:,:3].ravel())
lin=np.where(t[:,5:8]<.04045,t[:,5:8]/12.92,((t[:,5:8]+.055)/1.055)**2.4);rg=np.random.default_rng(3)
for n,ty,dat in(('sc','FLOAT_VECTOR',np.c_[t[:,3],t[:,3]*rg.uniform(.85,1.15,len(t)),t[:,4]]),('tint','FLOAT_VECTOR',lin),('rot','FLOAT',rg.uniform(0,6.283,len(t))),('kind','INT',rg.integers(0,3,len(t)))):
    at=m.attributes.new(n,ty,'POINT');at.data.foreach_set('vector' if ty=='FLOAT_VECTOR' else 'value',np.asarray(dat,'i4' if ty=='INT' else 'f4').ravel())
o=bpy.data.objects.new('樹木',m);cV.objects.link(o);g=bpy.data.node_groups.new('樹木を並べる','GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');N=g.nodes;L=g.links
gi,go,mp,ip,ci,cr=[N.new(x) for x in('NodeGroupInput','NodeGroupOutput','GeometryNodeMeshToPoints','GeometryNodeInstanceOnPoints','GeometryNodeCollectionInfo','ShaderNodeCombineXYZ')]
def at(n,ty): a=N.new('GeometryNodeInputNamedAttribute');a.data_type=ty;a.inputs['Name'].default_value=n;return a.outputs['Attribute']
ci.inputs['Collection'].default_value=cM;ci.inputs['Separate Children'].default_value=True;ci.inputs['Reset Children'].default_value=True
L.new(gi.outputs[0],mp.inputs['Mesh']);L.new(mp.outputs[0],ip.inputs['Points']);L.new(ci.outputs[0],ip.inputs['Instance']);ip.inputs['Pick Instance'].default_value=True;L.new(at('kind','INT'),ip.inputs['Instance Index']);L.new(at('rot','FLOAT'),cr.inputs['Z']);L.new(cr.outputs[0],ip.inputs['Rotation']);L.new(at('sc','FLOAT_VECTOR'),ip.inputs['Scale']);L.new(ip.outputs[0],go.inputs[0])
o.modifiers.new('並べる','NODES').node_group=g;bpy.context.view_layer.layer_collection.children['樹木の型'].exclude=False;cM.hide_render=True;cM.hide_viewport=True
# ---- かすみ(距離で空気の色を重ねる。カメラから見た時だけ)
hz=bpy.data.node_groups.new('かすみ','ShaderNodeTree');hz.interface.new_socket('Shader',in_out='INPUT',socket_type='NodeSocketShader');hz.interface.new_socket('Shader',in_out='OUTPUT',socket_type='NodeSocketShader');N=hz.nodes;L=hz.links
gi,go,cd,lp,mix,em=[N.new(x) for x in('NodeGroupInput','NodeGroupOutput','ShaderNodeCameraData','ShaderNodeLightPath','ShaderNodeMixShader','ShaderNodeEmission')]
def M(op,a,b=None): 
    x=N.new('ShaderNodeMath');x.operation=op
    for i,q in enumerate((a,b)):
        if q is None: continue
        if isinstance(q,(int,float)): x.inputs[i].default_value=q
        else: L.new(q,x.inputs[i])
    return x.outputs[0]
dv=M('DIVIDE',cd.outputs['View Distance'],-9000);dv.node.name='濃さ';fac=M('MULTIPLY',M('SUBTRACT',1,M('EXPONENT',dv)),lp.outputs['Is Camera Ray']);em.name='空気の色';em.inputs[0].default_value=(.62,.60,.60,1);L.new(fac,mix.inputs[0]);L.new(gi.outputs[0],mix.inputs[1]);L.new(em.outputs[0],mix.inputs[2]);L.new(mix.outputs[0],go.inputs[0])
for m in bpy.data.materials:
    nt=m.node_tree
    if not nt: continue
    out=nt.nodes['Material Output'];l=out.inputs[0].links[0];src=l.from_socket;nt.links.remove(l);h=nt.nodes.new('ShaderNodeGroup');h.node_tree=hz;h.name='かすみ';nt.links.new(src,h.inputs[0]);nt.links.new(h.outputs[0],out.inputs[0])
S.unit_settings.system='METRIC'
bpy.ops.wm.save_as_mainfile(filepath=R+'/霞ヶ浦.blend',compress=True)
print('BUILD_OK',{o.name:len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'})
