#!/usr/bin/env python3
"""Parametric MSLA/SLA Resin Flexure Cartridge Generator for the 111.30 mm Ballbar.

Generates watertight, strictly 2-manifold binary STL files (exact mm, Z-up) in
models/flexure/ designed to drop straight into the 6.00 mm front & rear bearing zones:
  1. flexure_disc_045mm.stl          - Nominal 0.45 mm blade (Tough resin ~1.5-2.2 GPa)
  2. flexure_disc_035mm.stl          - Soft 0.35 mm blade (stiffer >2.2 GPa resins / ultra-low force)
  3. flexure_relief_spacer.stl       - 1.40 mm axial stroke-relief spacer ring (OD 13.95, ID 12.70)
  4. flexure_cartridge_6mm_preview.stl - Full 6.00 mm counter-wound 4-piece stack preview
  5. flexure_bench_test_jig.stl      - Cutaway bench test sleeve to feel sag, twist & +-1.75 mm stroke
"""

from __future__ import annotations

import math
import struct
from collections import Counter
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

Vec2 = Tuple[float, float]
Vec3 = Tuple[float, float, float]
Tri = Tuple[int, int, int]

# ---------------------------------------------------------------------------
# Resin-Optimized Parametric Dimensions (all in mm)
# ---------------------------------------------------------------------------
FLEX_PARAMS = {
    "disc_od": 13.95,             # Slip-fit into 14.0 mm ID CF tube (r = 6.975)
    "rim_in_d": 12.70,            # Outer rim inner diameter (r = 6.35; 0.625 mm solid support wall)
    "hub_out_d": 7.10,            # Inner hub outer diameter (r = 3.55)
    "bore_d": 6.06,               # 6.06 mm slip-bond fit on 6.00 mm ZrO2 rod (r = 3.03)
    "chamfer": 0.15,              # 0.15 mm x 45 deg bore lead-in chamfers at top & bottom
    "disc_h": 1.60,               # Overall disc height (2 discs = 3.20 mm hub bore engagement)
    "spacer_h": 1.40,             # Front & rear relief spacer height (total cartridge = 6.00 mm)
    "notch_r": 0.30,              # 3x semi-cylindrical epoxy/drain/alignment channels at 0, 120, 240 deg

    "n_arms": 3,
    "wrap_deg": 195.0,            # Total centerline wrap angle (deg)
    "cubic_blend": 0.75,          # 75% cubic Hermite + 25% linear angle progression (blunt MSLA roots)
    "arm_width": 0.90,            # Nominal constant arm width (mm)
    "root_flare": 0.35,           # Quadratic width flare at hub and rim roots (mm)
    "root_flare_u": 0.14,         # Normalized span of root flare
    "stroke_max": 1.75,           # +-1.75 mm mechanical travel
}


# ---------------------------------------------------------------------------
# Vector & Watertight Mesh Helpers
# ---------------------------------------------------------------------------
def v_sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_norm(a: Vec3) -> Vec3:
    m = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (a[0] / m, a[1] / m, a[2] / m) if m > 1e-12 else (0.0, 0.0, 1.0)


class ManifoldMesh:
    """Exact-coordinate triangle mesh builder supporting arbitrary transformations."""

    def __init__(self, name: str = "mesh"):
        self.name = name
        self.positions: List[Vec3] = []
        self.tris: List[Tri] = []
        self._cache: Dict[Tuple[float, float, float], int] = {}

    def vtx(self, x: float, y: float, z: float) -> int:
        # Snap near-zero values and cache by rounded micron coordinate for float32 STL match
        key = (round(x, 6), round(y, 6), round(z, 6))
        idx = self._cache.get(key)
        if idx is None:
            idx = len(self.positions)
            self.positions.append(key)
            self._cache[key] = idx
        return idx

    def add_tri(self, i0: int, i1: int, i2: int) -> None:
        if i0 != i1 and i1 != i2 and i2 != i0:
            self.tris.append((i0, i1, i2))

    def add_quad(self, a: int, b: int, c: int, d: int) -> None:
        """Adds CCW quad a->b->c->d."""
        self.add_tri(a, b, c)
        self.add_tri(a, c, d)

    def signed_volume(self) -> float:
        vol = 0.0
        pos = self.positions
        for i0, i1, i2 in self.tris:
            vol += v_dot(pos[i0], v_cross(pos[i1], pos[i2])) / 6.0
        return vol

    def merge_transformed(
        self,
        other: "ManifoldMesh",
        flip_x: bool = False,
        dz: float = 0.0,
    ) -> None:
        """Merges `other` rotated 180 deg about X (if flip_x) and translated by +dz.
        Because rotating 180 deg around X is a proper rotation (det = +1), CCW winding is preserved!
        """
        idx_map: List[int] = []
        for x, y, z in other.positions:
            if flip_x:
                idx_map.append(self.vtx(x, -y, -z + dz))
            else:
                idx_map.append(self.vtx(x, y, z + dz))
        for i0, i1, i2 in other.tris:
            self.add_tri(idx_map[i0], idx_map[i1], idx_map[i2])


