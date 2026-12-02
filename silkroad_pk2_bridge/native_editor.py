"""Blender native-file workbench operators."""
import base64
import hashlib
import json
import os
import tempfile
import zlib
from pathlib import Path

import bpy
from bpy.props import BoolProperty, StringProperty
from bpy_extras.io_utils import ExportHelper
from . import native_formats as fmt, native_scene
from .bridge_core import InvalidAsset
from .pk2_core import replace_pk2_entry_safely


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def current(context):
    space = context.space_data
    if space and space.type == 'TEXT_EDITOR':
        doc = space.text
    elif space and space.type == 'IMAGE_EDITOR':
        doc = next((t for t in bpy.data.texts if space.image and t.get('image') == space.image), None)
    else:
        doc = context.scene.silkroad_editor.native_document
    if not doc or 'native_entry' not in doc:
        raise InvalidAsset('Open a native file first')
    return doc


def source(doc):
    return zlib.decompress(base64.b85decode(doc['native_source']))


def open_document(context, entry, archive, raw, use_scene=True, hex_mode=False):
    ext = Path(entry).suffix.lower()
    if not hex_mode:
        fmt.header(ext, raw)
    elif len(raw) > 2 * 1024 * 1024:
        raise InvalidAsset('The inline hex editor accepts files up to 2 MiB')
    doc = bpy.data.texts.new(Path(entry).name)
    try:
        doc['native_entry'], doc['native_archive'] = entry,str(archive)
        doc['native_source'] = base64.b85encode(zlib.compress(raw,3)).decode('ascii')
        doc['native_hash'] = digest(raw)
        doc.use_fake_user = True
        if hex_mode:
            doc['hex_mode'] = True
            doc.write('\n'.join(raw[i:i+16].hex(' ') for i in range(0,len(raw),16)))
        elif ext in fmt.TEXTURES:
            import numpy as np
            from .native_texture import image_bytes
            rgba=image_bytes(raw)
            h,w=rgba.shape[:2]
            image=bpy.data.images.new(Path(entry).name,width=w,height=h,alpha=True)
            image.colorspace_settings.name='Non-Color'
            image.alpha_mode='STRAIGHT'
            image.pixels.foreach_set((rgba[::-1].astype('f4')/255).ravel())
            image.update()
            image.pack()
            doc['image']=image
        else:
            doc.write(fmt.editable_text(ext,raw))
            if use_scene and ext in ('.ban','.bsk','.nvm','.dof'):
                data=json.loads(doc.as_string())
                if ext=='.ban':
                    rig=context.active_object
                    if rig and rig.type=='ARMATURE':
                        native_scene.bind_clip(doc,data,rig)
                elif ext=='.bsk':
                    native_scene.skeleton(doc,data,context)
                else:
                    native_scene.layout_objects(doc,data,context)
        context.scene.silkroad_editor.native_document=doc
        return doc
    except Exception:
        bpy.data.texts.remove(doc)
        raise


def output_bytes(doc):
    raw=source(doc)
    ext=Path(doc['native_entry']).suffix.lower()
    if doc.get('hex_mode'):
        return bytes.fromhex(doc.as_string())
    if ext in fmt.TEXTURES:
        import numpy as np
        from .native_texture import paint
        image=doc['image']
        w,h=image.size
        pixels=np.empty(w*h*4,dtype='f4')
        image.pixels.foreach_get(pixels)
        img=np.rint(np.clip(pixels,0,1)*255).astype('u1').reshape(h,w,4)[::-1]
        return paint(raw,img)
    if any(k in doc for k in ('rig','controls')):
        # Flush Edit Mode data before reading the rig or terrain.
        if bpy.context.object and bpy.context.object.mode=='EDIT':
            bpy.ops.object.mode_set(mode='OBJECT')
        data=json.loads(fmt.editable_text(ext,raw))
        if ext=='.ban':
            return fmt.write_ban(raw,native_scene.clip_data(doc,data))
        if ext=='.bsk':
            return fmt.write_fields(ext,raw,native_scene.skeleton_data(doc,data))
        return fmt.write_fields(ext,raw,native_scene.layout_data(doc,data))
    return fmt.encode_text(ext,raw,doc.as_string())


class SILKROAD_OT_EditNative(bpy.types.Operator):
    bl_idname='silkroad_editor.edit_native'
    bl_label='Edit native file'
    bl_description='Open the selected client asset for editing in Blender'
    fields_only: BoolProperty(default=False,options={'SKIP_SAVE'})
    hex_mode: BoolProperty(default=False,options={'SKIP_SAVE'})

    def execute(self,context):
        from . import _selected,_session_or_reopen,_report_error,_viewport_operator_context,_ensure_object_mode,_status
        props=context.scene.silkroad_editor
        try:
            row=_selected(props)
            ext=Path(row.path).suffix.lower()
            if row.is_folder or (ext not in fmt.EDITABLE and not self.hex_mode):
                raise InvalidAsset('Select a supported native file')
            if ext=='.bms' and not self.hex_mode:
                return bpy.ops.silkroad_editor.import_selected()
            session=_session_or_reopen(props)
            raw,archive=session.get(row.path)
            if raw is None:
                raise InvalidAsset('Entry is missing from the open archive')
            with _viewport_operator_context(context):
                _ensure_object_mode()
                doc=open_document(context,row.path,archive,raw,not self.fields_only,self.hex_mode)
            if 'image' in doc or not any(k in doc for k in ('rig','controls')):
                if context.area:
                    show_editor(context.area,doc)
            _status(props,'Editing {path}',path=row.path)
            return {'FINISHED'}
        except Exception as exc:
            return _report_error(self,context,exc)


