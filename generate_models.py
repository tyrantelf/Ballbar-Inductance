#!/usr/bin/env python3
"""Parametric 3D CAD generator for the 124.30 mm Straddle-Bearing LDC1612 + ESP32-S3 Ballbar.

Generates:
  - models/ldc1612_sensor_assembly.glb  (full PBR glTF 2.0 binary assembly, 1 unit = 1 mm)
  - models/ballbar_alt_pcb.glb          (actual KiCad 3D PCB + populated STEP components)
  - models/parts/*.stl                  (watertight binary STLs in exact mm, Z-up)

Design specification (124.30 mm nominal ball-center-to-ball-center telescoping ballbar):
  - Tooling balls: Ø12.70 mm (1/2") chrome steel at z = -14.50 mm and z = +109.80 mm
  - Outer carbon fiber tube: 16.0 mm OD x 14.0 mm ID, z = -1.5 .. 55.5 mm
  - RF-transparent rear radome: G10 fiberglass 16.0 OD x 14.0 ID, z = 55.5 .. 101.5 mm (+7.0 mm RF spacer behind ANT1)
  - Straddle polymer bushings: front (z=0..6 mm) & rear slotted (z=28.5..42.8 mm, 28.5 mm span)
  - Moving rod: 6.0 mm ZrO2 ceramic + 8.0x6.0x12.0 mm C110 copper target sleeve
  - Mechanical stops: +/-1.75 mm (3.50 mm travel) with O-ring cushions & M2 anti-rotation pin
  - Dual coaxial coils: 2 x 27 turns (54 turns) 30 AWG, 8.5 mm bays, 2.5 mm divider, 0.5 mm ferrite shield
  - Unified PCB: 12.0 x 1.0 x 50.0 mm (z = 43.5 .. 93.5 mm) with LDC1612DNTR, 40 MHz osc,
    LR4054A-T LiPo charger + TLV75733PDRVR WSON-6 LDO, top flush USB-C port (z=63.0),
    ESP32-S3FH4R2 (z=76.65), SW1 button (z=90.00), TMP112AIDRLR (z=53.39), and 2.4 GHz chip antenna (z=90.00)
  - Battery: protected 401035 3.7V LiPo pouch (4.0 x 10.0 x 35.0 mm) + 0.35 mm rigid G10 insulator shield
"""

from __future__ import annotations

import json
import math
import os
import shutil
import struct
import subprocess
from pathlib import Path
from typing import Iterable, List, Sequence, Tuple

Vec3 = Tuple[float, float, float]
Tri = Tuple[int, int, int]

# ---------------------------------------------------------------------------
# Master Parametric Dimensions (all in millimeters)
# ---------------------------------------------------------------------------
PARAMS = {
    "tube_od": 16.0,
    "tube_id": 14.0,
    "tube_z0": -1.5,
    "tube_z1": 55.5,

    "radome_z0": 55.5,
    "radome_z1": 101.5,
    "radome_collar_z0": 52.5,
    "radome_collar_r_in": 7.00,
    "radome_collar_r_out": 7.48,
    "cf_step_r_in": 7.50,
    "usbc_slot_z0": 55.5,
    "usbc_slot_z1": 67.9,
    "usbc_slot_w": 3.80,
    "sw1_slot_z0": 88.70,
    "sw1_slot_z1": 91.30,
    "sw1_slot_x0": -3.05,
    "sw1_slot_x1": -0.45,

    "front_cap_z0": -2.5,
    "front_cap_z1": 0.0,
    "front_cap_flange_z1": -1.5,
    "front_cap_plug_od": 13.95,
    "front_cap_bore": 6.4,

    "front_oring_z0": -3.5,
    "front_oring_z1": -2.5,
    "oring_od": 8.0,
    "oring_id": 6.0,

    "front_bush_z0": 0.0,
    "front_bush_z1": 6.0,
    "bush_od": 13.95,
    "bush_id": 6.04,

    "rear_bush_z0": 28.5,
    "rear_bush_journal_z1": 34.5,
    "rear_bush_z1": 42.8,
    "rear_bush_chamber_id": 10.5,
    "slot_z0": 35.85,
    "slot_z1": 42.15,
    "slot_w": 2.10,

    "rear_oring_z0": 34.5,
    "rear_oring_z1": 35.5,

    "ball_d": 12.70,
    "front_ball_z": -14.50,
    "rear_ball_z": 109.80,

    "rod_od": 6.0,
    "rod_z0": -9.00,
    "rod_z1": 40.75,

    "probe_shoulder_z0": -7.25,
    "probe_shoulder_z1": -5.25,
    "probe_shoulder_od": 10.0,

    "collar_z0": 37.25,
    "collar_z1": 40.75,
    "collar_od": 10.0,

    "pin_z": 39.00,
    "pin_d": 2.0,
    "pin_y0": 3.2,
    "pin_y1": 6.65,

    "cu_z0": 11.25,
    "cu_z1": 23.25,
    "cu_od": 8.0,
    "cu_id": 6.0,
    "bond_z0": 16.00,
    "bond_z1": 18.50,

    "bobbin_z0": 6.0,
    "bobbin_z1": 28.5,
    "bobbin_id": 8.80,
    "bobbin_core_od": 9.80,
    "bobbin_div_od": 11.50,
    "bobbin_flange_od": 13.90,
    "coil0_z0": 7.5,
    "coil0_z1": 16.0,
    "coil1_z0": 18.5,
    "coil1_z1": 27.0,
    "coil_od": 11.00,
    "kapton_od": 11.10,
    "notch_w": 1.0,

    "ferrite_z0": 7.6,
    "ferrite_z1": 26.9,
    "ferrite_id": 11.50,
    "ferrite_od": 12.50,
    "ferrite_seam_w": 1.20,

    "pcb_w": 12.0,
    "pcb_t": 1.0,
    "pcb_y0": 1.20,
    "pcb_y1": 2.20,
    "pcb_z0": 43.5,
    "pcb_z1": 93.5,

    "lipo_w": 10.0,
    "lipo_h": 4.0,
    "lipo_y0": -4.25,
    "lipo_y1": -0.25,
    "lipo_z0": 44.0,
    "lipo_z1": 79.0,

    "shield_y0": -0.15,
    "shield_y1": 0.20,

    "tray_od": 13.88,
    "tray_x_in": 5.10,
    "tray_y_bed": -4.30,
    "tray_z0": 44.0,
    "tray_z1": 80.0,

    "rear_cap_z0": 100.5,
    "rear_cap_flange_z0": 101.5,
    "rear_cap_flange_z1": 102.6,
    "rear_cap_neck_z1": 105.3,

    "stroke_max": 1.75,
    "stroke_linear": 1.50,
    "gltf_z_center": 47.65,
}


# ---------------------------------------------------------------------------
# Vector Math & Mesh Builder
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
    if m < 1e-12:
        return (0.0, 0.0, 1.0)
    return (a[0] / m, a[1] / m, a[2] / m)


class MeshBuilder:
    """Stores triangles in engineering coordinates (x, y, z) in mm."""

    def __init__(self, name: str = "mesh"):
        self.name = name
        self.positions: List[Vec3] = []
        self.normals: List[Vec3] = []
        self.indices: List[Tri] = []

    def add_vertex(self, p: Vec3, n: Vec3) -> int:
        idx = len(self.positions)
        self.positions.append(p)
        self.normals.append(v_norm(n))
        return idx

    def add_tri(self, i0: int, i1: int, i2: int) -> None:
        self.indices.append((i0, i1, i2))

    def add_quad_flat(self, p0: Vec3, p1: Vec3, p2: Vec3, p3: Vec3) -> None:
        """Adds a flat quad (p0->p1->p2->p3 CCW looking against normal)."""
        n = v_norm(v_cross(v_sub(p1, p0), v_sub(p2, p0)))
        i0 = self.add_vertex(p0, n)
        i1 = self.add_vertex(p1, n)
        i2 = self.add_vertex(p2, n)
        i3 = self.add_vertex(p3, n)
        self.add_tri(i0, i1, i2)
        self.add_tri(i0, i2, i3)

    def merge(self, other: "MeshBuilder") -> None:
        base = len(self.positions)
        self.positions.extend(other.positions)
        self.normals.extend(other.normals)
        for a, b, c in other.indices:
            self.indices.append((base + a, base + b, base + c))

    def signed_volume(self) -> float:
        vol = 0.0
        for i0, i1, i2 in self.indices:
            a = self.positions[i0]
            b = self.positions[i1]
            c = self.positions[i2]
            vol += v_dot(a, v_cross(b, c)) / 6.0
        return vol

    def bounds(self) -> Tuple[Vec3, Vec3]:
        xs = [p[0] for p in self.positions]
        ys = [p[1] for p in self.positions]
        zs = [p[2] for p in self.positions]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


# ---------------------------------------------------------------------------
# Geometric Primitives
# ---------------------------------------------------------------------------
def add_box(
    mb: MeshBuilder,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
) -> None:
    # 6 faces with outward-facing CCW quads
    mb.add_quad_flat((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))  # +Z
    mb.add_quad_flat((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0))  # -Z
    mb.add_quad_flat((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1))  # +X
    mb.add_quad_flat((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0))  # -X
    mb.add_quad_flat((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0))  # +Y
    mb.add_quad_flat((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))  # -Y