def write_binary_stl(path: Path, mesh: ManifoldMesh) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    header = f"Ballbar MSLA Resin Flexure - {mesh.name} (mm)".encode("ascii")[:80].ljust(80, b" ")
    buf = bytearray(header)
    buf += struct.pack("<I", len(mesh.tris))
    pos = mesh.positions
    for i0, i1, i2 in mesh.tris:
        p0, p1, p2 = pos[i0], pos[i1], pos[i2]
        fn = v_norm(v_cross(v_sub(p1, p0), v_sub(p2, p0)))
        buf += struct.pack(
            "<12fH",
            fn[0], fn[1], fn[2],
            p0[0], p0[1], p0[2],
            p1[0], p1[1], p1[2],
            p2[0], p2[1], p2[2],
            0,
        )
    path.write_bytes(bytes(buf))


def verify_stl_manifold(path: Path) -> Tuple[int, int, int, float, Tuple[Vec3, Vec3]]:
    """Reads actual float32 triangles from binary STL and checks 2-manifold closure."""
    data = path.read_bytes()
    tri_count = struct.unpack_from("<I", data, 80)[0]
    edge_counts: Counter[Tuple[Vec3, Vec3]] = Counter()
    vol = 0.0
    xs: List[float] = []
    ys: List[float] = []
    zs: List[float] = []
    offset = 84
    for _ in range(tri_count):
        vals = struct.unpack_from("<12fH", data, offset)
        offset += 50
        p0 = (vals[3], vals[4], vals[5])
        p1 = (vals[6], vals[7], vals[8])
        p2 = (vals[9], vals[10], vals[11])
        vol += v_dot(p0, v_cross(p1, p2)) / 6.0
        for p in (p0, p1, p2):
            xs.append(p[0])
            ys.append(p[1])
            zs.append(p[2])
        edge_counts[(p0, p1)] += 1
        edge_counts[(p1, p2)] += 1
        edge_counts[(p2, p0)] += 1

    open_edges = 0
    non_manifold = 0
    for (u, v), cnt in edge_counts.items():
        if cnt != 1:
            non_manifold += 1
        if edge_counts.get((v, u), 0) != 1:
            open_edges += 1

    bbox = ((min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs)))
    return tri_count, open_edges, non_manifold, vol, bbox


# ---------------------------------------------------------------------------
# 2D Spiral Curve Math & Clean Annular Triangulation
# ---------------------------------------------------------------------------
def spiral_centerline(u: float) -> Vec2:
    r_hub = FLEX_PARAMS["hub_out_d"] / 2.0
    r_rim = FLEX_PARAMS["rim_in_d"] / 2.0
    theta_tot = math.radians(FLEX_PARAMS["wrap_deg"])
    b = FLEX_PARAMS["cubic_blend"]

    uc = max(0.0, min(1.0, u))
    th_cub = (3.0 * uc * uc - 2.0 * uc * uc * uc) if (0.0 <= u <= 1.0) else (0.0 if u < 0.0 else 1.0)
    th = theta_tot * ((1.0 - b) * u + b * th_cub)
    r = r_hub + (r_rim - r_hub) * u
    return (r * math.cos(th), r * math.sin(th))


def arm_width_at(u: float) -> float:
    w = FLEX_PARAMS["arm_width"]
    flare = FLEX_PARAMS["root_flare"]
    uf = FLEX_PARAMS["root_flare_u"]
    if u < uf:
        t = (uf - max(-0.07, u)) / uf
        w += flare * (t * t)
    if u > 1.0 - uf:
        t = (min(1.07, u) - (1.0 - uf)) / uf
        w += flare * (t * t)
    return w


def compute_arm_edges(n_sample: int = 1200) -> Tuple[List[Vec2], List[Vec2], float]:
    """Computes exact CCW outer and inner edge polylines clipped to [r_hub, r_rim]."""
    r_hub = FLEX_PARAMS["hub_out_d"] / 2.0
    r_rim = FLEX_PARAMS["rim_in_d"] / 2.0
    us = [-0.40 + 1.90 * i / (n_sample - 1) for i in range(n_sample)]
    p_out_raw: List[Vec2] = []
    p_in_raw: List[Vec2] = []
    for u in us:
        du = 1e-4
        x0, y0 = spiral_centerline(u - du)
        x1, y1 = spiral_centerline(u + du)
        tx, ty = x1 - x0, y1 - y0
        tl = math.hypot(tx, ty)
        tx, ty = tx / tl, ty / tl
        nx, ny = ty, -tx  # radial-outward normal for CCW spiral
        cx, cy = spiral_centerline(u)
        hw = 0.5 * arm_width_at(u)
        p_out_raw.append((cx + hw * nx, cy + hw * ny))
        p_in_raw.append((cx - hw * nx, cy - hw * ny))

    def clip(pts: List[Vec2], r0: float, r1: float) -> List[Vec2]:
        def ir(a: Vec2, b: Vec2, rt: float) -> Vec2:
            ra, rb = math.hypot(a[0], a[1]), math.hypot(b[0], b[1])
            t = (rt - ra) / (rb - ra)
            x, y = a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])
            ang = math.atan2(y, x)
            return (rt * math.cos(ang), rt * math.sin(ang))

        res: List[Vec2] = []
        started = False
        for i in range(len(pts) - 1):
            ra = math.hypot(pts[i][0], pts[i][1])
            rb = math.hypot(pts[i + 1][0], pts[i + 1][1])
            if not started:
                if ra < r0 <= rb:
                    res.append(ir(pts[i], pts[i + 1], r0))
                    started = True
                    if rb <= r1:
                        res.append(pts[i + 1])
                    else:
                        res.append(ir(pts[i], pts[i + 1], r1))
                        break
            else:
                if rb <= r1:
                    res.append(pts[i + 1])
                else:
                    res.append(ir(pts[i], pts[i + 1], r1))
                    break
        return res

    def resample_by_arc(pts: List[Vec2], n_out: int) -> List[Vec2]:
        cum = [0.0]
        for i in range(len(pts) - 1):
            cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
        tot = cum[-1]
        out: List[Vec2] = [pts[0]]
        j = 0
        for k in range(1, n_out - 1):
            target = tot * k / (n_out - 1)
            while j < len(cum) - 2 and cum[j + 1] < target:
                j += 1
            seg = cum[j + 1] - cum[j]
            f = (target - cum[j]) / seg if seg > 1e-12 else 0.0
            out.append((pts[j][0] + f * (pts[j + 1][0] - pts[j][0]), pts[j][1] + f * (pts[j + 1][1] - pts[j][1])))
        out.append(pts[-1])
        return out

    po_clip = clip(p_out_raw, r_hub, r_rim)
    pi_clip = clip(p_in_raw, r_hub, r_rim)
    po = resample_by_arc(po_clip, 84)
    pi = resample_by_arc(pi_clip, 84)

    # Effective centerline arc length between r_hub and r_rim
    c_pts = [spiral_centerline(i / 400.0) for i in range(401)]
    L_eff = sum(math.hypot(c_pts[i + 1][0] - c_pts[i][0], c_pts[i + 1][1] - c_pts[i][1]) for i in range(400))
    return po, pi, L_eff


