# Approach

DocuMind uses a focused document-processing pipeline designed for dependable results. PDF files are read with PyMuPDF, while scanned pages and image uploads are handled through Tesseract OCR. Extracted text is normalized and represented with TF-IDF sentence vectors. Cosine-similarity centrality, position, sentence length, and a diversity penalty are combined to select representative sentences for short, medium, and long briefs. Key ideas are drawn from the strongest selected sentences rather than invented independently.

The application also evaluates readability, sentence density, paragraph structure, and repeated terminology to surface practical document-quality cues. A lightweight security pass masks secret-like strings in displayed analysis content.

The interface is a dedicated local web workspace with drag-and-drop upload, a guided analysis state, animated result presentation, document metrics, history, searchable saved analyses, extracted-content inspection, and one-click brief export. SQLite provides a durable local data layer for document metadata and analyses while the original uploaded binary is never persisted. The result is a compact, explainable application that directly addresses the assessment requirements while remaining easy to demonstrate and maintain.
