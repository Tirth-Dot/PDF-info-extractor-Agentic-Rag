"""Quick check: does EBITDA exist in any PDF? Also check employee count."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import pdfplumber
from pathlib import Path

data_path = Path('data')
terms_to_find = ['ebitda', 'employee', 'per employee', 'headcount', 'staff', 
                 'operating profit', 'profit before', 'net profit', 'total income',
                 'total revenue', 'net sales', 'gross profit']

for pdf_file in sorted(data_path.glob('*.pdf')):
    print(f'\n=== {pdf_file.name} ===')
    try:
        with pdfplumber.open(str(pdf_file)) as pdf:
            full_text = ''
            for page in pdf.pages:
                text = page.extract_text() or ''
                full_text += text.lower() + ' '
            
            for term in terms_to_find:
                count = full_text.count(term.lower())
                if count > 0:
                    print(f'  "{term}": {count} occurrences')
    except Exception as e:
        print(f'  ERROR: {e}')

# Also show the retrieval results for "Whose Sales is highest?"
print('\n\n=== RETRIEVAL TEST ===')
from hybrid_retriever import HybridRetriever
retriever = HybridRetriever(chroma_path='chroma', k=10)

queries = [
    "Whose Sales is highest?",
    "Whose EBITDA is Lowest?",
    "Which company has highest revenue per employee?"
]
for q in queries:
    print(f'\nQuery: {q}')
    results = retriever.retrieve(q)
    if not results:
        print('  NO RESULTS!')
        continue
    for i, (doc, score) in enumerate(results[:3]):
        tp = doc.metadata.get('type', '?')
        fn = doc.metadata.get('file_name', '?')
        pg = doc.metadata.get('page', '?')
        content_preview = doc.page_content[:150].replace('\n', ' ')
        print(f'  #{i+1} [type={tp}, file={fn}, p{pg}] {content_preview}...')

retriever.close()
