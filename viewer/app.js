import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

// ---------------------------------------------------------------------------
// Component Metadata & Design Specification (124.30 mm Straddle-Bearing Ballbar)
// ---------------------------------------------------------------------------
const Z_CENTER = 47.65; // glTF X = z_mm - 47.65
const NOMINAL_BALL_SPAN = 124.30;
const PCB_Z0 = 43.5;
const PCB_Y0 = 1.20;

const PART_SPECS = {
  cf_tube: {
    label: 'Carbon Fiber Tube',
    group: 'Housing & Straddle Bushings',
    swatch: '#262b33',
    dims: '16.0 OD × 14.0 ID × 57.0 mm',
    zSpan: 'z = -1.5 .. 55.5 mm',
    material: 'Unidirectional CF (0°)',
    notes: 'Structural outer housing (~0–1 ppm/°C axial CTE). Ends at z = 55.5 mm ahead of the G10 radome so CF does not shield 2.4 GHz RF.',
    shellClip: true,
    explode: [0, 22, 0],
  },
  rf_radome_sleeve: {
    label: 'G10 RF Radome Sleeve',
    group: 'Housing & Straddle Bushings',
    swatch: '#5c8575',
    dims: '16.0 OD × 14.0 ID × 48.5 mm',
    zSpan: 'z = 53.0 .. 101.5 mm',
    material: 'G10 Fiberglass (RF-Clear)',
    notes: 'RF-transparent rear housing bonding into CF tube via stepped lap joint, with +7.0 mm rear spacer keeping the metal rear cap 8.7 mm clear of ANT1.',
    shellClip: true,
    explode: [12, 22, 0],
  },
  front_end_cap: {
    label: 'Front End Cap',
    group: 'Housing & Straddle Bushings',
    swatch: '#384152',
    dims: '16.0 OD flange / 13.95 plug',
    zSpan: 'z = -2.5 .. 0.0 mm',
    material: 'Anodized Al / Delrin',
    notes: 'Retains the front straddle bushing and serves as the rigid push-in hard stop surface (cushioned by front O-ring).',
    shellClip: true,
    explode: [-16, 0, 0],
  },
  front_oring: {
    label: 'Front Cushion O-Ring',
    group: 'Housing & Straddle Bushings',
    swatch: '#18181b',
    dims: '8.0 OD × 6.0 ID × 1.0 mm',
    zSpan: 'z = -3.5 .. -2.5 mm',
    material: 'Viton Elastomer',
    notes: 'Cushions push-in hard stop at +1.75 mm stroke so the ceramic shaft never experiences sharp impact loads.',
    shellClip: true,
    explode: [-19, 0, 0],
  },
  front_bushing: {
    label: 'Front Straddle Bushing',
    group: 'Housing & Straddle Bushings',
    swatch: '#d9b53b',
    dims: '13.95 OD × 6.00 ID × 6.0 mm',
    zSpan: 'z = 0.0 .. 6.0 mm',
    material: 'iglidur J / Delrin Polymer',
    notes: 'Front straddle polymer bushing directly flanking Coil 0 (28.5 mm span to rear bushing, zero steel near coils).',
    shellClip: true,
    explode: [-8, 12, 0],
  },
  rear_bushing: {
    label: 'Rear Slotted Straddle Bushing',
    group: 'Housing & Straddle Bushings',
    swatch: '#d9b53b',
    dims: '13.95 OD × 6.00 / 10.50 ID',
    zSpan: 'z = 28.5 .. 42.8 mm',
    material: 'iglidur J / Delrin Polymer',
    notes: 'Rear straddle bushing directly behind Coil 1 with 5.50 × 2.10 mm top anti-rotation slot and -X/-Y coil lead grooves.',
    shellClip: true,
    explode: [4, 12, 0],
  },
  rear_oring: {
    label: 'Rear Cushion O-Ring',
    group: 'Housing & Straddle Bushings',
    swatch: '#18181b',
    dims: '8.0 OD × 6.0 ID × 1.0 mm',
    zSpan: 'z = 34.5 .. 35.5 mm',
    material: 'Viton Elastomer',
    notes: 'Cushions pull-out hard stop at -1.75 mm stroke between the Delrin stop collar and rear bushing journal.',
    shellClip: true,
    explode: [-2, 0, 0],
  },
  rear_end_cap: {
    label: 'Rear Ball End Cap',
    group: 'Housing & Straddle Bushings',
    swatch: '#aeb8c4',
    dims: '16.0 OD / Ø5.0 mm neck',
    zSpan: 'z = 100.5 .. 105.3 mm',
    material: '304 Stainless Steel',
    notes: 'Seals the extended G10 radome rear end (+7.0 mm clear of ANT1) and carries the precision Ø5.0 mm kinematic-cup neck for the stationary rear tooling ball.',
    shellClip: true,
    explode: [24, 0, 0],
  },
  rear_ball: {
    label: 'Rear Tooling Ball (Fixed)',
    group: 'Housing & Straddle Bushings',
    swatch: '#dce4ed',
    dims: 'Ø12.70 mm (1/2" Sphere)',
    zSpan: 'Center z = +109.80 mm',
    material: 'Grade 5 Chrome Steel',
    notes: 'Stationary rear ballbar reference sphere (L₀ = 124.30 mm nominal center-to-center to front ball) for magnetic kinematic sockets.',
    shellClip: false,
    explode: [30, 0, 0],
  },

  coil_bobbin: {
    label: 'Straddle Dual-Coil Bobbin',
    group: 'Sensing Coils & Shield',
    swatch: '#c2a67a',
    dims: '8.80 ID / 13.90 Flanges',
    zSpan: 'z = 6.0 .. 28.5 mm',
    material: 'Delrin / PEEK',
    notes: 'Compact 22.5 mm bobbin straddled between both polymer bushings, with 11.50 mm recessed divider and Ch0/Ch1 lead notches.',
    shellClip: true,
    explode: [0, -14, 0],
  },
  coil_0: {
    label: 'Coil 0 (Ch0 Winding)',
    group: 'Sensing Coils & Shield',
    swatch: '#d16129',
    dims: '9.80 ID × 11.00 OD (8.5 mm)',
    zSpan: 'z = 7.5 .. 16.0 mm',
    material: '30 AWG Copper (54 turns)',
    notes: '2 layers × 27 turns (~36.0 µH empty shielded, ~23.9 µH centered). Paired with 1.0 nF C0G cap → ~1028.8 kHz.',
    shellClip: true,
    explode: [0, -6, 0],
  },
  coil_1: {
    label: 'Coil 1 (Ch1 Winding)',
    group: 'Sensing Coils & Shield',
    swatch: '#d16129',
    dims: '9.80 ID × 11.00 OD (8.5 mm)',
    zSpan: 'z = 18.5 .. 27.0 mm',
    material: '30 AWG Copper (54 turns)',
    notes: '2 layers × 27 turns wound in matching sense. Paired with 2.2 nF C0G cap → ~693.6 kHz (32% frequency stagger).',
    shellClip: true,
    explode: [0, -6, 0],
  },
  kapton_wrap: {
    label: 'Kapton Insulation Wrap',
    group: 'Sensing Coils & Shield',
    swatch: '#ea8c15',
    dims: '11.00 ID × 11.10 OD',
    zSpan: 'z = 7.5..16.0 & 18.5..27.0',
    material: '0.05 mm Polyimide',
    notes: 'Locks outer magnet-wire layers and insulates windings from the sintered ferrite wrap.',
    shellClip: true,
    explode: [0, -10, 0],
  },
  ferrite_shield: {
    label: 'Sintered Ferrite Shield',
    group: 'Sensing Coils & Shield',
    swatch: '#3b3e47',
    dims: '11.50 ID × 12.50 OD × 19.3',
    zSpan: 'z = 7.6 .. 26.9 mm',
    material: '0.5 mm Flexible Ferrite (WE-FSFS)',
    notes: 'Contains flux inside the bobbin, isolating coils from the conductive CF tube & external steel. Top butt seam passes Ch0 leads.',
    shellClip: true,
    explode: [0, 15, 0],
  },
  coil_0_leads: {
    label: 'Coil 0 Twisted Pair Leads',
    group: 'Sensing Coils & Shield',
    swatch: '#e07a42',
    dims: '30 AWG Twisted Pair',
    zSpan: 'z = 17.25 .. 45.0 mm',
    material: 'Enameled Copper',
    notes: 'Exits center divider notch, routes outside ferrite, then runs along rear_bushing +X groove (clear of +Y pin slot) to PCB J1 (+4.0 mm, z=45.0).',
    shellClip: false,
    explode: [4, 16, 0],
  },
  coil_1_leads: {
    label: 'Coil 1 Twisted Pair Leads',
    group: 'Sensing Coils & Shield',
    swatch: '#e07a42',
    dims: '30 AWG Twisted Pair',
    zSpan: 'z = 26.8 .. 45.0 mm',
    material: 'Enameled Copper',
    notes: 'Exits rear flange -Y notch and runs along rear_bushing bottom groove up -X side directly to PCB J2 (-4.0 mm, z=45.0).',
    shellClip: false,
    explode: [-4, -10, 0],
  },

  front_ball: {
    label: 'Front Tooling Ball (Moving)',
    group: 'Moving Rod Assembly',
    swatch: '#dce4ed',
    dims: 'Ø12.70 mm (1/2" Sphere)',
    zSpan: 'Center z = -14.50 mm',
    material: 'Grade 5 Chrome Steel',
    notes: 'Moving front ballbar tooling sphere (L₀ = 100.00 mm nominal to rear ball). Seats into magnetic kinematic machine-tool cup.',
    shellClip: false,
    moving: true,
    explode: [-30, 0, 0],
  },
  front_ball_stem: {
    label: 'Ball Stem & Push-In Stop',
    group: 'Moving Rod Assembly',
    swatch: '#aeb8c4',
    dims: 'Ø5.0 neck / Ø10.0 shoulder',
    zSpan: 'z = -10.0 .. -4.75 mm',
    material: 'Stainless Steel',
    notes: 'Provides 1.75 mm clearance to front O-ring for push-in hard stop while bonding cleanly onto the 6.0 mm ceramic shaft.',
    shellClip: false,
    moving: true,
    explode: [-24, 0, 0],
  },
  ceramic_rod: {
    label: 'Ceramic Shaft (Moving)',
    group: 'Moving Rod Assembly',
    swatch: '#f2efe6',
    dims: '6.00 mm OD (h5/h6)',
    zSpan: 'z = -9.0 .. 40.75 mm',
    material: 'ZrO₂ Zirconia Ceramic',
    notes: 'Supported at both ends of the sensing core (28.5 mm straddle span) with zero cantilever amplification.',
    shellClip: false,
    moving: true,
    explode: [-12, 0, 0],
  },
  delrin_stop_collar: {
    label: 'Delrin Pull-Out Stop Collar',
    group: 'Moving Rod Assembly',
    swatch: '#dcd5c3',
    dims: '10.0 OD × 6.0 ID × 3.5 mm',
    zSpan: 'z = 37.25 .. 40.75 mm',
    material: 'Delrin (POM)',
    notes: 'Epoxied at rear of ceramic shaft; stops against rear O-ring at -1.75 mm pull-out and stays clear of unified PCB at +1.75 mm.',
    shellClip: false,
    moving: true,
    explode: [-12, 0, 0],
  },
  anti_rotation_pin: {
    label: 'Anti-Rotation Pin (M2)',
    group: 'Moving Rod Assembly',
    swatch: '#d6ad42',
    dims: 'Ø2.0 mm radial pin',
    zSpan: 'z = 39.00 mm (y = 3.2..6.85)',
    material: 'Brass / Nylon M2',
    notes: 'Rides in the 5.50 × 2.10 mm rear_bushing slot (5.50 - 2.00 = 3.50 mm = ±1.75 mm travel) and prevents shaft rotation.',
    shellClip: false,
    moving: true,
    explode: [-12, 7, 0],
  },
  copper_sleeve: {
    label: 'C110 Copper Target Sleeve',
    group: 'Moving Rod Assembly',
    swatch: '#eb7a4d',
    dims: '8.0 OD × 6.0 ID × 12.0 mm',
    zSpan: 'z = 11.25 .. 23.25 mm',
    material: 'C110 Copper (1.0 mm wall)',
    notes: 'Centered between both 8.5 mm coils (4.75 mm overlap each); shifts 3.25–6.25 mm over ±1.50 mm linear stroke.',
    shellClip: false,
    moving: true,
    explode: [-12, 0, 0],
  },
  center_bond_ring: {
    label: 'Center-Only Epoxy Bond',
    group: 'Moving Rod Assembly',
    swatch: '#29d18f',
    dims: '2.5 mm axial bond band',
    zSpan: 'z = 16.00 .. 18.50 mm',
    material: 'Structural Epoxy',
    notes: 'Copper sleeve is bonded ONLY at its axial midpoint so thermal expansion grows symmetrically into both coils and cancels out.',
    shellClip: false,
    moving: true,
    explode: [-12, 0, 0],
  },

  pcb_actual: {
    label: 'Actual KiCad 4-Layer PCB + All 63 Parts',
    group: 'Unified PCB & 401035 LiPo',
    swatch: '#166534',
    dims: '12.0 × 1.0 × 50.0 mm',
    zSpan: 'z = 43.5 .. 93.5 mm',
    material: '4-Layer FR-4 + All 63 STEP Models',
    notes: 'Direct KiCad 10 3D export (ballbar_alt_pcb.glb) with all 63 populated components: LDC1612DNTR (z=49.7), 40 MHz CMOS osc (z=49.8), GT-USB-7055AB vertical USB-C (z=63.0), TMP112AIDRLR temp sensor (z=53.4), ESP32-S3FH4R2 (z=76.7), SW1 tactile boot switch (z=90.0), 2.4 GHz chip antenna (z=90.0), LR4054A-T charger, and TLV75733PDRVR WSON-6 LDO.',
    shellClip: false,
    explode: [10, 6, 0],
  },
  battery_shield: {
    label: '0.35 mm G10 LiPo Shield',
    group: 'Unified PCB & 401035 LiPo',
    swatch: '#4d7c6f',
    dims: '0.35 × 10.0 × 36.0 mm',
    zSpan: 'z = 44.0 .. 80.0 mm',
    material: 'FR-4 / G10 Insulator Plate',
    notes: 'Rigid 0.35 mm puncture and electrical insulator plate bonded above the 401035 LiPo pouch (>= 1.05 mm air gap below PCB B.Cu).',
    shellClip: false,
    explode: [10, -3, 0],
  },
  battery_401035: {
    label: 'Protected 401035 3.7V LiPo Pouch',
    group: 'Unified PCB & 401035 LiPo',
    swatch: '#b8c2cf',
    dims: '4.0 × 10.0 × 35.0 mm (Protected)',
    zSpan: 'z = 44.0 .. 79.0 mm',
    material: 'Al-Laminated LiPo + PCM',
    notes: 'Protected 35 mm pouch cell (~110-130 mAh) stacked inside the Delrin tray below the 0.35 mm G10 shield, >= 6 mm clear of the ANT1 RF zone.',
    shellClip: false,
    explode: [10, -8, 0],
  },
  battery_tray: {
    label: 'Delrin LiPo + PCB Tray',
    group: 'Unified PCB & 401035 LiPo',
    swatch: '#dcd5c3',
    dims: '13.90 OD U-Tray (36.0 mm)',
    zSpan: 'z = 44.0 .. 80.0 mm',
    material: 'Delrin (POM)',
    notes: 'Cradles the protected 401035 LiPo cell and G10 shield inside the 14.0 mm bore while top rails support the 50 mm PCB beneath J3 USB-C.',
    shellClip: true,
    explode: [10, -16, 0],
  },
};

