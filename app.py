import os
import json
import sqlite3

from pathlib import Path
from datetime import datetime, timezone

from http.server import (
    SimpleHTTPRequestHandler,
    ThreadingHTTPServer
)

from urllib.parse import urlsplit, parse_qs


# ==============================
# PROJECT CONFIGURATION
# ==============================

BASE_DIR = Path(__file__).resolve().parent

DATABASE = BASE_DIR / "cellverse.db"

PORT = int(os.environ.get("PORT", 8000))


# ==============================
# CELL DATABASE
# ==============================

CELLS = [

    {
        "id": "k562",
        "name": "K-562",
        "category": "cancer",
        "origin": "Blood / Myeloid lineage",
        "type": "Leukaemia cell line",
        "morphology": "Rounded",
        "growth": "Suspension",

        "description":
            "K-562 is a human cancer cell line derived from a patient with chronic myeloid leukaemia in blast phase.",

        "research":
            "Blood cancer biology and cellular signalling.",

        "source":
            "https://www.cellosaurus.org/CVCL_0004"
    },

    {
        "id": "rpe1",
        "name": "hTERT RPE-1",
        "category": "normal",
        "origin": "Retinal pigment epithelium",
        "type": "Immortalised epithelial cell line",
        "morphology": "Epithelial-like",
        "growth": "Adherent",

        "description":
            "RPE-1 is a non-tumour-derived, telomerase-immortalised human retinal cell model.",

        "research":
            "Cell cycle, cellular structure and cilia biology.",

        "source":
            "https://www.cellosaurus.org/CVCL_4388"
    },

    {
        "id": "hela",
        "name": "HeLa",
        "category": "cancer",
        "origin": "Cervix",
        "type": "Cervical cancer cell line",
        "morphology": "Epithelial-like",
        "growth": "Adherent",

        "description":
            "HeLa is an immortal cancer cell line originating from cervical cancer tissue.",

        "research":
            "Cancer biology, cell division and genetics.",

        "source":
            "https://www.cellosaurus.org/CVCL_0030"
    },

    {
        "id": "mcf7",
        "name": "MCF-7",
        "category": "cancer",
        "origin": "Breast",
        "type": "Breast cancer cell line",
        "morphology": "Epithelial-like",
        "growth": "Adherent",

        "description":
            "MCF-7 is a human breast cancer-derived epithelial cell line.",

        "research":
            "Breast cancer biology and hormone signalling.",

        "source":
            "https://www.cellosaurus.org/CVCL_0031"
    },

    {
        "id": "a549",
        "name": "A549",
        "category": "cancer",
        "origin": "Lung",
        "type": "Lung cancer cell line",
        "morphology": "Epithelial-like",
        "growth": "Adherent",

        "description":
            "A549 is a human cell line derived from lung carcinoma.",

        "research":
            "Lung cancer and epithelial cell biology.",

        "source":
            "https://www.cellosaurus.org/CVCL_0023"
    },

    {
        "id": "hct116",
        "name": "HCT 116",
        "category": "cancer",
        "origin": "Colon",
        "type": "Colorectal cancer cell line",
        "morphology": "Epithelial-like",
        "growth": "Adherent",

        "description":
            "HCT 116 is a human colorectal cancer-derived cell line.",

        "research":
            "Cancer genetics and cellular signalling.",

        "source":
            "https://www.cellosaurus.org/CVCL_0291"
    },

    {
        "id": "u87",
        "name": "U-87MG Uppsala",
        "category": "cancer",
        "origin": "Brain",
        "type": "Glioblastoma cell line",
        "morphology": "Glial-like",
        "growth": "Adherent",

        "description":
            "The original Uppsala U-87MG cell line was derived from glioblastoma. It differs from the widely distributed U-87MG ATCC line.",

        "research":
            "Brain tumour biology.",

        "source":
            "https://www.cellosaurus.org/CVCL_GP63"
    },

    {
        "id": "mrc5",
        "name": "MRC-5",
        "category": "normal",
        "origin": "Lung",
        "type": "Finite fibroblast cell line",
        "morphology": "Fibroblast-like",
        "growth": "Adherent",

        "description":
            "MRC-5 is a human lung fibroblast model with a finite proliferative lifespan.",

        "research":
            "Cellular ageing and connective tissue biology.",

        "source":
            "https://www.cellosaurus.org/CVCL_0440"
    },

    {
        "id": "huvec",
        "name": "HUVEC",
        "category": "normal",
        "origin": "Umbilical vein",
        "type": "Primary endothelial cells",
        "morphology": "Endothelial-like",
        "growth": "Adherent",

        "description":
            "HUVEC are human umbilical vein endothelial cells that model the lining of blood vessels.",

        "research":
            "Blood vessel and endothelial cell biology.",

        "source":
            "https://www.ncbi.nlm.nih.gov/mesh/68061307"
    },

    {
        "id": "hdf",
        "name": "HDF",
        "category": "normal",
        "origin": "Skin dermis",
        "type": "Primary dermal fibroblasts",
        "morphology": "Fibroblast-like",
        "growth": "Adherent",

        "description":
            "Human dermal fibroblasts support the skin's connective tissue and extracellular matrix.",

        "research":
            "Skin structure and connective tissue biology."
    },

    {
        "id": "hacat",
        "name": "HaCaT",
        "category": "normal",
        "origin": "Skin epidermis",
        "type": "Immortalised keratinocyte cell line",
        "morphology": "Keratinocyte-like",
        "growth": "Adherent",

        "description":
            "HaCaT is a non-tumour-derived immortalised skin cell model with genetic alterations.",

        "research":
            "Skin biology and keratinocyte differentiation.",

        "source":
            "https://www.cellosaurus.org/CVCL_0038"
    },

    {
        "id": "hek293",
        "name": "HEK293",
        "category": "transformed",
        "origin": "Human embryonic kidney-derived",
        "type": "Transformed immortalised cell line",
        "morphology": "Epithelial-like",
        "growth": "Adherent",

        "description":
            "HEK293 is a transformed human cell line and is not equivalent to normal primary kidney cells.",

        "research":
            "General molecular and cellular biology.",

        "source":
            "https://www.cellosaurus.org/CVCL_0045"
    }

]