def build_outer_rim_profile(n_arc: int = 36, n_notch: int = 12) -> List[Vec2]:
    """Outer diameter 13.95 mm (r = 6.975) with 3 semi-cylindrical epoxy/drain channels at 0, 120, 240 deg."""
    r_out = FLEX_PARAMS["disc_od"] / 2.0
    nr = FLEX_PARAMS["notch_r"]
    # Intersection of circle x^2+y^2=r_out^2 and notch circle (x-r_out)^2+y^2=nr^2:
    # Half-chord angle alpha = 2 * asin(nr / (2 * r_out))
    d_ang = 2.0 * math.asin(nr / (2.0 * r_out))
    pts: List[Vec2] = []
    for k in range(3):
        phi_k = 2.0 * math.pi * k / 3.0
        # Semicircle notch centered on (r_out * cos(phi_k), r_out * sin(phi_k)), swept CCW from -phi_entry to +phi_entry
        cx, cy = r_out * math.cos(phi_k), r_out * math.sin(phi_k)
        p_start = (r_out * math.cos(phi_k - d_ang), r_out * math.sin(phi_k - d_ang))
        p_end = (r_out * math.cos(phi_k + d_ang), r_out * math.sin(phi_k + d_ang))
        ang_s = math.atan2(p_start[1] - cy, p_start[0] - cx)
        ang_e = math.atan2(p_end[1] - cy, p_end[0] - cx)
        # Sweep through the inward arc (around phi_k + pi) in CCW order -> decrementing angle!
        while ang_e > ang_s:
            ang_e -= 2.0 * math.pi
        for j in range(n_notch):
            a = ang_s + (ang_e - ang_s) * j / n_notch
            pts.append((cx + nr * math.cos(a), cy + nr * math.sin(a)))

        # Outer circular arc from end of notch k (phi_k + d_ang) to start of notch k+1 (phi_{k+1} - d_ang)
        phi_next = 2.0 * math.pi * (k + 1) / 3.0
        a0 = phi_k + d_ang
        a1 = phi_next - d_ang
        for j in range(n_arc):
            a = a0 + (a1 - a0) * j / n_arc
            pts.append((r_out * math.cos(a), r_out * math.sin(a)))
    return pts


