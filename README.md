# AI-103 Quizmaker

A local React + Vite practice-test app for the AI-103 question bank. Questions and answers are kept in separate JSON files.

## Features
- Choose a prepared range (Q1 through N) and test length.
- Shuffle the selected range or keep original order.
- Single-choice and multi-select controls; structured response entry for matching, matrices, code completion and exhibit-style questions.
- Confirm each response to reveal feedback and the answer explanation.
- Final score dashboard and per-question review.
- Optional countdown timer.

## Setup
1. Install Node.js 20+ and Python 3.10+.
2. Put the source PDF at the repository root and name it `AI-103.pdf`.
3. Install dependencies: `npm install`
4. Extract the question and answer banks once: `npm run extract`
5. Start the app: `npm run dev`

Open the local URL printed by Vite.

## Data format
- `data/questions.json`: question prompt, options, type, source page and review flag.
- `data/answers.json`: answer text and explanation keyed by question ID.
- `data/extraction-report.json`: extraction counts and manual-review list.

The extractor preserves the PDF's text as faithfully as possible. Questions containing image-only exhibits or answer areas are flagged for manual review. The app does not claim to automatically grade free-form matching, code or exhibit responses unless a reliable answer key can be parsed.

## Notes
The source PDF is not committed to this repository. Keep it locally (or add it privately) before running the one-time extraction. The generated JSON files are local outputs; commit them if you want the question bank hosted with the app.
