from pathlib import Path

import ollama


EMBEDDING_MODEL = "hf.co/CompendiumLabs/bge-base-en-v1.5-gguf"
LANGUAGE_MODEL = "hf.co/bartowski/Llama-3.2-1B-Instruct-GGUF"
CHUNK_SIZE = 2
CHUNK_OVERLAP = 1
VECTOR_DB = []


def read_dataset():
    dataset_path = Path(__file__).with_name("cat_facts.txt")
    with dataset_path.open("r", encoding="utf-8") as file:
        dataset = [line.strip() for line in file if line.strip()]
    print(f"Loaded {len(dataset)} entries")
    return dataset


def create_overlapping_chunks(dataset, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    if chunk_size < 1:
        raise ValueError("chunk_size must be at least 1")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be at least 0 and smaller than chunk_size")

    chunks = []
    step = chunk_size - overlap
    for start in range(0, len(dataset), step):
        chunk = " ".join(dataset[start:start + chunk_size])
        if chunk:
            chunks.append(chunk)
        if start + chunk_size >= len(dataset):
            break
    return chunks


def add_chunk_to_database(chunk):
    embedding_response = ollama.embed(model=EMBEDDING_MODEL, input=chunk)
    embedding = embedding_response["embeddings"][0]
    VECTOR_DB.append((chunk, embedding))


def cosine_similarity(a, b):
    dot_product = sum(x * y for x, y in zip(a, b))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(y * y for y in b) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot_product / (norm_a * norm_b)


def retrieve(query, top_n=3):
    query_embedding_response = ollama.embed(model=EMBEDDING_MODEL, input=query)
    query_embedding = query_embedding_response["embeddings"][0]
    similarities = [
        (chunk, cosine_similarity(query_embedding, embedding))
        for chunk, embedding in VECTOR_DB
    ]
    similarities.sort(key=lambda item: item[1], reverse=True)
    return similarities[:top_n]


if __name__ == "__main__":
    dataset = read_dataset()
    chunks = create_overlapping_chunks(dataset)

    for i, chunk in enumerate(chunks):
        add_chunk_to_database(chunk)
        print(f"Added chunk {i + 1}/{len(chunks)} to the database")

    while True:
        input_query = input("\nAsk me a question: ")
        retrieved_knowledge = retrieve(input_query)

        print("Retrieved knowledge:")
        for chunk, similarity in retrieved_knowledge:
            print(f" - (similarity: {similarity:.2f}) {chunk}")

        formatted_context = "\n".join(
            f" - {chunk}" for chunk, _similarity in retrieved_knowledge
        )
        instruction_prompt = f"""You are a helpful chatbot.
Use only the following pieces of context to answer the question. Don't make up any new information:
{formatted_context}
"""

        stream = ollama.chat(
            model=LANGUAGE_MODEL,
            messages=[
                {"role": "system", "content": instruction_prompt},
                {"role": "user", "content": input_query},
            ],
            stream=True,
        )

        print("Chatbot response:")
        for chunk in stream:
            print(chunk["message"]["content"], end="", flush=True)