def stitch_annular_loops(
    mesh: ManifoldMesh,
    inner_pts: Sequence[Vec2],
    outer_pts: Sequence[Vec2],
    z: float,
    up_normal: bool,
) -> None:
    """Bridges two closed CCW 2D loops at plane z without T-junctions using unwrapped radial angles."""
    # Unwrap outer angles monotonically starting near inner_pts[0] angle
    def unwrap_angles(pts: Sequence[Vec2], ref0: float) -> List[float]:
        angs: List[float] = []
        a = math.atan2(pts[0][1], pts[0][0])
        while a < ref0 - math.pi:
            a += 2.0 * math.pi
        while a >= ref0 + math.pi:
            a -= 2.0 * math.pi
        angs.append(a)
        for p in pts[1:]:
            na = math.atan2(p[1], p[0])
            while na < angs[-1] - 1e-6:
                na += 2.0 * math.pi
            while na - angs[-1] > math.pi:
                na -= 2.0 * math.pi
            angs.append(na)
        return angs

    a_in0 = math.atan2(inner_pts[0][1], inner_pts[0][0])
    ang_in = unwrap_angles(inner_pts, a_in0)
    ang_out = unwrap_angles(outer_pts, a_in0)

    # Rotate outer list so ang_out[0] is closest >= ang_in[0] - pi
    n_in = len(inner_pts)
    n_out = len(outer_pts)
    # Find start index in outer_pts with smallest angle >= ang_in[0]
    best_j = min(range(n_out), key=lambda j: (math.atan2(outer_pts[j][1], outer_pts[j][0]) - ang_in[0]) % (2.0 * math.pi))
    outer_rot = list(outer_pts[best_j:]) + list(outer_pts[:best_j])
    ang_out = unwrap_angles(outer_rot, ang_in[0])
    # Ensure ang_out[0] is >= ang_in[0] - 0.1 and < ang_in[0] + 2*pi
    if ang_out[0] < ang_in[0]:
        ang_out = [a + 2.0 * math.pi for a in ang_out] if (ang_in[0] - ang_out[0]) > math.pi else ang_out

    v_in = [mesh.vtx(p[0], p[1], z) for p in inner_pts]
    v_out = [mesh.vtx(p[0], p[1], z) for p in outer_rot]

    i, j = 0, 0
    while i < n_in or j < n_out:
        vi_cur = v_in[i % n_in]
        vj_cur = v_out[j % n_out]
        if i == n_in:
            vj_next = v_out[(j + 1) % n_out]
            tri = (vi_cur, vj_cur, vj_next) if up_normal else (vi_cur, vj_next, vj_cur)
            mesh.add_tri(*tri)
            j += 1
        elif j == n_out:
            vi_next = v_in[(i + 1) % n_in]
            tri = (vi_cur, vj_cur, vi_next) if up_normal else (vi_cur, vi_next, vj_cur)
            mesh.add_tri(*tri)
            i += 1
        else:
            ai_next = ang_in[i + 1] if (i + 1 < n_in) else (ang_in[0] + 2.0 * math.pi)
            aj_next = ang_out[j + 1] if (j + 1 < n_out) else (ang_out[0] + 2.0 * math.pi)
            if ai_next <= aj_next:
                vi_next = v_in[(i + 1) % n_in]
                tri = (vi_cur, vj_cur, vi_next) if up_normal else (vi_cur, vi_next, vj_cur)
                mesh.add_tri(*tri)
                i += 1
            else:
                vj_next = v_out[(j + 1) % n_out]
                tri = (vi_cur, vj_cur, vj_next) if up_normal else (vi_cur, vj_next, vj_cur)
                mesh.add_tri(*tri)
                j += 1


def stitch_wall(
    mesh: ManifoldMesh,
    ring_pts: Sequence[Vec2],
    z0: float,
    z1: float,
    outward: bool,
    closed: bool = True,
) -> None:
    """Extrudes a vertical wall (or frustum) between rings at z0 and z1."""
    n = len(ring_pts)
    segs = n if closed else n - 1
    for i in range(segs):
        j = (i + 1) % n
        a0 = mesh.vtx(ring_pts[i][0], ring_pts[i][1], z0)
        b0 = mesh.vtx(ring_pts[j][0], ring_pts[j][1], z0)
        b1 = mesh.vtx(ring_pts[j][0], ring_pts[j][1], z1)
        a1 = mesh.vtx(ring_pts[i][0], ring_pts[i][1], z1)
        if outward:
            mesh.add_quad(a0, b0, b1, a1)
        else:
            mesh.add_quad(a0, a1, b1, b0)


def stitch_frustum_wall(
    mesh: ManifoldMesh,
    pts0: Sequence[Vec2],
    z0: float,
    pts1: Sequence[Vec2],
    z1: float,
    outward: bool,
) -> None:
    n = len(pts0)
    assert len(pts1) == n
    for i in range(n):
        j = (i + 1) % n
        a0 = mesh.vtx(pts0[i][0], pts0[i][1], z0)
        b0 = mesh.vtx(pts0[j][0], pts0[j][1], z0)
        b1 = mesh.vtx(pts1[j][0], pts1[j][1], z1)
        a1 = mesh.vtx(pts1[i][0], pts1[i][1], z1)
        if outward:
            mesh.add_quad(a0, b0, b1, a1)
        else:
            mesh.add_quad(a0, a1, b1, b0)


def rotate_pts(pts: Sequence[Vec2], da: float) -> List[Vec2]:
    ca, sa = math.cos(da), math.sin(da)
    return [(x * ca - y * sa, x * sa + y * ca) for (x, y) in pts]