# ==============================
# DATABASE CONNECTION
# ==============================

def get_connection():

    connection = sqlite3.connect(DATABASE)

    connection.row_factory = sqlite3.Row

    return connection


# ==============================
# CREATE DATABASE
# ==============================

def initialise_database():

    with get_connection() as connection:

        connection.execute("""

            CREATE TABLE IF NOT EXISTS notes (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                cell TEXT NOT NULL,

                title TEXT NOT NULL,

                text TEXT NOT NULL,

                date TEXT NOT NULL

            )

        """)


# ==============================
# WEB SERVER
# ==============================

class CellVerseServer(SimpleHTTPRequestHandler):

    def __init__(self, *args, **kwargs):

        super().__init__(
            *args,
            directory=str(BASE_DIR),
            **kwargs
        )


    # --------------------------
    # Send JSON Responses
    # --------------------------

    def send_json(self, data, status=200):

        response = json.dumps(
            data,
            ensure_ascii=False
        ).encode("utf-8")

        self.send_response(status)

        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8"
        )

        self.send_header(
            "Content-Length",
            str(len(response))
        )

        self.send_header(
            "Cache-Control",
            "no-store"
        )

        self.end_headers()

        self.wfile.write(response)


    # --------------------------
    # GET Requests
    # --------------------------

    def do_GET(self):

        path = urlsplit(self.path).path
        # Return cell information

        if path == "/api/cells":

            self.send_json(CELLS)

            return


        # Return research notes

        if path == "/api/notes":

            with get_connection() as connection:

                records = connection.execute(

                    "SELECT * FROM notes ORDER BY id DESC"

                ).fetchall()

            notes = [
                dict(record)
                for record in records
            ]

            self.send_json(notes)

            return


        # Server status

        if path == "/api/status":

            self.send_json({

                "status": "online",

                "project": "CellVerse",

                "mode": "Educational Prototype"

            })

            return


        # Serve website files

        allowed_files = [

            "/",

            "/index.html",

            "/style.css",

            "/script.js",

            "/gene_impact_animation.mp4",

            "/assets/videos/cell-animation.mp4",
            "/assets/gene_impact_animation.mp4",
            "/assets/gene_impact_poster.png",
            "/gene_impact_poster.png",
            "/research.js",
            "/cell3d.js",
            "/cell.png",
            "/icon.png",
            "/icon.jpeg",
            "/k562%20and%20rep1.jpeg",
            "/lastslideimge.jpeg"

        ]

        if path in allowed_files:

            super().do_GET()

            return

        self.send_json(
            {"error": "Page not found"},
            404
        )


    # --------------------------
    # POST Requests
    # Save Research Observations
    # --------------------------

    def do_POST(self):

        path = urlsplit(self.path).path

        if path != "/api/notes":

            self.send_json(
                {"error": "Page not found"},
                404
            )

            return

        try:

            content_length = int(
                self.headers.get("Content-Length", "0")
            )

            if not 0 < content_length <= 30000:

                raise ValueError("Invalid request size")

            request_body = self.rfile.read(
                content_length
            )

            data = json.loads(request_body)

            if not isinstance(data, dict):

                raise ValueError("Invalid request")


            cell = data.get("cell")

            title = data.get("title")

            text = data.get("text")


            if not all(
                isinstance(item, str)
                for item in (cell, title, text)
            ):

                raise ValueError("Invalid fields")


            title = title.strip()

            text = text.strip()

            valid_cells = {
                model["id"]
                for model in CELLS
            }


            if cell not in valid_cells:

                raise ValueError("Invalid cell model")


            if not 1 <= len(title) <= 100:

                raise ValueError("Enter a valid title")


            if not 1 <= len(text) <= 5000:

                raise ValueError("Enter valid notes")


            date = datetime.now(
                timezone.utc
            ).isoformat()


            with get_connection() as connection:

                cursor = connection.execute("""

                    INSERT INTO notes (
                        cell,
                        title,
                        text,
                        date
                    )

                    VALUES (?, ?, ?, ?)

                """, (

                    cell,

                    title,

                    text,

                    date

                ))

                note_id = cursor.lastrowid


            self.send_json({

                "message": "Observation saved",

                "id": note_id

            }, 201)


        except (ValueError, TypeError, UnicodeError) as error:

            self.send_json({

                "error": str(error)

            }, 400)


    # --------------------------
    # DELETE Requests
    # --------------------------

    def do_DELETE(self):

        path = urlsplit(self.path).path

        if not path.startswith("/api/notes/"):

            self.send_json(
                {"error": "Page not found"},
                404
            )

            return

        try:

            note_id = int(
                path.rsplit("/", 1)[-1]
            )


            with get_connection() as connection:

                cursor = connection.execute(

                    "DELETE FROM notes WHERE id = ?",

                    (note_id,)

                )

                deleted = cursor.rowcount


            if deleted:

                self.send_json({

                    "message": "Observation deleted"

                })

            else:

                self.send_json({

                    "error": "Observation not found"

                }, 404)


        except ValueError:

            self.send_json({

                "error": "Invalid observation ID"

            }, 400)