def add_ring_strip(
    mb: MeshBuilder,
    z0: float,
    z1: float,
    pts_in: Sequence[Tuple[float, float]],
    pts_out: Sequence[Tuple[float, float]],
    closed: bool = True,
) -> None:
    """Extrudes a watertight annular strip along Z from z0 to z1.

    pts_in and pts_out must have identical length N and run CCW around +Z.
    If closed=False, adds radial end-wall caps at index 0 and index N-1.
    """
    n = len(pts_out)
    assert len(pts_in) == n and n >= 2
    segs = n if closed else n - 1

    # Compute smooth vertex normals for outer & inner walls
    def radial_norm(px: float, py: float, flip: float) -> Vec3:
        return v_norm((px * flip, py * flip, 0.0))

    # Outer wall
    out_z0 = [mb.add_vertex((x, y, z0), radial_norm(x, y, 1.0)) for (x, y) in pts_out]
    out_z1 = [mb.add_vertex((x, y, z1), radial_norm(x, y, 1.0)) for (x, y) in pts_out]
    for i in range(segs):
        j = (i + 1) % n
        mb.add_tri(out_z0[i], out_z0[j], out_z1[j])
        mb.add_tri(out_z0[i], out_z1[j], out_z1[i])

    # Inner wall (if non-zero inner radius)
    has_inner = any(abs(x) > 1e-7 or abs(y) > 1e-7 for (x, y) in pts_in)
    if has_inner:
        in_z0 = [mb.add_vertex((x, y, z0), radial_norm(x, y, -1.0)) for (x, y) in pts_in]
        in_z1 = [mb.add_vertex((x, y, z1), radial_norm(x, y, -1.0)) for (x, y) in pts_in]
        for i in range(segs):
            j = (i + 1) % n
            mb.add_tri(in_z0[i], in_z1[j], in_z0[j])
            mb.add_tri(in_z0[i], in_z1[i], in_z1[j])
    else:
        in_z0 = None
        in_z1 = None

    # Front cap (z = z0, normal -Z)
    f_out = [mb.add_vertex((x, y, z0), (0.0, 0.0, -1.0)) for (x, y) in pts_out]
    if has_inner:
        f_in = [mb.add_vertex((x, y, z0), (0.0, 0.0, -1.0)) for (x, y) in pts_in]
        for i in range(segs):
            j = (i + 1) % n
            mb.add_tri(f_out[i], f_in[i], f_in[j])
            mb.add_tri(f_out[i], f_in[j], f_out[j])
    else:
        c0 = mb.add_vertex((0.0, 0.0, z0), (0.0, 0.0, -1.0))
        for i in range(segs):
            j = (i + 1) % n
            mb.add_tri(c0, f_out[j], f_out[i])

    # Rear cap (z = z1, normal +Z)
    r_out = [mb.add_vertex((x, y, z1), (0.0, 0.0, 1.0)) for (x, y) in pts_out]
    if has_inner:
        r_in = [mb.add_vertex((x, y, z1), (0.0, 0.0, 1.0)) for (x, y) in pts_in]
        for i in range(segs):
            j = (i + 1) % n
            mb.add_tri(r_out[i], r_out[j], r_in[j])
            mb.add_tri(r_out[i], r_in[j], r_in[i])
    else:
        c1 = mb.add_vertex((0.0, 0.0, z1), (0.0, 0.0, 1.0))
        for i in range(segs):
            j = (i + 1) % n
            mb.add_tri(c1, r_out[i], r_out[j])

    # Cut walls if open arc
    if not closed and has_inner:
        ox0, oy0 = pts_out[0]
        ix0, iy0 = pts_in[0]
        mb.add_quad_flat((ox0, oy0, z0), (ox0, oy0, z1), (ix0, iy0, z1), (ix0, iy0, z0))

        ox1, oy1 = pts_out[-1]
        ix1, iy1 = pts_in[-1]
        mb.add_quad_flat((ox1, oy1, z0), (ix1, iy1, z0), (ix1, iy1, z1), (ox1, oy1, z1))


def add_annular_cylinder(
    mb: MeshBuilder,
    z0: float,
    z1: float,
    r_in: float,
    r_out: float,
    segs: int = 64,
) -> None:
    pts_out = []
    pts_in = []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        pts_out.append((r_out * ca, r_out * sa))
        pts_in.append((r_in * ca, r_in * sa))
    add_ring_strip(mb, z0, z1, pts_in, pts_out, closed=True)


def add_solid_cylinder(
    mb: MeshBuilder,
    z0: float,
    z1: float,
    r_out: float,
    segs: int = 48,
    cx: float = 0.0,
    cy: float = 0.0,
) -> None:
    pts_out = []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        pts_out.append((cx + r_out * math.cos(a), cy + r_out * math.sin(a)))

    # Smooth side wall
    side0 = []
    side1 = []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        n = (math.cos(a), math.sin(a), 0.0)
        px, py = pts_out[k]
        side0.append(mb.add_vertex((px, py, z0), n))
        side1.append(mb.add_vertex((px, py, z1), n))
    for k in range(segs):
        j = (k + 1) % segs
        mb.add_tri(side0[k], side0[j], side1[j])
        mb.add_tri(side0[k], side1[j], side1[k])

    # Caps
    c0 = mb.add_vertex((cx, cy, z0), (0.0, 0.0, -1.0))
    f_pts = [mb.add_vertex((px, py, z0), (0.0, 0.0, -1.0)) for (px, py) in pts_out]
    for k in range(segs):
        j = (k + 1) % segs
        mb.add_tri(c0, f_pts[j], f_pts[k])

    c1 = mb.add_vertex((cx, cy, z1), (0.0, 0.0, 1.0))
    r_pts = [mb.add_vertex((px, py, z1), (0.0, 0.0, 1.0)) for (px, py) in pts_out]
    for k in range(segs):
        j = (k + 1) % segs
        mb.add_tri(c1, r_pts[k], r_pts[j])


def add_radial_cylinder_y(
    mb: MeshBuilder,
    y0: float,
    y1: float,
    r_out: float,
    cx: float = 0.0,
    cz: float = 0.0,
    segs: int = 32,
) -> None:
    """Solid cylinder oriented along +Y (used for the radial anti-rotation pin)."""
    ring0 = []
    ring1 = []
    cap0 = []
    cap1 = []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        # In XZ plane: (sin a, 0, cos a) goes CCW looking down from +Y
        ca, sa = math.cos(a), math.sin(a)
        px = cx + r_out * sa
        pz = cz + r_out * ca
        n = (sa, 0.0, ca)
        ring0.append(mb.add_vertex((px, y0, pz), n))
        ring1.append(mb.add_vertex((px, y1, pz), n))
        cap0.append(mb.add_vertex((px, y0, pz), (0.0, -1.0, 0.0)))
        cap1.append(mb.add_vertex((px, y1, pz), (0.0, 1.0, 0.0)))

    for k in range(segs):
        j = (k + 1) % segs
        mb.add_tri(ring0[k], ring0[j], ring1[j])
        mb.add_tri(ring0[k], ring1[j], ring1[k])

    c0 = mb.add_vertex((cx, y0, cz), (0.0, -1.0, 0.0))
    c1 = mb.add_vertex((cx, y1, cz), (0.0, 1.0, 0.0))
    for k in range(segs):
        j = (k + 1) % segs
        mb.add_tri(c0, cap0[j], cap0[k])
        mb.add_tri(c1, cap1[k], cap1[j])


def add_c_arc_parallel_slot(
    mb: MeshBuilder,
    z0: float,
    z1: float,
    r_in: float,
    r_out: float,
    slot_specs: Sequence[Tuple[str, float]],
    segs: int = 72,
) -> None:
    """Extrudes a ring with exact parallel-walled rectangular slots/notches.

    slot_specs: list of (side, half_width), where side in {'+Y', '-Y', '+X', '-X'}.
    Each slot cuts a rectangular gap of width 2*half_width along that cardinal direction.
    """
    # Build angular intervals that remain solid
    cuts = []
    for side, hw in slot_specs:
        if side == "+Y":
            theta_c = math.pi / 2.0
        elif side == "-Y":
            theta_c = 3.0 * math.pi / 2.0
        elif side == "+X":
            theta_c = 0.0
        elif side == "-X":
            theta_c = math.pi
        else:
            raise ValueError(side)
        d_in = math.asin(min(0.999, hw / r_in))
        d_out = math.asin(min(0.999, hw / r_out))
        cuts.append((theta_c, hw, d_in, d_out, side))

    if len(cuts) == 1:
        theta_c, hw, d_in, d_out, side = cuts[0]
        a_start = theta_c + d_in
        a_end = theta_c + 2.0 * math.pi - d_in
        a_start_out = theta_c + d_out
        a_end_out = theta_c + 2.0 * math.pi - d_out
        pts_in = []
        pts_out = []
        for k in range(segs + 1):
            t = k / segs
            ai = a_start + t * (a_end - a_start)
            ao = a_start_out + t * (a_end_out - a_start_out)
            pts_in.append((r_in * math.cos(ai), r_in * math.sin(ai)))
            pts_out.append((r_out * math.cos(ao), r_out * math.sin(ao)))
        add_ring_strip(mb, z0, z1, pts_in, pts_out, closed=False)
        return

    # Multiple cuts: sort by center angle in [0, 2*pi)
    cuts_sorted = sorted(cuts, key=lambda c: c[0])
    n_c = len(cuts_sorted)
    for idx in range(n_c):
        c0 = cuts_sorted[idx]
        c1 = cuts_sorted[(idx + 1) % n_c]
        a0_in = c0[0] + c0[2]
        a0_out = c0[0] + c0[3]
        a1_in = c1[0] - c1[2]
        a1_out = c1[0] - c1[3]
        if idx == n_c - 1:
            a1_in += 2.0 * math.pi
            a1_out += 2.0 * math.pi
        arc_segs = max(8, int(round(segs * (a1_in - a0_in) / (2.0 * math.pi))))
        pts_in = []
        pts_out = []
        for k in range(arc_segs + 1):
            t = k / arc_segs
            ai = a0_in + t * (a1_in - a0_in)
            ao = a0_out + t * (a1_out - a0_out)
            pts_in.append((r_in * math.cos(ai), r_in * math.sin(ai)))
            pts_out.append((r_out * math.cos(ao), r_out * math.sin(ao)))
        add_ring_strip(mb, z0, z1, pts_in, pts_out, closed=False)


