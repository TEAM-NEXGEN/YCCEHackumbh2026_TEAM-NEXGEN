/* =========================
   GLOBAL VARIABLES
========================= */

const $ = id => document.getElementById(id);

let cells = [];
let notes = [];
let zoom = 1;
let phase = 0;
let simulationTimer = null;

let favourites = JSON.parse(
    localStorage.getItem("favourites") || "[]"
);

const categories = {
    cancer: "Cancerous Cell Line",
    normal: "Non-tumour-derived Model",
    transformed: "Transformed Cell Line"
};

const categoryColors = {
    cancer: "#A8DDD3",
    normal: "#D8C9F0",
    transformed: "#F5C6D6"
};


/* =========================
   SAFETY AND API FUNCTIONS
========================= */

function escapeHTML(value) {
    return String(value ?? "").replace(
        /[&<>"']/g,
        character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        })[character]
    );
}

async function api(url, options = {}) {

    const response = await fetch(url, options);
    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || "Request failed.");
    }

    return data;
}

async function loadData() {

    try {

        cells = await api("/api/cells");
        notes = await api("/api/notes");

        populateDropdowns();
        updateDashboard();
        displayCells();
        updateVirtualCell();
        compareCells();
        displayNotes();
        updateAnalytics();

    } catch (error) {

        showToast("Start the Python server using python app.py");
        console.error(error);

    }
}


/* =========================
   PAGE NAVIGATION
========================= */

function showPage(pageName) {

    document.querySelectorAll(".page").forEach(page => {
        page.classList.remove("active-page");
    });

    $(pageName).classList.add("active-page");

    document.querySelectorAll(".nav-btn").forEach(button => {

        button.classList.toggle(
            "active",
            button.dataset.page === pageName
        );

    });

    const pageTitles = {
        dashboard: "Dashboard",
        library: "Cell Library",
        explorer: "Virtual Cell Explorer",
        comparison: "Cell Comparison",
        simulation: "Simulation Lab",
        research: "Research Workspace",
        analytics: "Analytics & Reports",
        settings: "Settings",
        help: "Help Centre"
    };

    $("pageHeading").textContent = pageTitles[pageName];

    if (pageName !== "simulation") {
        stopSimulation();
    }

    if (pageName === "analytics") {
        updateAnalytics();
    }

    $("sidebar").classList.remove("open");

    window.scrollTo(0, 0);
}

document.querySelectorAll(".nav-btn").forEach(button => {

    button.addEventListener("click", () => {
        showPage(button.dataset.page);
    });

});

$("menuToggle").addEventListener("click", () => {

    $("sidebar").classList.toggle("open");

});


/* =========================
   CELL DATA HELPERS
========================= */

function findCell(id) {

    return cells.find(cell => cell.id === id);

}

function populateDropdowns() {

    const dropdowns = [
        "selectedCell",
        "compareA",
        "compareB",
        "researchCell"
    ];

    dropdowns.forEach(id => {

        $(id).innerHTML = cells.map(cell => `
            <option value="${escapeHTML(cell.id)}">
                ${escapeHTML(cell.name)}
            </option>
        `).join("");

    });

    $("selectedCell").value = "k562";
    $("compareA").value = "k562";
    $("compareB").value = "rpe1";

}


/* =========================
   CELL CARDS
========================= */

function createCellCard(cell) {

    let cellClass = "teal-cell";

    if (cell.category === "normal") {
        cellClass = "lavender-cell";
    }

    if (cell.category === "transformed") {
        cellClass = "pink-cell";
    }

    const saved = favourites.includes(cell.id);

    return `
        <article class="cell-card ${cell.category}">

            <div class="cell-image">

                <button class="favourite-btn"
                    onclick="toggleFavourite('${cell.id}')"
                    aria-label="Toggle favourite"
                    aria-pressed="${saved}">

                    ${saved ? "♥" : "♡"}

                </button>

                <div class="mini-cell ${cellClass}">
                    <div class="mini-nucleus"></div>
                </div>

            </div>

            <div class="cell-details">

                <span class="category">
                    ${categories[cell.category]}
                </span>

                <h2>${escapeHTML(cell.name)}</h2>

                <p>
                    <strong>Origin:</strong>
                    ${escapeHTML(cell.origin)}
                </p>

                <p>
                    ${escapeHTML(cell.description)}
                </p>

                <button onclick="exploreCell('${cell.id}')">
                    Explore Cell →
                </button>

            </div>

        </article>
    `;
}