# ==============================
# START APPLICATION
# ==============================
# ======================================
# ADDITIONAL HUMAN TISSUE DATABASE
# ======================================

def cv_tissue(name, tissue_type, description,
              location, structure, functions,
              importance, aliases="", models=None):

    return {

        "name": name,

        "type": tissue_type,

        "description": description,

        "location": location,

        "structure": structure,

        "functions": functions,

        "importance": importance,

        "aliases": aliases,

        "models": models or []

    }


CV_TISSUES = [

    cv_tissue(

        "Blood Tissue",

        "Connective Tissue",

        "Blood is a specialised fluid connective tissue.",

        "Heart and blood vessels.",

        "Red blood cells, white blood cells, platelets and plasma.",

        "Transport of oxygen, nutrients, hormones and waste. Immune defence and blood clotting.",

        "Maintains communication and transport between body systems.",

        "blood leukaemia leukemia hematopoietic k562 k-562 k652",

        ["k562"]

    ),

    cv_tissue(

        "Epithelial Tissue",

        "Primary Tissue Type",

        "A tissue that covers surfaces and lines body cavities.",

        "Skin, digestive tract, lungs, glands and internal surfaces.",

        "Closely arranged cells supported by a basement membrane.",

        "Protection, secretion, absorption and selective transport.",

        "Forms important protective barriers throughout the body.",

        "epithelium epithelial skin glands",

        ["rpe1", "hela", "mcf7", "a549", "hct116", "hacat"]

    ),

    cv_tissue(

        "Connective Tissue",

        "Primary Tissue Type",

        "Supports and connects the tissues and organs of the body.",

        "Skin, bones, tendons, ligaments and surrounding organs.",

        "Cells within an extracellular matrix containing fibres and ground substance.",

        "Structural support, protection, tissue repair and storage.",

        "Maintains the organisation and mechanical stability of organs.",

        "fibroblast collagen extracellular matrix",

        ["mrc5", "hdf"]

    ),

    cv_tissue(

        "Muscle Tissue",

        "Primary Tissue Type",

        "Specialised tissue capable of contraction.",

        "Skeletal muscles, heart and walls of hollow organs.",

        "Elongated cells containing contractile proteins.",

        "Movement, posture, circulation and movement of internal substances.",

        "Supports body movement and important involuntary functions.",

        "muscle contraction myocyte"

    ),

    cv_tissue(

        "Nervous Tissue",

        "Primary Tissue Type",

        "Specialised tissue responsible for communication and coordination.",

        "Brain, spinal cord and peripheral nerves.",

        "Neurons and supporting glial cells.",

        "Receives, processes and transmits information through electrical and chemical signals.",

        "Supports sensation, movement, learning and coordination.",

        "nerve neuron brain spinal cord glial",

        ["u87"]

    ),

    cv_tissue(

        "Retinal Pigment Epithelium",

        "Epithelial Tissue",

        "A specialised pigmented epithelial layer in the eye.",

        "Located between the photoreceptors and choroid of the retina.",

        "A layer of polarised epithelial cells that supports the retina.",

        "Nutrient transport, photoreceptor support and maintenance of the outer blood-retinal barrier.",

        "Important for normal retinal function and vision.",

        "eye retina retinal rpe1 rpe-1 vision",

        ["rpe1"]

    ),

    cv_tissue(

        "Lung Tissue",

        "Organ-specific Tissue",

        "Specialised tissue supporting respiration and gas exchange.",

        "Lungs, including airways and alveoli.",

        "Epithelial cells, fibroblasts, immune cells and vascular structures.",

        "Gas exchange, respiratory protection and tissue support.",

        "Enables oxygen uptake and carbon dioxide removal.",

        "lung pulmonary respiration alveoli",

        ["a549", "mrc5"]

    ),

    cv_tissue(

        "Skin Epidermis",

        "Epithelial Tissue",

        "The outer protective layer of the skin.",

        "External surface of the body.",

        "Stratified squamous epithelium containing keratinocytes.",

        "Protection, barrier formation and reduction of water loss.",

        "Protects underlying tissues from environmental exposure.",

        "skin epidermis keratinocyte",

        ["hacat"]

    ),

    cv_tissue(

        "Skin Dermis",

        "Connective Tissue",

        "The connective tissue layer beneath the epidermis.",

        "Below the outer layer of skin.",

        "Fibroblasts, collagen, elastin, blood vessels and nerves.",

        "Provides strength, elasticity and support for skin structures.",

        "Contributes to tissue repair and skin integrity.",

        "skin dermis collagen fibroblast",

        ["hdf"]

    ),

    cv_tissue(

        "Breast Tissue",

        "Organ-specific Tissue",

        "Tissue containing glandular, fatty and connective components.",

        "Mammary glands.",

        "Glandular epithelial cells, ducts, connective tissue and fat cells.",

        "Milk production during lactation and structural support.",

        "Important in reproductive physiology and breast biology.",

        "breast mammary gland",

        ["mcf7"]

    ),

    cv_tissue(

        "Cervical Tissue",

        "Organ-specific Tissue",

        "Tissue forming the cervix of the uterus.",

        "Lower portion of the uterus.",

        "Squamous and glandular epithelial regions with supporting connective tissue.",

        "Protection, mucus secretion and regulation of passage through the cervix.",

        "Supports reproductive tract structure and function.",

        "cervix cervical",

        ["hela"]

    ),

    cv_tissue(

        "Colorectal Tissue",

        "Organ-specific Tissue",

        "Tissue forming the colon and rectum.",

        "Large intestine.",

        "Epithelial lining, mucus-producing cells, smooth muscle and connective tissue.",

        "Water absorption, mucus production and movement of intestinal contents.",

        "Supports digestive function and intestinal barrier integrity.",

        "colon colorectal intestine digestive",

        ["hct116"]

    ),

    cv_tissue(

        "Brain Tissue",

        "Nervous Tissue",

        "Highly organised tissue of the central nervous system.",

        "Brain.",

        "Neurons, glial cells, blood vessels and specialised supporting structures.",

        "Information processing, memory, movement and regulation of body functions.",

        "Central to cognition and physiological coordination.",

        "brain neural nervous glial glioblastoma",

        ["u87"]

    ),

    cv_tissue(

        "Kidney Tissue",

        "Organ-specific Tissue",

        "Specialised tissue involved in blood filtration and fluid regulation.",

        "Kidneys.",

        "Nephrons, tubular epithelial cells, vascular and supporting tissue.",

        "Filtration, reabsorption and regulation of fluid and electrolytes.",

        "Maintains internal chemical balance and removes metabolic waste.",

        "kidney renal nephron",

        ["hek293"]

    ),

    cv_tissue(

        "Vascular Endothelium",

        "Epithelial Tissue",

        "A specialised cell layer lining blood vessels.",

        "Inner surfaces of blood and lymphatic vessels.",

        "Thin endothelial cells forming a selective interface.",

        "Regulation of vascular permeability and interactions between blood and tissues.",

        "Supports healthy circulation and vascular function.",

        "vascular endothelial vein artery huvec",

        ["huvec"]

    ),

    cv_tissue(

        "Bone Tissue",

        "Connective Tissue",

        "Mineralised connective tissue forming the skeleton.",

        "Bones throughout the body.",

        "Bone cells within an organised mineralised extracellular matrix.",

        "Support, protection, movement and mineral storage.",

        "Provides mechanical support and protects internal organs.",

        "bone osteocyte skeleton"

    ),

    cv_tissue(

        "Cartilage",

        "Connective Tissue",

        "Flexible supportive connective tissue.",

        "Joints, nose, ears and respiratory structures.",

        "Chondrocytes surrounded by a specialised extracellular matrix.",

        "Flexible support and reduction of friction at joints.",

        "Supports structures that require resilience and flexibility.",

        "cartilage chondrocyte joint"

    ),

    cv_tissue(

        "Adipose Tissue",

        "Connective Tissue",

        "Tissue containing specialised fat-storing cells.",

        "Beneath the skin and around internal organs.",

        "Adipocytes with supporting connective and vascular structures.",

        "Energy storage, insulation, cushioning and hormonal signalling.",

        "Contributes to normal metabolism and energy regulation.",

        "adipose adipocyte fat tissue"

    ),

    cv_tissue(

        "Cardiac Muscle",

        "Muscle Tissue",

        "Specialised involuntary muscle tissue of the heart.",

        "Heart wall.",

        "Branched muscle cells connected by intercalated discs.",

        "Rhythmic contraction to circulate blood.",

        "Maintains continuous blood circulation.",

        "cardiac muscle heart cardiomyocyte"

    ),

    cv_tissue(

        "Skeletal Muscle",

        "Muscle Tissue",

        "Muscle tissue responsible for voluntary body movement.",

        "Muscles generally attached to bones.",

        "Long, striated, multinucleated muscle fibres.",

        "Body movement, posture and heat production.",

        "Supports mobility and physical activities.",

        "skeletal muscle myofibre"

    ),

    cv_tissue(

        "Smooth Muscle",

        "Muscle Tissue",

        "Involuntary muscle tissue in internal organs.",

        "Intestine, bladder, uterus and blood vessels.",

        "Spindle-shaped, non-striated muscle cells.",

        "Moves substances through organs and regulates vessel diameter.",

        "Supports digestion, circulation and internal organ function.",

        "smooth muscle involuntary"

    )

]


