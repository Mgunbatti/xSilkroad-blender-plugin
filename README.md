# xSilkroad Blender Plugin

Browse vSRO and iSRO client archives in Blender. Import characters with their rigs and animations, edit meshes, or inspect terrain and dungeon resources.

## Installation

1. Download [Silkroad_PK2_Editor_v3_0_0.zip](releases/Silkroad_PK2_Editor_v3_0_0.zip).
2. In Blender choose **Edit → Preferences → Get Extensions → Install from Disk** and select the ZIP.
3. Open the **Silkroad** tab in the 3D Viewport sidebar (**N**). Choose **Install PK2 Engine** if prompted.

## Working with a client

Choose **vSRO** or **iSRO**, enter the archive key and open `Data.pk2`. Each profile remembers its last archive and key in the Blender scene. Select a file type to search the primary archive by extension alone, or narrow the results by name or path.

Select a row and choose **Check dependencies** to inspect the files used by the current import options. The Blender Text Editor shows the source PK2 for each resolved path and any optional missing files. Required dependency errors appear in the status and error log. Related Data, Media, Map and Particles archives and their numbered parts are resolved from the same client folder.

| Format | Content |
|---|---|
| BSR | Model and referenced resources |
| BMS | Mesh geometry |
| BSK | Skeleton |
| BAN | Animation |
| NVM | Terrain and navigation objects |
| DOF | Dungeon blocks and objects |

Use BSR for a textured model. For a standalone BAN, select a compatible armature. Save the scene as `.blend`, export FBX with PNG textures, or write supported BMS edits back to the source archive with a verified backup.

The profiles use the same PK2 reader and supported Joymax asset revisions. Compatibility depends on the client build, archive key and binary headers. A real iSRO build still needs validation.

[English guide](USER_GUIDE.md) · [Türkçe kılavuz](README_TR.md) · [Changelog](CHANGELOG.md)

## License

[GPL-3.0-or-later](silkroad_pk2_bridge/LICENSE-GPL-3.0.txt). Original importer copyright notices are retained in their source files. Game assets are not included.