def add_c_arc_top_x_slot(
    mb: MeshBuilder,
    z0: float,
    z1: float,
    r_in: float,
    r_out: float,
    x0: float,
    x1: float,
    segs: int = 64,
) -> None:
    """Extrudes a ring with a vertical parallel-walled slot on the +Y top between x0 and x1."""
    assert -r_in < x0 < x1 < r_in
    a_left_in = math.acos(x0 / r_in)
    a_right_in = math.acos(x1 / r_in)
    a_left_out = math.acos(x0 / r_out)
    a_right_out = math.acos(x1 / r_out)

    a_end_in = a_right_in + 2.0 * math.pi
    a_end_out = a_right_out + 2.0 * math.pi
    pts_in = []
    pts_out = []
    for k in range(segs + 1):
        t = k / segs
        ai = a_left_in + t * (a_end_in - a_left_in)
        ao = a_left_out + t * (a_end_out - a_left_out)
        pts_in.append((r_in * math.cos(ai), r_in * math.sin(ai)))
        pts_out.append((r_out * math.cos(ao), r_out * math.sin(ao)))
    add_ring_strip(mb, z0, z1, pts_in, pts_out, closed=False)


def add_revolved_profile(
    mb: MeshBuilder,
    profile_zr: Sequence[Tuple[float, float]],
    segs: int = 64,
    closed_ends: bool = True,
) -> None:
    """Revolves a polyline [(z, r), ...] around the Z-axis.

    Profile should run from smaller z to larger z on the outer side.
    If closed_ends=True and r[0] > 0 or r[-1] > 0, adds flat end caps.
    """
    n_p = len(profile_zr)
    for idx in range(n_p - 1):
        z0, r0 = profile_zr[idx]
        z1, r1 = profile_zr[idx + 1]
        if abs(z1 - z0) < 1e-9 and abs(r1 - r0) < 1e-9:
            continue
        dz = z1 - z0
        dr = r1 - r0
        # Outward normal in (r, z) plane: (dz, -dr) -> radial = dz, axial = -dr
        nr, nz = v_norm((dz, 0.0, -dr))[0], v_norm((dz, 0.0, -dr))[2]
        ring0 = []
        ring1 = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ca, sa = math.cos(a), math.sin(a)
            n = (nr * ca, nr * sa, nz)
            ring0.append(mb.add_vertex((r0 * ca, r0 * sa, z0), n))
            ring1.append(mb.add_vertex((r1 * ca, r1 * sa, z1), n))
        for k in range(segs):
            j = (k + 1) % segs
            if r0 > 1e-6 or r1 > 1e-6:
                mb.add_tri(ring0[k], ring0[j], ring1[j])
                mb.add_tri(ring0[k], ring1[j], ring1[k])

    if closed_ends:
        z_start, r_start = profile_zr[0]
        if r_start > 1e-6:
            c0 = mb.add_vertex((0.0, 0.0, z_start), (0.0, 0.0, -1.0))
            pts = [
                mb.add_vertex((r_start * math.cos(2 * math.pi * k / segs), r_start * math.sin(2 * math.pi * k / segs), z_start), (0.0, 0.0, -1.0))
                for k in range(segs)
            ]
            for k in range(segs):
                j = (k + 1) % segs
                mb.add_tri(c0, pts[j], pts[k])
        z_end, r_end = profile_zr[-1]
        if r_end > 1e-6:
            c1 = mb.add_vertex((0.0, 0.0, z_end), (0.0, 0.0, 1.0))
            pts = [
                mb.add_vertex((r_end * math.cos(2 * math.pi * k / segs), r_end * math.sin(2 * math.pi * k / segs), z_end), (0.0, 0.0, 1.0))
                for k in range(segs)
            ]
            for k in range(segs):
                j = (k + 1) % segs
                mb.add_tri(c1, pts[k], pts[j])


def add_torus(
    mb: MeshBuilder,
    z_center: float,
    r_major: float,
    r_minor: float,
    segs_major: int = 48,
    segs_minor: int = 20,
) -> None:
    rings: List[List[int]] = []
    for i in range(segs_major):
        u = 2.0 * math.pi * i / segs_major
        cu, su = math.cos(u), math.sin(u)
        ring = []
        for j in range(segs_minor):
            v = 2.0 * math.pi * j / segs_minor
            cv, sv = math.cos(v), math.sin(v)
            r = r_major + r_minor * cv
            px = r * cu
            py = r * su
            pz = z_center + r_minor * sv
            nx, ny, nz = cv * cu, cv * su, sv
            ring.append(mb.add_vertex((px, py, pz), (nx, ny, nz)))
        rings.append(ring)

    for i in range(segs_major):
        ni = (i + 1) % segs_major
        for j in range(segs_minor):
            nj = (j + 1) % segs_minor
            a = rings[i][j]
            b = rings[ni][j]
            c = rings[ni][nj]
            d = rings[i][nj]
            mb.add_tri(a, b, c)
            mb.add_tri(a, c, d)


def add_twisted_pair(
    mb: MeshBuilder,
    path_pts: Sequence[Vec3],
    wire_r: float = 0.145,
    twist_pitch: float = 2.8,
    segs_ring: int = 8,
) -> None:
    """Sweeps two intertwined copper strands along a 3D polyline."""
    # Resample path at fine step for smooth twisting
    dense: List[Vec3] = [path_pts[0]]
    for i in range(len(path_pts) - 1):
        p0, p1 = path_pts[i], path_pts[i + 1]
        d = v_sub(p1, p0)
        length = math.sqrt(v_dot(d, d))
        steps = max(2, int(math.ceil(length / 0.45)))
        for s in range(1, steps + 1):
            t = s / steps
            dense.append((p0[0] + d[0] * t, p0[1] + d[1] * t, p0[2] + d[2] * t))

    n_pts = len(dense)
    tangents: List[Vec3] = []
    arc_len: List[float] = [0.0]
    for i in range(n_pts):
        if i == 0:
            t_vec = v_sub(dense[1], dense[0])
        elif i == n_pts - 1:
            t_vec = v_sub(dense[-1], dense[-2])
        else:
            t_vec = v_sub(dense[i + 1], dense[i - 1])
        tangents.append(v_norm(t_vec))
        if i > 0:
            step_d = v_sub(dense[i], dense[i - 1])
            arc_len.append(arc_len[-1] + math.sqrt(v_dot(step_d, step_d)))

    # Parallel transport frame
    normals_frame: List[Vec3] = []
    binormals_frame: List[Vec3] = []
    t0 = tangents[0]
    ref = (1.0, 0.0, 0.0) if abs(t0[0]) < 0.8 else (0.0, 1.0, 0.0)
    n0 = v_norm(v_cross(t0, ref))
    b0 = v_norm(v_cross(t0, n0))
    normals_frame.append(n0)
    binormals_frame.append(b0)

    for i in range(1, n_pts):
        ti = tangents[i]
        prev_n = normals_frame[-1]
        # Project prev_n orthogonal to ti
        proj = v_dot(prev_n, ti)
        ni = v_norm((prev_n[0] - proj * ti[0], prev_n[1] - proj * ti[1], prev_n[2] - proj * ti[2]))
        bi = v_norm(v_cross(ti, ni))
        normals_frame.append(ni)
        binormals_frame.append(bi)

    for strand_phase in (0.0, math.pi):
        rings: List[List[int]] = []
        centers: List[Vec3] = []
        for i in range(n_pts):
            theta = strand_phase + 2.0 * math.pi * (arc_len[i] / twist_pitch)
            off_r = wire_r * 0.98
            n_vec = normals_frame[i]
            b_vec = binormals_frame[i]
            cx = dense[i][0] + off_r * (math.cos(theta) * n_vec[0] + math.sin(theta) * b_vec[0])
            cy = dense[i][1] + off_r * (math.cos(theta) * n_vec[1] + math.sin(theta) * b_vec[1])
            cz = dense[i][2] + off_r * (math.cos(theta) * n_vec[2] + math.sin(theta) * b_vec[2])
            centers.append((cx, cy, cz))

            ring = []
            for k in range(segs_ring):
                a = 2.0 * math.pi * k / segs_ring
                ca, sa = math.cos(a), math.sin(a)
                rn = (
                    ca * n_vec[0] + sa * b_vec[0],
                    ca * n_vec[1] + sa * b_vec[1],
                    ca * n_vec[2] + sa * b_vec[2],
                )
                px = cx + wire_r * rn[0]
                py = cy + wire_r * rn[1]
                pz = cz + wire_r * rn[2]
                ring.append(mb.add_vertex((px, py, pz), rn))
            rings.append(ring)

        for i in range(n_pts - 1):
            for k in range(segs_ring):
                nk = (k + 1) % segs_ring
                a = rings[i][k]
                b = rings[i][nk]
                c = rings[i + 1][nk]
                d = rings[i + 1][k]
                mb.add_tri(a, b, c)
                mb.add_tri(a, c, d)


# ---------------------------------------------------------------------------
# Sub-Assembly Builders
# ---------------------------------------------------------------------------
def build_cf_tube() -> MeshBuilder:
    mb = MeshBuilder("cf_tube")
    r_in = PARAMS["tube_id"] / 2.0   # 7.0
    r_out = PARAMS["tube_od"] / 2.0  # 8.0
    add_annular_cylinder(mb, PARAMS["tube_z0"], PARAMS["radome_collar_z0"], r_in, r_out, segs=64)
    # Female half-lap bore step (z=52.5..55.5) receiving G10 radome spigot flush at Ø14.00 mm ID
    add_annular_cylinder(mb, PARAMS["radome_collar_z0"], PARAMS["tube_z1"], PARAMS["cf_step_r_in"], r_out, segs=64)
    return mb


def build_front_end_cap() -> MeshBuilder:
    mb = MeshBuilder("front_end_cap")
    r_bore = PARAMS["front_cap_bore"] / 2.0     # 3.2
    r_flange = PARAMS["tube_od"] / 2.0          # 8.0
    r_plug = PARAMS["front_cap_plug_od"] / 2.0  # 6.975
    add_annular_cylinder(mb, PARAMS["front_cap_z0"], PARAMS["front_cap_flange_z1"], r_bore, r_flange, segs=64)
    add_annular_cylinder(mb, PARAMS["front_cap_flange_z1"], PARAMS["front_cap_z1"], r_bore, r_plug, segs=64)
    return mb


