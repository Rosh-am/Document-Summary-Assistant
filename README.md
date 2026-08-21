# 📄 DocuMind — Document Summary Assistant

> A local document intelligence web application that transforms lengthy PDF and image-based documents into concise, structured, and easy-to-understand summaries.

DocuMind helps users quickly understand documents without reading every page manually.

Upload a document, let DocuMind extract the content, and receive structured summaries, key points, document statistics, and useful insights through a clean browser interface.

---

## ✨ Features

### 📤 Document Upload
- Upload PDF documents
- Upload supported image documents
- Drag-and-drop interface
- File validation and size protection
- Clear loading and error states

### 🔍 Text Extraction
- Extracts text directly from digital PDFs
- OCR support for scanned/image-based documents
- Handles documents where normal text extraction is insufficient

### 🧠 Intelligent Summarization

Generates multiple summary levels:

- **Short Summary** — quick overview
- **Medium Summary** — balanced explanation
- **Long Summary** — more detailed understanding

The summarization pipeline uses document content itself to identify important sentences and information.

### 📌 Key Points

Important sentences and ideas are surfaced separately so users can quickly identify the major takeaways.

### 📊 Document Insights

DocuMind provides useful document statistics including:

- Word count
- Sentence count
- Estimated reading time
- Readability / clarity information
- Important terms
- Document improvement suggestions

### 🗂️ Analysis History

Previous document analyses are stored locally using SQLite so users can keep track of recently processed documents.

### 🔐 Local-First Processing

The application is designed to run locally.

No external AI API key is required for the core summarization workflow.

Documents are processed by the local application rather than being sent to an external AI service.

---

# 🖥️ Application Flow

```text
                ┌─────────────────────┐
                │   Upload Document   │
                │    PDF / Image      │
                └──────────┬──────────┘
                           │
                           ▼
                ┌─────────────────────┐
                │  Document Detection │
                └──────────┬──────────┘
                           │
              ┌────────────┴────────────┐
              │                         │
              ▼                         ▼
       Digital PDF                 Scanned/Image
              │                         │
              ▼                         ▼
       Text Extraction                  OCR
              │                         │
              └────────────┬────────────┘
                           ▼
                ┌─────────────────────┐
                │  Text Processing    │
                └──────────┬──────────┘
                           ▼
                ┌─────────────────────┐
                │   Summarization     │
                └──────────┬──────────┘
                           ▼
          ┌────────────────┼────────────────┐
          │                │                │
          ▼                ▼                ▼
      Summary          Key Points      Document Stats
          │                │                │
          └────────────────┼────────────────┘
                           ▼
                ┌─────────────────────┐
                │    Web Interface    │
                └─────────────────────┘
```

---

# 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python |
| Web Framework | FastAPI |
| Server | Uvicorn |
| PDF Processing | PyMuPDF |
| OCR | Tesseract + PyTesseract |
| Image Processing | Pillow |
| Numerical Processing | NumPy |
| NLP / Ranking | Scikit-learn |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript |
| Testing | Pytest |

---

# 📁 Project Structure

```text
Document-Summary-Assistant/
│
├── app/
│   ├── __init__.py
│   ├── database.py
│   ├── main.py
│   ├── pipeline.py
│   └── security.py
│
├── data/
│   └── .gitkeep
│
├── static/
│   ├── app.js
│   └── styles.css
│
├── templates/
│   └── index.html
│
├── tests/
│   └── test_core.py
│
├── .gitignore
├── ASSESSMENT_WRITEUP.md
├── README.md
├── requirements.txt
└── run.py
```

---

# 🚀 Run Locally

## 1. Clone the repository

```bash
git clone https://github.com/Rosh-am/Document-Summary-Assistant.git
cd Document-Summary-Assistant
```

## 2. Create a virtual environment

Python 3.12 is recommended.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

## 3. Install Python dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Install Tesseract OCR

### macOS

```bash
brew install tesseract
```

Verify:

```bash
tesseract --version
```

### Windows

Install Tesseract OCR and ensure its executable is available through PATH.

### Linux

```bash
sudo apt install tesseract-ocr
```

