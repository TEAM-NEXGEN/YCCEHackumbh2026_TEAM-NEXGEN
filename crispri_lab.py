import json
import re
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import anndata as ad
import numpy as np

print("Loading CRISPRi model...")

model = np.load("crispri_transfer_model.npz")

genes = model["genes"].tolist()
slope = model["slope"]
intercept = model["intercept"]
targets = model["testing_targets"].tolist()
target_set = set(targets)

files = list(Path("datasets").rglob("*.h5ad"))

kfile = next(f for f in files if "k562" in f.name.lower())
rfile = next(f for f in files if "rpe1" in f.name.lower())

gene_names = {}

def load_profiles(file):

    data = ad.read_h5ad(file)

    if "gene_name" in data.var.columns:
        gene_names.update(
            dict(zip(
                data.var_names,
                data.var["gene_name"].astype(str)
            ))
        )

    matrix = data[:, genes].X

    if hasattr(matrix, "toarray"):
        matrix = matrix.toarray()

    matrix = np.asarray(matrix, dtype=np.float32)

    controls = []
    groups = {}

    for i, name in enumerate(data.obs_names):

        if "non-targeting" in name.lower():
            controls.append(i)
            continue

        ids = set(re.findall(r"ENSG\d+", name))

        if len(ids) == 1:
            target = next(iter(ids))

            if target in target_set:
                groups.setdefault(target, []).append(i)

    if not controls:
        raise ValueError("Control records not found.")

    baseline = matrix[controls].mean(axis=0)

    return {
        target: matrix[rows].mean(axis=0) - baseline
        for target, rows in groups.items()
    }

source = load_profiles(kfile)
observed = load_profiles(rfile)

available = sorted(set(source).intersection(observed))

def simulate(target):

    if target not in source or target not in observed:
        raise ValueError("Target is not available.")

    prediction = source[target] * slope + intercept
    actual = observed[target]

    indices = np.argsort(-np.abs(prediction))[:12]

    results = []

    for i in indices:

        results.append({
            "gene": gene_names.get(genes[i], genes[i]),
            "id": genes[i],
            "before": 0.0,
            "predicted": float(prediction[i]),
            "observed": float(actual[i]),
            "source": float(source[target][i])
        })

    return {
        "target": gene_names.get(target, target),
        "rmse": float(
            np.sqrt(np.mean((prediction - actual) ** 2))
        ),
        "mae": float(
            np.mean(np.abs(prediction - actual))
        ),
        "genes": results
    }


def domino(target, threshold=0.05):

    if target not in source or target not in observed:
        raise ValueError("Target is not available.")

    prediction = source[target] * slope + intercept
    actual = observed[target]

    higher_idx = np.where(prediction > threshold)[0]
    lower_idx = np.where(prediction < -threshold)[0]
    unchanged_idx = np.where(np.abs(prediction) <= threshold)[0]

    higher_sorted = higher_idx[np.argsort(-prediction[higher_idx])][:8]
    lower_sorted = lower_idx[np.argsort(prediction[lower_idx])][:8]
    unchanged_sorted = unchanged_idx[np.argsort(np.abs(prediction[unchanged_idx]))][:6]

    def build_gene_entry(i, category):
        return {
            "gene": gene_names.get(genes[i], genes[i]),
            "id": genes[i],
            "before": 0.0,
            "predicted": float(prediction[i]),
            "observed": float(actual[i]),
            "source": float(source[target][i]),
            "category": category
        }

    higher_genes = [build_gene_entry(i, "higher") for i in higher_sorted]
    lower_genes = [build_gene_entry(i, "lower") for i in lower_sorted]
    unchanged_genes = [build_gene_entry(i, "unchanged") for i in unchanged_sorted]

    target_info = {
        "gene": gene_names.get(target, target),
        "id": target,
        "before": 0.0,
        "predicted": None,
        "observed": None,
        "source": None
    }
    if target in genes:
        t_idx = genes.index(target)
        target_info["predicted"] = float(prediction[t_idx])
        target_info["observed"] = float(actual[t_idx])
        target_info["source"] = float(source[target][t_idx])

    return {
        "target": target_info,
        "threshold": threshold,
        "rmse": float(np.sqrt(np.mean((prediction - actual) ** 2))),
        "mae": float(np.mean(np.abs(prediction - actual))),
        "counts": {
            "higher": int(len(higher_idx)),
            "lower": int(len(lower_idx)),
            "unchanged": int(len(unchanged_idx)),
            "total": int(len(genes))
        },
        "higher": higher_genes,
        "lower": lower_genes,
        "unchanged": unchanged_genes
    }


