"""Regression checks for edit/save without Blender."""
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest

from test_pk2_core import core, bsr, archive, FakePk2Stream
from silkroad_pk2_bridge import native_formats as fmt


class NativeEdits(unittest.TestCase):
    def test_variable_bsr_strings_relocate_section_offsets(self):
        data=bytearray(bsr())
        fields=fmt.fields('.bsr',data)
        old_mesh=fields['mesh[0].path'][0]-4
        struct.pack_into('<I',data,16,old_mesh)
        text=fmt.editable_text('.bsr',data)
        self.assertEqual(fmt.encode_text('.bsr',data,text),data)
        result=fmt.encode_text('.bsr',data,text.replace('My Monster','Longer Monster'))
        self.assertEqual(struct.unpack_from('<I',result,16)[0],old_mesh+4)
        self.assertEqual(fmt.fields('.bsr',result)['mesh[0].path'][0],old_mesh+8)

    def test_unicode_text_and_line_endings(self):
        raw=b'\xff\xfe'+'model\tÇin\r\n'.encode('utf-16-le')
        text=fmt.editable_text('.txt',raw)
        self.assertEqual(text,'model\tÇin\n')
        self.assertEqual(fmt.encode_text('.txt',raw,text),raw)
        self.assertEqual(fmt.encode_text('.txt',raw,text+'1\n'),raw+'1\r\n'.encode('utf-16-le'))

    def test_concurrent_edit_rejected_and_archive_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'Data.pk2'
            archive(path,{'example.txt':b'first'})
            old_hash=hashlib.sha256(b'first').hexdigest()
            core.replace_pk2_entry_safely(path,'example.txt',b'second',backend=FakePk2Stream,expected_hash=old_hash)
            after=path.read_bytes()
            with self.assertRaisesRegex(core.InvalidAsset,'changed'):
                core.replace_pk2_entry_safely(path,'example.txt',b'third',backend=FakePk2Stream,expected_hash=old_hash)
            self.assertEqual(path.read_bytes(),after)

    def test_dxt_blocks_and_mips(self):
        import numpy as np
        from silkroad_pk2_bridge import native_texture as tex
        for code in (b'DXT1',b'DXT3',b'DXT5'):
            with self.subTest(code=code):
                size=8 if code==b'DXT1' else 16
                raw=bytearray(128+size*3)
                raw[:4]=b'DDS '
                struct.pack_into('<I',raw,4,124)
                struct.pack_into('<II',raw,12,4,8)
                struct.pack_into('<I',raw,28,2)
                raw[84:88]=code
                image=tex.image_bytes(bytes(raw))
                self.assertEqual(tex.paint(bytes(raw),image),raw)
                image[0:4,0:4]=np.array([255,0,0,255],dtype='u1')
                edited=tex.paint(bytes(raw),image)
                self.assertEqual(edited[:128],raw[:128])
                self.assertEqual(edited[128+size:128+size*2],raw[128+size:128+size*2])
                self.assertTrue((tex.image_bytes(edited)[0,0]==[255,0,0,255]).all())
                self.assertNotEqual(raw[-size:],edited[-size:])

if __name__=='__main__':
    unittest.main()