def build_front_bushing() -> MeshBuilder:
    """Front straddle polymer bushing (13.95 OD x 6.00 ID x 6.0 mm, z=0..6)."""
    mb = MeshBuilder("front_bushing")
    add_annular_cylinder(
        mb,
        PARAMS["front_bush_z0"],
        PARAMS["front_bush_z1"],
        PARAMS["bush_id"] / 2.0,
        PARAMS["bush_od"] / 2.0,
        segs=64,
    )
    return mb


def build_rear_bushing() -> MeshBuilder:
    """Rear straddle polymer bushing (z=28.5..42.8) with 5.50x2.10 mm pin slot & coil lead grooves."""
    mb = MeshBuilder("rear_bushing")
    r_out = PARAMS["bush_od"] / 2.0                 # 6.975
    r_grv = 5.90                                    # outer wire-groove floor
    r_brg = PARAMS["bush_id"] / 2.0                 # 3.00
    r_chm = PARAMS["rear_bush_chamber_id"] / 2.0    # 5.25
    hw_pin = PARAMS["slot_w"] / 2.0                 # 1.05
    hw_wire = PARAMS["notch_w"] / 2.0               # 0.50

    z0 = PARAMS["rear_bush_z0"]                     # 28.5
    zj = PARAMS["rear_bush_journal_z1"]             # 34.5
    zs0 = PARAMS["slot_z0"]                         # 36.25
    zs1 = PARAMS["slot_z1"]                         # 41.75
    z1 = PARAMS["rear_bush_z1"]                     # 42.8

    # Journal zone (28.5..34.5): 6.00 ID inner sleeve + outer ring with +X (Ch0) & -Y (Ch1) lead grooves
    add_annular_cylinder(mb, z0, zj, r_brg, r_grv, segs=64)
    add_c_arc_parallel_slot(mb, z0, zj, r_grv, r_out, [("+X", hw_wire), ("-Y", hw_wire)], segs=64)

    # Stop chamber pre-slot (34.5..36.25)
    add_annular_cylinder(mb, zj, zs0, r_chm, r_grv, segs=64)
    add_c_arc_parallel_slot(mb, zj, zs0, r_grv, r_out, [("+X", hw_wire), ("-Y", hw_wire)], segs=64)

    # Anti-rotation slot zone (36.25..41.75): +Y pin slot cuts full wall; +X & -Y cut outer ring
    add_c_arc_parallel_slot(mb, zs0, zs1, r_chm, r_grv, [("+Y", hw_pin)], segs=64)
    add_c_arc_parallel_slot(
        mb, zs0, zs1, r_grv, r_out, [("+Y", hw_pin), ("+X", hw_wire), ("-Y", hw_wire)], segs=64
    )

    # Stop chamber post-slot (41.75..42.8)
    add_annular_cylinder(mb, zs1, z1, r_chm, r_grv, segs=64)
    add_c_arc_parallel_slot(mb, zs1, z1, r_grv, r_out, [("+X", hw_wire), ("-Y", hw_wire)], segs=64)
    return mb


def build_ceramic_rod() -> MeshBuilder:
    mb = MeshBuilder("ceramic_rod")
    add_solid_cylinder(mb, PARAMS["rod_z0"], PARAMS["rod_z1"], PARAMS["rod_od"] / 2.0, segs=48)
    return mb


def add_sphere(mb: MeshBuilder, z_center: float, radius: float, segs: int = 48, n_lat: int = 24) -> None:
    prof = []
    for i in range(n_lat + 1):
        phi = -math.pi / 2.0 + math.pi * i / n_lat
        z = z_center + radius * math.sin(phi)
        r = max(0.0, radius * math.cos(phi))
        prof.append((z, r))
    add_revolved_profile(mb, prof, segs=segs, closed_ends=False)


def build_front_ball() -> MeshBuilder:
    """Ø12.70 mm (1/2 inch) Grade 25 chrome steel ballbar tooling sphere at z = -14.50."""
    mb = MeshBuilder("front_ball")
    add_sphere(mb, PARAMS["front_ball_z"], PARAMS["ball_d"] / 2.0, segs=48, n_lat=24)
    return mb


def build_front_ball_stem() -> MeshBuilder:
    """Stainless steel Ø5.0 mm kinematic neck + Ø10.0 mm push-in stop shoulder onto 6 mm ceramic rod."""
    mb = MeshBuilder("front_ball_stem")
    prof = [
        (-10.00, 2.50),
        (-7.25, 2.50),
        (-7.25, 5.00),
        (-5.25, 5.00),
        (-4.75, 3.15),
    ]
    add_revolved_profile(mb, prof, segs=48, closed_ends=True)
    return mb


def build_delrin_stop_collar() -> MeshBuilder:
    mb = MeshBuilder("delrin_stop_collar")
    add_annular_cylinder(
        mb,
        PARAMS["collar_z0"],
        PARAMS["collar_z1"],
        PARAMS["rod_od"] / 2.0,
        PARAMS["collar_od"] / 2.0,
        segs=48,
    )
    return mb


def build_anti_rotation_pin() -> MeshBuilder:
    mb = MeshBuilder("anti_rotation_pin")
    add_radial_cylinder_y(
        mb,
        y0=PARAMS["pin_y0"],
        y1=PARAMS["pin_y1"],
        r_out=PARAMS["pin_d"] / 2.0,
        cx=0.0,
        cz=PARAMS["pin_z"],
        segs=28,
    )
    return mb


def build_copper_sleeve() -> MeshBuilder:
    mb = MeshBuilder("copper_sleeve")
    add_annular_cylinder(
        mb,
        PARAMS["cu_z0"],
        PARAMS["cu_z1"],
        PARAMS["cu_id"] / 2.0,
        PARAMS["cu_od"] / 2.0,
        segs=64,
    )
    return mb


def build_center_bond_ring() -> MeshBuilder:
    mb = MeshBuilder("center_bond_ring")
    add_annular_cylinder(mb, PARAMS["bond_z0"], PARAMS["bond_z1"], 3.01, 3.08, segs=40)
    return mb


def build_coil_bobbin() -> MeshBuilder:
    """Watertight 22.5 mm straddle-ready bobbin (z=6.0..28.5) with recessed divider & Ch0/Ch1 notches."""
    mb = MeshBuilder("coil_bobbin")
    r_bore = PARAMS["bobbin_id"] / 2.0       # 4.40
    r_core = PARAMS["bobbin_core_od"] / 2.0  # 4.90
    r_div = PARAMS["bobbin_div_od"] / 2.0    # 5.75
    r_flg = PARAMS["bobbin_flange_od"] / 2.0 # 6.95
    hw_notch = PARAMS["notch_w"] / 2.0       # 0.50

    # Front flange (6.0..7.5)
    add_annular_cylinder(mb, 6.0, 7.5, r_bore, r_flg, segs=64)
    # Coil 0 bay core (7.5..16.0)
    add_annular_cylinder(mb, 7.5, 16.0, r_bore, r_core, segs=64)
    # Center divider (16.0..18.5)
    add_annular_cylinder(mb, 16.0, 18.5, r_bore, r_core, segs=64)
    add_c_arc_parallel_slot(mb, 16.0, 18.5, r_core, r_div, [("+Y", hw_notch)], segs=64)
    # Coil 1 bay core (18.5..27.0)
    add_annular_cylinder(mb, 18.5, 27.0, r_bore, r_core, segs=64)
    # Rear flange (27.0..28.5): +X (Ch0) and -Y (Ch1) 1.0 mm notches feeding rear_bushing grooves
    add_annular_cylinder(mb, 27.0, 28.5, r_bore, r_core, segs=64)
    add_c_arc_parallel_slot(
        mb, 27.0, 28.5, r_core, r_flg, [("+X", hw_notch), ("-Y", hw_notch)], segs=64
    )
    return mb


def build_sculpted_coil(z0: float, z1: float, name: str) -> MeshBuilder:
    """Creates a realistic 2-layer x 27-turn (54 turns) wound 30 AWG magnet wire coil."""
    mb = MeshBuilder(name)
    r_in = PARAMS["bobbin_core_od"] / 2.0  # 4.90
    r_out_base = PARAMS["coil_od"] / 2.0   # 5.50
    turns = 27
    pitch = (z1 - z0) / turns

    # Inner cylinder wall (facing bobbin core)
    add_annular_cylinder(mb, z0, z1, r_in, r_in + 0.25, segs=56)

    # Sculpted outer turn profile (38 rounded wire ridges)
    prof: List[Tuple[float, float]] = [(z0, r_in + 0.25)]
    sub_per_turn = 4
    r_valley = r_out_base - 0.08
    r_crest = r_out_base
    for t in range(turns):
        zt0 = z0 + t * pitch
        for s in range(sub_per_turn):
            u = s / sub_per_turn
            r = r_valley + (r_crest - r_valley) * math.sin(math.pi * u)
            prof.append((zt0 + u * pitch, r))
    prof.append((z1, r_valley))
    prof.append((z1, r_in + 0.25))
    add_revolved_profile(mb, prof, segs=56, closed_ends=False)
    return mb


def build_kapton_wrap() -> MeshBuilder:
    mb = MeshBuilder("kapton_wrap")
    r_in = PARAMS["coil_od"] / 2.0     # 5.50
    r_out = PARAMS["kapton_od"] / 2.0  # 5.55
    add_annular_cylinder(mb, PARAMS["coil0_z0"], PARAMS["coil0_z1"], r_in, r_out, segs=64)
    add_annular_cylinder(mb, PARAMS["coil1_z0"], PARAMS["coil1_z1"], r_in, r_out, segs=64)
    return mb


def build_ferrite_shield() -> MeshBuilder:
    """0.5 mm flexible sintered ferrite wrap with top (+Y) butt seam for Ch0 lead exit."""
    mb = MeshBuilder("ferrite_shield")
    add_c_arc_parallel_slot(
        mb,
        PARAMS["ferrite_z0"],
        PARAMS["ferrite_z1"],
        PARAMS["ferrite_id"] / 2.0,
        PARAMS["ferrite_od"] / 2.0,
        [("+Y", PARAMS["ferrite_seam_w"] / 2.0)],
        segs=64,
    )
    return mb


