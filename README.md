# fbx Animation Extractor

for a bunch of fbx files representing different animatioins for the same character model, extracts the character model into an fbx file, and extract each animation as an fbx file in order to conserve disk space.

## Install Instructions

1. Install Blender
2. Add the path to blender.exe into PATH environment variable, so that you could call `blender` in the command line

## Configuration Instructions

configure this tool using `config.json`.

| variable name | description |
| - | - |
| directory | the directory to be processed. This dir contains a bunch of directories, each of which contains several fbx files containing animations for the same character |

## Usage

```bash
blender --background --python src/procfbx.py
```

type the above command in the command line

## Example

**files**

suppose you have the following files to be processed
```
motions
|- megan
   |- idle.fbx
   |- walk.fbx
   |- run.fbx
|- zombie
   |- idle.fbx
   |- attack.fbx
```

**config**

in `config.json`, you set the directory to `motions/`

**command**

you type `blender --background --python src/procfbx.py` in the command line

**result**

```
motions
|- megan
   |- mesh.fbx
   |- idle.fbx
   |- walk.fbx
   |- run.fbx
|- zombie
   |- mesh.fbx
   |- idle.fbx
   |- attack.fbx
```

the results are **in-place**