# ======================================
# K-562 BIOLOGICAL CHARACTERISTICS
# ======================================

CV_BIOLOGICAL_DETAILS = {

    "k562": {

        "Species": "Homo sapiens (Human)",

        "Cell Classification":
            "Malignant haematopoietic cell line",

        "Disease Association":
            "Chronic myeloid leukaemia, blast phase",

        "Original Sample":
            "Pleural effusion",

        "Genetic Characteristic":
            "BCR-ABL1 fusion gene",

        "Chromosome Profile":
            "Abnormal, predominantly triploid karyotype",

        "Growth Behaviour":
            "Suspension growth; cells are generally rounded",

        "Proliferation":
            "Continuous cancer-derived cell line",

        "Biological Significance":
            "Model of leukaemia biology and abnormal cellular signalling",

        "Model Limitation":
            "Does not represent every type of leukaemia or cancer",

        "Cellosaurus ID":
            "CVCL_0004"

    },


    # ==================================
    # RPE-1 BIOLOGICAL CHARACTERISTICS
    # ==================================

    "rpe1": {

        "Species": "Homo sapiens (Human)",

        "Cell Classification":
            "Non-tumour-derived retinal epithelial cell line",

        "Disease Association":
            "Non-tumour-derived model",

        "Original Sample":
            "Retinal pigment epithelium",

        "Genetic Characteristic":
            "Immortalisation through hTERT expression",

        "Chromosome Profile":
            "Often used as a near-diploid cell model; characteristics should be verified for the specific stock",

        "Growth Behaviour":
            "Adherent growth; epithelial-like morphology",

        "Proliferation":
            "Telomerase-immortalised cell line",

        "Biological Significance":
            "Model for studying cell division, cilia and epithelial cell biology",

        "Model Limitation":
            "An immortalised model, not identical to primary human retinal tissue",

        "Cellosaurus ID":
            "CVCL_4388"

    }

}