def build_coil_0_leads() -> MeshBuilder:
    """Coil 0 twisted pair exiting center divider seam, routing OUTSIDE ferrite & +X bushing groove to PCB J1."""
    mb = MeshBuilder("coil_0_leads")
    r_out_ferrite = PARAMS["ferrite_od"] / 2.0 + 0.22  # 6.47 mm
    y_pad = PARAMS["pcb_y1"] + 0.30  # 2.50 mm keeps both 0.14 mm twisted strands >= 2.22 mm above PCB_y1
    path = [
        (0.0, 5.45, 17.25),          # emerge from Coil 0 center divider notch
        (0.0, r_out_ferrite, 17.5),  # exit through ferrite butt seam
        (0.0, r_out_ferrite, 27.05), # clear ferrite rear end (z<=26.9)
        (4.6, 4.6, 27.15),           # step around to +X rear flange notch (clear of +Y pin slot)
        (6.45, 0.0, 27.4),           # enter rear flange +X notch
        (6.45, 0.0, 42.8),           # run straight along rear_bushing +X groove
        (6.20, 2.52, 43.35),         # step above PCB top surface clear of pcb_z0=43.5 & CF ID=7.0
        (4.0, y_pad, 44.7),          # terminate cleanly onto J1 F.Cu pads
    ]
    add_twisted_pair(mb, path, wire_r=0.14, twist_pitch=2.8, segs_ring=8)
    return mb


def build_coil_1_leads() -> MeshBuilder:
    """Coil 1 twisted pair exiting rear flange bottom -Y notch along rear_bushing groove to PCB J2."""
    mb = MeshBuilder("coil_1_leads")
    y_pad = PARAMS["pcb_y1"] + 0.30
    path = [
        (0.0, -5.45, 26.8),          # emerge from Coil 1 rear bay
        (0.0, -6.45, 27.3),          # pass through rear flange -Y notch
        (0.0, -6.45, 42.8),          # run straight along rear_bushing -Y groove
        (-4.6, -4.6, 43.0),          # sweep around -X perimeter ahead of tray_z0=44.0
        (-6.20, 0.0, 43.2),          # clear left edge of pcb_unified (x=-6.0)
        (-6.20, 2.52, 43.35),        # rise above PCB top surface ahead of pcb_z0=43.5
        (-4.0, y_pad, 44.7),         # terminate cleanly onto J2 F.Cu pads
    ]
    add_twisted_pair(mb, path, wire_r=0.14, twist_pitch=2.5, segs_ring=8)
    return mb


def build_pcb_unified() -> MeshBuilder:
    """Unified FR-4 PCB slab (12.0 x 1.0 x 50.0 mm) used for STL assembly export."""
    mb = MeshBuilder("pcb_unified")
    hw = PARAMS["pcb_w"] / 2.0
    add_box(mb, -hw, hw, PARAMS["pcb_y0"], PARAMS["pcb_y1"], PARAMS["pcb_z0"], PARAMS["pcb_z1"])
    return mb


def build_pcb_ldc1612() -> MeshBuilder:
    """LDC1612DNTR WSON-12 (4.0 x 4.0 x 0.80 mm) at U1 (z=50.0, x=0.0)."""
    mb = MeshBuilder("pcb_ldc1612")
    y0 = PARAMS["pcb_y1"]
    add_box(mb, -2.0, 2.0, y0, y0 + 0.80, 48.0, 52.0)
    return mb


def build_pcb_oscillator() -> MeshBuilder:
    """External 40 MHz CMOS clock oscillator (2.5 x 2.0 x 0.90 mm) at Y1 (z=49.6, x=-4.05)."""
    mb = MeshBuilder("pcb_oscillator")
    y0 = PARAMS["pcb_y1"]
    add_box(mb, -5.05, -3.05, y0, y0 + 0.90, 48.35, 50.85)
    return mb


def build_pcb_sw1() -> MeshBuilder:
    """TS-1187A-B-A-B tactile switch (5.1 x 5.1 x 1.50 mm) at SW1 (z=90.00, x=-1.75)."""
    mb = MeshBuilder("pcb_sw1")
    y0 = PARAMS["pcb_y1"]
    add_box(mb, -4.30, 0.80, y0, y0 + 0.85, 87.45, 92.55)
    add_radial_cylinder_y(mb, y0 + 0.85, y0 + 1.50, r_out=1.30, cx=-1.75, cz=90.00, segs=28)
    return mb


def _stadium_xz_loop(cx: float, cz: float, r: float, straight_hz: float, arc_segs: int = 16) -> List[Tuple[float, float]]:
    """CCW stadium boundary in (x, z) when looking from +Y (param: x = r*sin(a), z = r*cos(a))."""
    pts: List[Tuple[float, float]] = []
    for k in range(arc_segs + 1):
        a = -math.pi / 2.0 + math.pi * k / arc_segs  # -pi/2 -> +pi/2 around +Z cap
        pts.append((cx + r * math.sin(a), cz + straight_hz + r * math.cos(a)))
    for k in range(arc_segs + 1):
        a = math.pi / 2.0 + math.pi * k / arc_segs   # +pi/2 -> 3*pi/2 around -Z cap
        pts.append((cx + r * math.sin(a), cz - straight_hz + r * math.cos(a)))
    return pts


def build_usb_c_port() -> MeshBuilder:
    """Flush top-facing vertical USB-C receptacle (GT-USB-7055AB) at J3 (z=63.00, x=0.00)."""
    mb = MeshBuilder("usb_c_port")
    y0 = PARAMS["pcb_y1"]
    y_floor = y0 + 0.60
    y_top = 7.80
    cx, cz = 0.0, 63.00
    r_out = 1.60
    r_in = 1.28
    straight_hz = 2.87  # total length 8.94 mm = 2*(2.87 + 1.60)
    pts_out = _stadium_xz_loop(cx, cz, r_out, straight_hz, arc_segs=16)
    pts_in = _stadium_xz_loop(cx, cz, r_in, straight_hz, arc_segs=16)
    n = len(pts_out)

    # 1. Solid base floor (y0 .. y_floor)
    w0 = [mb.add_vertex((x, y0, z), (x, 0.0, z - cz)) for (x, z) in pts_out]
    w1 = [mb.add_vertex((x, y_floor, z), (x, 0.0, z - cz)) for (x, z) in pts_out]
    for i in range(n):
        j = (i + 1) % n
        mb.add_tri(w0[i], w0[j], w1[j])
        mb.add_tri(w0[i], w1[j], w1[i])
    c_bot = mb.add_vertex((cx, y0, cz), (0.0, -1.0, 0.0))
    b_pts = [mb.add_vertex((x, y0, z), (0.0, -1.0, 0.0)) for (x, z) in pts_out]
    for i in range(n):
        j = (i + 1) % n
        mb.add_tri(c_bot, b_pts[j], b_pts[i])

    # 2. Outer wall (y_floor .. y_top) & inner cavity wall (y_floor .. y_top)
    uo0 = [mb.add_vertex((x, y_floor, z), (x, 0.0, z - cz)) for (x, z) in pts_out]
    uo1 = [mb.add_vertex((x, y_top, z), (x, 0.0, z - cz)) for (x, z) in pts_out]
    ui0 = [mb.add_vertex((x, y_floor, z), (-x, 0.0, -(z - cz))) for (x, z) in pts_in]
    ui1 = [mb.add_vertex((x, y_top, z), (-x, 0.0, -(z - cz))) for (x, z) in pts_in]
    for i in range(n):
        j = (i + 1) % n
        mb.add_tri(uo0[i], uo0[j], uo1[j])
        mb.add_tri(uo0[i], uo1[j], uo1[i])
        mb.add_tri(ui0[i], ui1[j], ui0[j])
        mb.add_tri(ui0[i], ui1[i], ui1[j])

    # 3. Inner floor (+Y @ y_floor) & top rim (+Y @ y_top)
    fl_in = [mb.add_vertex((x, y_floor, z), (0.0, 1.0, 0.0)) for (x, z) in pts_in]
    c_in = mb.add_vertex((cx, y_floor, cz), (0.0, 1.0, 0.0))
    top_out = [mb.add_vertex((x, y_top, z), (0.0, 1.0, 0.0)) for (x, z) in pts_out]
    top_in = [mb.add_vertex((x, y_top, z), (0.0, 1.0, 0.0)) for (x, z) in pts_in]
    for i in range(n):
        j = (i + 1) % n
        mb.add_tri(c_in, fl_in[i], fl_in[j])
        mb.add_tri(top_out[i], top_out[j], top_in[j])
        mb.add_tri(top_out[i], top_in[j], top_in[i])
    return mb


def build_usb_c_tongue() -> MeshBuilder:
    """Internal black insulated tongue inside the vertical USB-C receptacle (z=63.00)."""
    mb = MeshBuilder("usb_c_tongue")
    y_floor = PARAMS["pcb_y1"] + 0.60
    add_box(mb, -0.35, 0.35, y_floor, 7.20, 63.00 - 3.345, 63.00 + 3.345)
    return mb


def build_battery_401035() -> MeshBuilder:
    """Protected 401035 3.7V LiPo pouch (4.0 x 10.0 x 35.0 mm) inside Delrin tray."""
    mb = MeshBuilder("battery_401035")
    hw = PARAMS["lipo_w"] / 2.0
    add_box(mb, -hw, hw, PARAMS["lipo_y0"], PARAMS["lipo_y1"], PARAMS["lipo_z0"], PARAMS["lipo_z1"])
    return mb


def build_battery_shield() -> MeshBuilder:
    """0.35 mm rigid G10 FR-4 puncture/insulation shield above 401035 LiPo cell."""
    mb = MeshBuilder("battery_shield")
    hw = PARAMS["lipo_w"] / 2.0
    add_box(mb, -hw, hw, PARAMS["shield_y0"], PARAMS["shield_y1"], PARAMS["tray_z0"], PARAMS["tray_z1"])
    return mb