# ---------------------------------------------------------------------------
# Component Builders
# ---------------------------------------------------------------------------
def build_flexure_disc(t_blade: float, name: str) -> ManifoldMesh:
    """Strictly 2-manifold 3-arm counter-wound-ready spiral flexure disc."""
    mesh = ManifoldMesh(name)
    H = FLEX_PARAMS["disc_h"]
    z_b0 = (H - t_blade) / 2.0
    z_b1 = (H + t_blade) / 2.0
    ch = FLEX_PARAMS["chamfer"]
    assert ch < z_b0 and z_b1 < H - ch

    r_bore = FLEX_PARAMS["bore_d"] / 2.0
    r_chamf = r_bore + ch
    r_hub = FLEX_PARAMS["hub_out_d"] / 2.0
    r_rim_in = FLEX_PARAMS["rim_in_d"] / 2.0

    po0, pi0, _ = compute_arm_edges()

    # Attachment spans for Arm 0 on r_hub and r_rim_in
    def unwrap_span(p_start: Vec2, p_end: Vec2) -> Tuple[float, float]:
        a0 = math.atan2(p_start[1], p_start[0])
        a1 = math.atan2(p_end[1], p_end[0])
        while a1 < a0:
            a1 += 2.0 * math.pi
        return a0, a1

    hub_a0, hub_a1 = unwrap_span(po0[0], pi0[0])
    rim_b0, rim_b1 = unwrap_span(po0[-1], pi0[-1])

    # Build hub outer ring (r_hub) & rim inner ring (r_rim_in) with exact attachment + gap arcs
    n_att = 8
    n_gap = 28
    hub_pts: List[Vec2] = []
    hub_att_arcs: List[List[Vec2]] = []
    hub_gap_arcs: List[List[Vec2]] = []

    rim_in_pts: List[Vec2] = []
    rim_att_arcs: List[List[Vec2]] = []
    rim_gap_arcs: List[List[Vec2]] = []

    for k in range(3):
        dk = 2.0 * math.pi * k / 3.0
        dk_next = 2.0 * math.pi * (k + 1) / 3.0

        # Hub attachment arc k
        ha = [
            (r_hub * math.cos(hub_a0 + dk + (hub_a1 - hub_a0) * s / n_att),
             r_hub * math.sin(hub_a0 + dk + (hub_a1 - hub_a0) * s / n_att))
            for s in range(n_att + 1)
        ]
        # Force exact match on endpoints to po_k[0], pi_k[0]
        po_k = rotate_pts(po0, dk)
        pi_k = rotate_pts(pi0, dk)
        ha[0] = po_k[0]
        ha[-1] = pi_k[0]
        hub_att_arcs.append(ha)
        hub_pts.extend(ha[:-1])

        # Hub gap arc k
        g_start, g_end = hub_a1 + dk, hub_a0 + dk_next
        while g_end <= g_start:
            g_end += 2.0 * math.pi
        hg = [
            (r_hub * math.cos(g_start + (g_end - g_start) * s / n_gap),
             r_hub * math.sin(g_start + (g_end - g_start) * s / n_gap))
            for s in range(n_gap + 1)
        ]
        hg[0] = pi_k[0]
        hg[-1] = rotate_pts(po0, dk_next)[0]
        hub_gap_arcs.append(hg)
        hub_pts.extend(hg[:-1])

        # Rim attachment arc k
        ra = [
            (r_rim_in * math.cos(rim_b0 + dk + (rim_b1 - rim_b0) * s / n_att),
             r_rim_in * math.sin(rim_b0 + dk + (rim_b1 - rim_b0) * s / n_att))
            for s in range(n_att + 1)
        ]
        ra[0] = po_k[-1]
        ra[-1] = pi_k[-1]
        rim_att_arcs.append(ra)
        rim_in_pts.extend(ra[:-1])

        # Rim gap arc k
        rg_start, rg_end = rim_b1 + dk, rim_b0 + dk_next
        while rg_end <= rg_start:
            rg_end += 2.0 * math.pi
        rg = [
            (r_rim_in * math.cos(rg_start + (rg_end - rg_start) * s / n_gap),
             r_rim_in * math.sin(rg_start + (rg_end - rg_start) * s / n_gap))
            for s in range(n_gap + 1)
        ]
        rg[0] = pi_k[-1]
        rg[-1] = rotate_pts(po0, dk_next)[-1]
        rim_gap_arcs.append(rg)
        rim_in_pts.extend(rg[:-1])

    # 1. Inner Bore (closed ring, chamfered top & bottom)
    n_bore = 144
    bore_in = [(r_bore * math.cos(2.0 * math.pi * i / n_bore), r_bore * math.sin(2.0 * math.pi * i / n_bore)) for i in range(n_bore)]
    bore_ch = [(r_chamf * math.cos(2.0 * math.pi * i / n_bore), r_chamf * math.sin(2.0 * math.pi * i / n_bore)) for i in range(n_bore)]
    stitch_frustum_wall(mesh, bore_ch, 0.0, bore_in, ch, outward=False)
    stitch_wall(mesh, bore_in, ch, H - ch, outward=False, closed=True)
    stitch_frustum_wall(mesh, bore_in, H - ch, bore_ch, H, outward=False)

    # 2. Hub Outer Wall (3 Z-bands: [0, z_b0], [z_b0, z_b1] open at arm windows, [z_b1, H])
    stitch_wall(mesh, hub_pts, 0.0, z_b0, outward=True, closed=True)
    for hg in hub_gap_arcs:
        stitch_wall(mesh, hg, z_b0, z_b1, outward=True, closed=False)
    stitch_wall(mesh, hub_pts, z_b1, H, outward=True, closed=True)

    # 3. Hub Top & Bottom Annular Caps
    stitch_annular_loops(mesh, bore_ch, hub_pts, 0.0, up_normal=False)
    stitch_annular_loops(mesh, bore_ch, hub_pts, H, up_normal=True)

    # 4. Rim Outer Wall (closed all 360 deg with 3 epoxy/drain notches)
    rim_out_pts = build_outer_rim_profile()
    stitch_wall(mesh, rim_out_pts, 0.0, H, outward=True, closed=True)

    # 5. Rim Inner Wall (3 Z-bands: [0, z_b0], [z_b0, z_b1] open at arm windows, [z_b1, H])
    stitch_wall(mesh, rim_in_pts, 0.0, z_b0, outward=False, closed=True)
    for rg in rim_gap_arcs:
        stitch_wall(mesh, rg, z_b0, z_b1, outward=False, closed=False)
    stitch_wall(mesh, rim_in_pts, z_b1, H, outward=False, closed=True)

    # 6. Rim Top & Bottom Annular Caps
    stitch_annular_loops(mesh, rim_in_pts, rim_out_pts, 0.0, up_normal=False)
    stitch_annular_loops(mesh, rim_in_pts, rim_out_pts, H, up_normal=True)

    # 7. Three Spiral Arms welded cleanly to hub_att_arcs & rim_att_arcs at z = z_b0, z_b1
    m_arm = len(po0)
    for k in range(3):
        dk = 2.0 * math.pi * k / 3.0
        po = rotate_pts(po0, dk)
        pi = rotate_pts(pi0, dk)
        ha = hub_att_arcs[k]
        ra = rim_att_arcs[k]

        # Outer & inner vertical side walls of the arm (z_b0 .. z_b1)
        stitch_wall(mesh, po, z_b0, z_b1, outward=True, closed=False)
        stitch_wall(mesh, pi, z_b0, z_b1, outward=False, closed=False)

        # Top (z_b1) & bottom (z_b0) surfaces of the arm
        for z_plane, up in ((z_b0, False), (z_b1, True)):
            # Body quad strip from index 1 to m_arm - 2
            for s in range(1, m_arm - 2):
                o0 = mesh.vtx(po[s][0], po[s][1], z_plane)
                o1 = mesh.vtx(po[s + 1][0], po[s + 1][1], z_plane)
                i1 = mesh.vtx(pi[s + 1][0], pi[s + 1][1], z_plane)
                i0 = mesh.vtx(pi[s][0], pi[s][1], z_plane)
                if up:
                    mesh.add_quad(o0, o1, i1, i0)
                else:
                    mesh.add_quad(o0, i0, i1, o1)

            # Root cap at hub: stitch arc ha[0..n_att] cleanly to po[1] and pi[1]
            # Split arc at mid_j = n_att // 2
            mid_j = len(ha) // 2
            vo1 = mesh.vtx(po[1][0], po[1][1], z_plane)
            vi1 = mesh.vtx(pi[1][0], pi[1][1], z_plane)
            vmid = mesh.vtx(ha[mid_j][0], ha[mid_j][1], z_plane)
            for j in range(mid_j):
                h0 = mesh.vtx(ha[j][0], ha[j][1], z_plane)
                h1 = mesh.vtx(ha[j + 1][0], ha[j + 1][1], z_plane)
                tri = (h0, vo1, h1) if up else (h0, h1, vo1)
                mesh.add_tri(*tri)
            tri_m = (vmid, vo1, vi1) if up else (vmid, vi1, vo1)
            mesh.add_tri(*tri_m)
            for j in range(mid_j, len(ha) - 1):
                h0 = mesh.vtx(ha[j][0], ha[j][1], z_plane)
                h1 = mesh.vtx(ha[j + 1][0], ha[j + 1][1], z_plane)
                tri = (h0, vi1, h1) if up else (h0, h1, vi1)
                mesh.add_tri(*tri)

            # Root cap at rim: stitch po[m-2] and pi[m-2] cleanly to ra[0..n_att]
            mid_rj = len(ra) // 2
            vo_e = mesh.vtx(po[-2][0], po[-2][1], z_plane)
            vi_e = mesh.vtx(pi[-2][0], pi[-2][1], z_plane)
            vrmid = mesh.vtx(ra[mid_rj][0], ra[mid_rj][1], z_plane)
            for j in range(mid_rj):
                r0 = mesh.vtx(ra[j][0], ra[j][1], z_plane)
                r1 = mesh.vtx(ra[j + 1][0], ra[j + 1][1], z_plane)
                tri = (vo_e, r0, r1) if up else (vo_e, r1, r0)
                mesh.add_tri(*tri)
            tri_rm = (vo_e, vrmid, vi_e) if up else (vo_e, vi_e, vrmid)
            mesh.add_tri(*tri_rm)
            for j in range(mid_rj, len(ra) - 1):
                r0 = mesh.vtx(ra[j][0], ra[j][1], z_plane)
                r1 = mesh.vtx(ra[j + 1][0], ra[j + 1][1], z_plane)
                tri = (vi_e, r0, r1) if up else (vi_e, r1, r0)
                mesh.add_tri(*tri)

    return mesh


