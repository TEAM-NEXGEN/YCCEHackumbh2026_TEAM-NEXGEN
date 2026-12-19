+import * as THREE from 'https://esm.sh/three@0.170.0';
import { OrbitControls } from 'https://esm.sh/three@0.170.0/examples/jsm/controls/OrbitControls.js';
import { EffectComposer } from 'https://esm.sh/three@0.170.0/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'https://esm.sh/three@0.170.0/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'https://esm.sh/three@0.170.0/examples/jsm/postprocessing/UnrealBloomPass.js';

const ORGANELLES = {
  membrane: {
    name: 'Cell Membrane',
    role: 'Semi-Permeable Lipid Bilayer',
    description:
      'A glowing cyan-blue phospholipid bilayer that encloses the cell, regulates nutrient transport, ion exchange, and receives extracellular signals.'
  },
  cytoplasm: {
    name: 'Cytoplasm',
    role: 'Intracellular Cytosol Matrix',
    description:
      'A translucent blue gel-like medium suspending all organelles, supporting metabolic pathways, molecular transport, and cellular structure.'
  },
  nucleus: {
    name: 'Nucleus',
    role: 'Genetic Control Centre',
    description:
      'Houses chromosomal DNA inside a porous purple-blue nuclear envelope and coordinates gene transcription, replication, and cell growth.'
  },
  nucleolus: {
    name: 'Nucleolus',
    role: 'Ribosome Biogenesis Core',
    description:
      'A dense, glowing magenta-purple region inside the nucleus responsible for transcribing ribosomal RNA (rRNA) and assembling ribosome subunits.'
  },
  dna: {
    name: 'DNA Strands',
    role: 'Double-Helix Genome',
    description:
      'Dynamic chromatin and double-helix strands encoding genetic instructions for protein synthesis, cell cycle regulation, and oncogenic pathways.'
  },
  mitochondria: {
    name: 'Mitochondria',
    role: 'Bioenergetic Powerhouse',
    description:
      'Double-membraned organelles with folded orange-pink cristae that generate ATP via oxidative phosphorylation and regulate apoptosis.'
  },
  er: {
    name: 'Endoplasmic Reticulum',
    role: 'Protein & Lipid Synthesis',
    description:
      'A folded network surrounding the nucleus: Rough ER (studded with ribosomes) synthesizes proteins, while Smooth ER synthesizes lipids.'
  },
  ribosomes: {
    name: 'Ribosomes',
    role: 'Molecular Translation Units',
    description:
      'Tiny ribonucleoprotein particles bound to the Rough ER and free in the cytoplasm that translate mRNA into functional polypeptide chains.'
  },
  golgi: {
    name: 'Golgi Apparatus',
    role: 'Sorting & Packaging Hub',
    description:
      'Curved, stacked purple cisternae that modify, sort, and package proteins and lipids into secretory vesicles for targeted delivery.'
  },
  lysosomes: {
    name: 'Lysosomes & Vesicles',
    role: 'Intracellular Recycling & Transport',
    description:
      'Membrane-bound spheres containing hydrolytic enzymes that digest waste, damaged organelles, and transport cargo across the cell.'
  },
  centrosome: {
    name: 'Centrosome & Centrioles',
    role: 'Microtubule Organizing Centre',
    description:
      'Paired cylindrical centrioles with radiating cytoskeletal filaments that organize microtubules and direct chromosome segregation during division.'
  }
};

const ILLUSTRATIVE_GENES = [
  { id: 'TP53', level: 0.88, pos: [0.18, 0.25, 0.22], color: 0xa855f7 },
  { id: 'MYC', level: 0.64, pos: [-0.28, -0.12, 0.2], color: 0xc084fc },
  { id: 'ATP5A1', level: 0.92, pos: [1.75, 0.55, 0.7], color: 0xfb923c },
  { id: 'GAPDH', level: 0.76, pos: [-1.65, -0.55, 0.6], color: 0x38bdf8 },
  { id: 'HSPA1A', level: 0.52, pos: [0.95, -1.15, -0.75], color: 0x22d3ee }
];

