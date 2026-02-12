"""Test improved table extraction — dump sample output to file"""
import logging
logging.basicConfig(level=logging.INFO)

from table_extractor import extract_tables_from_pdf

docs = extract_tables_from_pdf("data/Annual_Return_2025.pdf")

with open("improved_output.txt", "w", encoding="utf-8") as f:
    f.write(f"Total pages: {len(docs)}\n")
    table_pages = [d for d in docs if d.metadata.get("has_tables")]
    f.write(f"Pages with tables: {len(table_pages)}\n\n")
    
    for d in docs:
        pg = d.metadata['page']
        tc = d.metadata.get('table_count', 0)
        method = d.metadata.get('content_type', '')
        f.write(f"\n{'='*80}\n")
        f.write(f"PAGE {pg} | tables={tc} | type={method}\n")
        f.write(f"{'='*80}\n")
        f.write(d.page_content[:2000])
        f.write("\n")

print("Done — check improved_output.txt")
