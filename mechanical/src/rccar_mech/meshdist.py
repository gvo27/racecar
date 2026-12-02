"""Mesh tools for the gates: a shape as a mesh, and the distance from points to a mesh.

numpy only (the CAD image has no rtree). Units mm.
"""

import tempfile
from pathlib import Path

import numpy as np
import trimesh
from build123d import Shape

BLOCK = 2_000_000  # point-triangle pairs per block of the distance calculation (memory bound)


def mesh(shape: Shape, tolerance: float) -> trimesh.Trimesh:
    """The shape as a triangle mesh, chord tolerance in mm (absolute)."""
    from rccar_mech import export

    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "m.stl"
        export.write_stl(shape, path, tolerance)
        return trimesh.load(str(path), force="mesh")


def _closest(p: np.ndarray, a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Distance from each point p[i] to each triangle (a[j], b[j], c[j]): shape (len(p), len(a)).
    Closest point on a triangle: Ericson, Real-Time Collision Detection, 5.1.5."""
    p = p[:, None, :]
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1)
    bp = p - b
    d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1)
    cp = p - c
    d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    denom = va + vb + vc
    with np.errstate(divide="ignore", invalid="ignore"):
        v = np.where(denom != 0, vb / denom, 0.0)
        w = np.where(denom != 0, vc / denom, 0.0)
    q = a + v[..., None] * ab + w[..., None] * ac  # inside the face
    cases = [
        ((d1 <= 0) & (d2 <= 0), np.broadcast_to(a, q.shape)),
        ((d3 >= 0) & (d4 <= d3), np.broadcast_to(b, q.shape)),
        ((d6 >= 0) & (d5 <= d6), np.broadcast_to(c, q.shape)),
    ]
    with np.errstate(divide="ignore", invalid="ignore"):
        t_ab = np.clip(d1 / (d1 - d3), 0, 1)
        t_ac = np.clip(d2 / (d2 - d6), 0, 1)
        t_bc = np.clip((d4 - d3) / ((d4 - d3) + (d5 - d6)), 0, 1)
    cases += [
        ((vc <= 0) & (d1 >= 0) & (d3 <= 0), a + t_ab[..., None] * ab),
        ((vb <= 0) & (d2 >= 0) & (d6 <= 0), a + t_ac[..., None] * ac),
        ((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), b + t_bc[..., None] * (c - b)),
    ]
    for cond, pt in reversed(cases):  # the first case has priority
        q = np.where(cond[..., None], pt, q)
    return np.linalg.norm(p - q, axis=-1)


def max_distance(points: np.ndarray, target: trimesh.Trimesh) -> float:
    """The largest distance from a point to the surface of the target mesh."""
    tri = target.triangles
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    worst = 0.0
    chunk = max(1, BLOCK // max(1, len(tri)))
    for i in range(0, len(points), chunk):
        worst = max(worst, float(_closest(points[i : i + chunk], a, b, c).min(axis=1).max()))
    return worst


def surface_points(m: trimesh.Trimesh) -> np.ndarray:
    """Vertices and face centers of a mesh: the sample for a surface distance."""
    return np.vstack([m.vertices, m.triangles_center])