/* =========================
   DASHBOARD
========================= */

function updateDashboard() {

    $("totalCells").textContent = cells.length;

    $("cancerCount").textContent = cells.filter(
        cell => cell.category === "cancer"
    ).length;

    $("normalCount").textContent = cells.filter(
        cell => cell.category !== "cancer"
    ).length;

    $("notesCount").textContent = notes.length;

    $("featuredCells").innerHTML = cells.filter(
        cell => cell.id === "k562" || cell.id === "rpe1"
    ).map(createCellCard).join("");

}


/* =========================
   SEARCH AND FILTERS
========================= */

function displayCells() {

    const search = $("cellSearch").value.toLowerCase();

    const category = $("cellFilter").value;

    const onlyFavourites = $("favoritesOnly").checked;

    const filtered = cells.filter(cell => {

        const matchesSearch = [
            cell.name,
            cell.origin,
            cell.description,
            cell.type
        ].join(" ").toLowerCase().includes(search);

        const matchesCategory =
            category === "all" ||
            cell.category === category;

        const matchesFavourite =
            !onlyFavourites ||
            favourites.includes(cell.id);

        return matchesSearch &&
               matchesCategory &&
               matchesFavourite;

    });

    $("cellLibrary").innerHTML =
        filtered.map(createCellCard).join("") ||
        "<p>No matching cells found.</p>";

}

$("cellSearch").addEventListener("input", displayCells);

$("cellFilter").addEventListener("change", displayCells);

$("favoritesOnly").addEventListener("change", displayCells);

$("globalSearch").addEventListener("input", event => {

    $("cellSearch").value = event.target.value;

    $("cellFilter").value = "all";

    $("favoritesOnly").checked = false;

    showPage("library");

    displayCells();

});


/* =========================
   FAVOURITES
========================= */

function toggleFavourite(id) {

    if (favourites.includes(id)) {

        favourites = favourites.filter(item => item !== id);

        showToast("Removed from favourites");

    } else {

        favourites.push(id);

        showToast("Added to favourites");

    }

    localStorage.setItem(
        "favourites",
        JSON.stringify(favourites)
    );

    displayCells();
    updateDashboard();

}


/* =========================
   VIRTUAL CELL EXPLORER
========================= */

function exploreCell(id) {

    $("selectedCell").value = id;

    updateVirtualCell();

    showPage("explorer");

}

function updateVirtualCell() {

    const cell = findCell($("selectedCell").value);

    if (!cell) return;

    $("modelTitle").textContent = cell.name + " Structure";

    $("virtualCell").classList.toggle(
        "normal-cell",
        cell.category === "normal"
    );

    $("virtualCell").classList.toggle(
        "transformed-cell",
        cell.category === "transformed"
    );

    $("modelInfo").innerHTML = `
        <p><strong>Name:</strong>
            ${escapeHTML(cell.name)}
        </p>

        <p><strong>Category:</strong>
            ${categories[cell.category]}
        </p>

        <p><strong>Origin:</strong>
            ${escapeHTML(cell.origin)}
        </p>

        <p><strong>Cell Type:</strong>
            ${escapeHTML(cell.type)}
        </p>

        <p><strong>Morphology:</strong>
            ${escapeHTML(cell.morphology)}
        </p>

        <p><strong>Growth Form:</strong>
            ${escapeHTML(cell.growth)}
        </p>

        <p>${escapeHTML(cell.description)}</p>

        <p><strong>Research Context:</strong>
            ${escapeHTML(cell.research)}
        </p>
    `;

    inspectOrganelle("nucleus");

}