export function initVirtualCell3D() {
  const container = document.getElementById('cell3d-canvas-wrap');
  if (!container) return;

  const labelsContainer = document.getElementById('cell3d-labels');
  const tooltip = document.getElementById('cell3d-tooltip');
  const btnPause = document.getElementById('btn-pause-3d');
  const btnReset = document.getElementById('btn-reset-3d');
  const btnCrossSection = document.getElementById('btn-cross-section');
  const btnGeneLayer = document.getElementById('btn-gene-layer');
  const btnLabels = document.getElementById('btn-labels-3d');
  const btnZoomIn = document.getElementById('btn-zoom-in');
  const btnZoomOut = document.getElementById('btn-zoom-out');
  const geneLegend = document.getElementById('gene-layer-legend');

  const width = container.clientWidth || 720;
  const height = container.clientHeight || 560;

  // Scene
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x030712);
  scene.fog = new THREE.FogExp2(0x030712, 0.025);

  // Camera
  const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);
  const defaultCamPos = new THREE.Vector3(0, 1.4, 9.2);
  camera.position.copy(defaultCamPos);

  // Renderer
  const renderer = new THREE.WebGLRenderer({
    antialias: true,
    powerPreference: 'high-performance'
  });
  renderer.setSize(width, height);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  renderer.localClippingEnabled = true;
  container.appendChild(renderer.domElement);

  // Post-processing (soft neon bloom)
  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  const bloomPass = new UnrealBloomPass(
    new THREE.Vector2(width, height),
    0.42,
    0.65,
    0.55
  );
  composer.addPass(bloomPass);

  // Controls
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.06;
  controls.enablePan = false;
  controls.minDistance = 4.0;
  controls.maxDistance = 15.0;

  // Lighting
  const hemiLight = new THREE.HemisphereLight(0x7dd3fc, 0x0f172a, 1.2);
  scene.add(hemiLight);

  const keyLight = new THREE.DirectionalLight(0xe0f2fe, 2.2);
  keyLight.position.set(6, 8, 7);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  scene.add(keyLight);

  const cyanRimLight = new THREE.PointLight(0x22d3ee, 3.2, 18);
  cyanRimLight.position.set(-5.5, 3.5, -4);
  scene.add(cyanRimLight);

  const purpleCoreLight = new THREE.PointLight(0xa855f7, 2.8, 10);
  purpleCoreLight.position.set(0, 0, 0.5);
  scene.add(purpleCoreLight);

  const warmFillLight = new THREE.PointLight(0xfb923c, 1.4, 14);
  warmFillLight.position.set(4.5, -3.5, 4);
  scene.add(warmFillLight);

  // Clipping plane for cross-section
  const clipPlane = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0.15);
  let crossSectionActive = false;

  // Root group for cell rotation & floating
  const cellGroup = new THREE.Group();
  scene.add(cellGroup);

  const interactiveMeshes = [];
  const organelleGroups = {};
  const labelAnchors = [];

  function registerInteractive(mesh, key) {
    mesh.userData.organelleKey = key;
    interactiveMeshes.push(mesh);
    if (!organelleGroups[key]) organelleGroups[key] = [];
    organelleGroups[key].push(mesh);
  }

  function addLabelAnchor(key, text, position) {
    const anchor = new THREE.Object3D();
    anchor.position.copy(position);
    cellGroup.add(anchor);

    const el = document.createElement('button');
    el.type = 'button';
    el.className = 'cell3d-label';
    el.textContent = text;
    el.addEventListener('click', (e) => {
      e.stopPropagation();
      selectOrganelle(key);
    });
    if (labelsContainer) labelsContainer.appendChild(el);

    labelAnchors.push({ key, anchor, el });
  }

  // 1. OUTER CELL MEMBRANE (Glowing Cyan-Blue + Fresnel Rim)
  const membraneGeo = new THREE.SphereGeometry(3.25, 72, 72);
  const membraneMat = new THREE.MeshPhysicalMaterial({
    color: 0x0ea5e9,
    emissive: 0x0284c7,
    emissiveIntensity: 0.22,
    transparent: true,
    opacity: 0.22,
    roughness: 0.18,
    metalness: 0.05,
    clearcoat: 1.0,
    clearcoatRoughness: 0.12,
    side: THREE.DoubleSide,
    depthWrite: false
  });
  const membraneMesh = new THREE.Mesh(membraneGeo, membraneMat);
  cellGroup.add(membraneMesh);
  registerInteractive(membraneMesh, 'membrane');

  // Fresnel Rim Glow Shader for outer membrane
  const fresnelGeo = new THREE.SphereGeometry(3.29, 64, 64);
  const fresnelMat = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uColor: { value: new THREE.Color(0x22d3ee) }
    },
    vertexShader: `
      varying vec3 vNormal;
      varying vec3 vViewDir;
      void main() {
        vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
        vNormal = normalize(normalMatrix * normal);
        vViewDir = normalize(-mvPosition.xyz);
        gl_Position = projectionMatrix * mvPosition;
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform vec3 uColor;
      varying vec3 vNormal;
      varying vec3 vViewDir;
      void main() {
        float fresnel = pow(1.0 - abs(dot(vNormal, vViewDir)), 2.8);
        float pulse = 0.82 + 0.18 * sin(uTime * 2.0);
        gl_FragColor = vec4(uColor, fresnel * 0.78 * pulse);
      }
    `,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.FrontSide
  });
  const fresnelMesh = new THREE.Mesh(fresnelGeo, fresnelMat);
  cellGroup.add(fresnelMesh);
  addLabelAnchor('membrane', 'Cell Membrane', new THREE.Vector3(2.55, 2.15, 0.4));

  // 2. CYTOPLASM VOLUME & FLOATING PARTICLES
  const cytoGeo = new THREE.SphereGeometry(3.12, 48, 48);
  const cytoMat = new THREE.MeshBasicMaterial({
    color: 0x0369a1,
    transparent: true,
    opacity: 0.1,
    depthWrite: false
  });
  const cytoMesh = new THREE.Mesh(cytoGeo, cytoMat);
  cellGroup.add(cytoMesh);
  registerInteractive(cytoMesh, 'cytoplasm');

  const particleCount = 180;
  const particlePositions = new Float32Array(particleCount * 3);
  const particleSpeeds = [];
  for (let i = 0; i < particleCount; i++) {
    const r = 1.25 + Math.random() * 1.75;
    const theta = Math.random() * Math.PI * 2;
    const phi = Math.acos(2 * Math.random() - 1);
    particlePositions[i * 3] = r * Math.sin(phi) * Math.cos(theta);
    particlePositions[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta);
    particlePositions[i * 3 + 2] = r * Math.cos(phi);
    particleSpeeds.push({
      x: (Math.random() - 0.5) * 0.004,
      y: (Math.random() - 0.5) * 0.004,
      z: (Math.random() - 0.5) * 0.004
    });
  }
  const particleGeo = new THREE.BufferGeometry();
  particleGeo.setAttribute('position', new THREE.BufferAttribute(particlePositions, 3));
  const particleMat = new THREE.PointsMaterial({
    color: 0x7dd3fc,
    size: 0.055,
    transparent: true,
    opacity: 0.75,
    blending: THREE.AdditiveBlending
  });
  const cytoParticles = new THREE.Points(particleGeo, particleMat);
  cellGroup.add(cytoParticles);

  // 3. CENTRAL NUCLEUS (Purple-Blue Envelope + Chromatin + Nucleolus)
  const nucleusGroup = new THREE.Group();
  cellGroup.add(nucleusGroup);

  const nucEnvGeo = new THREE.SphereGeometry(1.08, 48, 48);
  const nucEnvMat = new THREE.MeshPhysicalMaterial({
    color: 0x4f46e5,
    emissive: 0x5b21b6,
    emissiveIntensity: 0.45,
    transparent: true,
    opacity: 0.52,
    roughness: 0.25,
    clearcoat: 0.8,
    side: THREE.DoubleSide
  });
  const nucEnvMesh = new THREE.Mesh(nucEnvGeo, nucEnvMat);
  nucleusGroup.add(nucEnvMesh);
  registerInteractive(nucEnvMesh, 'nucleus');

  // Nuclear pores
  const poreGeo = new THREE.SphereGeometry(0.032, 8, 8);
  const poreMat = new THREE.MeshStandardMaterial({
    color: 0x38bdf8,
    emissive: 0x38bdf8,
    emissiveIntensity: 0.9
  });
  for (let i = 0; i < 36; i++) {
    const theta = Math.random() * Math.PI * 2;
    const phi = Math.acos(2 * Math.random() - 1);
    const pore = new THREE.Mesh(poreGeo, poreMat);
    pore.position.set(
      1.08 * Math.sin(phi) * Math.cos(theta),
      1.08 * Math.sin(phi) * Math.sin(theta),
      1.08 * Math.cos(phi)
    );
    nucleusGroup.add(pore);
  }
  addLabelAnchor('nucleus', 'Nucleus', new THREE.Vector3(0.0, 1.25, 0.2));

  // Nucleolus (bright glowing magenta-purple core)
  const nucleolusGeo = new THREE.SphereGeometry(0.38, 32, 32);
  const nucleolusMat = new THREE.MeshStandardMaterial({
    color: 0xd946ef,
    emissive: 0xc026d3,
    emissiveIntensity: 1.35,
    roughness: 0.2
  });
  const nucleolusMesh = new THREE.Mesh(nucleolusGeo, nucleolusMat);
  nucleusGroup.add(nucleolusMesh);
  registerInteractive(nucleolusMesh, 'nucleolus');
  addLabelAnchor('nucleolus', 'Nucleolus', new THREE.Vector3(0.0, 0.0, 0.45));

  // 4. MOVING DNA STRANDS (Double Helix inside Nucleus)
  const dnaGroup = new THREE.Group();
  nucleusGroup.add(dnaGroup);
  const dnaStrandMat1 = new THREE.MeshStandardMaterial({
    color: 0xc084fc,
    emissive: 0xa855f7,
    emissiveIntensity: 1.1
  });
  const dnaStrandMat2 = new THREE.MeshStandardMaterial({
    color: 0x38bdf8,
    emissive: 0x0284c7,
    emissiveIntensity: 0.9
  });
  const rungMat = new THREE.MeshStandardMaterial({
    color: 0xf0abfc,
    emissive: 0xe879f9,
    emissiveIntensity: 0.7
  });

  const helixPts = 22;
  for (let i = 0; i < helixPts; i++) {
    const t = (i / helixPts) * Math.PI * 3.2;
    const y = (i / helixPts - 0.5) * 1.35;
    const r = 0.22;

    const b1 = new THREE.Mesh(new THREE.SphereGeometry(0.036, 10, 10), dnaStrandMat1);
    b1.position.set(Math.cos(t) * r, y, Math.sin(t) * r);
    dnaGroup.add(b1);
    registerInteractive(b1, 'dna');

    const b2 = new THREE.Mesh(new THREE.SphereGeometry(0.036, 10, 10), dnaStrandMat2);
    b2.position.set(Math.cos(t + Math.PI) * r, y, Math.sin(t + Math.PI) * r);
    dnaGroup.add(b2);
    registerInteractive(b2, 'dna');

    if (i % 2 === 0) {
      const rungGeo = new THREE.CylinderGeometry(0.012, 0.012, r * 2, 6);
      const rung = new THREE.Mesh(rungGeo, rungMat);
      rung.position.set(0, y, 0);
      rung.rotation.z = Math.PI / 2;
      rung.rotation.y = -t;
      dnaGroup.add(rung);
    }
  }
  dnaGroup.rotation.z = 0.35;

  // 5. MITOCHONDRIA (Translucent Blue Outer + Orange-Pink Cristae)
  const mitoConfigs = [
    { pos: [-1.85, 1.55, 0.65], rot: [0.4, 0.3, -0.6] },
    { pos: [1.75, 1.65, 0.55], rot: [-0.3, 0.5, 0.5] },
    { pos: [-2.15, -0.45, 0.85], rot: [0.5, -0.2, 0.8] },
    { pos: [2.1, -0.85, 0.65], rot: [-0.4, 0.3, -0.7] },
    { pos: [-1.65, -1.75, 0.5], rot: [0.2, 0.6, 0.4] },
    { pos: [0.95, 1.85, -1.25], rot: [0.6, -0.4, 0.2] }
  ];

  const mitoList = [];
  const mitoOuterMat = new THREE.MeshPhysicalMaterial({
    color: 0x38bdf8,
    emissive: 0x0284c7,
    emissiveIntensity: 0.35,
    transparent: true,
    opacity: 0.42,
    roughness: 0.15,
    clearcoat: 1.0
  });
  const cristaeMat = new THREE.MeshStandardMaterial({
    color: 0xfb923c,
    emissive: 0xf43f5e,
    emissiveIntensity: 0.85,
    roughness: 0.3
  });

  mitoConfigs.forEach((cfg, idx) => {
    const mGroup = new THREE.Group();
    mGroup.position.set(...cfg.pos);
    mGroup.rotation.set(...cfg.rot);

    const outer = new THREE.Mesh(new THREE.CapsuleGeometry(0.26, 0.52, 12, 24), mitoOuterMat);
    mGroup.add(outer);
    registerInteractive(outer, 'mitochondria');

    // Inner orange-pink cristae folds
    for (let c = -3; c <= 3; c++) {
      const fold = new THREE.Mesh(
        new THREE.TorusGeometry(0.14, 0.032, 8, 18),
        cristaeMat
      );
      fold.position.y = c * 0.085;
      fold.rotation.x = Math.PI / 2 + (c % 2 === 0 ? 0.25 : -0.25);
      mGroup.add(fold);
      registerInteractive(fold, 'mitochondria');
    }

    cellGroup.add(mGroup);
    mitoList.push({ group: mGroup, basePos: new THREE.Vector3(...cfg.pos), phase: idx * 1.1 });
  });
  addLabelAnchor('mitochondria', 'Mitochondria', new THREE.Vector3(1.85, 1.85, 0.6));

  // 6. ENDOPLASMIC RETICULUM & RIBOSOMES
  const roughErMat = new THREE.MeshStandardMaterial({
    color: 0x3b82f6,
    emissive: 0x1d4ed8,
    emissiveIntensity: 0.45,
    roughness: 0.35
  });
  const smoothErMat = new THREE.MeshStandardMaterial({
    color: 0x06b6d4,
    emissive: 0x0891b2,
    emissiveIntensity: 0.4,
    roughness: 0.3
  });
  const riboMat = new THREE.MeshStandardMaterial({
    color: 0xc084fc,
    emissive: 0xa855f7,
    emissiveIntensity: 1.0
  });

  // Rough ER (left/top arcs around nucleus)
  for (let i = 0; i < 4; i++) {
    const radius = 1.32 + i * 0.16;
    const arc = new THREE.Mesh(
      new THREE.TorusGeometry(radius, 0.055, 12, 36, Math.PI * 1.15),
      roughErMat
    );
    arc.rotation.z = Math.PI * 0.45 + i * 0.08;
    arc.rotation.x = 0.25 * (i % 2 === 0 ? 1 : -1);
    cellGroup.add(arc);
    registerInteractive(arc, 'er');

    // Stud with ribosomes
    for (let r = 0; r < 9; r++) {
      const angle = arc.rotation.z + (r / 9) * Math.PI * 1.1;
      const ribo = new THREE.Mesh(new THREE.SphereGeometry(0.028, 8, 8), riboMat);
      ribo.position.set(
        Math.cos(angle) * (radius + 0.055),
        Math.sin(angle) * (radius + 0.055),
        (Math.random() - 0.5) * 0.18
      );
      cellGroup.add(ribo);
      registerInteractive(ribo, 'ribosomes');
    }
  }

  // Smooth ER (right side tubular arcs)
  for (let i = 0; i < 3; i++) {
    const radius = 1.35 + i * 0.18;
    const tube = new THREE.Mesh(
      new THREE.TorusGeometry(radius, 0.05, 10, 30, Math.PI * 0.75),
      smoothErMat
    );
    tube.rotation.z = -Math.PI * 0.4 + i * 0.1;
    tube.rotation.y = 0.3;
    cellGroup.add(tube);
    registerInteractive(tube, 'er');
  }
  addLabelAnchor('er', 'Endoplasmic Reticulum', new THREE.Vector3(-1.75, 0.85, 0.4));
  addLabelAnchor('ribosomes', 'Ribosomes', new THREE.Vector3(-1.55, -0.15, 0.55));

  // 7. GOLGI APPARATUS (Curved Purple Stacked Cisternae)
  const golgiGroup = new THREE.Group();
  golgiGroup.position.set(0.1, -1.85, 0.55);
  golgiGroup.rotation.x = 0.35;
  cellGroup.add(golgiGroup);

  const golgiMat = new THREE.MeshStandardMaterial({
    color: 0x8b5cf6,
    emissive: 0x6d28d9,
    emissiveIntensity: 0.55,
    roughness: 0.28
  });

  for (let i = 0; i < 5; i++) {
    const r = 0.42 + i * 0.11;
    const cisterna = new THREE.Mesh(
      new THREE.TorusGeometry(r, 0.048, 10, 28, Math.PI * 0.85),
      golgiMat
    );
    cisterna.rotation.z = Math.PI * 0.08;
    cisterna.position.y = -i * 0.06;
    golgiGroup.add(cisterna);
    registerInteractive(cisterna, 'golgi');
  }
  addLabelAnchor('golgi', 'Golgi Apparatus', new THREE.Vector3(0.15, -2.25, 0.7));

  // 8. LYSOSOMES & VESICLES
  const lysoPositions = [
    [0.2, 2.1, 0.8],
    [-0.95, -2.0, 0.7],
    [1.35, -1.65, 0.85],
    [2.35, 0.35, -0.5],
    [-2.45, 0.55, -0.4],
    [0.65, -2.15, -0.6]
  ];
  const lysoMat = new THREE.MeshStandardMaterial({
    color: 0xa855f7,
    emissive: 0x7e22ce,
    emissiveIntensity: 0.8,
    roughness: 0.2
  });
  lysoPositions.forEach((pos) => {
    const lyso = new THREE.Mesh(new THREE.SphereGeometry(0.13, 18, 18), lysoMat);
    lyso.position.set(...pos);
    cellGroup.add(lyso);
    registerInteractive(lyso, 'lysosomes');
  });
  addLabelAnchor('lysosomes', 'Lysosomes', new THREE.Vector3(1.45, -1.7, 0.95));

  // 9. CENTROSOMES & CENTRIOLES (with radiating filaments)
  const centroGroup = new THREE.Group();
  centroGroup.position.set(-1.35, 1.85, -0.5);
  cellGroup.add(centroGroup);

  const centroMat = new THREE.MeshStandardMaterial({
    color: 0x67e8f9,
    emissive: 0x06b6d4,
    emissiveIntensity: 0.9
  });
  const c1 = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.26, 12), centroMat);
  const c2 = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.26, 12), centroMat);
  c2.rotation.z = Math.PI / 2;
  c2.position.set(0.1, 0.05, 0);
  centroGroup.add(c1, c2);
  registerInteractive(c1, 'centrosome');
  registerInteractive(c2, 'centrosome');

  // Radiating microtubule lines
  const lineMat = new THREE.LineBasicMaterial({
    color: 0x38bdf8,
    transparent: true,
    opacity: 0.35
  });
  for (let i = 0; i < 16; i++) {
    const dir = new THREE.Vector3(
      Math.random() - 0.5,
      Math.random() - 0.5,
      Math.random() - 0.5
    ).normalize().multiplyScalar(0.85);
    const lGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 0, 0), dir]);
    centroGroup.add(new THREE.Line(lGeo, lineMat));
  }
  addLabelAnchor('centrosome', 'Centrosome', new THREE.Vector3(-1.35, 2.05, -0.4));

  // GENE EXPRESSION LAYER (Illustrative)
  const geneGroup = new THREE.Group();
  geneGroup.visible = false;
  cellGroup.add(geneGroup);
  ILLUSTRATIVE_GENES.forEach((g) => {
    const marker = new THREE.Mesh(
      new THREE.SphereGeometry(0.1 + g.level * 0.08, 16, 16),
      new THREE.MeshBasicMaterial({ color: g.color, transparent: true, opacity: 0.85 })
    );
    marker.position.set(...g.pos);
    geneGroup.add(marker);
  });

  // INTERACTION: Raycaster for Hover & Click Highlight
  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  let selectedKey = null;
  const originalEmissive = new Map();

  function selectOrganelle(key) {
    // Restore previous highlight
    if (selectedKey && organelleGroups[selectedKey]) {
      organelleGroups[selectedKey].forEach((m) => {
        if (m.material && m.material.emissive && originalEmissive.has(m)) {
          m.material.emissiveIntensity = originalEmissive.get(m);
        }
      });
    }

    selectedKey = key;
    const data = ORGANELLES[key];
    if (!data) return;

    // Highlight new selection
    if (organelleGroups[key]) {
      organelleGroups[key].forEach((m) => {
        if (m.material && m.material.emissive) {
          if (!originalEmissive.has(m)) {
            originalEmissive.set(m, m.material.emissiveIntensity ?? 0.3);
          }
          m.material.emissiveIntensity = 1.85;
        }
      });
    }

    // Update UI Info Panel
    const orgNameEl = document.getElementById('orgName');
    const orgInfoEl = document.getElementById('orgInfo');
    if (orgNameEl) orgNameEl.textContent = `${data.name} — ${data.role}`;
    if (orgInfoEl) orgInfoEl.textContent = data.description;

    // Highlight active label
    labelAnchors.forEach(({ key: k, el }) => {
      el.classList.toggle('active', k === key);
    });
  }

  renderer.domElement.addEventListener('pointermove', (e) => {
    const rect = renderer.domElement.getBoundingClientRect();
    pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointer, camera);

    const hits = raycaster.intersectObjects(interactiveMeshes, false);
    if (hits.length > 0 && tooltip) {
      const key = hits[0].object.userData.organelleKey;
      const info = ORGANELLES[key];
      if (info) {
        tooltip.hidden = false;
        tooltip.textContent = info.name;
        tooltip.style.left = `${e.clientX - rect.left}px`;
        tooltip.style.top = `${e.clientY - rect.top}px`;
        renderer.domElement.style.cursor = 'pointer';
        return;
      }
    }
    if (tooltip) tooltip.hidden = true;
    renderer.domElement.style.cursor = 'grab';
  });

  renderer.domElement.addEventListener('click', (e) => {
    const rect = renderer.domElement.getBoundingClientRect();
    pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointer, camera);
    const hits = raycaster.intersectObjects(interactiveMeshes, false);
    if (hits.length > 0) {
      selectOrganelle(hits[0].object.userData.organelleKey);
    }
  });

  // UI BUTTONS
  let isPaused = false;
  let showLabels = true;

  if (btnPause) {
    btnPause.addEventListener('click', () => {
      isPaused = !isPaused;
      btnPause.textContent = isPaused ? '▶ Resume' : '⏸ Pause';
      btnPause.classList.toggle('active', isPaused);
    });
  }

  if (btnReset) {
    btnReset.addEventListener('click', () => {
      camera.position.copy(defaultCamPos);
      controls.target.set(0, 0, 0);
      controls.update();
    });
  }

  if (btnCrossSection) {
    btnCrossSection.addEventListener('click', () => {
      crossSectionActive = !crossSectionActive;
      btnCrossSection.classList.toggle('active', crossSectionActive);
      const plane = crossSectionActive ? [clipPlane] : [];
      membraneMat.clippingPlanes = plane;
      nucEnvMat.clippingPlanes = plane;
    });
  }

  if (btnGeneLayer) {
    btnGeneLayer.addEventListener('click', () => {
      geneGroup.visible = !geneGroup.visible;
      if (geneLegend) geneLegend.hidden = !geneGroup.visible;
      btnGeneLayer.classList.toggle('active', geneGroup.visible);
    });
  }

  if (btnLabels) {
    btnLabels.addEventListener('click', () => {
      showLabels = !showLabels;
      btnLabels.classList.toggle('active', showLabels);
      if (labelsContainer) labelsContainer.style.display = showLabels ? 'block' : 'none';
    });
  }

  if (btnZoomIn) {
    btnZoomIn.addEventListener('click', () => {
      camera.position.multiplyScalar(0.85);
      controls.update();
    });
  }

  if (btnZoomOut) {
    btnZoomOut.addEventListener('click', () => {
      camera.position.multiplyScalar(1.18);
      controls.update();
    });
  }

  // Resize handler
  window.addEventListener('resize', () => {
    const w = container.clientWidth;
    const h = container.clientHeight;
    if (!w || !h) return;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
    composer.setSize(w, h);
  });

  // ANIMATION LOOP
  const clock = new THREE.Clock();
  const tempVec = new THREE.Vector3();

  function animate() {
    requestAnimationFrame(animate);
    const dt = clock.getDelta();
    const elapsed = clock.getElapsedTime();

    if (!isPaused) {
      // Slow cell rotation & gentle floating
      cellGroup.rotation.y += dt * 0.14;
      cellGroup.position.y = Math.sin(elapsed * 0.9) * 0.12;

      // Pulsating glowing membrane
      fresnelMat.uniforms.uTime.value = elapsed;

      // Subtle glowing nucleus animation & DNA rotation
      nucleolusMat.emissiveIntensity = 1.2 + Math.sin(elapsed * 2.2) * 0.25;
      dnaGroup.rotation.y += dt * 0.65;

      // Rotating & moving mitochondria
      mitoList.forEach((m) => {
        m.group.rotation.y += dt * 0.35;
        m.group.position.y = m.basePos.y + Math.sin(elapsed * 1.3 + m.phase) * 0.06;
      });

      // Floating cytoplasm particles
      const posAttr = particleGeo.attributes.position;
      for (let i = 0; i < particleCount; i++) {
        let px = posAttr.getX(i) + particleSpeeds[i].x;
        let py = posAttr.getY(i) + particleSpeeds[i].y;
        let pz = posAttr.getZ(i) + particleSpeeds[i].z;
        const dist = Math.sqrt(px * px + py * py + pz * pz);
        if (dist > 3.0 || dist < 1.15) {
          particleSpeeds[i].x *= -1;
          particleSpeeds[i].y *= -1;
          particleSpeeds[i].z *= -1;
        }
        posAttr.setXYZ(i, px, py, pz);
      }
      posAttr.needsUpdate = true;
    }

    // Update 2D projected organelle labels
    if (showLabels && labelsContainer) {
      const w = container.clientWidth;
      const h = container.clientHeight;
      labelAnchors.forEach(({ anchor, el }) => {
        anchor.getWorldPosition(tempVec);
        tempVec.project(camera);
        if (tempVec.z > 1) {
          el.style.opacity = '0';
          return;
        }
        const x = (tempVec.x * 0.5 + 0.5) * w;
        const y = (-tempVec.y * 0.5 + 0.5) * h;
        el.style.left = `${x}px`;
        el.style.top = `${y}px`;
        el.style.opacity = '1';
      });
    }

    controls.update();
    composer.render();
  }

  animate();
}

initVirtualCell3D();