def build_relief_spacer() -> ManifoldMesh:
    """1.40 mm thick relief spacer ring (13.95 mm OD x 12.70 mm ID) matching 3 outer notches."""
    mesh = ManifoldMesh("flexure_relief_spacer")
    H = FLEX_PARAMS["spacer_h"]
    r_in = FLEX_PARAMS["rim_in_d"] / 2.0
    n_in = 144
    pts_in = [(r_in * math.cos(2.0 * math.pi * i / n_in), r_in * math.sin(2.0 * math.pi * i / n_in)) for i in range(n_in)]
    pts_out = build_outer_rim_profile()

    stitch_wall(mesh, pts_in, 0.0, H, outward=False, closed=True)
    stitch_wall(mesh, pts_out, 0.0, H, outward=True, closed=True)
    stitch_annular_loops(mesh, pts_in, pts_out, 0.0, up_normal=False)
    stitch_annular_loops(mesh, pts_in, pts_out, H, up_normal=True)
    return mesh


def build_cartridge_preview(disc_045: ManifoldMesh, spacer: ManifoldMesh) -> ManifoldMesh:
    """Reference stacked 6.00 mm cartridge: spacer + CW disc + CCW flipped disc + spacer.
    Each part sits with a tiny 0.005 mm visual gap between adjacent solids so slicers treat
    all 4 shells cleanly without coplanar-face ambiguity.
    """
    mesh2 = ManifoldMesh("flexure_cartridge_6mm_preview")
    H_s = FLEX_PARAMS["spacer_h"]
    H_d = FLEX_PARAMS["disc_h"]
    mesh2.merge_transformed(spacer, flip_x=False, dz=0.0)
    mesh2.merge_transformed(disc_045, flip_x=False, dz=H_s + 0.001)
    mesh2.merge_transformed(disc_045, flip_x=True, dz=H_s + H_d + H_d + 0.002)
    mesh2.merge_transformed(spacer, flip_x=False, dz=H_s + 2.0 * H_d + 0.003)
    return mesh2