// ---------------------------------------------------------------------------
// Three.js Scene Setup
// ---------------------------------------------------------------------------
const canvas = document.getElementById('viewport');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.98;
renderer.localClippingEnabled = true;

const scene = new THREE.Scene();
scene.background = new THREE.Color('#0b101b');

const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

const camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 0.2, 1000);
camera.position.set(16, 40, 144);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.07;
controls.target.set(0, 0, 0);

// Lights
const hemiLight = new THREE.HemisphereLight('#dce8ff', '#1e293b', 0.45);
scene.add(hemiLight);

const keyLight = new THREE.DirectionalLight('#ffffff', 1.15);
keyLight.position.set(60, 80, 90);
scene.add(keyLight);

const rimLight = new THREE.DirectionalLight('#7dd3fc', 0.70);
rimLight.position.set(-70, 30, -80);
scene.add(rimLight);

// Clipping Plane: cuts the front (+Z) half open toward the viewer (keeps gz <= 0)
const clipPlane = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0.0);

// Subtle grid floor below tube (tube radius = 8 mm -> floor at y = -16 mm)
const grid = new THREE.GridHelper(200, 20, 0x334155, 0x1e293b);
grid.position.y = -18;
scene.add(grid);

// Millimeter Z-Axis Ruler
const rulerGroup = createZRuler();
scene.add(rulerGroup);