HTML = """
<!DOCTYPE html>
<html lang="en">

<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">

<title>CellVerse CRISPRi Lab</title>

<style>

:root {
    --teal: #A6DCD2;
    --lavender: #D6C6EB;
    --blue: #EFF5FC;
    --pink: #F3C3D6;
    --navy: #192D48;
}

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    background: var(--blue);
    color: var(--navy);
    font-family: Arial, sans-serif;
}

header {
    background: white;
    padding: 25px 6%;
    border-bottom: 1px solid #dce4ee;
}

header h1 {
    margin: 0;
}

main {
    max-width: 1200px;
    margin: auto;
    padding: 30px;
}

.panel {
    background: white;
    padding: 24px;
    border-radius: 18px;
    margin-bottom: 22px;
    box-shadow: 0 4px 18px #192d4809;
}

input, select {
    width: 100%;
    padding: 13px;
    margin: 9px 0;
    border: 1px solid #cad6e3;
    border-radius: 9px;
    color: var(--navy);
}

button {
    background: var(--navy);
    color: white;
    border: 0;
    padding: 14px 25px;
    border-radius: 10px;
    cursor: pointer;
    font-weight: bold;
}

button:disabled {
    opacity: 0.5;
    cursor: wait;
}

.cards {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 15px;
    margin-bottom: 22px;
}

.card {
    padding: 22px;
    border-radius: 16px;
    background: var(--teal);
}

.card:nth-child(2) {
    background: var(--lavender);
}

.card:nth-child(3) {
    background: var(--pink);
}

table {
    width: 100%;
    border-collapse: collapse;
}

td, th {
    padding: 12px;
    text-align: left;
    border-bottom: 1px solid #e5eaf0;
}

.track {
    height: 17px;
    background: #edf1f5;
    border-radius: 5px;
    position: relative;
    margin-top: 5px;
    min-width: 100px;
}

.track::after {
    content: "";
    position: absolute;
    left: 50%;
    top: 0;
    height: 100%;
    width: 1px;
    background: #8293a8;
}

.bar {
    position: absolute;
    height: 100%;
    border-radius: 4px;
    animation: appear 0.4s ease;
}

@keyframes appear {
    from { opacity: 0; }
    to { opacity: 1; }
}

.positive {
    color: #14785c;
    font-weight: bold;
}

.negative {
    color: #b63e60;
    font-weight: bold;
}

.note {
    color: #65768b;
    line-height: 1.6;
}

.table-wrap {
    overflow-x: auto;
}

/* Gene Domino Effect Section */
.domino-section {
    border: 2px solid var(--lavender);
    background: linear-gradient(180deg, #ffffff 0%, #f9fbff 100%);
}

.domino-header {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 16px;
}

.domino-badge {
    display: inline-block;
    padding: 6px 12px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: bold;
    background: var(--lavender);
    color: var(--navy);
}

.domino-grid {
    display: grid;
    grid-template-columns: 1.15fr 1fr;
    gap: 20px;
    margin-bottom: 20px;
}

@media (max-width: 900px) {
    .domino-grid {
        grid-template-columns: 1fr;
    }
}

.domino-box {
    background: var(--blue);
    border: 1px solid #dce4ee;
    border-radius: 16px;
    padding: 16px;
}

.domino-video-wrap {
    position: relative;
    border-radius: 12px;
    overflow: hidden;
    background: var(--navy);
}

.domino-video-wrap video {
    width: 100%;
    display: block;
    max-height: 320px;
    object-fit: contain;
    background: var(--navy);
}

.domino-controls {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    margin-top: 10px;
    padding: 10px 12px;
    background: white;
    border-radius: 12px;
    border: 1px solid #dce4ee;
}

.domino-btn {
    width: auto;
    padding: 7px 12px;
    border: none;
    border-radius: 8px;
    background: var(--teal);
    color: var(--navy);
    font-weight: bold;
    font-size: 13px;
    cursor: pointer;
}

.domino-btn:hover {
    filter: brightness(0.95);
}

.domino-btn.secondary {
    background: var(--lavender);
}

.domino-seek {
    flex: 1;
    min-width: 90px;
    padding: 0;
    accent-color: var(--navy);
}

.domino-speed {
    width: auto;
    padding: 6px 8px;
    border-radius: 8px;
    border: 1px solid #dce4ee;
    font-size: 12px;
    background: var(--blue);
    color: var(--navy);
}

.domino-time {
    font-size: 12px;
    color: #65768b;
    min-width: 72px;
    text-align: right;
}

.domino-video-error {
    display: none;
    padding: 14px;
    border-radius: 10px;
    background: var(--pink);
    color: var(--navy);
    font-size: 13px;
    margin-top: 10px;
}

.domino-network-svg {
    width: 100%;
    height: 340px;
    background: white;
    border-radius: 12px;
    border: 1px solid #dce4ee;
    display: block;
}

.domino-cat-cards {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    margin-bottom: 16px;
}

@media (max-width: 700px) {
    .domino-cat-cards {
        grid-template-columns: 1fr;
    }
}

.domino-cat-card {
    padding: 14px;
    border-radius: 14px;
    text-align: center;
    border: 1px solid #dce4ee;
}

.domino-cat-card.higher {
    background: #e6f7f4;
    border-color: var(--teal);
}

.domino-cat-card.lower {
    background: #fdf0f5;
    border-color: var(--pink);
}

.domino-cat-card.unchanged {
    background: #f3effa;
    border-color: var(--lavender);
}

.domino-cat-card h3 {
    margin: 4px 0 0;
    font-size: 24px;
}

.domino-tabs {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 12px;
}

.domino-tab {
    width: auto;
    padding: 7px 14px;
    border-radius: 999px;
    border: 1px solid #dce4ee;
    background: white;
    color: var(--navy);
    font-weight: bold;
    font-size: 13px;
    cursor: pointer;
}

.domino-tab.active {
    background: var(--navy);
    color: white;
    border-color: var(--navy);
}

.domino-gene-list {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 16px;
}

.domino-gene-pill {
    width: auto;
    padding: 7px 12px;
    border-radius: 10px;
    border: 1px solid #dce4ee;
    background: white;
    color: var(--navy);
    font-size: 13px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
}

.domino-gene-pill.selected {
    outline: 2px solid var(--navy);
    font-weight: bold;
}

.domino-dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    display: inline-block;
}

.domino-dot.higher { background: #136f63; }
.domino-dot.lower { background: #b63e60; }
.domino-dot.unchanged { background: #7b68a6; }

.domino-inspector {
    background: white;
    border: 1px solid #dce4ee;
    border-radius: 14px;
    padding: 16px;
}

.domino-bars {
    display: grid;
    gap: 10px;
    margin-top: 12px;
}

.domino-bar-row {
    display: grid;
    grid-template-columns: 120px 1fr 75px;
    align-items: center;
    gap: 10px;
    font-size: 13px;
}

.domino-bar-track {
    height: 12px;
    background: var(--blue);
    border-radius: 999px;
    overflow: hidden;
    position: relative;
}

.domino-bar-fill {
    height: 100%;
    border-radius: 999px;
    transition: width 0.25s ease;
}

</style>
</head>

<body>

<header>
    <h1>CellVerse</h1>
    <p>CRISPRi Gene Perturbation Lab</p>
</header>

<main>

<div class="panel">

<h2>Cross-cell expression prediction</h2>

<p>Predict RPE-1 responses using measured K-562
perturbation profiles and the trained regression model.</p>

<label>Search available test perturbations</label>

<input id="search" placeholder="Search gene name or ID">

<select id="target"></select>

<button id="run" disabled onclick="simulate()">
    Run CRISPRi Simulation
</button>

<p id="status">Loading available targets...</p>

</div>

<div class="cards">

    <div class="card">
        <p>Selected gene</p>
        <h2 id="selected">--</h2>
    </div>

    <div class="card">
        <p>Prediction RMSE</p>
        <h2 id="rmse">--</h2>
    </div>

    <div class="card">
        <p>Mean absolute error</p>
        <h2 id="mae">--</h2>
    </div>

</div>

<div class="panel">

<h2>Before and After Perturbation</h2>

<p class="note">
Zero is the control-centred reference.
Positive scores indicate higher relative expression.
Negative scores indicate lower relative expression.
Values are normalized scores, not percentages.
</p>

<div class="table-wrap">

<table>

<thead>
<tr>
    <th>Gene</th>
    <th>Before (control)</th>
    <th>Predicted RPE-1</th>
    <th>Observed RPE-1</th>
    <th>Predicted direction</th>
</tr>
</thead>

<tbody id="results"></tbody>

</table>

</div>

</div>

<div class="panel">
<h3>Model information</h3>
<p class="note">
The model predicts relative expression responses for
held-out matching perturbations using measured
K-562 inputs. Observed RPE-1 values are used for
evaluation, not as prediction inputs. The largest
predicted changes are displayed, not statistically
confirmed direct gene interactions.
</p>
</div>

<section class="panel domino-section" id="geneDominoSection">
    <div class="domino-header">
        <div>
            <h2 style="margin:0 0 4px;">Gene Domino Effect</h2>
            <p class="note" style="margin:0;">
                Explore how suppressing one target gene with CRISPRi cascades into higher, lower, and unchanged expression across other genes.
            </p>
        </div>
        <span class="domino-badge" id="dominoTargetBadge">Select a target &amp; run simulation</span>
    </div>

    <div class="domino-grid">
        <div class="domino-box">
            <h3 style="margin-top:0;">Educational Animation</h3>
            <div class="domino-video-wrap" id="dominoVideoWrap">
                <video id="dominoVideo" preload="metadata" playsinline>
                    <source src="/gene_impact_animation.mp4" type="video/mp4">
                    Your browser does not support HTML5 video.
                </video>
            </div>
            <div class="domino-controls">
                <button type="button" class="domino-btn" id="dominoPlayBtn">Play</button>
                <button type="button" class="domino-btn secondary" id="dominoReplayBtn">Replay</button>
                <input type="range" class="domino-seek" id="dominoSeek" min="0" max="100" value="0" step="0.1" aria-label="Video progress">
                <span class="domino-time" id="dominoTime">0:00 / 0:00</span>
                <select class="domino-speed" id="dominoSpeed" aria-label="Playback speed">
                    <option value="0.5">0.5x</option>
                    <option value="1" selected>1x</option>
                    <option value="1.5">1.5x</option>
                    <option value="2">2x</option>
                </select>
                <button type="button" class="domino-btn secondary" id="dominoFullscreenBtn">Fullscreen</button>
            </div>
            <div class="domino-video-error" id="dominoVideoError">
                Video file <code>gene_impact_animation.mp4</code> was not found in the server directory. Place <code>gene_impact_animation.mp4</code> next to <code>crispri_lab.py</code> and reload.
            </div>
        </div>

        <div class="domino-box">
            <h3 style="margin-top:0;">Gene Response Network</h3>
            <p class="note" style="margin:0 0 8px;font-size:13px;">
                Center: suppressed target gene. Outer nodes: top predicted responders. Click any node to inspect.
            </p>
            <svg class="domino-network-svg" id="dominoNetwork" viewBox="0 0 460 340" role="img" aria-label="Gene response network"></svg>
        </div>
    </div>

    <div class="domino-cat-cards">
        <div class="domino-cat-card higher">
            <span>Higher Expression (&gt; +0.05)</span>
            <h3 id="dominoHigherCount">--</h3>
        </div>
        <div class="domino-cat-card lower">
            <span>Lower Expression (&lt; -0.05)</span>
            <h3 id="dominoLowerCount">--</h3>
        </div>
        <div class="domino-cat-card unchanged">
            <span>Unchanged (|score| &le; 0.05)</span>
            <h3 id="dominoUnchangedCount">--</h3>
        </div>
    </div>

    <div class="domino-tabs" role="tablist">
        <button type="button" class="domino-tab active" data-cat="all">All Responders</button>
        <button type="button" class="domino-tab" data-cat="higher">Higher</button>
        <button type="button" class="domino-tab" data-cat="lower">Lower</button>
        <button type="button" class="domino-tab" data-cat="unchanged">Unchanged</button>
    </div>

    <div class="domino-gene-list" id="dominoGeneList">
        <span class="note">Run a CRISPRi simulation above to populate gene domino responses from the K-562 and RPE-1 datasets.</span>
    </div>

    <div class="domino-inspector" id="dominoInspector">
        <h3 style="margin:0 0 6px;">Interactive Gene Inspector</h3>
        <p class="note" style="margin:0;">Select any gene from the network or category list to compare its before-and-after expression.</p>
    </div>
</section>

</main>

<script>

let targets = [];

const select = document.getElementById("target");
const statusText = document.getElementById("status");
const run = document.getElementById("run");

function showTargets() {

    const query = document.getElementById("search")
        .value.toLowerCase();

    select.replaceChildren();

    for (const target of targets) {

        if (target.label.toLowerCase().includes(query)) {

            const option = document.createElement("option");
            option.value = target.id;
            option.textContent = target.label;
            select.appendChild(option);

        }

    }

    run.disabled = select.options.length === 0;

}

document.getElementById("search")
    .addEventListener("input", showTargets);

async function loadTargets() {

    try {

        const response = await fetch("/api/targets");

        if (!response.ok) throw new Error("Loading failed");

        targets = await response.json();

        showTargets();

        statusText.textContent =
            targets.length + " held-out perturbations available.";

    } catch (error) {

        statusText.textContent = error.message;

    }
}

function createBar(value, max, color) {

    const track = document.createElement("div");
    track.className = "track";

    const bar = document.createElement("div");
    bar.className = "bar";

    const width = Math.abs(value) / max * 50;

    bar.style.width = width + "%";
    bar.style.left = (value >= 0 ? 50 : 50 - width) + "%";
    bar.style.background = color;

    track.appendChild(bar);

    return track;
}

async function simulate() {

    run.disabled = true;
    statusText.textContent = "Running model prediction...";

    try {

        const target = select.value;

        const response = await fetch(
            "/api/simulate?target=" +
            encodeURIComponent(target)
        );

        const data = await response.json();

        if (!response.ok) throw new Error(data.error);

        document.getElementById("selected").textContent =
            data.target;

        document.getElementById("rmse").textContent =
            data.rmse.toFixed(4);

        document.getElementById("mae").textContent =
            data.mae.toFixed(4);

        const results = document.getElementById("results");

        results.replaceChildren();

        const max = Math.max(
            0.001,
            ...data.genes.map(g =>
                Math.max(
                    Math.abs(g.predicted),
                    Math.abs(g.observed)
                )
            )
        );

        data.genes.forEach(gene => {

            const row = document.createElement("tr");

            row.insertCell().textContent = gene.gene;
            row.insertCell().textContent = "0.000";

            const predicted = row.insertCell();
            predicted.textContent = gene.predicted.toFixed(3);

            predicted.appendChild(
                createBar(gene.predicted, max, "#A6DCD2")
            );

            const observed = row.insertCell();
            observed.textContent = gene.observed.toFixed(3);

            observed.appendChild(
                createBar(gene.observed, max, "#D6C6EB")
            );

            const direction = row.insertCell();

            direction.textContent =
                gene.predicted > 0 ? "Higher" :
                gene.predicted < 0 ? "Lower" :
                "Unchanged";

            direction.className =
                gene.predicted > 0 ? "positive" : "negative";

            results.appendChild(row);

        });

        statusText.textContent =
            "Prediction completed successfully.";

        await loadDomino(select.value);

    } catch (error) {

        statusText.textContent = error.message;

    } finally {

        run.disabled = select.options.length === 0;

    }
}

loadTargets();

// --- Gene Domino Effect: Video Player Controls ---
const dominoVideo = document.getElementById("dominoVideo");
const dominoPlayBtn = document.getElementById("dominoPlayBtn");
const dominoReplayBtn = document.getElementById("dominoReplayBtn");
const dominoSeek = document.getElementById("dominoSeek");
const dominoTime = document.getElementById("dominoTime");
const dominoSpeed = document.getElementById("dominoSpeed");
const dominoFullscreenBtn = document.getElementById("dominoFullscreenBtn");
const dominoVideoWrap = document.getElementById("dominoVideoWrap");
const dominoVideoError = document.getElementById("dominoVideoError");

function formatTime(sec) {
    if (!isFinite(sec)) return "0:00";
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return m + ":" + (s < 10 ? "0" + s : s);
}

dominoPlayBtn.addEventListener("click", () => {
    if (dominoVideo.paused) {
        dominoVideo.play().catch(() => {});
    } else {
        dominoVideo.pause();
    }
});

dominoVideo.addEventListener("play", () => {
    dominoPlayBtn.textContent = "Pause";
});

dominoVideo.addEventListener("pause", () => {
    dominoPlayBtn.textContent = "Play";
});

dominoVideo.addEventListener("ended", () => {
    dominoPlayBtn.textContent = "Play";
});

dominoReplayBtn.addEventListener("click", () => {
    dominoVideo.currentTime = 0;
    dominoVideo.play().catch(() => {});
});

dominoVideo.addEventListener("loadedmetadata", () => {
    dominoSeek.max = dominoVideo.duration || 100;
    dominoTime.textContent = "0:00 / " + formatTime(dominoVideo.duration);
});

dominoVideo.addEventListener("timeupdate", () => {
    if (dominoVideo.duration) {
        dominoSeek.value = dominoVideo.currentTime;
        dominoTime.textContent =
            formatTime(dominoVideo.currentTime) + " / " + formatTime(dominoVideo.duration);
    }
});

dominoSeek.addEventListener("input", () => {
    dominoVideo.currentTime = Number(dominoSeek.value);
});

dominoSpeed.addEventListener("change", () => {
    dominoVideo.playbackRate = Number(dominoSpeed.value);
});

dominoFullscreenBtn.addEventListener("click", () => {
    if (document.fullscreenElement) {
        document.exitFullscreen();
    } else if (dominoVideoWrap.requestFullscreen) {
        dominoVideoWrap.requestFullscreen();
    } else if (dominoVideo.requestFullscreen) {
        dominoVideo.requestFullscreen();
    }
});

dominoVideo.addEventListener("error", () => {
    dominoVideoError.style.display = "block";
});

// --- Gene Domino Effect: Data, Network & Inspector ---
let dominoData = null;
let activeDominoCategory = "all";
let selectedGeneId = null;

document.querySelectorAll(".domino-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
        document.querySelectorAll(".domino-tab").forEach((t) => t.classList.remove("active"));
        tab.classList.add("active");
        activeDominoCategory = tab.dataset.cat;
        renderDominoList();
    });
});

async function loadDomino(targetId) {
    try {
        const res = await fetch("/api/domino?target=" + encodeURIComponent(targetId));
        if (!res.ok) throw new Error("Failed to load domino data");
        dominoData = await res.json();

        document.getElementById("dominoTargetBadge").textContent =
            "Target Suppressed: " + dominoData.target.gene + " (" + dominoData.target.id + ")";

        document.getElementById("dominoHigherCount").textContent = dominoData.counts.higher;
        document.getElementById("dominoLowerCount").textContent = dominoData.counts.lower;
        document.getElementById("dominoUnchangedCount").textContent = dominoData.counts.unchanged;

        const allGenes = [
            ...dominoData.higher,
            ...dominoData.lower,
            ...dominoData.unchanged
        ];
        selectedGeneId = allGenes.length ? allGenes[0].id : null;

        renderDominoNetwork();
        renderDominoList();
        if (selectedGeneId) {
            const firstGene = allGenes.find((g) => g.id === selectedGeneId);
            if (firstGene) selectDominoGene(firstGene);
        }
    } catch (err) {
        document.getElementById("dominoGeneList").textContent = err.message;
    }
}

function getFilteredDominoGenes() {
    if (!dominoData) return [];
    if (activeDominoCategory === "higher") return dominoData.higher;
    if (activeDominoCategory === "lower") return dominoData.lower;
    if (activeDominoCategory === "unchanged") return dominoData.unchanged;
    return [...dominoData.higher, ...dominoData.lower, ...dominoData.unchanged];
}

function renderDominoList() {
    const container = document.getElementById("dominoGeneList");
    container.replaceChildren();
    const list = getFilteredDominoGenes();

    if (!list.length) {
        const msg = document.createElement("span");
        msg.className = "note";
        msg.textContent = "No genes in this category for the current target.";
        container.appendChild(msg);
        return;
    }

    list.forEach((g) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "domino-gene-pill" + (g.id === selectedGeneId ? " selected" : "");
        const dot = document.createElement("span");
        dot.className = "domino-dot " + g.category;
        const label = document.createElement("span");
        label.textContent = g.gene + " (" + g.predicted.toFixed(3) + ")";
        btn.appendChild(dot);
        btn.appendChild(label);
        btn.addEventListener("click", () => {
            selectedGeneId = g.id;
            renderDominoList();
            renderDominoNetwork();
            selectDominoGene(g);
        });
        container.appendChild(btn);
    });
}

function renderDominoNetwork() {
    const svg = document.getElementById("dominoNetwork");
    svg.replaceChildren();
    if (!dominoData) return;

    const ns = "http://www.w3.org/2000/svg";
    const cx = 230;
    const cy = 170;
    const nodes = [
        ...dominoData.higher.slice(0, 5),
        ...dominoData.lower.slice(0, 5),
        ...dominoData.unchanged.slice(0, 2)
    ];

    const colors = {
        higher: { fill: "#A6DCD2", stroke: "#136f63" },
        lower: { fill: "#F3C3D6", stroke: "#b63e60" },
        unchanged: { fill: "#D6C6EB", stroke: "#7b68a6" }
    };

    nodes.forEach((g, idx) => {
        const angle = (idx / nodes.length) * Math.PI * 2 - Math.PI / 2;
        const radius = 122;
        const nx = cx + Math.cos(angle) * radius;
        const ny = cy + Math.sin(angle) * radius;
        const palette = colors[g.category];

        const line = document.createElementNS(ns, "line");
        line.setAttribute("x1", cx);
        line.setAttribute("y1", cy);
        line.setAttribute("x2", nx);
        line.setAttribute("y2", ny);
        line.setAttribute("stroke", palette.stroke);
        line.setAttribute("stroke-opacity", "0.55");
        line.setAttribute("stroke-width", Math.max(1.5, Math.min(5, Math.abs(g.predicted) * 8)));
        svg.appendChild(line);

        const group = document.createElementNS(ns, "g");
        group.style.cursor = "pointer";
        group.addEventListener("click", () => {
            selectedGeneId = g.id;
            renderDominoList();
            renderDominoNetwork();
            selectDominoGene(g);
        });

        const circle = document.createElementNS(ns, "circle");
        circle.setAttribute("cx", nx);
        circle.setAttribute("cy", ny);
        circle.setAttribute("r", g.id === selectedGeneId ? 22 : 18);
        circle.setAttribute("fill", palette.fill);
        circle.setAttribute("stroke", g.id === selectedGeneId ? "#192D48" : palette.stroke);
        circle.setAttribute("stroke-width", g.id === selectedGeneId ? "3" : "1.5");
        group.appendChild(circle);

        const text = document.createElementNS(ns, "text");
        text.setAttribute("x", nx);
        text.setAttribute("y", ny + 4);
        text.setAttribute("text-anchor", "middle");
        text.setAttribute("font-size", "10");
        text.setAttribute("font-weight", "bold");
        text.setAttribute("fill", "#192D48");
        text.textContent = g.gene.slice(0, 8);
        group.appendChild(text);

        svg.appendChild(group);
    });

    const centerCircle = document.createElementNS(ns, "circle");
    centerCircle.setAttribute("cx", cx);
    centerCircle.setAttribute("cy", cy);
    centerCircle.setAttribute("r", 30);
    centerCircle.setAttribute("fill", "#192D48");
    svg.appendChild(centerCircle);

    const centerText = document.createElementNS(ns, "text");
    centerText.setAttribute("x", cx);
    centerText.setAttribute("y", cy + 4);
    centerText.setAttribute("text-anchor", "middle");
    centerText.setAttribute("font-size", "11");
    centerText.setAttribute("font-weight", "bold");
    centerText.setAttribute("fill", "#ffffff");
    centerText.textContent = dominoData.target.gene.slice(0, 9);
    svg.appendChild(centerText);
}

function selectDominoGene(g) {
    const inspector = document.getElementById("dominoInspector");
    const maxAbs = Math.max(0.2, Math.abs(g.predicted), Math.abs(g.observed), Math.abs(g.source));
    const predPct = Math.min(100, (Math.abs(g.predicted) / maxAbs) * 100);
    const obsPct = Math.min(100, (Math.abs(g.observed) / maxAbs) * 100);
    const srcPct = Math.min(100, (Math.abs(g.source) / maxAbs) * 100);

    const catLabel =
        g.category === "higher" ? "Higher Expression" :
        g.category === "lower" ? "Lower Expression" : "Unchanged Expression";

    const barColor =
        g.category === "higher" ? "#136f63" :
        g.category === "lower" ? "#b63e60" : "#7b68a6";

    inspector.innerHTML = `
        <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center;">
            <h3 style="margin:0;">${g.gene} <span style="font-weight:normal;color:#65768b;font-size:14px;">(${g.id})</span></h3>
            <span class="domino-badge">${catLabel}</span>
        </div>
        <p class="note" style="margin:6px 0 10px;font-size:13px;">
            Before perturbation (control-centred baseline): <strong>0.0000</strong> &middot;
            Prediction error |Predicted - Observed|: <strong>${Math.abs(g.predicted - g.observed).toFixed(4)}</strong>
        </p>
        <div class="domino-bars">
            <div class="domino-bar-row">
                <span>Before (Control)</span>
                <div class="domino-bar-track"><div class="domino-bar-fill" style="width:2%;background:#94a3b8;"></div></div>
                <strong>0.0000</strong>
            </div>
            <div class="domino-bar-row">
                <span>Predicted RPE-1</span>
                <div class="domino-bar-track"><div class="domino-bar-fill" style="width:${predPct}%;background:${barColor};"></div></div>
                <strong>${g.predicted.toFixed(4)}</strong>
            </div>
            <div class="domino-bar-row">
                <span>Observed RPE-1</span>
                <div class="domino-bar-track"><div class="domino-bar-fill" style="width:${obsPct}%;background:#192D48;"></div></div>
                <strong>${g.observed.toFixed(4)}</strong>
            </div>
            <div class="domino-bar-row">
                <span>K-562 Source</span>
                <div class="domino-bar-track"><div class="domino-bar-fill" style="width:${srcPct}%;background:#7b68a6;"></div></div>
                <strong>${g.source.toFixed(4)}</strong>
            </div>
        </div>
    `;
}

</script>

</body>
</html>
"""

