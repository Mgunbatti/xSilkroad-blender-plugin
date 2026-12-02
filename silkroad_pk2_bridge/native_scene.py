"""Translate native document fields to Blender animation, rig and layout controls."""
import math
import bpy
from mathutils import Matrix, Quaternion, Vector, Euler
from .bridge_core import InvalidAsset


def axis():
    return Euler((math.radians(-90), 0, math.pi)).to_matrix().to_4x4()


def transform(key):
    x,y,z,w,tx,ty,tz = key
    return Matrix.Translation((-tx,-ty,-tz)) @ Quaternion((w,x,y,z)).to_matrix().to_4x4()


def values(matrix, original=None):
    loc, q, scale = matrix.decompose()
    if any(abs(s-1)>1e-4 for s in scale):
        raise InvalidAsset('Native bone transforms cannot store scale')
    if original and q.dot(Quaternion((original[3],*original[:3]))) < 0:
        q.negate()
    result = [q.x,q.y,q.z,q.w,*(-loc)]
    if original and all(abs(a-b)<2e-5 for a,b in zip(result,original)):
        return original
    return result


def rest_relative(bone):
    base = bone.parent.matrix_local if bone.parent else axis()
    return base.inverted() @ bone.matrix_local


def bind_clip(doc, data, rig):
    if rig is None or rig.type != 'ARMATURE':
        raise InvalidAsset('Select the matching armature and open the BAN again')
    missing = set(data['tracks']) - set(rig.pose.bones.keys())
    if missing:
        raise InvalidAsset(f'Rig is missing {len(missing)} tracks, including {min(missing)}')
    action = bpy.data.actions.new(data['name'])
    action.use_fake_user = True
    action.use_cyclic = bool(data['cyclic'])
    anim = rig.animation_data_create()
    anim.action = action
    if hasattr(action, 'slots'):
        slot = action.slots.new('OBJECT', rig.name)
        bag = action.layers.new('Clip').strips.new(type='KEYFRAME').channelbag(slot, ensure=True)
        anim.action_slot = slot
        curves = bag.fcurves
    else:
        curves = action.fcurves
    for name, keys in data['tracks'].items():
        bone = rig.pose.bones[name]
        bone.rotation_mode = 'QUATERNION'
        rest_inv = rest_relative(bone.bone).inverted()
        samples = []
        prev = None
        for key in keys:
            loc,q,_ = (rest_inv @ transform(key)).decompose()
            if prev and q.dot(prev)<0:
                q.negate()
            samples.append((*loc,*q))
            prev = q
        for col in range(7):
            path = 'location' if col<3 else 'rotation_quaternion'
            idx = col if col<3 else col-3
            curve = curves.new(bone.path_from_id(path), index=idx)
            curve.keyframe_points.add(len(keys))
            for k,point in enumerate(curve.keyframe_points):
                point.co = (data['times_ms'][k]*data['fps']/1000, samples[k][col])
                point.interpolation = 'LINEAR'
            curve.update()
    doc['rig'], doc['action'] = rig, action
    bpy.context.scene.render.fps = data['fps']
    bpy.context.scene.render.fps_base = 1.0
    bpy.context.scene.frame_end = max(1,math.ceil(data['duration_ms']*data['fps']/1000))
    bpy.context.view_layer.update()


def clip_data(doc, data):
    action,rig = doc['action'],doc['rig']
    if hasattr(action, 'slots'):
        from bpy_extras import anim_utils
        if len(action.slots)!=1:
            raise InvalidAsset('Select a single-slot native clip')
        curves = anim_utils.action_get_channelbag_for_slot(action, action.slots[0]).fcurves
    else:
        curves = action.fcurves
    tracks = {}
    for name in data['tracks']:
        bone = rig.pose.bones.get(name)
        if bone is None:
            raise InvalidAsset(f'Rig no longer contains {name}')
        channels = [curves.find(bone.path_from_id(prop),index=i)
                    for prop,n in (('location',3),('rotation_quaternion',4)) for i in range(n)]
        if any(c is None for c in channels):
            raise InvalidAsset(f'Missing transform channels for {name}')
        tracks[name] = (rest_relative(bone.bone), channels)
    used = {c.as_pointer() for _,cs in tracks.values() for c in cs}
    if any(c.as_pointer() not in used for c in curves):
        raise InvalidAsset('This BAN clip supports its existing location and quaternion tracks')
    frames = sorted({float(p.co.x) for c in curves for p in c.keyframe_points})
    times = [round(f*1000/data['fps']) for f in frames]
    if not frames or times[0]<0 or len(set(times))!=len(frames):
        raise InvalidAsset('Key times must map to distinct non-negative milliseconds')
    source_index = {v:k for k,v in enumerate(data['times_ms'])}
    changed_tracks = {}
    for name,(rest,channels) in tracks.items():
        output = []
        for frame,ms in zip(frames,times):
            nums = [c.evaluate(frame) for c in channels]
            local = Matrix.Translation(nums[:3]) @ Quaternion(nums[3:]).normalized().to_matrix().to_4x4()
            old = data['tracks'][name][source_index[ms]] if ms in source_index else None
            output.append(values(rest @ local,old))
        changed_tracks[name] = output
    return dict(data, times_ms=times, duration_ms=max(times[-1],data['duration_ms']),
                cyclic=int(action.use_cyclic), tracks=changed_tracks)