function createZRuler() {
  const grp = new THREE.Group();
  const yBase = -14.5;
  const lineGeo = new THREE.BufferGeometry().setFromPoints([
    new THREE.Vector3(-22 - Z_CENTER, yBase, 0),
    new THREE.Vector3(110 - Z_CENTER, yBase, 0),
  ]);
  grp.add(new THREE.Line(lineGeo, new THREE.LineBasicMaterial({ color: 0x475569 })));

  const milestones = [
    { z: -14.5, label: '-14.5 Ball', dy: 0 },
    { z: 0, label: '0 B1', dy: -3.4 },
    { z: 17.25, label: '17.25 Coils', dy: 0 },
    { z: 31.5, label: '31.5 B2', dy: -3.4 },
    { z: 39, label: '39 Pin', dy: 0 },
    { z: 50, label: '50 LDC', dy: -3.4 },
    { z: 63, label: '63 USB-C', dy: 0 },
    { z: 76.65, label: '76.7 ESP32', dy: -3.4 },
    { z: 90.0, label: '90 ANT1/SW1', dy: 0 },
    { z: 102.8, label: '102.8 Ball', dy: -3.4 },
  ];

  for (const m of milestones) {
    const x = m.z - Z_CENTER;
    const tickGeo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(x, yBase - 1.5, 0),
      new THREE.Vector3(x, yBase + 2.0, 0),
    ]);
    grp.add(new THREE.Line(tickGeo, new THREE.LineBasicMaterial({ color: 0x64748b })));

    const sprite = makeTextSprite(m.label);
    sprite.position.set(x, yBase - 4.0 + m.dy, 0);
    grp.add(sprite);
  }
  return grp;
}

