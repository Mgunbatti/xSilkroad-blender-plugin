# xSilkroad Blender Plugin

Browse TRSRO, iSRO and vSRO client archives in Blender. Import characters with their rigs and animations, edit meshes, or inspect terrain and dungeon resources.

## Installation

1. Download [Silkroad_PK2_Editor_v3_2_1.zip](releases/Silkroad_PK2_Editor_v3_2_1.zip).
2. In Blender choose **Edit → Preferences → Get Extensions → Install from Disk** and select the ZIP.
3. Open the **Silkroad** tab in the 3D Viewport sidebar (**N**). Choose **Install PK2 Engine** if prompted.

## Working with a client

Choose **TRSRO**, **iSRO** or **vSRO**, enter the archive key and open `Data.pk2`. Each profile remembers its last archive and key in the Blender scene. Select a file type to search the primary archive by extension alone, or narrow the results by name or path.

Select a row and choose **Check dependencies** to inspect the files used by the current import options. The Blender Text Editor shows the source PK2 for each resolved path and any optional missing files. Required dependency errors appear in the status and error log. Related Data, Media, Map and Particles archives and their numbered parts are resolved from the same client folder.

Select an entry and choose **Edit native file**. Select the character's armature before opening a BAN for timeline editing. **Export edited game file** writes a loose game file. **Write edited file to PK2** verifies the replacement and creates a backup. The Text and Image Editors also have a **Silkroad** sidebar.

| File | Editable content |
|---|---|
| BMS | Mesh geometry and UVs. Use **Save Selected Mesh to PK2** for the active source mesh. |
| BAN | Bone location and quaternion keys in the Action Editor. The field editor also exposes duration, FPS, loop and track records. |
| BSK | Rest pose in Edit Mode, parent and bind records. Keep the existing names and hierarchy in the scene editor. |
| BSR / BMT | Model references, bounds, material colors, power and texture paths in the Text Editor. |
| NVM | Original 97 × 97 grid heights, tile_id face attribute and existing placement controls. |
| DOF | Move and rotate existing block and object controls, scale objects or edit fields. String edits keep their original encoded length. |
| DDJ / DDS | Paint 2D DXT1, DXT3 and DXT5 textures in the Image Editor. Save retains the dimensions, compression family and mip count. |
| Text and tables | Edit TXT, INI, CSV, XML, LUA, JSON and CFG in the Text Editor. |
| Other entries | Edit raw hexadecimal bytes for unknown formats up to 2 MiB. |

**Advanced → Edit native fields** opens supported structured records directly. Reference and placement edits use the existing record counts. Terrain edits preserve the navigation graph. Rebuilding navigation and adding new dungeon blocks require separate tools.

The profiles use the same PK2 reader and supported Joymax asset revisions. Compatibility depends on the client build, archive key and binary headers. The installed SilkroadTR and international Silkroad clients passed Blender editing and PK2 write-back tests on copies of their assets.

[English guide](USER_GUIDE.md) · [Türkçe kılavuz](README_TR.md) · [Changelog](CHANGELOG.md)

## License

[GPL-3.0-or-later](silkroad_pk2_bridge/LICENSE-GPL-3.0.txt). Original importer copyright notices are retained in their source files. Game assets are not included.