## 5. Start the application

```bash
python run.py
```

Open:

```text
http://127.0.0.1:8000
```

---

# 🧪 Run Tests

With the virtual environment activated:

```bash
pytest -q
```

---

# 📄 Supported Documents

DocuMind supports:

```text
PDF
PNG
JPG
JPEG
WEBP
TIFF
```

Digital PDFs are processed through direct text extraction.

Scanned PDFs and image documents can fall back to OCR when readable text is unavailable.

---

# 🧠 How Summarization Works

DocuMind uses an extractive summarization approach.

Instead of generating unsupported information, the pipeline identifies sentences that are most representative of the document and selects them for different summary levels.

```text
Document
   ↓
Text Extraction / OCR
   ↓
Text Cleaning
   ↓
Sentence Detection
   ↓
TF-IDF Representation
   ↓
Sentence Similarity / Importance Ranking
   ↓
Important Sentence Selection
   ↓
Short / Medium / Long Summary
```

This keeps summaries grounded in the uploaded document.

---

# 🗃️ Local Database

DocuMind uses SQLite for local analysis history.

The database is created automatically inside:

```text
data/
```

Database files are intentionally excluded from Git through `.gitignore`.

No external database server is required.

---

# 🔒 Security & Validation

The application includes basic upload safeguards:

- Supported file-type validation
- File-size validation
- Safe filename handling
- Local database storage
- No requirement for external API credentials

---

# 🎨 Interface

The frontend uses standard:

```text
HTML
CSS
JavaScript
```

The interface includes:

- Drag-and-drop upload
- Document processing state
- Summary presentation
- Summary length switching
- Key-point display
- Document statistics
- Important-term display
- Readability information
- Analysis history
- Responsive layout
- Error feedback

No frontend framework is required.

---

# 📌 Example Usage

1. Start the application:

```bash
python run.py
```

2. Open:

```text
http://127.0.0.1:8000
```

3. Upload a PDF or supported image.

4. DocuMind extracts the document content.

5. OCR is used when necessary.

6. The document is analyzed.

7. Review:

```text
Executive Summary
Key Points
Important Terms
Document Statistics
Readability
Suggestions
```

8. Switch between:

```text
Short
Medium
Long
```

to control the amount of information displayed.

---

# 🧩 Main Components

### `app/main.py`

Responsible for:

- FastAPI application
- Web routes
- File upload endpoint
- History endpoint
- Application startup

### `app/pipeline.py`

Responsible for:

- PDF extraction
- OCR
- Text cleaning
- Sentence processing
- Summarization
- Key-point extraction
- Term extraction
- Readability analysis

### `app/database.py`

Responsible for:

- SQLite initialization
- Saving analysis results
- Retrieving recent analyses

### `app/security.py`

Responsible for:

- File validation
- File-size validation
- Safe filenames

### `templates/index.html`

Contains the main application interface.

### `static/styles.css`

Controls the visual design and responsive layout.

### `static/app.js`

Handles:

- Upload interaction
- Drag and drop
- API communication
- Loading states
- Result rendering
- Summary switching
- History display

---

# 🧹 Git / Development

Generated and local-only files are excluded:

```text
.venv/
__pycache__/
.pytest_cache/
.DS_Store
*.pyc
*.log
data/*.db
data/*.db-shm
data/*.db-wal
```

After making changes:

```bash
git status
git add .
git commit -m "Describe your changes"
git push
```

---

# 📝 Project Purpose

DocuMind was developed as a document-understanding assistant that reduces the effort required to process lengthy documents.

The goal is:

```text
Long documents
      ↓
Structured information
      ↓
Faster understanding
```

while keeping the application simple to run locally and easy to understand from the source code.

---

# 👨‍💻 Author

**Rosh-am**

GitHub:

https://github.com/Rosh-am/Document-Summary-Assistant

---

# ⭐ Quick Start

For someone who just cloned the repository:

```bash
git clone https://github.com/Rosh-am/Document-Summary-Assistant.git
cd Document-Summary-Assistant
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
brew install tesseract
python run.py
```

Then open:

```text
http://127.0.0.1:8000
```

**That's it.**