$("selectedCell").addEventListener(
    "change",
    updateVirtualCell
);


/* =========================
   ORGANELLE INFORMATION
========================= */

const organelles = {

    nucleus: {
        name: "Nucleus",
        function:
            "Contains most of the cell's DNA and helps regulate cellular activities."
    },

    mitochondria: {
        name: "Mitochondria",
        function:
            "Help generate ATP, an important energy carrier used by cells."
    },

    golgi: {
        name: "Golgi Apparatus",
        function:
            "Modifies, sorts and packages proteins and lipids."
    },

    er: {
        name: "Endoplasmic Reticulum",
        function:
            "The rough ER supports protein production, while the smooth ER has roles in lipid production."
    },

    lysosome: {
        name: "Lysosome",
        function:
            "Breaks down and recycles cellular materials."
    },

    ribosome: {
        name: "Ribosome",
        function:
            "Produces proteins using information from messenger RNA."
    },

    membrane: {
        name: "Cell Membrane",
        function:
            "Protects the cell and selectively regulates movement of substances across the cell boundary."
    }

};

function inspectOrganelle(key) {

    const organelle = organelles[key];

    $("organelleInfo").innerHTML = `
        <h3>${organelle.name}</h3>
        <p>${organelle.function}</p>
    `;

}


/* =========================
   ZOOM AND ANIMATION
========================= */

function changeZoom(value) {

    zoom = Math.max(
        0.6,
        Math.min(1.4, zoom + value)
    );

    $("virtualCell").style.setProperty(
        "--zoom",
        zoom
    );

}

function resetZoom() {

    zoom = 1;

    $("virtualCell").style.setProperty(
        "--zoom",
        zoom
    );

}

function toggleAnimation() {

    $("virtualCell").classList.toggle("paused");

}


/* =========================
   CELL COMPARISON
========================= */

function compareCells() {

    const a = findCell($("compareA").value);
    const b = findCell($("compareB").value);

    if (!a || !b) return;

    $("compareInfoA").innerHTML = createCellCard(a);

    $("compareInfoB").innerHTML = createCellCard(b);

    const properties = [

        ["Category",
            categories[a.category],
            categories[b.category]],

        ["Tissue / Origin", a.origin, b.origin],

        ["Cell Type", a.type, b.type],

        ["Morphology", a.morphology, b.morphology],

        ["Growth Form", a.growth, b.growth],

        ["Research Context", a.research, b.research]

    ];

    $("comparisonTable").innerHTML = `

        <thead>
            <tr>
                <th>Characteristic</th>
                <th>${escapeHTML(a.name)}</th>
                <th>${escapeHTML(b.name)}</th>
            </tr>
        </thead>

        <tbody>
            ${properties.map(row => `
                <tr>
                    ${row.map(value =>
                        `<td>${escapeHTML(value)}</td>`
                    ).join("")}
                </tr>
            `).join("")}
        </tbody>

    `;

}

$("compareA").addEventListener("change", compareCells);

$("compareB").addEventListener("change", compareCells);


/* =========================
   CELL CYCLE SIMULATION
========================= */

const phases = [

    {
        name: "G1 Phase — Growth",
        description:
            "The cell grows and carries out its normal biological functions."
    },

    {
        name: "S Phase — DNA Synthesis",
        description:
            "The cell copies its DNA in preparation for division."
    },

    {
        name: "G2 Phase — Preparation",
        description:
            "The cell prepares for division and checks whether DNA replication is complete."
    },

    {
        name: "M Phase — Division",
        description:
            "Chromosomes are separated and the cell divides into two daughter cells."
    }

];

