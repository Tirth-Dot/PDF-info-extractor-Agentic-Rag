import argparse
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import OllamaLLM  # Updated import

from get_embedding_function import get_embedding_function

CHROMA_PATH = "chroma"

PROMPT_TEMPLATE = """
Answer the question based only on the following context.

IMPORTANT INSTRUCTIONS FOR READING THE CONTEXT:
1. The context may come from scanned/OCR'd PDF documents. Minor character errors
   are possible (e.g., "fe)" or "ie)" might actually be "0", "|" in numbers is
   a scanning artifact). Use your best judgement to interpret such errors.
2. Markdown tables enclosed in [TABLE] and [/TABLE] tags represent structured data:
   - The first row is the header with column names
   - Each subsequent row contains data values aligned to those columns
   - Use column headers and row values to answer questions about specific data
3. Key-value pairs may appear as **Label**: Value — use these for specific facts
   like dates, names, amounts, and identifiers.
4. The same data may appear in both flowing text AND a structured table — prefer
   the structured table version when both are available.

Context:

{context}

---

Answer the question based on the above context: {question}
"""

def main():
    # Create CLI.
    parser = argparse.ArgumentParser()
    parser.add_argument("query_text", type=str, help="The query text.")
    args = parser.parse_args()
    query_text = args.query_text
    query_rag(query_text)

def query_rag(query_text: str):
    # Prepare the DB.
    embedding_function = get_embedding_function()
    db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embedding_function)

    # Search the DB.
    results = db.similarity_search_with_score(query_text, k=5)

    context_text = "\n\n---\n\n".join([doc.page_content for doc, _score in results])
    prompt_template = ChatPromptTemplate.from_template(PROMPT_TEMPLATE)
    prompt = prompt_template.format(context=context_text, question=query_text)
    # print(prompt)

    model = OllamaLLM(model="mistral")  # Updated class name
    response_text = model.invoke(prompt)

    sources = [doc.metadata.get("id", None) for doc, _score in results]
    formatted_response = f"Response: {response_text}\nSources: {sources}"
    print(formatted_response)
    return response_text

if __name__ == "__main__":
    main()