# Add information to existing cell database

for cell in CELLS:

    cell["biological"] = (

        CV_BIOLOGICAL_DETAILS.get(

            cell["id"],

            {}

        )

    )


# ======================================
# ADDITIONAL API ENDPOINTS
# ======================================

# Extend the existing server without
# deleting any of its previous functions.

class CellVerseServer(CellVerseServer):

    def do_GET(self):

       
        path = urlsplit(self.path).path


        # New tissue database endpoint

        if path == "/api/tissues":

            self.send_json(CV_TISSUES)

            return


        # Allow the comparison image

        if path == "/comparison.png":

            SimpleHTTPRequestHandler.do_GET(self)

            return


        # Keep all existing routes unchanged

        super().do_GET()
        # =====================================
# AI/ML MODEL RESULTS INTEGRATION
# =====================================

class CellVerseServer(CellVerseServer):

    def do_GET(self):

        path = urlsplit(self.path).path
        # CRISPRi perturbation API: use the existing trained model and datasets.
        if path in ("/api/crispri/targets", "/api/crispri/simulate",
                    "/api/crispri/metrics"):
            try:
                import crispri_lab as lab
                if path == "/api/crispri/targets":
                    if callable(getattr(lab, "targets", None)):
                        return self.send_json(lab.targets())
                    return self.send_json([
                        {
                            "id": target,
                            "label": str(lab.gene_names.get(target, target))
                                     + " (" + str(target) + ")"
                        }
                        for target in lab.available
                    ])
                if path == "/api/crispri/metrics":
                    if callable(getattr(lab, "service", None)):
                        return self.send_json(lab.service()["metrics"])
                    return self.send_json({
                        "error": "Aggregate metrics are not exposed by this version of crispri_lab.py."
                    }, 404)
                target = parse_qs(urlsplit(self.path).query).get("target", [""])[0]
                if not target:
                    return self.send_json({"error": "Select a perturbation target."}, 400)
                return self.send_json(lab.simulate(target))
            except FileNotFoundError as error:
                return self.send_json({"error": str(error)}, 404)
            except ValueError as error:
                return self.send_json({"error": str(error)}, 400)
            except Exception as error:
                return self.send_json({"error": str(error)}, 500)

        if path == "/api/ml/dashboard":

            try:

                results_folder = (

                    Path(__file__).resolve().parent

                    / "results"

                )

                metrics_file = (

                    results_folder / "metrics.json"

                )

                predictions_file = (

                    results_folder

                    / "sample_predictions.json"

                )


                with open(

                    metrics_file,

                    "r",

                    encoding="utf-8"

                ) as file:

                    metrics = json.load(file)


                with open(

                    predictions_file,

                    "r",

                    encoding="utf-8"

                ) as file:

                    samples = json.load(file)


                self.send_json({

                    "metrics": metrics,

                    "samples": samples

                })


            except FileNotFoundError:

                self.send_json({

                    "error":

                    "Model results not found. Run python quick_ml.py first."

                }, 404)


            except (ValueError, OSError) as error:

                self.send_json({

                    "error": str(error)

                }, 500)

            return


        super().do_GET()
if __name__ == "__main__":

    initialise_database()

    server = ThreadingHTTPServer(

     ("0.0.0.0" if "PORT" in os.environ else "127.0.0.1", PORT)

        CellVerseServer

    )

    print("-------------------------------------")

    print("CellVerse Virtual Cell Laboratory")

    print("Server is running successfully!")

    print("Open: http://127.0.0.1:8000")

    print("-------------------------------------")


    try:

        server.serve_forever()


    except KeyboardInterrupt:

        print("\nCellVerse server stopped.")


    finally:

        server.server_close()