function setPhase(index) {

    phase = (index + phases.length) % phases.length;

    $("phaseTitle").textContent = phases[phase].name;

    $("phaseInfo").innerHTML = `
        <h3>${phases[phase].name}</h3>
        <p>${phases[phase].description}</p>
    `;

    $("progress").style.width =
        ((phase + 1) / phases.length * 100) + "%";

    let cellHTML = `
        <div class="mini-cell teal-cell">
            <div class="mini-nucleus"></div>
        </div>
    `;

    if (phase === 3) {

        $("simulationCells").innerHTML =
            cellHTML + cellHTML;

    } else {

        $("simulationCells").innerHTML = cellHTML;

        const simulatedCell =
            $("simulationCells").querySelector(".mini-cell");

        simulatedCell.style.width =
            (110 + phase * 15) + "px";

        simulatedCell.style.height =
            (110 + phase * 15) + "px";

    }

}

function startSimulation() {

    stopSimulation();

    const speed = Number($("simulationSpeed").value);

    simulationTimer = setInterval(() => {

        setPhase(phase + 1);

    }, speed);

}

function stopSimulation() {

    clearInterval(simulationTimer);

    simulationTimer = null;

}

function nextPhase() {

    stopSimulation();

    setPhase(phase + 1);

}

function previousPhase() {

    stopSimulation();

    setPhase(phase - 1);

}

function resetSimulation() {

    stopSimulation();

    setPhase(0);

}

$("simulationSpeed").addEventListener("change", () => {

    if (simulationTimer !== null) {
        startSimulation();
    }

});


/* =========================
   RESEARCH WORKSPACE
========================= */

$("researchForm").addEventListener(
    "submit",
    async event => {

        event.preventDefault();

        const newNote = {

            cell: $("researchCell").value,

            title: $("noteTitle").value.trim(),

            text: $("noteText").value.trim()

        };

        if (!newNote.title || !newNote.text) {

            showToast("Please fill all fields.");

            return;

        }

        try {

            await api("/api/notes", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(newNote)

            });

            notes = await api("/api/notes");

            $("noteTitle").value = "";
            $("noteText").value = "";

            displayNotes();
            updateDashboard();
            updateAnalytics();

            showToast("Observation saved successfully!");

        } catch (error) {

            showToast(error.message);

        }

    }
);

function displayNotes() {

    $("savedNotes").innerHTML = notes.map(note => {

        const model = findCell(note.cell);

        return `
            <div class="note-card">

                <h3>${escapeHTML(note.title)}</h3>

                <p>
                    <strong>Cell:</strong>
                    ${escapeHTML(model?.name || note.cell)}
                </p>

                <p>${escapeHTML(note.text)}</p>

                <p class="small-text">
                    ${escapeHTML(
                        new Date(note.date).toLocaleString()
                    )}
                </p>

                <button class="delete-btn"
                    onclick="deleteNote(${Number(note.id)})">

                    Delete

                </button>

            </div>
        `;

    }).join("") || "<p>No observations saved yet.</p>";

}

async function deleteNote(id) {

    if (!confirm("Delete this observation?")) return;

    try {

        await api("/api/notes/" + id, {
            method: "DELETE"
        });

        notes = await api("/api/notes");

        displayNotes();
        updateDashboard();
        updateAnalytics();

        showToast("Observation deleted.");

    } catch (error) {

        showToast(error.message);

    }
}


/* =========================
   ANALYTICS
========================= */

function createBar(label, value, total, color) {

    const percentage = total > 0
        ? Math.min(100, value / total * 100)
        : 0;

    return `
        <div class="chart-row">

            <div class="chart-label">
                <span>${escapeHTML(label)}</span>
                <strong>${value}</strong>
            </div>

            <div class="chart-track">

                <div class="chart-fill"
                    style="
                        width: ${percentage}%;
                        background: ${color};
                    ">
                </div>

            </div>

        </div>
    `;

}