function makeTextSprite(text) {
  const c = document.createElement('canvas');
  c.width = 256;
  c.height = 64;
  const ctx = c.getContext('2d');
  ctx.font = '600 26px ui-monospace, Menlo, Consolas, monospace';
  ctx.fillStyle = '#94a3b8';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(text, 128, 32);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false });
  const spr = new THREE.Sprite(mat);
  spr.scale.set(16, 4, 1);
  return spr;
}

// ---------------------------------------------------------------------------
// Model Loading & State Management
// ---------------------------------------------------------------------------
const nodeMap = new Map(); // name -> { obj, spec, meshes, origMaterials }
let currentViewMode = 'half-cutaway';
let currentStroke = 0.0;
let currentExplode = 0.0;
let selectedName = null;
let playingSweep = false;
let sweepPhase = 0.0;

const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
let pointerDownPos = { x: 0, y: 0 };

function base64ToUint8Array(b64) {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes;
}

function triggerBlobDownload(bytes, filename, mime) {
  const blob = new Blob([bytes], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}

function buildFullAssemblyStlBytes() {
  const skip = new Set(['kapton_wrap', 'center_bond_ring', 'pcb_actual']);
  let totalTris = 0;
  const parts = [];
  for (const [name, entry] of nodeMap.entries()) {
    if (skip.has(name) || !entry.meshes.length || !entry.meshes[0].geometry) continue;
    const geo = entry.meshes[0].geometry;
    const pos = geo.getAttribute('position');
    const idx = geo.getIndex();
    const triCount = idx ? idx.count / 3 : pos.count / 3;
    totalTris += triCount;
    parts.push({ pos, idx, triCount });
  }

  const out = new ArrayBuffer(84 + totalTris * 50);
  const u8 = new Uint8Array(out);
  const header = 'LDC1612 Sensor CAD - full_assembly (units: mm)';
  for (let i = 0; i < 80; i++) {
    u8[i] = i < header.length ? header.charCodeAt(i) : 32;
  }
  const view = new DataView(out);
  view.setUint32(80, totalTris, true);

  let off = 84;
  for (const { pos, idx, triCount } of parts) {
    for (let t = 0; t < triCount; t++) {
      const i0 = idx ? idx.getX(t * 3) : t * 3;
      const i1 = idx ? idx.getX(t * 3 + 1) : t * 3 + 1;
      const i2 = idx ? idx.getX(t * 3 + 2) : t * 3 + 2;

      // Inverse of (x, y, z) -> (z - Z_CENTER, y, -x)
      const x0 = -pos.getZ(i0), y0 = pos.getY(i0), z0 = pos.getX(i0) + Z_CENTER;
      const x1 = -pos.getZ(i1), y1 = pos.getY(i1), z1 = pos.getX(i1) + Z_CENTER;
      const x2 = -pos.getZ(i2), y2 = pos.getY(i2), z2 = pos.getX(i2) + Z_CENTER;

      const ax = x1 - x0, ay = y1 - y0, az = z1 - z0;
      const bx = x2 - x0, by = y2 - y0, bz = z2 - z0;
      let nx = ay * bz - az * by;
      let ny = az * bx - ax * bz;
      let nz = ax * by - ay * bx;
      const mag = Math.hypot(nx, ny, nz) || 1.0;
      nx /= mag; ny /= mag; nz /= mag;

      view.setFloat32(off, nx, true);
      view.setFloat32(off + 4, ny, true);
      view.setFloat32(off + 8, nz, true);
      view.setFloat32(off + 12, x0, true);
      view.setFloat32(off + 16, y0, true);
      view.setFloat32(off + 20, z0, true);
      view.setFloat32(off + 24, x1, true);
      view.setFloat32(off + 28, y1, true);
      view.setFloat32(off + 32, z1, true);
      view.setFloat32(off + 36, x2, true);
      view.setFloat32(off + 40, y2, true);
      view.setFloat32(off + 44, z2, true);
      view.setUint16(off + 48, 0, true);
      off += 50;
    }
  }
  return u8;
}

function wireStandaloneDownloads(glbBytes, pcbGlbBytes) {
  document.querySelectorAll('.dl-link').forEach((link) => {
    const href = link.getAttribute('href') || '';
    const filename = href.split('/').pop();
    link.addEventListener('click', (e) => {
      e.preventDefault();
      if (filename === 'ldc1612_sensor_assembly.glb') {
        triggerBlobDownload(glbBytes, filename, 'model/gltf-binary');
      } else if (filename === 'ballbar_alt_pcb.glb' && pcbGlbBytes) {
        triggerBlobDownload(pcbGlbBytes, filename, 'model/gltf-binary');
      } else if (window.__EMBEDDED_STLS_B64__ && window.__EMBEDDED_STLS_B64__[filename]) {
        triggerBlobDownload(base64ToUint8Array(window.__EMBEDDED_STLS_B64__[filename]), filename, 'model/stl');
      } else if (filename === 'full_assembly.stl') {
        triggerBlobDownload(buildFullAssemblyStlBytes(), filename, 'model/stl');
      }
    });
  });
}

let assemblyLoaded = false;
let pcbLoaded = false;

function tryFinalizeScene() {
  if (!assemblyLoaded || !pcbLoaded) return;
  buildPartsTree();
  applyViewMode(currentViewMode);
  applyTransforms();
  updateTelemetry(0.0);
  selectPart('pcb_actual');

  document.getElementById('loading-overlay').classList.add('hidden');
}

function registerMeshMaterial(mesh, partName) {
  const mat = mesh.material.clone();
  mesh.material = mat;
  mesh.userData.partName = partName;
  mesh.userData.baseEmissive = mat.emissive ? mat.emissive.clone() : new THREE.Color(0x000000);
  mesh.userData.baseOpacity = mat.opacity;
  mesh.userData.baseTransparent = mat.transparent;
}

function onAssemblyLoaded(gltf) {
  const root = gltf.scene;
  scene.add(root);

  root.traverse((obj) => {
    if (!obj.isMesh) return;
    const nodeName = obj.name || (obj.parent ? obj.parent.name : '');
    const spec = PART_SPECS[nodeName];
    if (!spec) return;

    registerMeshMaterial(obj, nodeName);

    if (!nodeMap.has(nodeName)) {
      nodeMap.set(nodeName, {
        name: nodeName,
        obj,
        meshes: [obj],
        spec,
        basePos: obj.position.clone(),
        visible: true,
      });
    }
  });

  assemblyLoaded = true;
  tryFinalizeScene();
}

function onPcbLoaded(gltf) {
  const pcbGroup = new THREE.Group();
  pcbGroup.name = 'pcb_actual';
  pcbGroup.add(gltf.scene);
  pcbGroup.scale.set(1000, 1000, 1000);
  pcbGroup.position.set(PCB_Z0 - Z_CENTER - 100.0, PCB_Y0, -106.0);
  scene.add(pcbGroup);

  const meshes = [];
  pcbGroup.traverse((obj) => {
    if (!obj.isMesh) return;
    registerMeshMaterial(obj, 'pcb_actual');
    meshes.push(obj);
  });

  nodeMap.set('pcb_actual', {
    name: 'pcb_actual',
    obj: pcbGroup,
    meshes,
    spec: PART_SPECS.pcb_actual,
    basePos: pcbGroup.position.clone(),
    visible: true,
  });

  pcbLoaded = true;
  tryFinalizeScene();
}

function onGltfError(err) {
  console.error('Failed to load GLB:', err);
  document.getElementById('loading-text').textContent = 'Error loading 3D model. Check console.';
}

const loader = new GLTFLoader();
if (window.__EMBEDDED_GLB_B64__) {
  const glbBytes = base64ToUint8Array(window.__EMBEDDED_GLB_B64__);
  const pcbGlbBytes = window.__EMBEDDED_PCB_GLB_B64__ ? base64ToUint8Array(window.__EMBEDDED_PCB_GLB_B64__) : null;
  wireStandaloneDownloads(glbBytes, pcbGlbBytes);
  loader.parse(glbBytes.buffer, '', onAssemblyLoaded, onGltfError);
  if (pcbGlbBytes) {
    loader.parse(pcbGlbBytes.buffer, '', onPcbLoaded, onGltfError);
  } else {
    pcbLoaded = true;
  }
} else {
  loader.load('../models/ldc1612_sensor_assembly.glb', onAssemblyLoaded, undefined, onGltfError);
  loader.load('../models/ballbar_alt_pcb.glb', onPcbLoaded, undefined, onGltfError);
}

// ---------------------------------------------------------------------------
// View Modes (Full / Half Cutaway / Full Slice / X-Ray Tube)
// ---------------------------------------------------------------------------
function applyViewMode(mode) {
  currentViewMode = mode;
  document.querySelectorAll('#view-modes .btn').forEach((b) => {
    b.classList.toggle('active', b.dataset.mode === mode);
  });

  for (const [name, entry] of nodeMap.entries()) {
    const isShell = entry.spec.shellClip;
    for (const m of entry.meshes) {
      const mat = m.material;

      // Reset transparency defaults
      mat.opacity = m.userData.baseOpacity;
      mat.transparent = m.userData.baseTransparent;
      mat.depthWrite = !mat.transparent;

      if (mode === 'full') {
        mat.clippingPlanes = [];
        mat.side = THREE.FrontSide;
      } else if (mode === 'half-cutaway') {
        if (isShell) {
          mat.clippingPlanes = [clipPlane];
          mat.side = THREE.DoubleSide;
        } else {
          mat.clippingPlanes = [];
          mat.side = THREE.FrontSide;
        }
      } else if (mode === 'full-slice') {
        mat.clippingPlanes = [clipPlane];
        mat.side = THREE.DoubleSide;
      } else if (mode === 'xray') {
        mat.clippingPlanes = [];
        mat.side = THREE.FrontSide;
        if (
          name === 'cf_tube' ||
          name === 'rf_radome_sleeve' ||
          name === 'ferrite_shield' ||
          name === 'front_bushing' ||
          name === 'rear_bushing' ||
          name === 'battery_tray'
        ) {
          mat.transparent = true;
          mat.opacity = (name === 'cf_tube' || name === 'rf_radome_sleeve') ? 0.24 : 0.32;
          mat.depthWrite = false;
        }
      }
      mat.needsUpdate = true;
    }
  }
}

// ---------------------------------------------------------------------------
// Stroke + Explode Transform Updates
// ---------------------------------------------------------------------------
function applyTransforms() {
  const e = currentExplode / 100.0;
  for (const entry of nodeMap.values()) {
    const exp = entry.spec.explode || [0, 0, 0];
    const dxStroke = entry.spec.moving ? currentStroke : 0.0;
    entry.obj.position.set(
      entry.basePos.x + dxStroke + exp[0] * e,
      entry.basePos.y + exp[1] * e,
      entry.basePos.z + exp[2] * e
    );
  }
}

// ---------------------------------------------------------------------------
// LDC1612 Physics & Telemetry (8.5 mm coils, 54 turns, 12.0 mm Cu sleeve)
// ---------------------------------------------------------------------------
const L_EMPTY = 36.0; // uH
const FILL_K = 0.60;
const COIL_LEN = 8.5;
const C0_NF = 1.0;
const C1_NF = 2.2;

function calcSensorState(x) {
  const ov0 = 4.75 - x;
  const ov1 = 4.75 + x;
  const l0 = L_EMPTY * (1.0 - FILL_K * (ov0 / COIL_LEN));
  const l1 = L_EMPTY * (1.0 - FILL_K * (ov1 / COIL_LEN));
  const f0 = 1.0 / (2 * Math.PI * Math.sqrt(l0 * 1e-6 * C0_NF * 1e-9)) / 1e3;
  const f1 = 1.0 / (2 * Math.PI * Math.sqrt(l1 * 1e-6 * C1_NF * 1e-9)) / 1e3;
  return { ov0, ov1, l0, l1, f0, f1 };
}

const CENTER_STATE = calcSensorState(0.0);

function calcDiff(x) {
  const s = calcSensorState(x);
  const u0 = (CENTER_STATE.f0 * CENTER_STATE.f0) / (s.f0 * s.f0) - 1.0;
  const u1 = (CENTER_STATE.f1 * CENTER_STATE.f1) / (s.f1 * s.f1) - 1.0;
  return (u0 - u1) / (2.0 + u0 + u1);
}

function updateTelemetry(x) {
  const s = calcSensorState(x);
  const d = calcDiff(x);
  const dx = 0.001;
  const slope = Math.abs(calcDiff(x + dx) - calcDiff(x - dx)) / (2 * dx);
  const ppmPer01um = slope * 1e-4 * 1e6;

  document.getElementById('stroke-val').textContent = `${x >= 0 ? '+' : ''}${x.toFixed(2)} mm`;
  document.getElementById('ball-length-val').textContent = `${(NOMINAL_BALL_SPAN - x).toFixed(2)} mm`;
  document.getElementById('tel-f0').textContent = `${s.f0.toFixed(1)} kHz`;
  document.getElementById('tel-l0').textContent = `${s.l0.toFixed(1)} µH · Ov ${s.ov0.toFixed(2)} mm`;
  document.getElementById('tel-f1').textContent = `${s.f1.toFixed(1)} kHz`;
  document.getElementById('tel-l1').textContent = `${s.l1.toFixed(1)} µH · Ov ${s.ov1.toFixed(2)} mm`;
  document.getElementById('tel-du').textContent = `${d >= 0 ? '+' : ''}${d.toFixed(4)}`;
  document.getElementById('tel-sens').textContent = `${ppmPer01um.toFixed(1)} ppm / 0.1µm`;

  const statusEl = document.getElementById('stroke-status');
  if (Math.abs(x) >= 1.74) {
    statusEl.textContent = x > 0
      ? 'At +1.75 mm push-in hard stop (front O-ring engaged)'
      : 'At -1.75 mm pull-out hard stop (rear O-ring engaged)';
    statusEl.className = 'status-line warn';
  } else if (Math.abs(x) > 1.50) {
    statusEl.textContent = 'Overtravel cushion zone (±1.50 to ±1.75 mm)';
    statusEl.className = 'status-line warn';
  } else if (Math.abs(x) < 0.02) {
    statusEl.textContent = 'Centered · Within ±1.50 mm linear stroke';
    statusEl.className = 'status-line';
  } else {
    statusEl.textContent = 'Active ±1.50 mm linear measurement range';
    statusEl.className = 'status-line';
  }

  document.querySelectorAll('.snap-btn').forEach((btn) => {
    const v = parseFloat(btn.dataset.stroke);
    btn.classList.toggle('active', Math.abs(v - x) < 0.005);
  });
}

// ---------------------------------------------------------------------------
// Parts Tree & Selection Inspector
// ---------------------------------------------------------------------------
function buildPartsTree() {
  const container = document.getElementById('parts-tree');
  container.innerHTML = '';

  const groups = new Map();
  for (const [name, spec] of Object.entries(PART_SPECS)) {
    if (!nodeMap.has(name)) continue;
    if (!groups.has(spec.group)) groups.set(spec.group, []);
    groups.get(spec.group).push({ name, spec });
  }

  for (const [groupName, items] of groups.entries()) {
    const groupDiv = document.createElement('div');
    const title = document.createElement('div');
    title.className = 'tree-group-title';
    title.textContent = groupName;
    groupDiv.appendChild(title);

    for (const { name, spec } of items) {
      const row = document.createElement('div');
      row.className = 'tree-row';
      row.dataset.part = name;

      const sw = document.createElement('span');
      sw.className = 'swatch';
      sw.style.background = spec.swatch;

      const lbl = document.createElement('span');
      lbl.className = 'tree-label';
      lbl.textContent = spec.label;

      const eye = document.createElement('button');
      eye.className = 'eye-btn';
      eye.title = 'Toggle visibility';
      eye.textContent = '👁';
      eye.addEventListener('click', (ev) => {
        ev.stopPropagation();
        const entry = nodeMap.get(name);
        entry.visible = !entry.visible;
        entry.obj.visible = entry.visible;
        row.classList.toggle('hidden-part', !entry.visible);
      });

      row.append(sw, lbl, eye);
      row.addEventListener('click', () => selectPart(name));
      groupDiv.appendChild(row);
    }
    container.appendChild(groupDiv);
  }
}

function selectPart(name) {
  if (selectedName && nodeMap.has(selectedName)) {
    for (const prev of nodeMap.get(selectedName).meshes) {
      if (prev.material.emissive) {
        prev.material.emissive.copy(prev.userData.baseEmissive);
      }
    }
  }
  selectedName = name;

  document.querySelectorAll('.tree-row').forEach((r) => {
    r.classList.toggle('selected', r.dataset.part === name);
  });

  const entry = nodeMap.get(name);
  if (!entry) return;
  for (const m of entry.meshes) {
    if (m.material.emissive) {
      m.material.emissive.set('#1e40af');
    }
  }

  const s = entry.spec;
  document.getElementById('insp-name').textContent = s.label;
  document.getElementById('insp-meta').innerHTML = `
    <span class="meta-pill mono">${s.dims}</span>
    <span class="meta-pill mono">${s.zSpan}</span>
    <span class="meta-pill">${s.material}</span>
  `;
  document.getElementById('insp-notes').textContent = s.notes;
}

// ---------------------------------------------------------------------------
// Camera Presets (smooth lerp)
// ---------------------------------------------------------------------------
let camAnim = null;

function flyCamera(pos, target) {
  camAnim = {
    startPos: camera.position.clone(),
    endPos: new THREE.Vector3(...pos),
    startTarget: controls.target.clone(),
    endTarget: new THREE.Vector3(...target),
    t: 0,
  };
}

const CAM_PRESETS = {
  iso: { pos: [16, 40, 144], target: [0, 0, 0] },
  'front-cut': { pos: [0, 5, 152], target: [0, 0, 0] },
  top: { pos: [0, 152, 0.01], target: [0, 0, 0] },
  coils: { pos: [17.25 - Z_CENTER - 4, 14, 34], target: [17.25 - Z_CENTER, 0, 0] },
  stop: { pos: [39.0 - Z_CENTER - 4, 15, 28], target: [39.0 - Z_CENTER, 2, 0] },
  unified: { pos: [68.5 - Z_CENTER - 6, 22, 46], target: [68.5 - Z_CENTER, 0, 0] },
  esp32: { pos: [76.5 - Z_CENTER - 4, 24, 34], target: [76.5 - Z_CENTER, 2, 0] },
  reset: { pos: [16, 40, 144], target: [0, 0, 0] },
};

// ---------------------------------------------------------------------------
// UI Event Bindings
// ---------------------------------------------------------------------------
document.querySelectorAll('#view-modes .btn').forEach((btn) => {
  btn.addEventListener('click', () => applyViewMode(btn.dataset.mode));
});

document.querySelectorAll('#camera-presets .btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    const p = CAM_PRESETS[btn.dataset.cam];
    if (p) flyCamera(p.pos, p.target);
  });
});

