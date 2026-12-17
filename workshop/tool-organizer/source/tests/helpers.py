"""Shared mesh assertions for part tests."""
from organizer import geo


def report(ob):
    return geo.mesh_report(ob)


class MeshAssertions:
    """Mixin for unittest.TestCase."""

    def assertSize(self, ob, size, tol=0.05):
        lo, hi = report(ob)["bbox"]
        got = tuple(hi[i] - lo[i] for i in range(3))
        for g, w in zip(got, size):
            self.assertAlmostEqual(g, w, delta=tol, msg=f"bbox size {got} != {size}")

    def assertFits(self, ob, mx, my, mz):
        lo, hi = report(ob)["bbox"]
        self.assertAlmostEqual(lo[2], 0.0, delta=1e-3, msg="part does not rest on z = 0")
        for i, m in enumerate((mx, my, mz)):
            self.assertLessEqual(hi[i] - lo[i], m, msg=f"axis {i} size {hi[i] - lo[i]} exceeds {m}")

    def assertInside(self, ob, point):
        self.assertTrue(geo.point_inside(geo.bvh_tree(ob), point), f"expected solid at {point}")

    def assertOutside(self, ob, point):
        self.assertFalse(geo.point_inside(geo.bvh_tree(ob), point), f"expected empty at {point}")