def build_battery_tray() -> MeshBuilder:
    """Watertight Delrin U-shaped tray holding 401035 LiPo below and unified PCB rails on top."""
    mb = MeshBuilder("battery_tray")
    r_out = PARAMS["tray_od"] / 2.0   # 6.95
    x_in = PARAMS["tray_x_in"]        # 5.05
    y_bed = PARAMS["tray_y_bed"]      # -4.23
    y_top = PARAMS["pcb_y0"]          # +1.20
    z0 = PARAMS["tray_z0"]            # 44.0
    z1 = PARAMS["tray_z1"]            # 80.0

    theta_bed_l = math.pi + math.asin(abs(y_bed) / r_out)
    theta_bed_r = 2.0 * math.pi - math.asin(abs(y_bed) / r_out)
    theta_top_l = math.pi - math.asin(y_top / r_out)
    theta_top_r = 2.0 * math.pi + math.asin(y_top / r_out)

    # Build paired inner U-pocket and outer arc CCW from theta_top_l -> theta_top_r
    n_side = 10
    n_bed = 24
    pts_in: List[Tuple[float, float]] = []
    pts_out: List[Tuple[float, float]] = []

    # Left wall: top -> bed
    for k in range(n_side):
        t = k / n_side
        al = theta_top_l + t * (theta_bed_l - theta_top_l)
        pts_out.append((r_out * math.cos(al), r_out * math.sin(al)))
        pts_in.append((-x_in, y_top + t * (y_bed - y_top)))

    # Bottom bed: left -> right
    for k in range(n_bed):
        t = k / n_bed
        ab = theta_bed_l + t * (theta_bed_r - theta_bed_l)
        pts_out.append((r_out * math.cos(ab), r_out * math.sin(ab)))
        pts_in.append((-x_in + t * (2.0 * x_in), y_bed))

    # Right wall: bed -> top (inclusive of end point)
    for k in range(n_side + 1):
        t = k / n_side
        ar = theta_bed_r + t * (theta_top_r - theta_bed_r)
        pts_out.append((r_out * math.cos(ar), r_out * math.sin(ar)))
        pts_in.append((x_in, y_bed + t * (y_top - y_bed)))

    # Monolithic U-cradle across z=44.0..80.0 (flush 7.00 mm bore needs no collar relief notch)
    add_ring_strip(mb, z0, z1, pts_in, pts_out, closed=False)
    # Dual underside PCB support cross-ribs bracketing J3 pins (57.5..59.5 & 66.5..68.5)
    add_box(mb, -x_in, x_in, PARAMS["shield_y1"], y_top, 57.5, 59.5)
    add_box(mb, -x_in, x_in, PARAMS["shield_y1"], y_top, 66.5, 68.5)
    return mb


def build_rf_radome_sleeve() -> MeshBuilder:
    """2.4 GHz RF-transparent G10 fiberglass rear sleeve (z=52.5..101.5) with open-front USB-C slide-on slot & SW1 pinhole."""
    mb = MeshBuilder("rf_radome_sleeve")
    r_in = PARAMS["tube_id"] / 2.0   # 7.0
    r_out = PARAMS["tube_od"] / 2.0  # 8.0

    # Male half-lap spigot (z = 52.5..55.5) with open +Y USB-C slide-on slot (flush Ø14.00 mm ID)
    add_c_arc_parallel_slot(
        mb,
        PARAMS["radome_collar_z0"],
        PARAMS["radome_z0"],
        PARAMS["radome_collar_r_in"],
        PARAMS["radome_collar_r_out"],
        [("+Y", PARAMS["usbc_slot_w"] / 2.0)],
        segs=64,
    )
    # Open-front top (+Y) USB-C cutout continuing across 55.5..67.9 so sleeve slides cleanly over vertical J3
    add_c_arc_parallel_slot(
        mb,
        PARAMS["usbc_slot_z0"],
        PARAMS["usbc_slot_z1"],
        r_in,
        r_out,
        [("+Y", PARAMS["usbc_slot_w"] / 2.0)],
        segs=64,
    )
    # Continuous solid ring from USB-C cutout to SW1 boot-access pinhole (67.9 .. 88.7)
    add_annular_cylinder(mb, PARAMS["usbc_slot_z1"], PARAMS["sw1_slot_z0"], r_in, r_out, segs=64)
    # 2.6 x 2.6 mm SW1 boot-button pinhole over SW1 plunger (x=-1.75, z=90.00)
    add_c_arc_top_x_slot(
        mb,
        PARAMS["sw1_slot_z0"],
        PARAMS["sw1_slot_z1"],
        r_in,
        r_out,
        PARAMS["sw1_slot_x0"],
        PARAMS["sw1_slot_x1"],
        segs=64,
    )
    # Continuous solid rear ring from SW1 pinhole to rear end cap (91.3 .. 101.5, +7 mm RF spacer)
    add_annular_cylinder(mb, PARAMS["sw1_slot_z1"], PARAMS["radome_z1"], r_in, r_out, segs=64)
    return mb


def build_rear_end_cap() -> MeshBuilder:
    """Watertight stainless/anodized rear cap with Ø5.0 mm kinematic ballbar neck."""
    mb = MeshBuilder("rear_end_cap")
    add_solid_cylinder(mb, PARAMS["rear_cap_z0"], PARAMS["rear_cap_flange_z0"], 6.975, segs=64)
    add_solid_cylinder(mb, PARAMS["rear_cap_flange_z0"], PARAMS["rear_cap_flange_z1"], 8.0, segs=64)
    add_solid_cylinder(mb, PARAMS["rear_cap_flange_z1"], PARAMS["rear_cap_neck_z1"], 2.50, segs=48)
    return mb


def build_rear_ball() -> MeshBuilder:
    """Matching Ø12.70 mm (1/2 inch) Grade 25 chrome steel tooling sphere at z = +109.80 mm."""
    mb = MeshBuilder("rear_ball")
    add_sphere(mb, PARAMS["rear_ball_z"], PARAMS["ball_d"] / 2.0, segs=48, n_lat=24)
    return mb


# ---------------------------------------------------------------------------
# Coordinate Conversion & Exporters (Binary STL + Binary glTF 2.0 GLB)
# ---------------------------------------------------------------------------
def to_gltf_coords(p: Vec3, z_center: float) -> Vec3:
    """Right-handed rotation: (x, y, z) -> (z - z_center, y, -x). Det = +1."""
    return (p[2] - z_center, p[1], -p[0])


def to_gltf_normal(n: Vec3) -> Vec3:
    return (n[2], n[1], -n[0])


def write_binary_stl(path: Path, mesh: MeshBuilder, z_offset: float = 0.0) -> None:
    """Writes a binary STL file in mm with cylinder axis along +Z starting at z_offset."""
    path.parent.mkdir(parents=True, exist_ok=True)
    header = f"LDC1612 Sensor CAD - {mesh.name} (units: mm)".encode("ascii")[:80].ljust(80, b" ")
    tri_count = len(mesh.indices)
    buf = bytearray(header)
    buf += struct.pack("<I", tri_count)

    pos = mesh.positions
    for i0, i1, i2 in mesh.indices:
        p0 = (pos[i0][0], pos[i0][1], pos[i0][2] + z_offset)
        p1 = (pos[i1][0], pos[i1][1], pos[i1][2] + z_offset)
        p2 = (pos[i2][0], pos[i2][1], pos[i2][2] + z_offset)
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


def export_glb(
    path: Path,
    nodes_spec: List[Tuple[str, MeshBuilder, int]],
    materials_spec: List[dict],
    z_center: float,
) -> None:
    """Packs multiple named meshes & PBR materials into a single valid glTF 2.0 .glb."""
    path.parent.mkdir(parents=True, exist_ok=True)

    bin_blob = bytearray()
    buffer_views = []
    accessors = []
    meshes_json = []
    nodes_json = []

    def pad4(buf: bytearray) -> None:
        while len(buf) % 4 != 0:
            buf.append(0)

    for node_idx, (name, mb, mat_idx) in enumerate(nodes_spec):
        if not mb.indices:
            raise ValueError(f"Empty mesh: {name}")

        # 1. Positions (VEC3 FLOAT)
        pos_offset = len(bin_blob)
        min_v = [float("inf"), float("inf"), float("inf")]
        max_v = [float("-inf"), float("-inf"), float("-inf")]
        for p in mb.positions:
            gp = to_gltf_coords(p, z_center)
            for k in range(3):
                if gp[k] < min_v[k]:
                    min_v[k] = gp[k]
                if gp[k] > max_v[k]:
                    max_v[k] = gp[k]
            bin_blob += struct.pack("<3f", gp[0], gp[1], gp[2])
        pos_len = len(bin_blob) - pos_offset
        pad4(bin_blob)

        bv_pos = len(buffer_views)
        buffer_views.append({
            "buffer": 0,
            "byteOffset": pos_offset,
            "byteLength": pos_len,
            "target": 34962,
        })
        acc_pos = len(accessors)
        accessors.append({
            "bufferView": bv_pos,
            "componentType": 5126,  # FLOAT
            "count": len(mb.positions),
            "type": "VEC3",
            "min": min_v,
            "max": max_v,
        })

        # 2. Normals (VEC3 FLOAT)
        norm_offset = len(bin_blob)
        for n in mb.normals:
            gn = to_gltf_normal(n)
            bin_blob += struct.pack("<3f", gn[0], gn[1], gn[2])
        norm_len = len(bin_blob) - norm_offset
        pad4(bin_blob)

        bv_norm = len(buffer_views)
        buffer_views.append({
            "buffer": 0,
            "byteOffset": norm_offset,
            "byteLength": norm_len,
            "target": 34962,
        })
        acc_norm = len(accessors)
        accessors.append({
            "bufferView": bv_norm,
            "componentType": 5126,
            "count": len(mb.normals),
            "type": "VEC3",
        })

        # 3. Indices (SCALAR UNSIGNED_INT)
        idx_offset = len(bin_blob)
        for i0, i1, i2 in mb.indices:
            bin_blob += struct.pack("<3I", i0, i1, i2)
        idx_len = len(bin_blob) - idx_offset
        pad4(bin_blob)

        bv_idx = len(buffer_views)
        buffer_views.append({
            "buffer": 0,
            "byteOffset": idx_offset,
            "byteLength": idx_len,
            "target": 34963,
        })
        acc_idx = len(accessors)
        accessors.append({
            "bufferView": bv_idx,
            "componentType": 5125,  # UNSIGNED_INT
            "count": len(mb.indices) * 3,
            "type": "SCALAR",
        })

        meshes_json.append({
            "name": name,
            "primitives": [{
                "attributes": {"POSITION": acc_pos, "NORMAL": acc_norm},
                "indices": acc_idx,
                "material": mat_idx,
            }],
        })
        nodes_json.append({
            "name": name,
            "mesh": node_idx,
        })

    gltf = {
        "asset": {"version": "2.0", "generator": "Ballbar_alts generate_models.py"},
        "scene": 0,
        "scenes": [{"name": "LDC1612_Sensor_Assembly", "nodes": list(range(len(nodes_json)))}],
        "nodes": nodes_json,
        "meshes": meshes_json,
        "materials": materials_spec,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_blob)}],
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    glb = bytearray()
    glb += struct.pack("<3I", 0x46546C67, 2, total_len)  # magic "glTF", version 2
    glb += struct.pack("<2I", len(json_bytes), 0x4E4F534A)  # JSON chunk
    glb += json_bytes
    glb += struct.pack("<2I", len(bin_blob), 0x004E4942)    # BIN chunk
    glb += bin_blob

    path.write_bytes(bytes(glb))


