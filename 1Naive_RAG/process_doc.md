# Install python 
# Install Ollama
# pull models
# pip install ollama (to use in python)

# Drawbacks
This may not always give the best results, especially when each chunks contains a lot of information.

To address this issue, we can use a reranking model to re-rank the retrieved chunks based on their relevance to the query.

The database is stored in memory, which may not be scalable for large datasets. We can use a more efficient vector database such as Qdrant, Pinecone, pgvector