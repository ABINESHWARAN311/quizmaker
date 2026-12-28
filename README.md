# AI-103 Quizmaker (Python + Streamlit)

A local practice exam app built with Python and Streamlit. Node.js is not required.

## Setup on Windows

```cmd
py -3.10 -m venv .venv
.venv\\Scripts\\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Question data

Download `ai103-question-data.zip` from the repository's Releases or the supplied conversation attachment and extract it into the repository root, preserving the `data/` folder. The data archive contains the two JSON banks, extraction report and visual question images.

To rebuild from the source PDF, place `AI-103.pdf` in the project root and run:

```cmd
python scripts/extract_pdf.py AI-103.pdf --out data
```

## Run

```cmd
streamlit run app.py
```

Open `http://localhost:8501`.

## Features and notes

- Inclusive question range: Start Q20, End Q30 includes Q20 through Q30.
- Q6 has a dedicated drag-and-drop matcher. Tools can be reused in multiple target boxes.
- Visual question snapshots are shown with the question. The extractor crops each question before its `Answer:` section where detected.
- Some visual/code/exhibit questions still require manual review because their answer formats cannot be reliably auto-graded from extracted text.
- Verify visual crops before using them for a live practice exam.
