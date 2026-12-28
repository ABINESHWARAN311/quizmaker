# AI-103 Quizmaker — Python + Streamlit

A local Python quiz application. Node.js and npm are not required.

## Windows CMD setup

Install Python 3.10+ first. Clone this repository, then:

```cmd
cd /d D:\quizmaker
py -3.10 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Place the source PDF in the project root as `AI-103.pdf`. Generate the separate question and answer banks:

```cmd
python scripts/extract_pdf.py AI-103.pdf --out data
```

Run the app:

```cmd
streamlit run app.py
```

Open http://localhost:8501.

## Question selection

Enter a **Start question** and **End question**. The range is inclusive: start 20 and end 30 selects Q20 through Q30. Then select the number of questions to attempt and optionally shuffle the order.

## Data files

- `data/questions.json`: question prompts, options, types, PDF page references and review flags.
- `data/answers.json`: extracted answer text and explanations.
- `data/extraction-report.json`: extraction counts and manual-review list.

Single-choice and multi-select questions with extractable answer keys are automatically graded. Other formats are captured for review when the PDF does not provide a reliable machine-readable grading key. Questions flagged for exhibits or visual details should be checked against the source PDF.
