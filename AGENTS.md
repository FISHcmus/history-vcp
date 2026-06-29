# Repository Guidelines

## Project Structure & Module Organization
This repository is a course-document workspace, not an application codebase. Most working files live at the repository root:

- `README.md`: short project overview.
- `Chu de tieu luan.*`, `De cuong mon hoc.*`: course prompts and syllabus.
- `Mau bai Tieu luan mon hoc.doc`: authoritative submission template.
- `tieu-luan-chu-de-16-van-hoa-thoi-ky-doi-moi.{md,docx,pdf}`: current paper outputs.
- `giao-trinh-lich-su-dang-md/`: extracted textbook pages and chapter notes for research only.
- `scripts/`: helper scripts for PDF extraction and template-based document assembly.

There is no `src/` or automated test tree. Keep notes in Markdown, but treat final deliverables as Office/PDF documents.

## Build, Test, and Development Commands
There is no compile step. Use these commands for document work:

- `pandoc draft.md -o draft.docx`: turn a Markdown draft into a Word body.
- `python3 scripts/build_submission_from_template.py "Mau bai Tieu luan mon hoc.docx" body.docx final.docx`: preserve the original cover and grading page.
- `libreoffice --headless --convert-to pdf final.docx`: export the submission PDF.
- `pdfinfo final.pdf`: confirm page count before submission.
- `git status`: confirm only intended files changed before commit.

## Coding Style & Naming Conventions
For Markdown, use ATX headings (`#`, `##`), UTF-8 text, and short academic paragraphs. Preserve Vietnamese diacritics and descriptive filenames. Final references must cite original sources such as the textbook, syllabus, Party resolutions, and official documents. Do not cite local extraction artifacts like `giao-trinh-...md` in submitted papers.

No formatter or linter is configured. Avoid committing local artifacts such as `.venv/` or `__pycache__/`, which are already ignored.

## Testing Guidelines
Testing here is manual document review. Before committing:

- open the edited file in Word or LibreOffice;
- verify the template cover remains intact;
- check headings, page breaks, references, and Vietnamese diacritics;
- export to PDF and confirm the assignment page limit.

If `README.md` changes, preview it in a Markdown viewer and check links and heading order.

## Commit & Pull Request Guidelines
Git history is minimal, but the existing style is short and imperative (`Init history-vcp repo`). Follow that pattern: `Add essay outline`, `Update topic draft`, `Revise README`.

Pull requests should include a brief summary, list the files changed, and mention any formatting-sensitive edits. Attach a screenshot or exported PDF when layout changes matter. If a binary document was updated, say what section changed because Git diffs are limited for Office files.
