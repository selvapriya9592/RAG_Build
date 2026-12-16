import sys

from pypdf import PdfReader

import pysqlite3
import re

sys.modules["sqlite3"] = pysqlite3 

import chromadb
import ollama

def extract_text_from_pdf(pdf_path):
    """
    Extracts text from a PDF file.

    Args:
        pdf_path (str): The path to the PDF file."""
        
    reader = PdfReader(pdf_path)
    text = ""
    text_pages_dict = {}
    for i, page in enumerate(reader.pages):
        page_text = page.extract_text()
        text_pages_dict[str(i)] = clean_page_text(page_text)
    return text_pages_dict


def chunk_text_with_linebreaks(text, chunk_size=1000, overlap=200):
    """
    Splits the text into chunks of specified size with overlap.

    Args:
        text (str): The text to be chunked.
        chunk_size (int): The size of each chunk.
        overlap (int): The number of overlapping characters between chunks.

    Returns:
        list: A list of text chunks.
    """
    chunks = re.split(r'(?<=[.!?])(?![.!?])\s+', text.strip())
    return chunks


def chunk_with_overlap(text, chunk_size=1000, overlap=200):
    """
    Splits the text into chunks of specified size with overlap.

    Args:
        text (str): The text to be chunked.
        chunk_size (int): The size of each chunk.
        overlap (int): The number of overlapping characters between chunks.

    Returns:
        list: A list of text chunks.
    """
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end])
        start = end - overlap
    return chunks

    
def ingest_to_db(text_pages_dict):
    """
    Ingests the extracted text into a database.

    Args:
        text_pages_dict (dict): A dictionary containing page numbers as keys and extracted text as values.
    """
    # Implement your database ingestion logic here
    chromadb_client = chromadb.PersistentClient(path="./chroma_db")
    collections = chromadb_client.get_or_create_collection("NationalLeaders")
    # automatically do an embedding for each document
    collections.add( 
        documents=list(text_pages_dict.values()),
        metadatas=[{"pgno": int(page_num) + 1} for page_num in text_pages_dict.keys()],
        ids=list(text_pages_dict.keys())
    )
    print("Ingestion completed successfully.")
    return collections

def clean_page_text(text):
    lines = text.splitlines()

    # Page numbers are usually among the first or last few non-empty lines.
    nonempty = [
        (index, line.strip())
        for index, line in enumerate(lines)
        if line.strip()
    ]
    boundary_lines = nonempty[:3] + nonempty[-3:]
    page_number_indexes = {
        index
        for index, line in boundary_lines
        if re.fullmatch(r"\d+", line)
    }

    cleaned_lines = []
    for index, line in enumerate(lines):
        if index in page_number_indexes:
            continue
        if re.search(
            r"AROHA\s+IAS|UPSC\s+PRELIMS|www\.arohaias\.com|Click Here to join Telegram",
            line,
            flags=re.IGNORECASE,
        ):
            continue
        cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


def ingest_chunked_text_to_db(text_pages_dict):
    """
    Ingests the extracted text into a database after chunking it.

    Args:
        text_pages_dict (dict): A dictionary containing page numbers as keys and extracted text as values.
    """
    # Implement your database ingestion logic here
    chromadb_client = chromadb.PersistentClient(path="./chroma_db")
    collections = chromadb_client.get_or_create_collection("NationalLeaders")
    documents = []
    metadatas = []
    ids = []

    for page_num, page_text in text_pages_dict.items():
        chunks = chunk_text_with_linebreaks(page_text, chunk_size=chunk_size, overlap=overlap)
        for chunk_num, chunk in enumerate(chunks):  

            documents.append(chunk)
            metadatas.append({"chunk": chunk_num, "pgno": int(page_num) + 1})
            ids.append(f"{page_num}_{chunk_num}")
    
    batch_size = 100
    for start in range(0, len(documents), batch_size):
        end = start + batch_size
        collections.upsert( # Updates the record with the new document and metadata
            documents=documents[start:end],
            metadatas=metadatas[start:end],
            ids=ids[start:end],
        )
        print(f"Ingested {min(end, len(documents))}/{len(documents)} chunks")

def delete_collection():
    """
    Deletes the "NationalLeaders" collection from the database.
    """
    chromadb_client = chromadb.PersistentClient(path="./chroma_db")
    existing = {
        item if isinstance(item, str) else item.name
        for item in chromadb_client.list_collections()
    }
    if "NationalLeaders" in existing:
        chromadb_client.delete_collection(name="NationalLeaders")
        print("Collection deleted successfully.")
    else:
        print("Collection not found.")

def query_db(query):
    """
    Queries the database for relevant documents based on the provided query.

    Args:
        query (str): The query string to search for relevant documents.
    """
    chromadb_client = chromadb.PersistentClient(path="./chroma_db")
    collections = chromadb_client.get_or_create_collection("NationalLeaders")
    results = collections.query(
        query_texts=[query],
        n_results=3  # Number of results to retrieve
    )
    return results

def generate_prompt(query, context):
    """
    Generates a prompt for the language model based on the query and context.

    Args:
        query (str): The query string.
        context (str): The context retrieved from the database.

    Returns:
        str: The generated prompt.
    """
    
    response = ollama.chat(model="qwen2.5:1.5b", 
                            messages=[{'role': 'system', 'content': "Answer using only the provided context. "
                    "If the answer is not present, clearly say you do not know.\n\n"
                    f"Context:\n{context}"},
                    {"role": "user", "content": q}])
    print(f"Response: {response['message']['content']}")

if __name__ == "__main__":

    delete_collection()
    pdfpath = "/mnt/d/TNPSC_FINAL/National Leaders.pdf"
    overlap = 200  # Number of overlapping characters between chunks
    chunk_size = 1000  # Size of each chunk
    text_pages_dict = extract_text_from_pdf(pdfpath)
    '''for page_num, page_text in text_pages_dict.items():
        print(f"Page {page_num}:\n{page_text}\n")'''
    
    ingest_chunked_text_to_db(text_pages_dict)
    query = ["Who was India's first prime minister?", "Who was the first president of India?","Tell about sardar vallabhai patel","Tell about mahatma gandhi"]
    
    # ====== Querying the database =====
    max_distance = 1.0  # Example only; tune this for your collection and metric
    for i,q in enumerate(query):
        results = query_db(q)
        matches = []
        # Chroma’s results are nested by query, so the code reads the first query’s results using [0]
        print(f"====== \nQuery {i+1}: {q} ========")
        for document, metadata, distance in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            print(f" Metadata: {metadata}, Distance: {distance}")
            if distance <= max_distance:
                matches.append((document, metadata, distance))
        if not matches:
            distances = results["distances"][0]
            if distances:
                print(
                    "No sufficiently relevant passages found. "
                    f"Closest distance: {min(distances):.4f}; "
                    f"current cutoff: {max_distance:.4f}"
                )
            else:
                print("No passages were returned by ChromaDB.")
        else:
            '''for document, metadata, distance in matches:
                print(f"Page {metadata['pgno']} (distance: {distance:.4f})")
                print(document)'''
            context = "\n\n".join(document for document, _, _ in matches)

            generate_prompt(q, context)