class Handler(BaseHTTPRequestHandler):

    def send_data(self, data, content_type, status=200):

        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(data.encode("utf-8"))

    def do_GET(self):

        parsed = urlparse(self.path)

        if parsed.path == "/":

            self.send_data(HTML, "text/html; charset=utf-8")

        elif parsed.path == "/api/targets":

            data = [
                {
                    "id": target,
                    "label": gene_names.get(target, target)
                        + " (" + target + ")"
                }
                for target in available
            ]

            self.send_data(json.dumps(data), "application/json")

        elif parsed.path == "/api/simulate":

            try:

                target = parse_qs(parsed.query).get(
                    "target", [""]
                )[0]

                self.send_data(
                    json.dumps(simulate(target)),
                    "application/json"
                )

            except Exception as error:

                self.send_data(
                    json.dumps({"error": str(error)}),
                    "application/json",
                    400
                )

        elif parsed.path == "/api/domino":

            try:

                target = parse_qs(parsed.query).get(
                    "target", [""]
                )[0]

                self.send_data(
                    json.dumps(domino(target)),
                    "application/json"
                )

            except Exception as error:

                self.send_data(
                    json.dumps({"error": str(error)}),
                    "application/json",
                    400
                )

        elif parsed.path in ("/gene_impact_animation.mp4", "/static/gene_impact_animation.mp4"):

            video_path = Path("gene_impact_animation.mp4")
            if not video_path.exists():
                self.send_data("gene_impact_animation.mp4 not found", "text/plain", 404)
                return

            file_size = video_path.stat().st_size
            range_header = self.headers.get("Range")

            if range_header and range_header.startswith("bytes="):
                byte_range = range_header.replace("bytes=", "").split("-")
                start = int(byte_range[0]) if byte_range[0] else 0
                end = int(byte_range[1]) if len(byte_range) > 1 and byte_range[1] else file_size - 1
                end = min(end, file_size - 1)
                length = end - start + 1

                self.send_response(206)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
                self.send_header("Content-Length", str(length))
                self.end_headers()

                with video_path.open("rb") as f:
                    f.seek(start)
                    self.wfile.write(f.read(length))
            else:
                self.send_response(200)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(file_size))
                self.end_headers()

                with video_path.open("rb") as f:
                    self.wfile.write(f.read())

        else:

            self.send_data("Not found", "text/plain", 404)


print("CRISPRi Lab ready!")
print("Open http://127.0.0.1:8001")

ThreadingHTTPServer(
    ("127.0.0.1", 8001),
    Handler
).serve_forever()