def export_kicad_pcb_glb(root: Path) -> Path:
    """Exports the actual KiCad PCB with STEP 3D component models as binary glTF (.glb)."""
    kcli = shutil.which("kicad-cli")
    if not kcli:
        cand = Path(r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
        if cand.exists():
            kcli = str(cand)
    if not kcli:
        raise FileNotFoundError("kicad-cli not found on PATH or C:\\Program Files\\KiCad\\10.0\\bin\\kicad-cli.exe")

    pcb_path = root / "kicad" / "ballbar_alt" / "ballbar_alt.kicad_pcb"
    out_path = root / "models" / "ballbar_alt_pcb.glb"
    cmd = [
        kcli,
        "pcb",
        "export",
        "glb",
        "--force",
        "--subst-models",
        "--no-dnp",
        "--include-pads",
        "--include-soldermask",
        "--include-silkscreen",
        "-o",
        str(out_path),
        str(pcb_path),
    ]
    subprocess.run(cmd, check=True)
    return out_path


# ---------------------------------------------------------------------------
# Main Assembly & Verification
# ---------------------------------------------------------------------------
def main() -> None:
    root = Path(__file__).resolve().parent
    models_dir = root / "models"
    parts_dir = models_dir / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)

    # Geometric & ballbar clearance assertions (124.30 mm straddle-bearing ballbar)
    assert abs((PARAMS["rear_ball_z"] - PARAMS["front_ball_z"]) - 124.30) < 1e-6, "Nominal ballbar span must be 124.30 mm"
    assert PARAMS["cu_od"] < PARAMS["bobbin_id"], "Copper sleeve must clear bobbin ID"
    assert PARAMS["kapton_od"] < PARAMS["ferrite_id"], "Kapton-wrapped coils must clear ferrite ID"
    assert PARAMS["ferrite_od"] < PARAMS["tube_id"], "Ferrite shield must clear CF tube ID"
    assert PARAMS["pin_y1"] <= PARAMS["tube_id"] / 2.0 - 0.30, "Anti-rotation pin must keep >= 0.30 mm radial clearance to CF tube ID"
    assert PARAMS["bush_id"] > PARAMS["rod_od"] + 0.02, "Bushing ID must keep running clearance around Ø6.00 rod"
    pcb_top_r = math.hypot(PARAMS["pcb_w"] / 2.0, PARAMS["pcb_y1"])
    assert pcb_top_r < PARAMS["tube_id"] / 2.0, "Unified PCB top corners must clear 14.0 mm ID"
    lipo_bot_r = math.hypot(PARAMS["lipo_w"] / 2.0, PARAMS["lipo_y0"])
    assert lipo_bot_r < PARAMS["tube_id"] / 2.0, "401035 LiPo bottom corners must clear 14.0 mm ID"
    assert PARAMS["shield_y0"] >= PARAMS["lipo_y1"] + 0.05, "G10 battery shield must keep >= 0.05 mm clearance above 401035 LiPo"
    assert PARAMS["pcb_y0"] - PARAMS["shield_y1"] >= 1.00 - 1e-6, "Battery shield must keep >= 1.00 mm gap under PCB B.Cu"
    tray_corner_r = math.hypot(PARAMS["tray_x_in"], PARAMS["tray_y_bed"])
    assert (PARAMS["tray_od"] / 2.0 - tray_corner_r) > 0.25, "Battery tray must keep > 0.25 mm corner wall"
    assert PARAMS["radome_collar_r_in"] >= PARAMS["tube_id"] / 2.0 - 1e-6, "Radome spigot bore must remain flush >= 7.00 mm"
    assert PARAMS["radome_collar_r_out"] < PARAMS["cf_step_r_in"], "Radome spigot OD must fit inside CF step bore"
    assert PARAMS["usbc_slot_w"] >= 3.20 + 0.50, "USB-C slot width must provide >= 0.25 mm per side clearance"
    assert PARAMS["usbc_slot_z1"] >= 67.47 + 0.30 and PARAMS["usbc_slot_z0"] <= PARAMS["radome_z0"], "Open-front USB-C slot must allow rear radome insertion over J3"
    assert math.hypot(1.60, 7.80) < PARAMS["tube_od"] / 2.0, "USB-C shell corners must stay flush inside 16.0 mm OD"
    assert math.hypot(4.30, PARAMS["pcb_y1"] + 0.85) < PARAMS["tube_id"] / 2.0, "SW1 switch must clear 14.0 mm radome ID"
    assert 90.00 - PARAMS["tube_z1"] >= 15.0, "2.4 GHz antenna must stay >= 15 mm clear of CF tube"
    assert 85.30 - PARAMS["lipo_z1"] >= 5.0, "401035 LiPo pouch must stay >= 5.0 mm clear of ANT1 RF keepout"
    assert PARAMS["rear_cap_z0"] - 91.82 >= 7.0, "Metal rear cap must stay >= 7.0 mm clear of ANT1 radiating tip"

    # Axial travel assertions at +/- 1.75 mm hard stops
    s_max = PARAMS["stroke_max"]
    assert PARAMS["collar_z0"] - s_max >= PARAMS["rear_oring_z1"] - 1e-6, "Pull-out stop hits rear O-ring"
    assert PARAMS["collar_z1"] + s_max <= PARAMS["rear_bush_z1"] + 0.05, "Collar stays inside stop chamber"
    assert PARAMS["pin_z"] - s_max - PARAMS["pin_d"] / 2.0 >= PARAMS["slot_z0"] + 0.30, "Pin must keep >= 0.30 mm front slot margin at max retraction"
    assert PARAMS["pin_z"] + s_max + PARAMS["pin_d"] / 2.0 <= PARAMS["slot_z1"] - 0.30, "Pin must keep >= 0.30 mm rear slot margin at max extension"
    assert PARAMS["rod_z1"] + s_max < PARAMS["pcb_z0"], "Rod rear end must clear unified PCB"
    assert PARAMS["cu_z0"] - s_max > PARAMS["coil0_z0"], "Cu sleeve stays inside Coil 0"
    assert PARAMS["cu_z1"] + s_max < PARAMS["coil1_z1"], "Cu sleeve stays inside Coil 1"

    # Build individual meshes
    cf_tube = build_cf_tube()
    rf_radome_sleeve = build_rf_radome_sleeve()
    front_end_cap = build_front_end_cap()

    front_oring = MeshBuilder("front_oring")
    add_torus(front_oring, -3.0, 3.5, 0.50, segs_major=48, segs_minor=18)

    front_bushing = build_front_bushing()
    rear_bushing = build_rear_bushing()

    rear_oring = MeshBuilder("rear_oring")
    add_torus(rear_oring, 35.0, 3.5, 0.50, segs_major=48, segs_minor=18)

    front_ball = build_front_ball()
    front_ball_stem = build_front_ball_stem()
    ceramic_rod = build_ceramic_rod()
    delrin_stop_collar = build_delrin_stop_collar()
    anti_rotation_pin = build_anti_rotation_pin()
    copper_sleeve = build_copper_sleeve()
    center_bond_ring = build_center_bond_ring()

    coil_bobbin = build_coil_bobbin()
    coil_0 = build_sculpted_coil(PARAMS["coil0_z0"], PARAMS["coil0_z1"], "coil_0")
    coil_1 = build_sculpted_coil(PARAMS["coil1_z0"], PARAMS["coil1_z1"], "coil_1")
    kapton_wrap = build_kapton_wrap()
    ferrite_shield = build_ferrite_shield()
    coil_0_leads = build_coil_0_leads()
    coil_1_leads = build_coil_1_leads()

    pcb_unified = build_pcb_unified()
    pcb_ldc1612 = build_pcb_ldc1612()
    pcb_oscillator = build_pcb_oscillator()
    pcb_sw1 = build_pcb_sw1()
    usb_c_port = build_usb_c_port()
    usb_c_tongue = build_usb_c_tongue()

    battery_401035 = build_battery_401035()
    battery_shield = build_battery_shield()
    battery_tray = build_battery_tray()

    for inner_mesh in (battery_tray, battery_401035, battery_shield, pcb_unified):
        for vx, vy, vz in inner_mesh.positions:
            assert math.hypot(vx, vy) < PARAMS["tube_id"] / 2.0, (
                f"{inner_mesh.name} vertex ({vx:.3f},{vy:.3f},{vz:.3f}) exceeds 14.0 mm bore ID"
            )
    for lead_mesh in (coil_0_leads, coil_1_leads):
        for vx, vy, vz in lead_mesh.positions:
            assert not (-5.95 < vx < 5.95 and 1.22 < vy < 2.18 and 43.55 < vz < 93.45), (
                f"{lead_mesh.name} penetrates PCB interior at ({vx:.3f},{vy:.3f},{vz:.3f})"
            )
            assert not (vz > 44.05 and vy < 1.15), (
                f"{lead_mesh.name} penetrates battery_tray zone at ({vx:.3f},{vy:.3f},{vz:.3f})"
            )

    rear_end_cap = build_rear_end_cap()
    rear_ball = build_rear_ball()

    # Remove obsolete bearing_sleeve_slotted.stl if present
    (parts_dir / "bearing_sleeve_slotted.stl").unlink(missing_ok=True)

    # Export print-ready / machinable STL parts (Z-up, grounded at z=0)
    stl_exports = [
        ("coil_bobbin.stl", coil_bobbin, -PARAMS["bobbin_z0"]),
        ("front_bushing.stl", front_bushing, -PARAMS["front_bush_z0"]),
        ("rear_bushing_slotted.stl", rear_bushing, -PARAMS["rear_bush_z0"]),
        ("delrin_stop_collar.stl", delrin_stop_collar, -PARAMS["collar_z0"]),
        ("front_end_cap.stl", front_end_cap, -PARAMS["front_cap_z0"]),
        ("rf_radome_sleeve.stl", rf_radome_sleeve, -PARAMS["radome_collar_z0"]),
        ("battery_tray.stl", battery_tray, -PARAMS["tray_z0"]),
        ("rear_end_cap.stl", rear_end_cap, -PARAMS["rear_cap_z0"]),
    ]
    for fname, mesh, z_off in stl_exports:
        vol = mesh.signed_volume()
        assert vol > 0.0, f"{fname} has non-positive volume ({vol:.3f}), check winding!"
        write_binary_stl(parts_dir / fname, mesh, z_offset=z_off)

    # Full assembly STL
    full_stl = MeshBuilder("full_assembly")
    all_parts_for_stl = [
        cf_tube, rf_radome_sleeve, front_end_cap, front_oring, front_bushing, rear_bushing, rear_oring,
        front_ball, front_ball_stem, ceramic_rod, delrin_stop_collar, anti_rotation_pin, copper_sleeve,
        coil_bobbin, coil_0, coil_1, ferrite_shield, coil_0_leads, coil_1_leads,
        pcb_unified, pcb_ldc1612, pcb_oscillator, pcb_sw1, usb_c_port, usb_c_tongue,
        battery_401035, battery_shield, battery_tray,
        rear_end_cap, rear_ball,
    ]
    for m in all_parts_for_stl:
        full_stl.merge(m)
    write_binary_stl(parts_dir / "full_assembly.stl", full_stl, z_offset=0.0)

    # Verify winding on supplemental GLB meshes
    for sup_name, sup_mesh in (
        ("usb_c_port", usb_c_port),
        ("usb_c_tongue", usb_c_tongue),
        ("pcb_ldc1612", pcb_ldc1612),
        ("pcb_oscillator", pcb_oscillator),
        ("pcb_sw1", pcb_sw1),
    ):
        sv = sup_mesh.signed_volume()
        assert sv > 0.0, f"{sup_name} has non-positive volume ({sv:.3f}), check winding!"

    # Define PBR materials for glTF 2.0
    materials = [
        {"name": "carbon_fiber", "pbrMetallicRoughness": {"baseColorFactor": [0.10, 0.11, 0.13, 1.0], "metallicFactor": 0.15, "roughnessFactor": 0.42}},
        {"name": "anodized_black", "pbrMetallicRoughness": {"baseColorFactor": [0.16, 0.17, 0.20, 1.0], "metallicFactor": 0.72, "roughnessFactor": 0.36}},
        {"name": "viton_rubber", "pbrMetallicRoughness": {"baseColorFactor": [0.06, 0.06, 0.07, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.85}},
        {"name": "bearing_steel", "pbrMetallicRoughness": {"baseColorFactor": [0.72, 0.76, 0.80, 1.0], "metallicFactor": 0.94, "roughnessFactor": 0.18}},
        {"name": "delrin_natural", "pbrMetallicRoughness": {"baseColorFactor": [0.85, 0.82, 0.74, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.46}},
        {"name": "zro2_ceramic", "pbrMetallicRoughness": {"baseColorFactor": [0.95, 0.94, 0.90, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.16}},
        {"name": "brass_pin", "pbrMetallicRoughness": {"baseColorFactor": [0.84, 0.68, 0.26, 1.0], "metallicFactor": 0.90, "roughnessFactor": 0.28}},
        {"name": "c110_copper", "pbrMetallicRoughness": {"baseColorFactor": [0.92, 0.48, 0.30, 1.0], "metallicFactor": 0.96, "roughnessFactor": 0.20}},
        {"name": "epoxy_bond", "pbrMetallicRoughness": {"baseColorFactor": [0.16, 0.82, 0.56, 0.85], "metallicFactor": 0.0, "roughnessFactor": 0.25}, "alphaMode": "BLEND"},
        {"name": "bobbin_peek", "pbrMetallicRoughness": {"baseColorFactor": [0.76, 0.65, 0.48, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.45}},
        {"name": "magnet_wire", "pbrMetallicRoughness": {"baseColorFactor": [0.82, 0.38, 0.16, 1.0], "metallicFactor": 0.88, "roughnessFactor": 0.26}},
        {"name": "kapton_amber", "pbrMetallicRoughness": {"baseColorFactor": [0.92, 0.55, 0.08, 0.46], "metallicFactor": 0.0, "roughnessFactor": 0.22}, "alphaMode": "BLEND"},
        {"name": "sintered_ferrite", "pbrMetallicRoughness": {"baseColorFactor": [0.22, 0.23, 0.27, 1.0], "metallicFactor": 0.25, "roughnessFactor": 0.78}},
        {"name": "fr4_green", "pbrMetallicRoughness": {"baseColorFactor": [0.06, 0.32, 0.18, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.52}},
        {"name": "ic_epoxy", "pbrMetallicRoughness": {"baseColorFactor": [0.08, 0.08, 0.09, 1.0], "metallicFactor": 0.05, "roughnessFactor": 0.38}},
        {"name": "smd_ceramic", "pbrMetallicRoughness": {"baseColorFactor": [0.74, 0.58, 0.42, 1.0], "metallicFactor": 0.15, "roughnessFactor": 0.38}},
        {"name": "gold_enig", "pbrMetallicRoughness": {"baseColorFactor": [0.94, 0.77, 0.32, 1.0], "metallicFactor": 0.95, "roughnessFactor": 0.20}},
        {"name": "g10_radome", "pbrMetallicRoughness": {"baseColorFactor": [0.36, 0.52, 0.46, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.40}},
        {"name": "lipo_pouch", "pbrMetallicRoughness": {"baseColorFactor": [0.70, 0.74, 0.80, 1.0], "metallicFactor": 0.75, "roughnessFactor": 0.30}},
        {"name": "chrome_ball", "pbrMetallicRoughness": {"baseColorFactor": [0.84, 0.87, 0.91, 1.0], "metallicFactor": 0.98, "roughnessFactor": 0.08}},
        {"name": "esp_shield", "pbrMetallicRoughness": {"baseColorFactor": [0.14, 0.15, 0.18, 1.0], "metallicFactor": 0.35, "roughnessFactor": 0.32}},
        {"name": "chip_ant_white", "pbrMetallicRoughness": {"baseColorFactor": [0.92, 0.90, 0.84, 1.0], "metallicFactor": 0.05, "roughnessFactor": 0.30}},
        {"name": "iglidur_yellow", "pbrMetallicRoughness": {"baseColorFactor": [0.86, 0.72, 0.24, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.44}},
    ]

    nodes_spec = [
        ("cf_tube", cf_tube, 0),
        ("rf_radome_sleeve", rf_radome_sleeve, 17),
        ("front_end_cap", front_end_cap, 1),
        ("front_oring", front_oring, 2),
        ("front_bushing", front_bushing, 22),
        ("rear_bushing", rear_bushing, 22),
        ("rear_oring", rear_oring, 2),
        ("front_ball", front_ball, 19),
        ("front_ball_stem", front_ball_stem, 3),
        ("ceramic_rod", ceramic_rod, 5),
        ("delrin_stop_collar", delrin_stop_collar, 4),
        ("anti_rotation_pin", anti_rotation_pin, 6),
        ("copper_sleeve", copper_sleeve, 7),
        ("center_bond_ring", center_bond_ring, 8),
        ("coil_bobbin", coil_bobbin, 9),
        ("coil_0", coil_0, 10),
        ("coil_1", coil_1, 10),
        ("kapton_wrap", kapton_wrap, 11),
        ("ferrite_shield", ferrite_shield, 12),
        ("coil_0_leads", coil_0_leads, 10),
        ("coil_1_leads", coil_1_leads, 10),
        ("battery_401035", battery_401035, 18),
        ("battery_shield", battery_shield, 17),
        ("battery_tray", battery_tray, 4),
        ("rear_end_cap", rear_end_cap, 3),
        ("rear_ball", rear_ball, 19),
    ]

    glb_path = models_dir / "ldc1612_sensor_assembly.glb"
    export_glb(glb_path, nodes_spec, materials, z_center=PARAMS["gltf_z_center"])
    pcb_glb_path = export_kicad_pcb_glb(root)

    # Summary output
    print("=== Generated 3D CAD Models ===")
    print(f"GLB: {glb_path} ({glb_path.stat().st_size:,} bytes, {len(nodes_spec)} nodes)")
    print(f"PCB GLB: {pcb_glb_path} ({pcb_glb_path.stat().st_size:,} bytes)")
    total_tris = sum(len(m.indices) for _, m, _ in nodes_spec)
    print(f"Total assembly triangles: {total_tris:,}")
    for fname, mesh, _ in stl_exports:
        p = parts_dir / fname
        print(f"STL: {p} ({p.stat().st_size:,} bytes, {len(mesh.indices):,} tris, vol={mesh.signed_volume():.2f} mm^3)")
    p_full = parts_dir / "full_assembly.stl"
    print(f"STL: {p_full} ({p_full.stat().st_size:,} bytes, {len(full_stl.indices):,} tris)")


if __name__ == "__main__":
    main()