document.getElementById('toggle-ruler').addEventListener('click', (e) => {
  rulerGroup.visible = !rulerGroup.visible;
  e.currentTarget.classList.toggle('active', rulerGroup.visible);
});

document.getElementById('show-all-btn').addEventListener('click', () => {
  for (const entry of nodeMap.values()) {
    entry.visible = true;
    entry.obj.visible = true;
  }
  document.querySelectorAll('.tree-row').forEach((r) => r.classList.remove('hidden-part'));
});

document.getElementById('collapse-left-btn').addEventListener('click', (e) => {
  const p = document.getElementById('panel-left');
  p.classList.toggle('collapsed');
  e.currentTarget.textContent = p.classList.contains('collapsed') ? '▶' : '◀';
});

document.getElementById('collapse-right-btn').addEventListener('click', (e) => {
  const p = document.getElementById('panel-right');
  p.classList.toggle('collapsed');
  e.currentTarget.textContent = p.classList.contains('collapsed') ? '◀' : '▶';
});

const strokeSlider = document.getElementById('stroke-slider');
strokeSlider.addEventListener('input', () => {
  playingSweep = false;
  document.getElementById('play-stroke-btn').textContent = '▶ Sweep';
  currentStroke = parseFloat(strokeSlider.value);
  applyTransforms();
  updateTelemetry(currentStroke);
});

