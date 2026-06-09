# Vector Search

Vector search converts text into high-dimensional embeddings and finds nearest neighbors using cosine similarity or Euclidean distance. It enables semantic search — finding documents by meaning rather than exact keyword matches.

## How It Works

1. **Embedding Generation**: Text is converted to a fixed-length vector by an embedding model
2. **Indexing**: Vectors are stored in a specialized index structure (e.g., HNSW, IVFFlat)
3. **Querying**: A query is embedded and the index returns the k-nearest neighbors

## pgvector

pgvector is a PostgreSQL extension that adds vector similarity search capabilities, supporting IVFFlat and HNSW indexes. It allows storing embeddings alongside relational data.

## Distance Metrics

- **Cosine Similarity**: Measures the angle between vectors. Range: [-1, 1]
- **Euclidean Distance**: Straight-line distance between vectors. Range: [0, ∞)
- **Dot Product**: Sum of element-wise products. Higher is more similar.