def build_bench_test_jig() -> ManifoldMesh:
    """Cutaway bench test sleeve (14.05 mm ID x 18.0 mm OD, 14.0 mm tall) with two 90-deg
    inspection windows to observe a 6.00 mm cartridge + 6.00 mm rod deflecting +-1.75 mm.
    """
    mesh = ManifoldMesh("flexure_bench_test_jig")
    r_lip = 6.35     # 12.70 mm ID bottom stop lip supporting spacer outer rim
    r_in = 7.025     # 14.05 mm ID bore (slip-fit around 13.95 mm cartridge)
    r_out = 9.00     # 18.00 mm OD
    z0, z1, z2, z3, z4 = 0.0, 1.50, 2.20, 11.50, 14.00

    # Shared ring subdivisions aligned so window pillars ([45..135] and [225..315] deg) share exact vertices!
    n_seg_per_45 = 16
    n_tot = 8 * n_seg_per_45  # 128 segments (each 45 deg octant = 16 segments)
    ring_lip = [(r_lip * math.cos(2.0 * math.pi * i / n_tot), r_lip * math.sin(2.0 * math.pi * i / n_tot)) for i in range(n_tot)]
    ring_in = [(r_in * math.cos(2.0 * math.pi * i / n_tot), r_in * math.sin(2.0 * math.pi * i / n_tot)) for i in range(n_tot)]
    ring_out = [(r_out * math.cos(2.0 * math.pi * i / n_tot), r_out * math.sin(2.0 * math.pi * i / n_tot)) for i in range(n_tot)]

    # Bottom lip: z0 .. z1 (r_lip .. r_out)
    stitch_wall(mesh, ring_lip, z0, z1, outward=False, closed=True)
    stitch_wall(mesh, ring_out, z0, z1, outward=True, closed=True)
    stitch_annular_loops(mesh, ring_lip, ring_out, z0, up_normal=False)
    stitch_annular_loops(mesh, ring_lip, ring_in, z1, up_normal=True)

    # Lower full collar: z1 .. z2 (r_in .. r_out)
    stitch_wall(mesh, ring_in, z1, z2, outward=False, closed=True)
    stitch_wall(mesh, ring_out, z1, z2, outward=True, closed=True)

    # Middle window band z2 .. z3: open windows on octants [0,1] (0..90 -> shift so 315..45 and 135..225 are windows!)
    # Pillars at indices [16..48] (45..135 deg) and [80..112] (225..315 deg)
    pillars = [(16, 48), (80, 112)]
    windows = [(112, 144), (48, 80)]  # mod 128

    for s0, s1 in windows:
        w_in = [ring_in[k % n_tot] for k in range(s0, s1 + 1)]
        w_out = [ring_out[k % n_tot] for k in range(s0, s1 + 1)]
        # Floor cap of window at z2 (up_normal=True) & ceiling cap of window at z3 (up_normal=False)
        for idx in range(len(w_in) - 1):
            a0 = mesh.vtx(w_in[idx][0], w_in[idx][1], z2)
            a1 = mesh.vtx(w_out[idx][0], w_out[idx][1], z2)
            b1 = mesh.vtx(w_out[idx + 1][0], w_out[idx + 1][1], z2)
            b0 = mesh.vtx(w_in[idx + 1][0], w_in[idx + 1][1], z2)
            mesh.add_quad(a0, a1, b1, b0)

            c0 = mesh.vtx(w_in[idx][0], w_in[idx][1], z3)
            c1 = mesh.vtx(w_out[idx][0], w_out[idx][1], z3)
            d1 = mesh.vtx(w_out[idx + 1][0], w_out[idx + 1][1], z3)
            d0 = mesh.vtx(w_in[idx + 1][0], w_in[idx + 1][1], z3)
            mesh.add_quad(c0, d0, d1, c1)

    for s0, s1 in pillars:
        p_in = [ring_in[k % n_tot] for k in range(s0, s1 + 1)]
        p_out = [ring_out[k % n_tot] for k in range(s0, s1 + 1)]
        stitch_wall(mesh, p_in, z2, z3, outward=False, closed=False)
        stitch_wall(mesh, p_out, z2, z3, outward=True, closed=False)
        # Side walls at s0 (normal -theta) and s1 (normal +theta)
        for edge_idx, flip in ((s0, False), (s1, True)):
            px_in, py_in = ring_in[edge_idx % n_tot]
            px_out, py_out = ring_out[edge_idx % n_tot]
            vi0 = mesh.vtx(px_in, py_in, z2)
            vo0 = mesh.vtx(px_out, py_out, z2)
            vo1 = mesh.vtx(px_out, py_out, z3)
            vi1 = mesh.vtx(px_in, py_in, z3)
            if flip:
                mesh.add_quad(vi0, vi1, vo1, vo0)
            else:
                mesh.add_quad(vi0, vo0, vo1, vi1)

    # Upper full collar: z3 .. z4 (r_in .. r_out)
    stitch_wall(mesh, ring_in, z3, z4, outward=False, closed=True)
    stitch_wall(mesh, ring_out, z3, z4, outward=True, closed=True)
    stitch_annular_loops(mesh, ring_in, ring_out, z4, up_normal=True)
    return mesh