function updateAnalytics() {

    const cancer = cells.filter(
        cell => cell.category === "cancer"
    ).length;

    const normal = cells.filter(
        cell => cell.category === "normal"
    ).length;

    const transformed = cells.filter(
        cell => cell.category === "transformed"
    ).length;

    $("analyticsChart").innerHTML =

        createBar(
            "Cancerous Cells",
            cancer,
            cells.length,
            "#A8DDD3"
        ) +

        createBar(
            "Non-tumour-derived Models",
            normal,
            cells.length,
            "#D8C9F0"
        ) +

        createBar(
            "Transformed Cells",
            transformed,
            cells.length,
            "#F5C6D6"
        );

    $("activityChart").innerHTML = cells.map(cell => {

        const count = notes.filter(
            note => note.cell === cell.id
        ).length;

        return count > 0
            ? createBar(
                cell.name,
                count,
                notes.length,
                categoryColors[cell.category]
            )
            : "";

    }).join("") || "<p>No research activity recorded.</p>";

}


/* =========================
   DOWNLOAD REPORTS
========================= */

function downloadFile(filename, content, type) {

    const blob = new Blob([content], {type: type});

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;

    link.download = filename;

    document.body.appendChild(link);

    link.click();

    link.remove();

    setTimeout(() => URL.revokeObjectURL(url), 1000);

    showToast("Download prepared.");

}

function downloadReport() {

    const report = [

        "CELLVERSE - RESEARCH OBSERVATIONS",

        "Generated: " + new Date().toLocaleString(),

        "Educational prototype only.",

        "",

        ...notes.map(note =>

            "Cell: " +
            (findCell(note.cell)?.name || note.cell) +
            "\nTitle: " + note.title +
            "\nObservation: " + note.text +
            "\nDate: " + note.date +
            "\n------------------------------\n"

        )

    ].join("\n");

    downloadFile(
        "CellVerse-Research-Report.txt",
        report,
        "text/plain"
    );

}

function exportCells() {

    downloadFile(

        "CellVerse-Cell-Data.json",

        JSON.stringify(cells, null, 2),

        "application/json"

    );

}


/* =========================
   THEME SETTINGS
========================= */

function applyTheme(isDark) {

    document.body.classList.toggle(
        "dark-mode",
        isDark
    );

    $("darkMode").checked = isDark;

    $("themeToggle").textContent =
        isDark ? "☀" : "☾";

    localStorage.setItem(
        "darkMode",
        String(isDark)
    );

}

$("themeToggle").addEventListener("click", () => {

    applyTheme(
        !document.body.classList.contains("dark-mode")
    );

});

$("darkMode").addEventListener("change", event => {

    applyTheme(event.target.checked);

});

function applyAnimations(enabled) {

    document.body.classList.toggle(
        "no-animation",
        !enabled
    );

    $("animationSetting").checked = enabled;

    localStorage.setItem(
        "animations",
        String(enabled)
    );

}

$("animationSetting").addEventListener(
    "change",
    event => {

        applyAnimations(event.target.checked);

    }
);

function applyFontSize(size) {

    document.documentElement.style.fontSize =
        size + "px";

    $("fontSize").value = size;

    localStorage.setItem("fontSize", size);

}

$("fontSize").addEventListener("change", event => {

    applyFontSize(event.target.value);

});

function resetSettings() {

    applyTheme(false);

    applyAnimations(true);

    applyFontSize("16");

    showToast("Default settings restored.");

}


/* =========================
   NOTIFICATIONS
========================= */

let toastTimer;

function showToast(message) {

    $("toast").textContent = message;

    $("toast").style.display = "block";

    clearTimeout(toastTimer);

    toastTimer = setTimeout(() => {

        $("toast").style.display = "none";

    }, 3000);

}


/* =========================
   WEBSITE INITIALISATION
========================= */

document.addEventListener("DOMContentLoaded", () => {

    applyTheme(
        localStorage.getItem("darkMode") === "true"
    );

    applyAnimations(
        localStorage.getItem("animations") !== "false"
    );

    applyFontSize(
        localStorage.getItem("fontSize") || "16"
    );

    setPhase(0);

    loadData();

});
/* AI/ML LAB INTEGRATION */

let cvMLData = null;

function cvMLPercent(value) {
    return (Number(value) * 100).toFixed(2) + "%";
}

