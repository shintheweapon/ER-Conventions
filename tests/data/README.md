# Test data

`float_roundtrip.flver` is made for the tests, not taken from the game: one triangle whose first vertex has position
x = 0.1f and UV u = 0.7314453125. Their shortest float decimals ("0.1", "0.7314453") read back in Python as different
doubles, so `tests/test_dumper_floats.py` can tell whether the dumper writes floats exactly.

It was written with SoulsFormatsNEXT by this C# program (a console app referencing SoulsFormats, run with the output
path as its argument):

```csharp
using System.Numerics;
using SoulsFormats;

var flver = new FLVER2();
flver.Header.Version = 0x2001A;
flver.Skeletons = new FLVER2.SkeletonSet();
flver.Materials.Add(new FLVER2.Material("Test", "P[X]_Test.matxml", 0));
flver.BufferLayouts.Add(new FLVER2.BufferLayout
{
    new FLVER.LayoutMember(FLVER.LayoutType.Float3, FLVER.LayoutSemantic.Position),
    new FLVER.LayoutMember(FLVER.LayoutType.Float4, FLVER.LayoutSemantic.Normal),
    new FLVER.LayoutMember(FLVER.LayoutType.Float4, FLVER.LayoutSemantic.Tangent),
    new FLVER.LayoutMember(FLVER.LayoutType.Float2, FLVER.LayoutSemantic.UV),
});
var mesh = new FLVER2.Mesh { MaterialIndex = 0 };
mesh.VertexBuffers.Add(new FLVER2.VertexBuffer(0));
var corners = new[] { (new Vector3(0.1f, 0, 0), new Vector2(0.7314453125f, 0)), (new Vector3(1, 0, 0), new Vector2(1, 0)),
                      (new Vector3(0, 1, 0), new Vector2(0, 1)) };
foreach (var (p, uv) in corners)
{
    var v = new FLVER.Vertex();
    v.Positions.Add(p);
    v.Normals.Add(new Vector3(0, 0, -1));
    v.NormalWs.Add(0);
    v.Tangents.Add(new Vector4(0, 1, 0, 1));
    v.UVs.Add(new Vector3(uv, 0));
    mesh.Vertices.Add(v);
}
mesh.FaceSets.Add(new FLVER2.FaceSet(FLVER2.FaceSet.FSFlags.None, false, true, 0, new List<int> { 0, 1, 2 }));
flver.Meshes.Add(mesh);
flver.Write(args[0]);
```