def skeleton(doc, data, context):
    arm = bpy.data.armatures.new(doc.name)
    rig = bpy.data.objects.new(doc.name, arm)
    context.collection.objects.link(rig)
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    context.view_layer.objects.active = rig
    rig.show_in_front = True
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        i = 0
        while f'bone[{i}].name' in data:
            pre = f'bone[{i}].'
            b = arm.edit_bones.new(data[pre+'name'])
            b.length = 0.5
            parent = data[pre+'parent']
            b.parent = arm.edit_bones[parent] if parent else None
            base = b.parent.matrix if b.parent else axis()
            b.matrix = base @ transform(data[pre+'parent_rotation_xyzw']+data[pre+'parent_translation'])
            i+=1
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')
    for b in arm.bones:
        b['native_rest'] = [x for row in b.matrix_local for x in row]
    doc['rig'] = rig


def skeleton_data(doc, data):
    arm = doc['rig'].data
    names = [data[f'bone[{i}].name'] for i in range(len(arm.bones)) if f'bone[{i}].name' in data]
    if len(names)!=len(arm.bones) or f'bone[{len(names)}].name' in data or set(names)!=set(arm.bones.keys()):
        raise InvalidAsset('Keep the source bone names and hierarchy when editing a native rig')
    def old(b):
        v=b['native_rest']
        return Matrix([v[i:i+4] for i in range(0,16,4)])
    for i,name in enumerate(names):
        pre=f'bone[{i}].'
        b=arm.bones[name]
        if (b.parent.name if b.parent else '') != data[pre+'parent']:
            raise InvalidAsset('Changing the rest hierarchy requires updating skin and animation references')
        # Transform only records affected by the edit. Some source bones have special bind records.
        old_abs=axis().inverted() @ old(b)
        new_abs=axis().inverted() @ b.matrix_local
        old_rel=(old(b.parent) if b.parent else axis()).inverted() @ old(b)
        new_rel=rest_relative(b)
        for space,before,after in (('parent',old_rel,new_rel),('origin',old_abs,new_abs),
                                   ('local',old_abs.inverted(),new_abs.inverted())):
            if max(abs(before[r][c]-after[r][c]) for r in range(4) for c in range(4)) < 1e-6:
                continue
            rk,tk=pre+space+'_rotation_xyzw',pre+space+'_translation'
            orig=data[rk]+data[tk]
            result=values(after @ before.inverted() @ transform(orig),orig)
            data[rk],data[tk]=result[:4],result[4:]
    return data


def xyz(v):
    return v[0],v[2],v[1]


def layout_objects(doc,data,context):
    group=bpy.data.collections.new(doc.name)
    context.collection.children.link(group)
    doc['controls']=group
    if 'height_row[0]' in data:
        verts=[(x*20,y*20,z) for y in range(97) for x,z in enumerate(data[f'height_row[{y}]'])]
        indices=[y*97+x for y in range(96) for x in range(96)]
        mesh=bpy.data.meshes.new(doc.name)
        mesh.from_pydata(verts,[],[(a,a+1,a+98,a+97) for a in indices])
        attr=mesh.attributes.new('tile_id','INT','FACE')
        attr.data.foreach_set('value',[data[f'tile[{y},{x}]'] for y in range(96) for x in range(96)])
        terrain=bpy.data.objects.new(doc.name+' terrain',mesh)
        group.objects.link(terrain)
        doc['terrain']=terrain
    for key,pos in data.items():
        if not key.endswith('.position_xzy'):
            continue
        pre=key.rsplit('.',1)[0]+'.'
        obj=bpy.data.objects.new(data.get(pre+'name') or pre.rstrip('.'),None)
        group.objects.link(obj)
        obj.empty_display_type='ARROWS'
        obj.empty_display_size=5
        obj['placement']=pre
        obj.location=xyz(pos)
        if pre+'rotation_xzy' in data:
            obj.rotation_euler=xyz(data[pre+'rotation_xzy'])
            obj.scale=xyz(data[pre+'scale_xzy'])
        else:
            obj.rotation_euler.z=data[pre+'yaw']
            obj.lock_rotation=(True,True,False)
            obj.lock_scale=(True,True,True)


def layout_data(doc,data):
    terrain=doc.get('terrain')
    if 'height_row[0]' in data:
        if not terrain or len(terrain.data.vertices)!=9409 or len(terrain.data.polygons)!=9216:
            raise InvalidAsset('Keep the original 97 by 97 terrain grid')
        attr=terrain.data.attributes.get('tile_id')
        if not attr or attr.domain!='FACE' or attr.data_type!='INT':
            raise InvalidAsset('Missing terrain tile_id face attribute')
        for i,v in enumerate(terrain.data.vertices):
            y,x=divmod(i,97)
            if abs(v.co.x-x*20)>0.001 or abs(v.co.y-y*20)>0.001:
                raise InvalidAsset('Terrain vertices can move vertically on the original grid')
            data[f'height_row[{y}]'][x]=v.co.z
        for i,item in enumerate(attr.data):
            y,x=divmod(i,96)
            data[f'tile[{y},{x}]']=item.value
    found=set()
    for obj in doc['controls'].objects:
        pre=obj.get('placement')
        if not pre:
            continue
        if pre in found or pre+'position_xzy' not in data:
            raise InvalidAsset('Keep one control per original placement')
        found.add(pre)
        data[pre+'position_xzy']=list(xyz(obj.location))
        if pre+'rotation_xzy' in data:
            data[pre+'rotation_xzy']=list(xyz(obj.rotation_euler))
            data[pre+'scale_xzy']=list(xyz(obj.scale))
        else:
            data[pre+'yaw']=obj.rotation_euler.z
    if len(found)!=sum(k.endswith('.position_xzy') for k in data):
        raise InvalidAsset('A source placement was deleted')
    return data