function cvMLEscape(value) {
    return String(value ?? "").replace(
        /[&<>"']/g,
        character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        })[character]
    );
}


async function cvLoadML() {

    document.getElementById("mlStatus").textContent =
        "Loading trained model results...";

    try {

        const response = await fetch("/api/ml/dashboard");

        const data = await response.json();

        if (!response.ok) {

            throw new Error(
                data.error || "Unable to load results"
            );

        }

        cvMLData = data;

        const metrics = data.metrics;


        /* Model evaluation cards */

        document.getElementById("mlStats").innerHTML = `

            <div class="cv-ml-card">

                <h3>Test Accuracy</h3>

                <h1>
                    ${cvMLPercent(metrics.test_accuracy)}
                </h1>

            </div>

            <div class="cv-ml-card">

                <h3>Balanced Accuracy</h3>

                <h1>
                    ${cvMLPercent(
                        metrics.test_balanced_accuracy
                    )}
                </h1>

            </div>

            <div class="cv-ml-card">

                <h3>Macro F1-Score</h3>

                <h1>
                    ${Number(
                        metrics.test_macro_f1
                    ).toFixed(3)}
                </h1>

            </div>

        `;


        /* Dataset information */

        document.getElementById(
            "mlDatasetInfo"
        ).innerHTML = `

            <p><b>Algorithm:</b>
                Logistic Regression
            </p>

            <p><b>Total Expression Records:</b>
                ${metrics.records}
            </p>

            <p><b>Shared Features:</b>
                ${metrics.shared_features}
            </p>

            <p><b>Features Used:</b>
                ${metrics.features_used}
            </p>

            <p><b>Training Records:</b>
                ${metrics.train_records}
            </p>

            <p><b>Validation Records:</b>
                ${metrics.validation_records}
            </p>

            <p><b>Testing Records:</b>
                ${metrics.test_records}
            </p>

        `;


        /* Sample prediction dropdown */

        document.getElementById(
            "mlSample"
        ).innerHTML = data.samples.map(

            (sample, index) => `

                <option value="${index}">

                    ${cvMLEscape(sample.record)}

                </option>

            `

        ).join("");


        /* Active learning charts */

        document.getElementById(
            "mlActiveChart"
        ).innerHTML = metrics.active_learning.map(

            round => `

                <div class="cv-ml-round">

                    <h3>Round ${round.round}</h3>

                    <p>
                        Labelled records:
                        ${round.labeled_records}
                    </p>

                    <b>
                        Active Learning:
                        ${cvMLPercent(
                            round.active_validation_balanced_accuracy
                        )}
                    </b>

                    <div class="cv-ml-track">

                        <div class="cv-ml-bar active"
                             style="width:${
                                round.active_validation_balanced_accuracy * 100
                             }%">
                        </div>

                    </div>

                    <b>
                        Random Sampling:
                        ${cvMLPercent(
                            round.random_validation_balanced_accuracy
                        )}
                    </b>

                    <div class="cv-ml-track">

                        <div class="cv-ml-bar random"
                             style="width:${
                                round.random_validation_balanced_accuracy * 100
                             }%">
                        </div>

                    </div>

                </div>

            `

        ).join("");


        /* Confusion matrix */

        const labels = metrics.confusion_labels;

        document.getElementById("mlConfusion").innerHTML = `

            <thead>

                <tr>

                    <th>Actual / Predicted</th>

                    ${labels.map(label => `

                        <th>${cvMLEscape(label)}</th>

                    `).join("")}

                </tr>

            </thead>

            <tbody>

                ${metrics.confusion_matrix.map(

                    (row, index) => `

                        <tr>

                            <th>
                                ${cvMLEscape(labels[index])}
                            </th>

                            ${row.map(value => `

                                <td>${value}</td>

                            `).join("")}

                        </tr>

                    `

                ).join("")}

            </tbody>

        `;


        document.getElementById(
            "mlLimitations"
        ).textContent = metrics.limitation;


        document.getElementById(
            "mlStatus"
        ).textContent = "Saved model results loaded successfully.";

        cvShowPrediction();

    } catch (error) {

        document.getElementById(
            "mlStatus"
        ).textContent = error.message;

    }

}


