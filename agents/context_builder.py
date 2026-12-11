
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np


# Embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

# Chunking configuration
CHUNK_SIZE = 100
CHUNK_OVERLAP = 20
TOP_K = 5


def split_into_chunks(text):
    """
    Split Go source code into overlapping line-based chunks.
    Each chunk retains its original line-number range.
    """

    lines = text.splitlines()

    chunks = []
    step = CHUNK_SIZE - CHUNK_OVERLAP

    for start in range(0, len(lines), step):
        end = min(start + CHUNK_SIZE, len(lines))

        chunk_content = "\n".join(lines[start:end])

        if chunk_content.strip():
            chunk = (
                f"Lines {start + 1}-{end}:\n"
                f"{chunk_content}"
            )
            chunks.append(chunk)

        if end == len(lines):
            break

    return chunks


def build_context(go_files):
    """
    Read Go files, create overlapping chunks,
    generate embeddings and build a FAISS index.
    """

    chunks = []
    file_names = []

    for file_path in go_files:
        try:
            with open(
                file_path,
                "r",
                encoding="utf-8",
                errors="ignore"
            ) as file:

                text = file.read()

            file_chunks = split_into_chunks(text)

            for chunk in file_chunks:
                chunks.append(chunk)
                file_names.append(file_path)

        except OSError as error:
            print(
                f"Could not read {file_path}: {error}"
            )

    if not chunks:
        raise ValueError(
            "No readable Go code chunks found in the repository."
        )

    # Generate normalized embeddings
    embeddings = model.encode(
        chunks,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    embeddings = np.asarray(
        embeddings,
        dtype=np.float32
    )

    # Build cosine-similarity index
    dimension = embeddings.shape[1]

    index = faiss.IndexFlatIP(dimension)

    index.add(embeddings)

    print(f"Indexed {len(chunks)} code chunks.")

    return index, chunks, file_names


def search_context(
    query,
    index,
    chunks,
    file_names
):
    """
    Retrieve the most relevant code chunks
    using FAISS similarity search.
    """

    if index is None or index.ntotal == 0:
        return ""

    query_embedding = model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    query_embedding = np.asarray(
        query_embedding,
        dtype=np.float32
    )

    # Never request more results than available chunks
    k = min(TOP_K, index.ntotal)

    scores, indices = index.search(
        query_embedding,
        k
    )

    context_parts = []

    for score, idx in zip(
        scores[0],
        indices[0]
    ):

        # Ignore invalid FAISS indices
        if idx < 0 or idx >= len(chunks):
            continue

        context_parts.append(
            f"\nFILE: {file_names[idx]}\n"
            f"SIMILARITY: {float(score):.4f}\n"
            f"{chunks[idx]}\n"
        )

    return "\n".join(context_parts)
