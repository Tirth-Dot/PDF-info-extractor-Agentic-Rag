import argparse
import sys
import io
from langchain_core.prompts import ChatPromptTemplate
try:
    from langchain_ollama import OllamaLLM
except ImportError:
    from langchain_community.llms import Ollama as OllamaLLM


from hybrid_retriever import HybridRetriever
from config import Config

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

CHROMA_PATH = "chroma"

PROMPT_TEMPLATE = """
You are an expert financial data analyst. Answer the question based ONLY on the following context.

IMPORTANT RULES:
1. The context may contain tables in Markdown format and structured "Header: Value" data.
2. Pay VERY close attention to ALL tables - extract exact numbers and compare values.
3. Financial terms may use different names for the same concept:
   - "Sales" = "Revenue" = "Turnover" = "Income from Operations" = "Total Income"
   - "EBITDA" = "Operating Profit" = "Profit Before Tax" = "PBDIT"
   - "Employees" = "Headcount" = "Staff" = "Workforce" = "Personnel"
4. When comparing across companies, list EACH company with its exact value, then state the final answer.
5. Look at ALL context chunks - the answer might span multiple sources/pages.

Context:
{context}

---

Question: {question}

Answer with specific numbers and company names. If comparing, format as:
- Company A: [value]
- Company B: [value]
Then state the final conclusion.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("query_text", type=str, help="The query text.")
    args = parser.parse_args()
    query_text = args.query_text
    query_rag(query_text)

def query_rag(query_text: str):
    # Use hybrid retriever with query expansion (semantic + keyword + synonyms).
    retriever = HybridRetriever(chroma_path=CHROMA_PATH, k=Config.NUM_SEARCH_RESULTS)

    try:
        results = retriever.retrieve(query_text)

        if not results:
            print("No relevant documents found.")
            return "No relevant documents found."

        context_text = "\n\n---\n\n".join([doc.page_content for doc, _score in results])
        prompt_template = ChatPromptTemplate.from_template(PROMPT_TEMPLATE)
        prompt = prompt_template.format(context=context_text, question=query_text)

        model = OllamaLLM(model=Config.LLM_MODEL, num_ctx=Config.OLLAMA_NUM_CTX)
        response_text = model.invoke(prompt)

        sources = [doc.metadata.get("id", None) for doc, _score in results]
        doc_types = [doc.metadata.get("type", "text") for doc, _score in results]
        formatted_response = f"Response: {response_text}\nSources: {sources}\nChunk Types: {doc_types}"
        print(formatted_response)
        return response_text

    finally:
        retriever.close()

if __name__ == "__main__":
    main()