/* Display saved sample prediction */

function cvShowPrediction() {

    if (!cvMLData) return;

    const index = Number(

        document.getElementById("mlSample").value

    );

    const sample = cvMLData.samples[index];

    if (!sample) return;

    document.getElementById("mlPrediction").innerHTML = `

        <div class="cv-ml-result">

            <h2>
                Predicted Source:
                ${cvMLEscape(sample.predicted_source)}
            </h2>

            <p>

                <b>Actual Source:</b>

                ${cvMLEscape(sample.known_source)}

            </p>

            ${Object.entries(sample.model_scores).map(

                ([label, score]) => `

                    <p>

                        <b>${cvMLEscape(label)}:</b>

                        ${cvMLPercent(score)}

                    </p>

                `

            ).join("")}

            <p class="small-text">

                Scores are model estimates, not
                validated clinical probabilities.

            </p>

        </div>

    `;

}


/* Connect the new page to existing website navigation */

const cvPreviousShowPage = showPage;

showPage = function(pageName) {

    cvPreviousShowPage(pageName);

    if (pageName === "mlLab") {

        document.getElementById(
            "pageHeading"
        ).textContent = "AI/ML Prediction Lab";

        cvLoadML();

    }

};
const cvFooter = document.querySelector("footer");

if (cvFooter) {
    cvFooter.parentElement.appendChild(cvFooter);
}


// --- Gene Knockdown Animation Slide Controls ---
(function initGeneAnimationSlide() {
    const video = document.getElementById("geneAnimVideo");
    const videoBox = document.getElementById("geneAnimVideoBox");
    const playBtn = document.getElementById("geneAnimPlayBtn");
    const pauseBtn = document.getElementById("geneAnimPauseBtn");
    const replayBtn = document.getElementById("geneAnimReplayBtn");
    const fullscreenBtn = document.getElementById("geneAnimFullscreenBtn");
    const prevBtn = document.getElementById("geneAnimPrevBtn");
    const nextBtn = document.getElementById("geneAnimNextBtn");

    if (!video) return;

    if (playBtn) {
        playBtn.addEventListener("click", () => {
            video.play().catch(() => {});
        });
    }

    if (pauseBtn) {
        pauseBtn.addEventListener("click", () => {
            video.pause();
        });
    }

    if (replayBtn) {
        replayBtn.addEventListener("click", () => {
            video.currentTime = 0;
            video.play().catch(() => {});
        });
    }

    if (fullscreenBtn) {
        fullscreenBtn.addEventListener("click", () => {
            if (document.fullscreenElement) {
                document.exitFullscreen();
            } else if (videoBox && videoBox.requestFullscreen) {
                videoBox.requestFullscreen();
            } else if (video.requestFullscreen) {
                video.requestFullscreen();
            }
        });
    }

    if (prevBtn) {
        prevBtn.addEventListener("click", () => {
            if (typeof showPage === "function") showPage("mlLab");
        });
    }

    if (nextBtn) {
        nextBtn.addEventListener("click", () => {
            if (typeof showPage === "function") showPage("settings");
        });
    }
})();



/* ===== ML DASHBOARD RESTORE ===== */

