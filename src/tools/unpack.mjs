// unpack.mjs <in.glb.gz> <out.glb> : gunzip, decode meshopt, dequantize, bake node transforms into the meshes
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { dequantize, clearNodeTransform } from "@gltf-transform/functions";
import { MeshoptDecoder } from "meshoptimizer";
import fs from "fs";
import zlib from "zlib";

const [, , inp, out] = process.argv;
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.decoder": MeshoptDecoder });
let buf = fs.readFileSync(inp);
if (inp.endsWith(".gz")) buf = zlib.gunzipSync(buf);
const doc = await io.readBinary(new Uint8Array(buf));
for (const e of doc.getRoot().listExtensionsUsed()) {
  const n = e.extensionName;
  if (n === "EXT_meshopt_compression" || n === "KHR_mesh_quantization") e.dispose();
}
await doc.transform(dequantize());
// bake every node's transform down into its mesh (children first so parents stay valid)
const nodes = doc.getRoot().listNodes();
const depth = (n) => { let d = 0, p = n.getParentNode(); while (p) { d++; p = p.getParentNode(); } return d; };
for (const n of nodes.sort((a, b) => depth(a) - depth(b))) clearNodeTransform(n);
fs.writeFileSync(out, await io.writeBinary(doc));