document.querySelectorAll('.snap-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    playingSweep = false;
    document.getElementById('play-stroke-btn').textContent = '▶ Sweep';
    currentStroke = parseFloat(btn.dataset.stroke);
    strokeSlider.value = currentStroke.toFixed(2);
    applyTransforms();
    updateTelemetry(currentStroke);
  });
});

document.getElementById('play-stroke-btn').addEventListener('click', (e) => {
  playingSweep = !playingSweep;
  e.currentTarget.textContent = playingSweep ? '⏸ Pause' : '▶ Sweep';
});

const explodeSlider = document.getElementById('explode-slider');
explodeSlider.addEventListener('input', () => {
  currentExplode = parseFloat(explodeSlider.value);
  document.getElementById('explode-val').textContent = `${Math.round(currentExplode)}%`;
  applyTransforms();
});

// Raycast click to select part
renderer.domElement.addEventListener('pointerdown', (e) => {
  pointerDownPos = { x: e.clientX, y: e.clientY };
});

renderer.domElement.addEventListener('pointerup', (e) => {
  const dist = Math.hypot(e.clientX - pointerDownPos.x, e.clientY - pointerDownPos.y);
  if (dist > 5) return; // Ignore orbit drag

  pointer.x = (e.clientX / window.innerWidth) * 2 - 1;
  pointer.y = -(e.clientY / window.innerHeight) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);

  const visibleMeshes = [];
  for (const entry of nodeMap.values()) {
    if (entry.obj.visible) visibleMeshes.push(...entry.meshes);
  }
  const hits = raycaster.intersectObjects(visibleMeshes, false);
  if (hits.length > 0 && hits[0].object.userData.partName) {
    selectPart(hits[0].object.userData.partName);
  }
});

// Resize
window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// Animation Loop
let lastTime = performance.now();
function animate(now) {
  requestAnimationFrame(animate);
  const dt = Math.min(0.05, (now - lastTime) / 1000);
  lastTime = now;

  if (playingSweep) {
    sweepPhase += dt * 1.4;
    currentStroke = 1.50 * Math.sin(sweepPhase);
    strokeSlider.value = currentStroke.toFixed(2);
    applyTransforms();
    updateTelemetry(currentStroke);
  }

  if (camAnim) {
    camAnim.t = Math.min(1.0, camAnim.t + dt * 3.0);
    const ease = 1 - Math.pow(1 - camAnim.t, 3);
    camera.position.lerpVectors(camAnim.startPos, camAnim.endPos, ease);
    controls.target.lerpVectors(camAnim.startTarget, camAnim.endTarget, ease);
    if (camAnim.t >= 1.0) camAnim = null;
  }

  controls.update();
  renderer.render(scene, camera);
}

requestAnimationFrame(animate);