cvLoadML = async function () {

    const status = document.getElementById("mlStatus");

    status.textContent = "Loading trained model results...";

    const esc = value => String(value ?? "Not available")
        .replace(/[&<>"']/g, c => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        })[c]);

    const percent = value =>
        typeof value === "number"
            ? (value * 100).toFixed(2) + "%"
            : "Not available";

    try {

        const response = await fetch("/api/ml/dashboard", {
            cache: "no-store"
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Backend error");
        }

        if (!data.metrics) {
            throw new Error("Model metrics not found.");
        }

        cvMLData = data;

        const m = data.metrics;

        /* Accuracy cards */

        document.getElementById("mlStats").innerHTML = `
            <div class="cv-ml-card">
                <h3>Test Accuracy</h3>
                <h1>${percent(m.test_accuracy)}</h1>
            </div>

            <div class="cv-ml-card">
                <h3>Balanced Accuracy</h3>
                <h1>${percent(m.test_balanced_accuracy)}</h1>
            </div>

            <div class="cv-ml-card">
                <h3>Macro F1-Score</h3>
                <h1>${
                    typeof m.test_macro_f1 === "number"
                    ? m.test_macro_f1.toFixed(3)
                    : "Not available"
                }</h1>
            </div>
        `;

        /* Dataset details */

        document.getElementById("mlDatasetInfo").innerHTML = `
            <p><b>Algorithm:</b> Logistic Regression</p>

            <p><b>Total Records:</b>
                ${esc(m.records)}</p>

            <p><b>Shared Genes:</b>
                ${esc(m.shared_features)}</p>

            <p><b>Features Used:</b>
                ${esc(m.features_used)}</p>

            <p><b>Training Records:</b>
                ${esc(m.train_records)}</p>

            <p><b>Validation Records:</b>
                ${esc(m.validation_records)}</p>

            <p><b>Testing Records:</b>
                ${esc(m.test_records)}</p>
        `;

        /* Sample predictions */

        const samples = Array.isArray(data.samples)
            ? data.samples : [];

        cvMLData.samples = samples;

        document.getElementById("mlSample").innerHTML =
            samples.map((sample, index) => `
                <option value="${index}">
                    ${esc(sample.record)}
                </option>
            `).join("");

        /* Active learning */

        document.getElementById("mlActiveChart").innerHTML =
            (m.active_learning || []).map(round => `

                <div class="cv-ml-round">

                    <h3>Round ${esc(round.round)}</h3>

                    <p>Labelled Records:
                        ${esc(round.labeled_records)}
                    </p>

                    <p>Active Learning Accuracy:
                        ${percent(
                            round.active_validation_balanced_accuracy
                        )}
                    </p>

                    <div class="cv-ml-track">
                        <div class="cv-ml-bar active"
                            style="width:${
                                Number.isFinite(round.active_validation_balanced_accuracy)
                                ? Math.max(0, Math.min(100,
                                    round.active_validation_balanced_accuracy * 100))
                                : 0
                            }%">
                        </div>
                    </div>

                    <p>Random Sampling Accuracy:
                        ${percent(
                            round.random_validation_balanced_accuracy
                        )}
                    </p>

                    <div class="cv-ml-track">
                        <div class="cv-ml-bar random"
                            style="width:${
                                Number.isFinite(round.random_validation_balanced_accuracy)
                                ? Math.max(0, Math.min(100,
                                    round.random_validation_balanced_accuracy * 100))
                                : 0
                            }%">
                        </div>
                    </div>

                </div>

            `).join("") || "No active learning results available.";

        /* Confusion matrix */

        const labels = m.confusion_labels || [];
        const matrix = m.confusion_matrix || [];

        document.getElementById("mlConfusion").innerHTML = `
            <thead>
                <tr>
                    <th>Actual / Predicted</th>

                    ${labels.map(label =>
                        `<th>${esc(label)}</th>`
                    ).join("")}

                </tr>
            </thead>

            <tbody>
                ${matrix.map((row, index) => `
                    <tr>

                        <th>${esc(labels[index])}</th>

                        ${row.map(value =>
                            `<td>${esc(value)}</td>`
                        ).join("")}

                    </tr>
                `).join("")}
            </tbody>
        `;

        /* Model limitations */

        document.getElementById("mlLimitations")
            .textContent = m.limitation ||
            "Educational source classification model.";

        status.textContent =
            "Model results loaded successfully!";

        if (samples.length > 0) {
            cvShowPrediction();
        }

    } catch (error) {

        status.textContent =
            "Unable to load model results: " + error.message +
            " | Check Python server and results folder.";

        console.error(error);
    }
};
