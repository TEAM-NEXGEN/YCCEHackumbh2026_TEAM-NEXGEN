import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

// Palette constants
const PALETTE = {
    bg: 0xF3F4F6,
    membrane: 0xC4B5FD,
    nucleus: 0x6D28D9,
    dna: 0x8B5CF6,
    mitochondria: 0xB8A9D6,
    er: 0xA78BFA,
    golgi: 0x9F7AEA,
    ribosome: 0xDDD6FE,
    cytoplasm: 0xEDE9FE,
    particleWhite: 0xFFFFFF,
    particleLavender: 0xC4B5FD
};

// Organelle metadata for hover/click inspection
const ORGANELLE_DATA = {
    membrane: {
        name: 'Cell Membrane',
        color: '#C4B5FD',
        description: 'Semi-permeable phospholipid bilayer regulating nutrient uptake, signaling, and cellular protection.',
        illustrativeExpression: '72% (Illustrative)'
    },
    nucleus: {
        name: 'Nucleus',
        color: '#6D28D9',
        description: 'Control center housing genomic DNA and coordinating transcription, replication, and cell division.',
        illustrativeExpression: '94% (Illustrative)'
    },
    dna: {
        name: 'DNA Double Helix',
        color: '#8B5CF6',
        description: 'Genetic blueprint encoding protein synthesis and regulatory RNA networks.',
        illustrativeExpression: '89% (Illustrative)'
    },
    mitochondria: {
        name: 'Mitochondria',
        color: '#B8A9D6',
        description: 'Bioenergetic powerhouses generating ATP through oxidative phosphorylation.',
        illustrativeExpression: '81% (Illustrative)'
    },
    er: {
        name: 'Endoplasmic Reticulum',
        color: '#A78BFA',
        description: 'Folded membrane network responsible for protein folding, modification, and lipid synthesis.',
        illustrativeExpression: '68% (Illustrative)'
    },
    golgi: {
        name: 'Golgi Apparatus',
        color: '#9F7AEA',
        description: 'Stacked cisternae that sort, package, and traffic proteins and lipids to their destinations.',
        illustrativeExpression: '64% (Illustrative)'
    },
    ribosome: {
        name: 'Ribosomes',
        color: '#DDD6FE',
        description: 'Macromolecular complexes translating mRNA transcripts into functional polypeptide chains.',
        illustrativeExpression: '77% (Illustrative)'
    },
    cytoplasm: {
        name: 'Cytoplasm',
        color: '#EDE9FE',
        description: 'Gel-like intracellular matrix suspending organelles and enabling metabolic transport.',
        illustrativeExpression: '55% (Illustrative)'
    }
};

// DOM Elements
const container = document.getElementById('cell-canvas-container');
const tooltip = document.getElementById('organelle-tooltip');
const infoPanel = document.getElementById('organelle-info-panel');
const infoTitle = document.getElementById('info-title');
const infoDesc = document.getElementById('info-desc');
const infoColorDot = document.getElementById('info-color-dot');
const infoCloseBtn = document.getElementById('info-close-btn');
const infoGeneMetric = document.getElementById('info-gene-metric');
const infoGeneValue = document.getElementById('info-gene-value');

const btnPlayPause = document.getElementById('btn-play-pause');
const btnReset = document.getElementById('btn-reset');
const btnViewMode = document.getElementById('btn-view-mode');
const btnGeneLayer = document.getElementById('btn-gene-layer');

// State
let isPaused = false;
let isCrossSection = false;
let isGeneLayerActive = false;
let entranceProgress = 0;
let hoveredObject = null;
let selectedOrganelleKey = null;
