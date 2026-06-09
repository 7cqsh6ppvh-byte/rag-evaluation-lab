# LangChain: Introduction

LangChain is a framework for building applications powered by large language models (LLMs). It provides a standard interface for chains, lots of integrations with other tools, and end-to-end chains for common applications.

## Key Concepts

### Chains
Chains are sequences of calls to an LLM or other utilities. LangChain provides a standard interface for chains.

### Agents
Agents use an LLM to determine which actions to take and in what order. They are more flexible than chains.

### Retrieval-Augmented Generation (RAG)
Retrieval-Augmented Generation (RAG) is a technique that enhances LLM outputs by retrieving relevant documents before generating responses. This grounds the model in external knowledge.

### Memory
Memory is the concept of persisting state between calls of a chain/agent.

## Embeddings

Embeddings are dense vector representations of text where semantically similar texts map to nearby points in the vector space. LangChain supports many embedding providers including OpenAI, Cohere, and open-source models.