def show_editor(area,doc):
    if 'image' in doc:
        area.type='IMAGE_EDITOR'
        area.spaces.active.image=doc['image']
    else:
        area.type='TEXT_EDITOR'
        area.spaces.active.text=doc
        doc.cursor_set(0)


class SILKROAD_OT_OpenNativeEditor(bpy.types.Operator):
    bl_idname='silkroad_editor.open_native_editor'
    bl_label='Open editor'

    def execute(self,context):
        show_editor(context.area,current(context))
        return {'FINISHED'}


class SILKROAD_OT_ExportNative(bpy.types.Operator,ExportHelper):
    bl_idname='silkroad_editor.export_native'
    bl_label='Export edited game file'
    filename_ext=''
    filepath: StringProperty(subtype='FILE_PATH')

    def invoke(self,context,event):
        self.filepath=Path(current(context)['native_entry']).name
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self,context):
        from . import _report_error
        try:
            doc=current(context)
            dest=Path(bpy.path.abspath(self.filepath))
            if dest.suffix.lower()!=Path(doc['native_entry']).suffix.lower():
                raise InvalidAsset('Choose a filename with the source extension')
            data=output_bytes(doc)
            with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as f:
                tmp=Path(f.name)
                try:
                    f.write(data)
                except Exception:
                    f.close()
                    tmp.unlink(missing_ok=True)
                    raise
            try:
                os.replace(tmp,dest)
            finally:
                tmp.unlink(missing_ok=True)
            self.report({'INFO'},dest.name)
            return {'FINISHED'}
        except Exception as exc:
            return _report_error(self,context,exc)


class SILKROAD_OT_WriteNative(bpy.types.Operator):
    bl_idname='silkroad_editor.write_native'
    bl_label='Write edited file to PK2'
    approved: BoolProperty(default=False,options={'SKIP_SAVE'})
    document: StringProperty(options={'HIDDEN','SKIP_SAVE'})

    def invoke(self,context,event):
        self.approved=False
        self.document=current(context).name
        return context.window_manager.invoke_props_dialog(self,width=470)

    def draw(self,context):
        from . import _t
        doc=current(context)
        self.layout.label(text=doc['native_archive'])
        self.layout.label(text=doc['native_entry'])
        self.layout.prop(self,'approved',text=_t('I approve backing up and modifying the PK2 archive',context.scene.silkroad_editor))

    def execute(self,context):
        from . import _report_error,_session_or_reopen,_close_session,_start_archive_load,_t
        props=context.scene.silkroad_editor
        reopen=False
        try:
            doc=current(context)
            if not self.approved or (self.document and self.document!=doc.name):
                return {'CANCELLED'}
            path=Path(doc['native_archive']).resolve()
            if path not in _session_or_reopen(props).streams:
                raise InvalidAsset('Open the source client archive before saving')
            raw=output_bytes(doc)
            _close_session()
            reopen=True
            backup=replace_pk2_entry_safely(path,doc['native_entry'],raw,key=props.key,expected_hash=doc['native_hash'],
                                            raw_entry=bool(doc.get('hex_mode')))
            doc['native_hash']=digest(raw)
            self.report({'INFO'},_t('Saved to PK2. Original backup: {backup}',props,backup=str(backup)))
            return {'FINISHED'}
        except Exception as exc:
            return _report_error(self,context,exc)
        finally:
            if reopen:
                _start_archive_load(props)


def draw_document(layout, props, doc=None):
    from . import _t
    if doc is None:
        layout.template_ID(props, 'native_document')
        doc = props.native_document
    if not doc or 'native_entry' not in doc:
        return
    layout.label(text=doc['native_entry'], icon='FILE')
    if not any(k in doc for k in ('rig','controls')):
        layout.operator('silkroad_editor.open_native_editor', text=_t('Open editor', props))
    layout.operator('silkroad_editor.export_native', text=_t('Export edited game file', props), icon='EXPORT')
    layout.operator('silkroad_editor.write_native', text=_t('Write edited file to PK2', props), icon='FILE_TICK')


class DocumentPanel:
    bl_label = 'Silkroad'
    bl_region_type = 'UI'
    bl_category = 'Silkroad'

    @classmethod
    def poll(cls, context):
        try:
            return current(context) is not None
        except InvalidAsset:
            return False

    def draw(self, context):
        draw_document(self.layout, context.scene.silkroad_editor, current(context))


class SILKROAD_PT_TextDocument(DocumentPanel,bpy.types.Panel):
    bl_space_type = 'TEXT_EDITOR'


class SILKROAD_PT_ImageDocument(DocumentPanel,bpy.types.Panel):
    bl_space_type = 'IMAGE_EDITOR'


CLASSES=(SILKROAD_OT_EditNative,SILKROAD_OT_OpenNativeEditor,SILKROAD_OT_ExportNative,SILKROAD_OT_WriteNative,
         SILKROAD_PT_TextDocument,SILKROAD_PT_ImageDocument)
