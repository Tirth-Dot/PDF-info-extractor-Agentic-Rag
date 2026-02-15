"""Check what financial terms exist in PDFs directly via pdfplumber text."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import pdfplumber
from pathlib import Path

data_path = Path('data')
search_terms = ['ebitda', 'sales', 'revenue', 'employee', 'per employee', 'profit', 'margin', 'turnover']

for pdf_file in sorted(data_path.glob('*.pdf')):
    print(f'\n=== {pdf_file.name} ===')
    try:
        with pdfplumber.open(str(pdf_file)) as pdf:
            full_text = ''
            for page in pdf.pages:
                text = page.extract_text() or ''
                full_text += text.lower() + ' '
            
            for term in search_terms:
                count = full_text.count(term.lower())
                if count > 0:
                    print(f'  "{term}": {count} occurrences')
                    # Find first occurrence context
                    idx = full_text.find(term.lower())
                    start = max(0, idx - 60)
                    end = min(len(full_text), idx + 60)
                    context = full_text[start:end].replace('\n', ' ')
                    print(f'    Context: ...{context}...')
    except Exception as e:
        print(f'  ERROR: {e}')
