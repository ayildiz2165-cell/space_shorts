import bpy, time, math
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=24; sc.cycles.use_denoising=True
sc.render.resolution_x=1080; sc.render.resolution_y=1920; sc.render.resolution_percentage=50
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Punchy'
# world: black + stars via noise
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear()
tc=nt.nodes.new('ShaderNodeTexCoord'); vor=nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value=400
ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=0.0; ramp.color_ramp.elements[1].position=0.04
ramp.color_ramp.elements[0].color=(1,1,1,1); ramp.color_ramp.elements[1].color=(0,0,0,1)
bg=nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value=1.5; out=nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Generated'],vor.inputs['Vector']); nt.links.new(vor.outputs['Distance'],ramp.inputs['Fac'])
nt.links.new(ramp.outputs['Color'],bg.inputs['Color']); nt.links.new(bg.outputs['Background'],out.inputs['Surface'])
# planet
bpy.ops.mesh.primitive_uv_sphere_add(segments=128,ring_count=64,radius=1); p=bpy.context.object; bpy.ops.object.shade_smooth()
m=bpy.data.materials.new('V'); m.use_nodes=True; n=m.node_tree; bsdf=n.nodes['Principled BSDF']
noise=n.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=3; noise.inputs['Detail'].default_value=12; noise.inputs['Distortion'].default_value=1.5
wave=n.nodes.new('ShaderNodeTexWave'); wave.inputs['Scale'].default_value=2; wave.inputs['Distortion'].default_value=8; wave.wave_type='BANDS'; wave.bands_direction='Z'
mix=n.nodes.new('ShaderNodeMix'); mix.data_type='FLOAT'; mix.inputs['Factor'].default_value=0.5
cr=n.nodes.new('ShaderNodeValToRGB'); e=cr.color_ramp.elements; e[0].color=(0.55,0.35,0.12,1); e[1].color=(1.0,0.86,0.55,1)
n.links.new(noise.outputs['Fac'],mix.inputs[2]); n.links.new(wave.outputs['Fac'],mix.inputs[3]); n.links.new(mix.outputs[0],cr.inputs['Fac']); n.links.new(cr.outputs['Color'],bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value=0.9; p.data.materials.append(m)
# atmosphere shell
bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=48,radius=1.04); a=bpy.context.object; bpy.ops.object.shade_smooth()
am=bpy.data.materials.new('A'); am.use_nodes=True; an=am.node_tree; an.nodes.clear()
vs=an.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value=2.5; vs.inputs['Color'].default_value=(1,0.8,0.5,1)
ao=an.nodes.new('ShaderNodeOutputMaterial'); an.links.new(vs.outputs[0],ao.inputs['Volume']); a.data.materials.append(am)
# sun
bpy.ops.object.light_add(type='SUN',rotation=(0,math.radians(70),math.radians(-30))); bpy.context.object.data.energy=6
bpy.ops.object.camera_add(location=(0,-5.2,0.4),rotation=(math.radians(86),0,0)); sc.camera=bpy.context.object; sc.camera.data.lens=50
sc.render.filepath='//venus_test.png'
t=time.time(); bpy.ops.render.render(write_still=True); print('render s',time.time()-t)
