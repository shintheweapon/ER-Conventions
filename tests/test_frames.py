"""The tangent-frame check and survey, and the survey driver."""

import os
import unittest

from checks import frame_checks, frame_survey, geometry, survey
from helpers import EXAMPLE_NORMAL, EXAMPLE_POSITIONS, EXAMPLE_UVS, NO_FALLBACK, close


class TestFrameChecks(unittest.TestCase):
    """The frame check on frames built in the game's convention."""

    def checks(self, uvs, tangents=None, triangles=((0, 1, 2),)):
        normals = [EXAMPLE_NORMAL] * 3
        if tangents is None:
            tangents = [tuple(t) + (w,) for t, w in geometry.build_frame(EXAMPLE_POSITIONS, normals, uvs, triangles,
                                                                         NO_FALLBACK)]
        return frame_checks.frame_checks(EXAMPLE_POSITIONS, normals, uvs, triangles, tangents)

    def test_frames_in_the_game_convention_pass_on_both_uv_orientations(self):
        for uvs in (EXAMPLE_UVS, [(-u, v) for u, v in EXAMPLE_UVS]):
            corners = self.checks(uvs)
            self.assertEqual(len(corners), 3)
            for corner in corners:
                with self.subTest(uvs=uvs):
                    self.assertTrue(corner.w_rule)
                    self.assertAlmostEqual(corner.v_cos, 1.0)
                    self.assertAlmostEqual(corner.normal_dot, 0.0)
                    self.assertAlmostEqual(corner.length, 1.0)
        self.assertEqual({c.uv_sign for c in self.checks(EXAMPLE_UVS)}, {1})
        self.assertEqual({c.uv_sign for c in self.checks([(-u, v) for u, v in EXAMPLE_UVS])}, {-1})

    def test_flipped_w_breaks_the_rule(self):
        corners = self.checks(EXAMPLE_UVS, [(0.0, 0.0, 1.0, 1.0)] * 3)
        self.assertFalse(any(corner.w_rule for corner in corners))

    def test_tangent_along_u_is_orthogonal_to_v(self):
        corners = self.checks(EXAMPLE_UVS, [(1.0, 0.0, 0.0, -1.0)] * 3)
        for corner in corners:
            self.assertAlmostEqual(corner.v_cos, 0.0)

    def test_degenerate_triangles_are_skipped(self):
        tangents = [(0.0, 0.0, 1.0, -1.0)] * 3
        self.assertEqual(len(self.checks(EXAMPLE_UVS, tangents)), 3)
        self.assertEqual(self.checks(EXAMPLE_UVS, tangents, ((0, 0, 2),)), [])
        self.assertEqual(self.checks([(0.0, 0.0), (0.5, 0.0), (1.0, 0.0)], tangents), [])
        self.assertEqual(self.checks(EXAMPLE_UVS, NO_FALLBACK), [])

    def test_summarise(self):
        corners = self.checks(EXAMPLE_UVS) + self.checks(EXAMPLE_UVS, [(0.0, 0.0, 2.0, 1.0)] * 3)
        summary = frame_checks.summarise(corners)
        self.assertEqual(summary["w_values"], [-1, 1])
        self.assertTrue(close(summary["length"], (1.0, 2.0)))
        self.assertAlmostEqual(summary["normal_dot_99"], 0.0)
        self.assertAlmostEqual(summary["v_cos_median"], 1.0)
        self.assertAlmostEqual(summary["w_rule"], 0.5)
        self.assertEqual(summary["w_rule_by_uv_sign"][1], 0.5)
        self.assertIsNone(summary["w_rule_by_uv_sign"][-1])

    def test_summarise_needs_corners(self):
        with self.assertRaises(ValueError):
            frame_checks.summarise([])


def frame_mesh(material, mirrored=False, flip_w=False, mtd=None):
    """One dumped mesh: the example triangle with tangents in the game's convention."""
    uvs = [(-u, v) for u, v in EXAMPLE_UVS] if mirrored else list(EXAMPLE_UVS)
    frames = geometry.build_frame(EXAMPLE_POSITIONS, [EXAMPLE_NORMAL] * 3, uvs, [(0, 1, 2)], NO_FALLBACK)
    vertices = [{"p": list(p), "n": list(EXAMPLE_NORMAL), "t": [list(t) + [-w if flip_w else w]], "uv": [list(uv)]}
                for p, uv, (t, w) in zip(EXAMPLE_POSITIONS, uvs, frames)]
    return {"material": material, "mtd": "data\\" + (mtd or f"P[X]_{material}.matxml"), "vertices": vertices,
            "triangles": [0, 1, 2]}


