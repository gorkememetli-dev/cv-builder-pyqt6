@"
# CV Builder (PyQt6)

Desktop CV builder app that can save/load data (JSON) and export to Word (DOCX) and PDF.

## Features
- Form-based CV editing
- Save / Load as JSON
- Export to DOCX
- Export to PDF (TTF font embedding supported)

## Setup
\`\`\`bash
pip install -r requirements.txt
\`\`\`

## Run
\`\`\`bash
python src/cv_builder.py
\`\`\`

## Sample Data
Open this file from the app:
- \`sample/example_profile.json\`

## Notes (Turkish characters in PDF)
Place a TTF font at:
- \`assets/fonts/DejaVuSans.ttf\`

"@ | Set-Content -Encoding UTF8 .\README.md
