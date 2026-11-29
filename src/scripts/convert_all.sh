#!/bin/bash
cd /mnt/user-data/uploads/Deeds
find . -iname "*.fbx" | sort | while read f; do
  base=$(basename "$f"); base="${base%.*}"
  name="dk_$(echo "$base" | sed 's/^SM_//; s/^Mycelium_/MYCE_/; s/ /_/g' | tr 'A-Z' 'a-z')"
  dir=$(dirname "$(dirname "$f")")
  tex=2048; case "$name" in *giant_tree*|*basebigcliff*) tex=2048;; *) tex=1024;; esac
  drop=""; case "$name" in *giant_tree*) drop="drop=glass";; esac
  /home/claude/bvenv/bin/python /home/claude/ng/scripts/fbx2glb.py -- "$PWD/$f" "$name" "$PWD/$dir" maxtex=$tex $drop 2>&1 | grep -E "^MAT|^OUT|Error" | sed "s#^#[$name] #"
done