# ---------------------------------------------------------------------------
# Clearance & Mechanics Verification
# ---------------------------------------------------------------------------
def verify_spiral_clearances() -> Tuple[float, float, float, float]:
    po, pi, L_eff = compute_arm_edges()
    arm1_o = rotate_pts(po, 2.0 * math.pi / 3.0)
    arm1_i = rotate_pts(pi, 2.0 * math.pi / 3.0)
    min_arm_gap = min(
        math.hypot(x2 - x1, y2 - y1)
        for (x1, y1) in (po + pi)
        for (x2, y2) in (arm1_o + arm1_i)
    )
    r_hub = FLEX_PARAMS["hub_out_d"] / 2.0
    r_rim = FLEX_PARAMS["rim_in_d"] / 2.0
    # Outside root flare zones (middle 64% of arm)
    n_lo, n_hi = int(0.18 * len(pi)), int(0.82 * len(po))
    min_hub_clr = min(math.hypot(x, y) - r_hub for (x, y) in pi[n_lo:])
    min_rim_clr = min(r_rim - math.hypot(x, y) for (x, y) in po[:n_hi])
    return min_arm_gap, min_hub_clr, min_rim_clr, L_eff


def main() -> None:
    root = Path(__file__).resolve().parent
    out_dir = root / "models" / "flexure"
    out_dir.mkdir(parents=True, exist_ok=True)

    min_arm_gap, min_hub_clr, min_rim_clr, L_eff = verify_spiral_clearances()
    assert min_arm_gap >= 0.40, f"Arm-to-arm gap too tight for MSLA: {min_arm_gap:.3f} mm"
    assert min_hub_clr >= 0.35, f"Arm-to-hub clearance too tight: {min_hub_clr:.3f} mm"
    assert min_rim_clr >= 0.35, f"Arm-to-rim clearance too tight: {min_rim_clr:.3f} mm"

    disc_045 = build_flexure_disc(0.45, "flexure_disc_045mm")
    disc_035 = build_flexure_disc(0.35, "flexure_disc_035mm")
    spacer = build_relief_spacer()
    preview = build_cartridge_preview(disc_045, spacer)
    jig = build_bench_test_jig()

    exports = [
        ("flexure_disc_045mm.stl", disc_045),
        ("flexure_disc_035mm.stl", disc_035),
        ("flexure_relief_spacer.stl", spacer),
        ("flexure_cartridge_6mm_preview.stl", preview),
        ("flexure_bench_test_jig.stl", jig),
    ]

    print("=== Generated MSLA Resin Flexure STLs ===")
    for fname, mesh in exports:
        fpath = out_dir / fname
        write_binary_stl(fpath, mesh)
        tris, open_e, nm_e, vol, (bmin, bmax) = verify_stl_manifold(fpath)
        print(
            f"  {fname:<34s} tris={tris:5d} open={open_e} non_man={nm_e} "
            f"vol={vol:7.2f} mm^3 bbox=({bmin[0]:.2f}..{bmax[0]:.2f}, {bmin[1]:.2f}..{bmax[1]:.2f}, {bmin[2]:.2f}..{bmax[2]:.2f})"
        )
        assert open_e == 0, f"{fname} has {open_e} open edges!"
        assert nm_e == 0, f"{fname} has {nm_e} non-manifold edges!"
        assert vol > 0.0, f"{fname} has non-positive volume!"

    print("\n=== Spiral Geometry & MSLA Clearance Checks ===")
    print(f"  Effective arm centerline length L_eff : {L_eff:.2f} mm")
    print(f"  Min slot gap between adjacent arms    : {min_arm_gap:.3f} mm")
    print(f"  Min free-edge clearance to hub/rim    : {min_hub_clr:.3f} / {min_rim_clr:.3f} mm")
    print(f"  Outer rim thickness behind notches    : {FLEX_PARAMS['disc_od']/2 - FLEX_PARAMS['notch_r'] - FLEX_PARAMS['rim_in_d']/2:.3f} mm")
    print(f"  Axial cartridge height (nominal)      : {2*FLEX_PARAMS['spacer_h'] + 2*FLEX_PARAMS['disc_h']:.2f} mm")

    E = 1800.0  # MPa (typical Tough / ABS-like cured MSLA resin)
    d_max = FLEX_PARAMS["stroke_max"]
    w = FLEX_PARAMS["arm_width"]
    print("\n=== Analytical Mechanics (E = 1.8 GPa Tough Resin, +-1.75 mm stroke) ===")
    for t_b in (0.45, 0.35):
        eps = 3.0 * t_b * d_max / (L_eff ** 2) * 100.0
        k_4 = 12.0 * E * w * (t_b ** 3) / (L_eff ** 3)  # N/mm for 4 discs (2 pairs)
        f_4 = k_4 * d_max
        blade_gap_pair = FLEX_PARAMS["disc_h"] - t_b  # 2 * ((H - t_b)/2)
        outer_sweep_clr = FLEX_PARAMS["spacer_h"] + (FLEX_PARAMS["disc_h"] - t_b) / 2.0
        print(
            f"  t={t_b:.2f} mm | peak_strain={eps:.2f}% | 4-disc F_max={f_4:.2f} N "
            f"| pair_gap={blade_gap_pair:.3f} mm | outer_sweep_clr={outer_sweep_clr:.3f} mm"
        )


if __name__ == "__main__":
    main()
