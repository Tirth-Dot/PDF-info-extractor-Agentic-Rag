"""Diagnostic script to inspect what's in the vector DB and test retrieval quality."""
import sys
from langchain_chroma import Chroma
from get_embedding_function import get_embedding_function

db = Chroma(persist_directory='chroma', embedding_function=get_embedding_function())
all_data = db.get(include=['documents', 'metadatas'])
docs = all_data['documents']
metas = all_data['metadatas']

# Count by type
types = {}
for m in metas:
    t = m.get('type', 'text')
    types[t] = types.get(t, 0) + 1
print('Chunk types:', types)
print('Total chunks:', len(docs))

# Search for Sales/EBITDA/Revenue keywords in ALL chunks
print('\n--- KEYWORD SEARCH IN ALL CHUNKS ---')
keywords = ['sales', 'ebitda', 'revenue', 'employee', 'revenue per employee']
for kw in keywords:
    matches = []
    for d, m in zip(docs, metas):
        if kw.lower() in d.lower():
            matches.append((m.get('file_name', '?'), m.get('page', '?'), m.get('type', '?')))
    print(f'  "{kw}": {len(matches)} chunks')
    for fn, pg, tp in matches[:3]:
        print(f'    -> {fn}, page {pg}, type={tp}')

# Show actual content of chunks containing "sales" from table type
print('\n--- TABLE CHUNKS WITH "SALES" ---')
count = 0
for d, m in zip(docs, metas):
    if m.get('type') == 'table' and 'sales' in d.lower() and count < 2:
        fn = m.get('file_name', '?')
        pg = m.get('page', '?')
        print(f'\n[{fn}, page {pg}]')
        print(d[:800])
        print('---')
        count += 1

# Show actual content of chunks containing "ebitda"
print('\n--- CHUNKS WITH "EBITDA" ---')
count = 0
for d, m in zip(docs, metas):
    if 'ebitda' in d.lower() and count < 2:
        fn = m.get('file_name', '?')
        pg = m.get('page', '?')
        tp = m.get('type', '?')
        print(f'\n[{fn}, page {pg}, type={tp}]')
        print(d[:800])
        print('---')
        count += 1

if count == 0:
    print('  NO chunks contain "ebitda"!')

# Test retrieval for query 1
print('\n\n=== RETRIEVAL TEST: "Whose Sales is highest?" ===')
from hybrid_retriever import HybridRetriever
retriever = HybridRetriever(chroma_path='chroma', k=8)
results = retriever.retrieve("Whose Sales is highest?")
for i, (doc, score) in enumerate(results):
    tp = doc.metadata.get('type', '?')
    fn = doc.metadata.get('file_name', '?')
    pg = doc.metadata.get('page', '?')
    print(f'\n  Result {i+1} (score={score:.4f}, type={tp}, file={fn}, page={pg}):')
    print(f'    {doc.page_content[:200]}...')

retriever.close()