class TestFrameSurvey(unittest.TestCase):
    """The survey: per mesh, per prefix, cloth meshes and exceptions."""

    mesh = staticmethod(frame_mesh)

    def test_frames_in_the_game_convention_hold_everywhere(self):
        part = frame_survey.part_survey("BD_M_0000", [self.mesh("Fabric"), self.mesh("Fabric", mirrored=True)])
        self.assertEqual(part["corners"], 6)
        self.assertTrue(part["w_exact"])
        self.assertEqual(part["held"], {"+": [3, 3], "-": [3, 3]})

    def test_flipped_w_fails_and_meshes_without_tangents_are_skipped(self):
        empty = {"material": "x", "vertices": [], "triangles": []}
        part = frame_survey.part_survey("BD_M_0000", [self.mesh("Fabric_Cloth", flip_w=True), empty])
        self.assertEqual([m["index"] for m in part["meshes"]], [0])
        self.assertEqual(part["held"]["+"], [0, 3])
        self.assertIsNone(frame_survey.part_survey("BD_M_0001", [empty]))

    def test_cloth_means_underscore_cloth_in_the_name(self):
        self.assertFalse(frame_survey.is_cloth("cloth_back"))
        self.assertFalse(frame_survey.is_cloth("Cloth"))
        self.assertTrue(frame_survey.is_cloth("Fabric_Cloth"))
        self.assertTrue(frame_survey.is_cloth("x_cloth_2side"))

    def test_cloth_split_and_exceptions(self):
        parts = [frame_survey.part_survey("BD_M_0000", [self.mesh("Fabric"), self.mesh("Fabric_Cloth", flip_w=True)]),
                 frame_survey.part_survey("WP_A_0000", [self.mesh("Metal")])]
        split = frame_survey.by_cloth(parts)
        self.assertEqual((split["cloth"]["meshes"], split["cloth"]["parts"]), (1, 1))
        self.assertEqual(split["cloth"]["held"]["+"], [0, 3])
        self.assertEqual((split["other"]["meshes"], split["other"]["parts"]), (2, 2))
        groups = frame_survey.exceptions(parts)
        self.assertEqual([(g["material"], g["meshes"], g["failed"]) for g in groups],
                         [("Fabric_Cloth", [("BD_M_0000", 1)], 3)])
        rows = frame_survey.summary_by_prefix(parts)
        self.assertEqual([(r["prefix"], r["parts"], r["corners"]) for r in rows], [("BD", 1, 6), ("WP", 1, 3)])

    def test_material_file_is_stored_without_its_path(self):
        part = frame_survey.part_survey("BD_M_0000", [self.mesh("Fabric")])
        self.assertEqual(part["meshes"][0]["mtd"], "P[X]_Fabric.matxml")

    def test_mesh_behaviour(self):
        entry = lambda held, total: {"held": {"+": [held, total], "-": [0, 0]}}
        self.assertEqual(frame_survey.mesh_behaviour(entry(100, 100)), frame_survey.FOLLOWS)
        self.assertEqual(frame_survey.mesh_behaviour(entry(2, 100)), frame_survey.KEEPS)
        self.assertEqual(frame_survey.mesh_behaviour(entry(50, 100)), frame_survey.MIXED)
        self.assertIsNone(frame_survey.mesh_behaviour(entry(0, 0)))

    def test_cloth_rule(self):
        # The unmirrored UVs of the example give d > 0 corners, where the W rule asks for W = +1
        parts = [frame_survey.part_survey("BD_M_0000", [
            self.mesh("Fabric"),
            self.mesh("Fabric_Cloth", flip_w=True),
            self.mesh("skirt_cloth", mtd="P[X]_Skirt.matxml", flip_w=True)])]
        rule = frame_survey.cloth_rule(parts)
        self.assertEqual(rule["counts"], {(False, frame_survey.FOLLOWS): 1, (True, frame_survey.KEEPS): 1,
                                          (False, frame_survey.KEEPS): 1})
        self.assertEqual(rule["name_and_file_differ"], 1)
        self.assertEqual(rule["file_right"], 0)
        self.assertEqual(rule["disagreeing"],
                         [("BD_M_0000", 2, "skirt_cloth", "P[X]_Skirt.matxml", frame_survey.KEEPS)])

    def test_misfits(self):
        parts = [frame_survey.part_survey("BD_M_0000", [
            self.mesh("Fabric"),
            self.mesh("Metal", flip_w=True),
            self.mesh("Fabric_Cloth", flip_w=False)])]
        found = frame_survey.misfits(parts)
        self.assertEqual((found["meshes"], found["corners"], found["small"]), (2, 6, 2))
        self.assertEqual(found["large_other_mixed"]["meshes"], 0)
        self.assertEqual(found["large_cloth_following"], [])

    def test_committed_survey_has_no_paths(self):
        for part in frame_survey.load():
            with self.subTest(part=part["name"]):
                self.assertNotRegex(part["name"], r"[\\/:]")
                for mesh in part["meshes"]:
                    self.assertNotRegex(mesh["material"], r"^[A-Za-z]:|[\\/]")
                    self.assertNotRegex(mesh["mtd"], r"^[A-Za-z]:|[\\/]")


class TestSurveyDriver(unittest.TestCase):
    """Finding the FLVERs and naming each survey's progress file."""

    def test_flver_paths_lists_one_file_per_name(self):
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            for folder, name in (("b", "BD_M_0001.flver"), ("a", "bd_m_0001.flver"), ("a", "WP_A_0001.flver"),
                                 ("a", "notes.txt")):
                os.makedirs(os.path.join(root, folder), exist_ok=True)
                open(os.path.join(root, folder, name), "w").close()
            found = [os.path.relpath(p, root) for p in survey.flver_paths(root)]
        self.assertEqual(found, [os.path.join("a", "bd_m_0001.flver"), os.path.join("a", "WP_A_0001.flver")])

    def test_missing_dumper_stops_before_writing(self):
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(FileNotFoundError):
                survey.main(os.path.join(root, "flverdump.exe"), [root], frame_survey)
            self.assertEqual(os.listdir(root), [])

    def test_each_survey_has_its_own_progress_file(self):
        self.assertEqual(survey.progress_name(frame_survey), "frame_survey_progress.jsonl")
