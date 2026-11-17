// Dumps a FLVER2 file as JSON.
// flverdump <file.flver> <out.json>        each mesh: material, MTD, node, use_bone_weights; per vertex position,
//                                          normal, NormalW, tangents (xyzw), Bitangent (xyzw), UVs; the LOD0 triangles;
//                                          and every face set: flags, cull, strip, triangles.
// flverdump <file.flver> <out.json> nodes  each node: name, flags, parent index and world position (local transforms
//                                          composed through the parents, as Node.ComputeLocalTransform gives them).
using System.Globalization;
using System.Numerics;
using System.Text;
using SoulsFormats;

var flver = FLVER2.Read(args[0]);
var sb = new StringBuilder();
// A float's exact value, written as a double: the shortest float decimal (e.g. 0.7314453 for 0.7314453125) reads
// back as a different double in Python, which shifts near-degenerate triangles.
string F(float v) => ((double)v).ToString("R", CultureInfo.InvariantCulture);
// Names as JSON strings: backslash escaped, double quote as ', control characters as \u00XX
string Name(string s) => string.Concat(s.Replace("\\", "\\\\").Replace("\"", "'")
    .Select(c => c < ' ' ? $"\\u{(int)c:x4}" : c.ToString()));

if (args.Length > 2 && args[2] == "nodes")
{
    Matrix4x4 World(int i)
    {
        var node = flver.Nodes[i];
        var local = node.ComputeLocalTransform();
        return node.ParentIndex >= 0 && node.ParentIndex < flver.Nodes.Count ? local * World(node.ParentIndex) : local;
    }
    sb.Append("[");
    for (int i = 0; i < flver.Nodes.Count; i++)
    {
        var p = World(i).Translation;
        if (i > 0) sb.Append(",");
        sb.Append("{\"name\":\"").Append(Name(flver.Nodes[i].Name)).Append("\",\"flags\":").Append((int)flver.Nodes[i].Flags)
          .Append(",\"parent\":").Append(flver.Nodes[i].ParentIndex).Append(",\"world\":[")
          .Append(F(p.X)).Append(",").Append(F(p.Y)).Append(",").Append(F(p.Z)).Append("]}");
    }
    sb.Append("]");
    File.WriteAllText(args[1], sb.ToString());
    Console.WriteLine($"nodes {flver.Nodes.Count} -> {args[1]}");
    return;
}

sb.Append("[");
for (int m = 0; m < flver.Meshes.Count; m++)
{
    var mesh = flver.Meshes[m];
    var mat = flver.Materials[mesh.MaterialIndex];
    if (m > 0) sb.Append(",");
    sb.Append("{\"index\":").Append(m).Append(",\"material\":\"").Append(Name(mat.Name))
      .Append("\",\"mtd\":\"").Append(mat.MTD.Replace("\\", "\\\\")).Append("\",\"node\":\"")
      .Append(mesh.NodeIndex >= 0 && mesh.NodeIndex < flver.Nodes.Count ? Name(flver.Nodes[mesh.NodeIndex].Name) : "")
      .Append("\",\"use_bone_weights\":").Append(mesh.UseBoneWeights ? "true" : "false").Append(",\"vertices\":[");
    for (int i = 0; i < mesh.Vertices.Count; i++)
    {
        var v = mesh.Vertices[i];
        if (i > 0) sb.Append(",");
        sb.Append("{\"p\":[").Append(F(v.Position.X)).Append(",").Append(F(v.Position.Y)).Append(",").Append(F(v.Position.Z))
          .Append("],\"n\":[").Append(F(v.Normal.X)).Append(",").Append(F(v.Normal.Y)).Append(",").Append(F(v.Normal.Z))
          .Append("],\"nw\":").Append(v.NormalW).Append(",\"t\":[");
        sb.Append(string.Join(",", v.Tangents.Select(t => $"[{F(t.X)},{F(t.Y)},{F(t.Z)},{F(t.W)}]")));
        sb.Append("],\"bt\":[").Append(F(v.Bitangent.X)).Append(",").Append(F(v.Bitangent.Y)).Append(",")
          .Append(F(v.Bitangent.Z)).Append(",").Append(F(v.Bitangent.W));
        sb.Append("],\"uv\":[").Append(string.Join(",", v.UVs.Select(u => $"[{F(u.X)},{F(u.Y)}]"))).Append("]}");
    }
    bool small = mesh.Vertices.Count < ushort.MaxValue;
    var fs = mesh.FaceSets.FirstOrDefault(f => (f.Flags & (FLVER2.FaceSet.FSFlags.LodLevel1 | FLVER2.FaceSet.FSFlags.LodLevel2 | FLVER2.FaceSet.FSFlags.MotionBlur)) == 0);
    var tris = fs == null ? new List<int>() : fs.Triangulate(small);
    sb.Append("],\"triangles\":[").Append(string.Join(",", tris)).Append("],\"face_sets\":[");
    for (int f = 0; f < mesh.FaceSets.Count; f++)
    {
        var set = mesh.FaceSets[f];
        if (f > 0) sb.Append(",");
        sb.Append("{\"flags\":").Append((uint)set.Flags).Append(",\"cull\":").Append(set.CullBackfaces ? "true" : "false")
          .Append(",\"strip\":").Append(set.TriangleStrip ? "true" : "false")
          .Append(",\"triangles\":[").Append(string.Join(",", set.Triangulate(small))).Append("]}");
    }
    sb.Append("]}");
}
sb.Append("]");
File.WriteAllText(args[1], sb.ToString());
Console.WriteLine($"meshes {flver.Meshes.Count} -> {args[1]}");
