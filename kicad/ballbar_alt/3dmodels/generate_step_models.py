#!/usr/bin/env python3
"""Generates valid ISO-10303-21 AP214 colored STEP models for SW1 (TS-1187A-B-A-B) and J3 (GT-USB-7055AB)."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

Vec3 = Tuple[float, float, float]
Poly = List[Vec3]
RGB = Tuple[float, float, float]


def v_sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_norm(a: Vec3) -> Vec3:
    m = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    if m < 1e-12:
        return (0.0, 0.0, 1.0)
    return (a[0] / m, a[1] / m, a[2] / m)


def v_ortho(n: Vec3) -> Vec3:
    ref = (1.0, 0.0, 0.0) if abs(n[0]) < 0.9 else (0.0, 1.0, 0.0)
    return v_norm(v_cross(n, ref))


def make_box_faces(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> List[Poly]:
    """Outward-facing CCW planar quads of an axis-aligned box."""
    return [
        [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],  # +Z
        [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)],  # -Z
        [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)],  # +X
        [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)],  # -X
        [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)],  # +Y
        [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],  # -Y
    ]


def make_cyl_z_faces(cx: float, cy: float, z0: float, z1: float, r: float, segs: int = 32) -> List[Poly]:
    """Outward-facing CCW closed cylinder along +Z."""
    pts0 = [(cx + r * math.cos(2 * math.pi * k / segs), cy + r * math.sin(2 * math.pi * k / segs), z0) for k in range(segs)]
    pts1 = [(x, y, z1) for (x, y, _) in pts0]
    faces: List[Poly] = []
    for k in range(segs):
        j = (k + 1) % segs
        faces.append([pts0[k], pts0[j], pts1[j], pts1[k]])
    faces.append(list(reversed(pts0)))  # -Z cap
    faces.append(list(pts1))            # +Z cap
    return faces


def _stadium_xy_loop(cx: float, cy: float, r: float, straight_hx: float, arc_segs: int = 16) -> List[Tuple[float, float]]:
    """CCW stadium boundary in XY plane with length along X and radius r along Y."""
    pts: List[Tuple[float, float]] = []
    for k in range(arc_segs + 1):
        a = -math.pi / 2.0 + math.pi * k / arc_segs
        pts.append((cx + straight_hx + r * math.cos(a), cy + r * math.sin(a)))
    for k in range(arc_segs + 1):
        a = math.pi / 2.0 + math.pi * k / arc_segs
        pts.append((cx - straight_hx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def make_extruded_xy_solid(pts_xy: Sequence[Tuple[float, float]], z0: float, z1: float) -> List[Poly]:
    """Closed CCW polygon extruded along Z from z0 to z1."""
    n = len(pts_xy)
    pts0 = [(x, y, z0) for (x, y) in pts_xy]
    pts1 = [(x, y, z1) for (x, y) in pts_xy]
    faces: List[Poly] = []
    for i in range(n):
        j = (i + 1) % n
        faces.append([pts0[i], pts0[j], pts1[j], pts1[i]])
    faces.append(list(reversed(pts0)))
    faces.append(list(pts1))
    return faces


def make_hollow_extruded_xy_solid(
    pts_out: Sequence[Tuple[float, float]],
    pts_in: Sequence[Tuple[float, float]],
    z0: float,
    z1: float,
) -> List[Poly]:
    """Closed annular extruded loop along Z from z0 to z1 (caps split cleanly into quads so each face has one outer loop)."""
    n = len(pts_out)
    assert len(pts_in) == n
    o0 = [(x, y, z0) for (x, y) in pts_out]
    o1 = [(x, y, z1) for (x, y) in pts_out]
    i0 = [(x, y, z0) for (x, y) in pts_in]
    i1 = [(x, y, z1) for (x, y) in pts_in]
    faces: List[Poly] = []
    for k in range(n):
        j = (k + 1) % n
        faces.append([o0[k], o0[j], o1[j], o1[k]])  # outer wall
        faces.append([i0[j], i0[k], i1[k], i1[j]])  # inner wall (inward facing)
        faces.append([o0[k], i0[k], i0[j], o0[j]])  # bottom -Z ring quad
        faces.append([o1[k], o1[j], i1[j], i1[k]])  # top +Z ring quad
    return faces


class StepWriter:
    def __init__(self, product_name: str):
        self.product_name = product_name
        self.lines: List[str] = []
        self.nid = 1
        self.pt_cache: Dict[Tuple[float, float, float], int] = {}

    def add(self, entity: str) -> int:
        eid = self.nid
        self.nid += 1
        self.lines.append(f"#{eid}={entity};")
        return eid

    def fmt(self, v: float) -> str:
        s = f"{v:.6f}".rstrip("0").rstrip(".")
        return s if "." in s else s + "."

    def point(self, p: Vec3) -> int:
        key = (round(p[0], 6), round(p[1], 6), round(p[2], 6))
        if key not in self.pt_cache:
            self.pt_cache[key] = self.add(
                f"CARTESIAN_POINT('',({self.fmt(key[0])},{self.fmt(key[1])},{self.fmt(key[2])}))"
            )
        return self.pt_cache[key]

    def write(self, path: Path, solids: Sequence[Tuple[str, List[Poly], RGB]]) -> None:
        # Application & product metadata
        app_ctx = self.add("APPLICATION_CONTEXT('core data for automotive mechanical design processes')")
        self.add(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,#{app_ctx})")
        prod_ctx = self.add(f"PRODUCT_CONTEXT('',#1,'mechanical')")
        prod = self.add(f"PRODUCT('{self.product_name}','{self.product_name}','',(#{prod_ctx}))")
        self.add(f"PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,(#{prod}))")
        form = self.add(f"PRODUCT_DEFINITION_FORMATION('','',#{prod})")
        pd_ctx = self.add(f"PRODUCT_DEFINITION_CONTEXT('part definition',#{app_ctx},'design')")
        pd = self.add(f"PRODUCT_DEFINITION('design','',#{form},#{pd_ctx})")
        pds = self.add(f"PRODUCT_DEFINITION_SHAPE('','',#{pd})")

        # Context + millimeter SI units
        len_u = self.add("( LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.) )")
        ang_u = self.add("( NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.) )")
        sang_u = self.add("( NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT() )")
        unc = self.add(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-05),#{len_u},'distance_accuracy_value','confusion accuracy')")
        ctx = self.add(
            f"( GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#{unc})) "
            f"GLOBAL_UNIT_ASSIGNED_CONTEXT((#{len_u},#{ang_u},#{sang_u})) "
            f"REPRESENTATION_CONTEXT('Context #1','3D Context with UNIT and UNCERTAINTY') )"
        )

        ax_p = self.point((0.0, 0.0, 0.0))
        ax_z = self.add("DIRECTION('',(0.,0.,1.))")
        ax_x = self.add("DIRECTION('',(1.,0.,0.))")
        origin_ax = self.add(f"AXIS2_PLACEMENT_3D('',#{ax_p},#{ax_z},#{ax_x})")

        brep_ids: List[int] = []
        styled_ids: List[int] = []

        for sname, faces, (r, g, b) in solids:
            col = self.add(f"COLOUR_RGB('',{self.fmt(r)},{self.fmt(g)},{self.fmt(b)})")
            f_col = self.add(f"FILL_AREA_STYLE_COLOUR('',#{col})")
            f_sty = self.add(f"FILL_AREA_STYLE('',(#{f_col}))")
            ss_fa = self.add(f"SURFACE_STYLE_FILL_AREA(#{f_sty})")
            ss = self.add(f"SURFACE_SIDE_STYLE('',(#{ss_fa}))")
            ssu = self.add(f"SURFACE_STYLE_USAGE(.BOTH.,#{ss})")
            psa = self.add(f"PRESENTATION_STYLE_ASSIGNMENT((#{ssu}))")

            face_ids: List[int] = []
            for poly in faces:
                p0, p1, p2 = poly[0], poly[1], poly[2]
                nvec = v_norm(v_cross(v_sub(p1, p0), v_sub(p2, p0)))
                refdir = v_ortho(nvec)
                pt_ids = [self.point(p) for p in poly]
                ploop = self.add("POLY_LOOP('',(" + ",".join(f"#{i}" for i in pt_ids) + "))")
                fob = self.add(f"FACE_OUTER_BOUND('',#{ploop},.T.)")
                orig = self.point(p0)
                nd = self.add(f"DIRECTION('',({self.fmt(nvec[0])},{self.fmt(nvec[1])},{self.fmt(nvec[2])}))")
                rd = self.add(f"DIRECTION('',({self.fmt(refdir[0])},{self.fmt(refdir[1])},{self.fmt(refdir[2])}))")
                ax = self.add(f"AXIS2_PLACEMENT_3D('',#{orig},#{nd},#{rd})")
                pln = self.add(f"PLANE('',#{ax})")
                f_id = self.add(f"FACE_SURFACE('',(#{fob}),#{pln},.T.)")
                face_ids.append(f_id)
                styled_ids.append(self.add(f"STYLED_ITEM('color',(#{psa}),#{f_id})"))

            shell = self.add("CLOSED_SHELL('',(" + ",".join(f"#{i}" for i in face_ids) + "))")
            brep = self.add(f"FACETED_BREP('{sname}',#{shell})")
            brep_ids.append(brep)

        sr_items = ",".join([f"#{origin_ax}"] + [f"#{i}" for i in brep_ids])
        rep = self.add(f"FACETED_BREP_SHAPE_REPRESENTATION('',({sr_items}),#{ctx})")
        self.add(f"SHAPE_DEFINITION_REPRESENTATION(#{pds},#{rep})")
        self.add("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',(" + ",".join(f"#{i}" for i in styled_ids) + f"),#{ctx})")

        header = "\n".join([
            "ISO-10303-21;",
            "HEADER;",
            f"FILE_DESCRIPTION(('3D model of {self.product_name}'),'2;1');",
            f"FILE_NAME('{path.name}','2026-11-30T09:45:00',('Ballbar_alts'),('Ballbar_alts'),'STEP AP214','generate_step_models.py','');",
            "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));",
            "ENDSEC;",
            "DATA;",
        ])
        footer = "\nENDSEC;\nEND-ISO-10303-21;\n"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(header + "\n" + "\n".join(self.lines) + footer, encoding="utf-8")


def build_sw1_step(out_path: Path) -> None:
    """TS-1187A-B-A-B: 5.1 x 5.1 x 1.50 mm SMD tactile switch, pads at X=+/-3.00, Y=+/-1.875."""
    dark_body = (0.14, 0.14, 0.16)
    silver = (0.76, 0.78, 0.80)
    brass_dome = (0.85, 0.70, 0.28)
    tin_pad = (0.82, 0.83, 0.85)

    solids: List[Tuple[str, List[Poly], RGB]] = [
        ("sw_base", make_box_faces(-2.55, 2.55, -2.55, 2.55, 0.05, 0.72), dark_body),
        ("sw_cover", make_box_faces(-2.55, 2.55, -2.55, 2.55, 0.72, 0.88), silver),
        ("sw_dome", make_cyl_z_faces(0.0, 0.0, 0.88, 1.50, 1.30, segs=28), brass_dome),
    ]
    for idx, (sx, sy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)], 1):
        x0, x1 = (2.40, 3.30) if sx > 0 else (-3.30, -2.40)
        yc = sy * 1.875
        solids.append((f"sw_lead_{idx}", make_box_faces(x0, x1, yc - 0.38, yc + 0.38, 0.0, 0.25), tin_pad))

    StepWriter("TS-1187A-B-A-B").write(out_path, solids)


def build_j3_step(out_path: Path) -> None:
    """GT-USB-7055AB: 8.94 x 3.20 x 5.60 mm vertical USB-C receptacle, shield tabs X=+/-2.40, Y=+/-2.15."""
    stainless = (0.76, 0.78, 0.82)
    tongue_lcp = (0.11, 0.11, 0.13)

    r_out, r_in, hx = 1.60, 1.28, 2.87  # total X = 2*(2.87+1.60) = 8.94, Y = 3.20
    pts_out = _stadium_xy_loop(0.0, 0.0, r_out, hx, arc_segs=16)
    pts_in = _stadium_xy_loop(0.0, 0.0, r_in, hx, arc_segs=16)

    solids: List[Tuple[str, List[Poly], RGB]] = [
        ("usbc_base_plate", make_extruded_xy_solid(pts_out, 0.0, 0.60), stainless),
        ("usbc_shell_wall", make_hollow_extruded_xy_solid(pts_out, pts_in, 0.60, 5.60), stainless),
        ("usbc_tongue", make_box_faces(-3.345, 3.345, -0.35, 0.35, 0.60, 5.00), tongue_lcp),
    ]
    for idx, (sx, sy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)], 1):
        xc = sx * 2.40
        yc = sy * 2.15
        y_bridge0, y_bridge1 = (1.50, 2.35) if sy > 0 else (-2.35, -1.50)
        solids.append((f"usbc_sh_tab_{idx}", make_box_faces(xc - 0.35, xc + 0.35, y_bridge0, y_bridge1, 0.0, 0.35), stainless))
        solids.append((f"usbc_sh_pin_{idx}", make_box_faces(xc - 0.25, xc + 0.25, yc - 0.15, yc + 0.15, -1.20, 0.0), stainless))

    StepWriter("GT-USB-7055AB").write(out_path, solids)


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    sw1 = out_dir / "TS-1187A-B-A-B.step"
    j3 = out_dir / "GT-USB-7055AB.step"
    build_sw1_step(sw1)
    build_j3_step(j3)
    print(f"Wrote {sw1} ({sw1.stat().st_size:,} B)")
    print(f"Wrote {j3} ({j3.stat().st_size:,} B)")


if __name__ == "__main__":
    main()
