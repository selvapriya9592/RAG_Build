`To compare the similarity between two vectors, we can use cosine similarity, Euclidean distance, or other distance metrics.

# Install langchain and chromadb
`.python311/bin/python -m pip install langchain-text-splitters chromadb`

    `chromadb.Client() # creates temporary memory in a current directory
`client = chromadb.PersistentClient(path="./chroma_db") # present across restart until we delete
collections = client.get_create_collections(name="docs")
chromadb.delete_collection(name="docs")`
# Install pdf and doc readers
`pip install pypdf python-docx `

# Issues Faced
1. chromadb expect collection name to alphabets or numbers format. No special characters
2. ids --> must be string

04/12/2026 --> Results are not accurate. giving more info. Why to pass ids & metadata. 

# Python package
`source /mnt/d/selva_official/codebase/rag_python/.venv/bin/activate`