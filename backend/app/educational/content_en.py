"""
Educational content for the RAG Learning Lab.

This module contains all the teaching material structured by stage
of the RAG pipeline. The content is consumed by the UI to teach
users how each phase of the process works.
"""

from typing import Optional


EN_CONTENT: dict[str, dict] = {
    # ------------------------------------------------------------------
    # EXTRACTION
    # ------------------------------------------------------------------
    "extraction": {
        "stage": "extraction",
        "title": "Text Extraction",
        "description": (
            "Text extraction is the first step of the RAG pipeline: "
            "converting documents in various formats (PDF, DOCX, HTML, TXT) "
            "into usable plain text. The quality of this stage sets the "
            "ceiling for the entire system, because no downstream step "
            "can recover information that was lost here."
        ),
        "key_concepts": [
            {
                "title": "Source formats",
                "explanation": (
                    "Each format comes with its own challenges. PDFs may contain "
                    "text as images (requiring OCR), DOCX files have an internal "
                    "XML structure, and HTML mixes content with markup. Understanding "
                    "the source format is key to choosing the right extraction "
                    "strategy."
                ),
            },
            {
                "title": "Clean extraction vs. raw extraction",
                "explanation": (
                    "Raw extraction dumps all content as-is, including headers, "
                    "footers, page numbers, and artifacts. Clean extraction applies "
                    "heuristics to remove noise, but runs the risk of discarding "
                    "relevant content. The right balance between the two depends "
                    "on the type of document."
                ),
            },
            {
                "title": "Structure preservation",
                "explanation": (
                    "Some documents have meaningful structure: headings, lists, "
                    "tables. Preserving that structure helps downstream stages "
                    "like heading-based chunking. Losing it forces the use of "
                    "less precise segmentation strategies."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Raw extraction",
                "pros": [
                    "No content from the original document is lost",
                    "Simple and reproducible process",
                    "Useful as a baseline for comparison",
                ],
                "cons": [
                    "Includes noise: repeated headers, footers, page numbers",
                    "May contain unreadable characters or formatting artifacts",
                    "Paragraphs may appear merged or in the wrong order",
                ],
            },
            {
                "option": "Clean extraction",
                "pros": [
                    "More readable text, ready for processing",
                    "Less noise improves chunking and search quality",
                    "Reduces text size, saving tokens",
                ],
                "cons": [
                    "Risk of accidentally removing relevant content",
                    "Cleaning heuristics may not work well with every document type",
                    "Requires tuning depending on the document type",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Compare raw vs. clean extraction",
                "description": (
                    "Upload the same document and observe the difference between "
                    "the raw text and the cleaned text. Look for content that was "
                    "lost or noise that was correctly removed."
                ),
                "steps": [
                    "Upload a PDF document that has headers and footers",
                    "Examine the extracted text in raw mode",
                    "Enable cleaning and compare the result",
                    "Verify that no important content was lost",
                ],
            },
            {
                "title": "Test with and without header removal",
                "description": (
                    "Repeated headers on every page contaminate the chunks. "
                    "Try removing them and observe how the coherence of the "
                    "resulting text improves."
                ),
                "steps": [
                    "Upload a document with a repeated header on every page",
                    "Extract without removing headers and review the generated chunks",
                    "Enable header removal and compare",
                    "Notice how the quality of the chunks changes",
                ],
            },
        ],
        "what_to_observe": [
            "Missing content: paragraphs or sections that disappeared during extraction",
            "Unreadable text: strange characters, broken encoding, or meaningless symbols",
            "Merged paragraphs: two distinct paragraphs that appear as one",
            "Residual noise: page numbers, repeated headers, duplicated footnotes",
            "Content order: whether the text follows the logical flow of the original document",
        ],
    },
    # ------------------------------------------------------------------
    # PREPROCESSING
    # ------------------------------------------------------------------
    "preprocessing": {
        "stage": "preprocessing",
        "title": "Text Preprocessing",
        "description": (
            "Preprocessing transforms the extracted text to improve "
            "retrieval quality. It includes operations such as normalizing "
            "letter case, removing special characters, and segmenting sections. "
            "Each transformation involves a trade-off between uniformity "
            "and information preservation."
        ),
        "key_concepts": [
            {
                "title": "Why preprocessing matters",
                "explanation": (
                    "Good preprocessing improves search quality by reducing "
                    "superficial variation in the text. If 'RAG' and 'rag' are "
                    "treated as different words, the system may miss relevant "
                    "results. But over-normalizing can strip away useful "
                    "information."
                ),
            },
            {
                "title": "Text normalization",
                "explanation": (
                    "This includes converting to lowercase, removing accents, "
                    "expanding abbreviations, and unifying date formats. Each "
                    "operation reduces text variety at the cost of losing "
                    "nuance."
                ),
            },
            {
                "title": "Section-based segmentation",
                "explanation": (
                    "Splitting the document into logical sections before chunking "
                    "ensures that each chunk belongs to a coherent section. "
                    "This is especially useful in long documents with clear "
                    "structure, such as manuals or reports."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Convert to lowercase",
                "pros": [
                    "Improves matching: 'Python' and 'python' are treated equally",
                    "Reduces the dimensionality of the vocabulary",
                    "Simple to implement and conceptually reversible",
                ],
                "cons": [
                    "Proper nouns are lost: 'Apple' (company) vs 'apple' (fruit)",
                    "Acronyms lose their meaning: 'NASA' becomes 'nasa'",
                    "In some languages, capitalization carries semantic weight",
                ],
            },
            {
                "option": "Remove special characters",
                "pros": [
                    "Reduces noise in the text",
                    "Avoids tokenization issues",
                    "Improves embedding consistency",
                ],
                "cons": [
                    "Mathematical formulas and source code are lost",
                    "Symbols like '@', '#', and '$' can be semantically relevant",
                    "URLs and email addresses become unusable",
                ],
            },
            {
                "option": "Remove stopwords",
                "pros": [
                    "Reduces text size",
                    "Can improve precision in keyword-based search",
                ],
                "cons": [
                    "Modern embedding models already handle stopwords well",
                    "Phrases like 'to be or not to be' lose their meaning entirely",
                    "Can negatively affect contextual embeddings",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Compare with and without lowercasing",
                "description": (
                    "Process the same text with and without lowercasing. "
                    "Search for a term that appears in both forms and compare "
                    "the retrieval results."
                ),
                "steps": [
                    "Upload a document containing proper nouns and acronyms",
                    "Process with lowercasing enabled",
                    "Process without lowercasing and compare the resulting chunks",
                    "Search for a proper noun and observe the differences",
                ],
            },
            {
                "title": "Test section-based segmentation",
                "description": (
                    "Use a document with clear structure (headings, subheadings) "
                    "and compare the results of section-based segmentation vs. "
                    "no segmentation."
                ),
                "steps": [
                    "Upload a document with well-defined sections",
                    "Process without segmentation and examine the chunks",
                    "Enable section-based segmentation",
                    "Compare whether the chunks respect the logical boundaries of the document",
                ],
            },
        ],
        "what_to_observe": [
            "Information loss: proper nouns, acronyms, or data that disappear",
            "Structural preservation: whether sections and paragraphs maintain their coherence",
            "Search impact: whether results improve or worsen after preprocessing",
            "Text size: how much the volume is reduced and whether the reduction is desirable",
        ],
    },
    # ------------------------------------------------------------------
    # CHUNKING  (most extensive section due to its importance)
    # ------------------------------------------------------------------
    "chunking": {
        "stage": "chunking",
        "title": "Chunking: Text Segmentation",
        "description": (
            "Chunking is arguably the most critical stage of the RAG pipeline. "
            "It involves splitting the text into fragments (chunks) that will "
            "be individually indexed and retrieved. The size, strategy, and "
            "overlap of the chunks directly determine the quality of the "
            "generated answers: chunks that are too small lose context, "
            "and chunks that are too large dilute the relevant information."
        ),
        "key_concepts": [
            {
                "title": "What chunking is and why it matters",
                "explanation": (
                    "When a user asks a question, the RAG system does not search "
                    "the entire document -- it searches individual chunks. If the "
                    "answer spans two chunks with no overlap, the system may fail "
                    "to find it. If a chunk is too long, the answer gets diluted "
                    "among irrelevant information. Chunking defines the 'units of "
                    "knowledge' in the system."
                ),
            },
            {
                "title": "The chunk size trade-off",
                "explanation": (
                    "Small chunks (100-200 tokens) are more precise but lose "
                    "context. Large chunks (800-1500 tokens) preserve context "
                    "but may mix different topics and dilute relevance. There "
                    "is no universally optimal size -- it depends on the document "
                    "type, the kinds of questions expected, and the embedding "
                    "model being used."
                ),
            },
            {
                "title": "Overlap",
                "explanation": (
                    "Overlap is the amount of text shared between consecutive "
                    "chunks. It exists to solve a fundamental problem: when an "
                    "important idea falls right at the boundary between two "
                    "chunks, without overlap that idea gets cut off and neither "
                    "chunk contains it in full. An overlap of 10-20%% of the "
                    "chunk size is usually a good starting point. Too much "
                    "overlap creates redundancy and inflates the index; too "
                    "little overlap risks losing information at the edges."
                ),
            },
            {
                "title": "Chunking strategies",
                "explanation": (
                    "There are multiple strategies, each optimized for different "
                    "types of content. Choosing the right strategy is just as "
                    "important as choosing the right chunk size. A technical "
                    "document with clear sections benefits from heading-based "
                    "chunking; a flowing narrative text may work better with "
                    "paragraph-based or semantic chunking."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Fixed-size chunking (fixed_size)",
                "pros": [
                    "Simple and predictable: every chunk has the same size",
                    "Easy to implement and debug",
                    "Works reasonably well as a baseline",
                    "Precise control over the number of tokens per chunk",
                ],
                "cons": [
                    "Cuts sentences and paragraphs in half without respecting natural boundaries",
                    "A chunk may start in the middle of one idea and end in the middle of another",
                    "Does not leverage the document's structure",
                    "May separate a question from its answer in an FAQ",
                ],
            },
            {
                "option": "Paragraph-based chunking (paragraph)",
                "pros": [
                    "Respects natural text boundaries",
                    "Each chunk tends to contain a complete idea",
                    "Does not require additional structural information",
                    "Good default choice for narrative text",
                ],
                "cons": [
                    "Chunk sizes are variable and unpredictable",
                    "Very short paragraphs produce chunks with little context",
                    "Very long paragraphs may exceed the embedding limit",
                    "Does not work well with text that lacks clear paragraphs",
                ],
            },
            {
                "option": "Heading-based chunking (heading)",
                "pros": [
                    "Leverages the logical structure of the document",
                    "Each chunk corresponds to a coherent thematic section",
                    "Makes it easy to assign metadata (section title)",
                    "Ideal for technical documents, manuals, and reports",
                ],
                "cons": [
                    "Requires the document to have well-defined headings",
                    "Very long sections produce oversized chunks that need further splitting",
                    "Very short sections produce chunks with little context",
                    "Does not work with documents that lack a heading structure",
                ],
            },
            {
                "option": "Semantic chunking (semantic)",
                "pros": [
                    "Groups content by actual topical similarity",
                    "Automatically detects topic shifts",
                    "Produces chunks with high internal coherence",
                    "Does not depend on the document's surface structure",
                ],
                "cons": [
                    "Computationally expensive: requires computing embeddings for each sentence",
                    "Less predictable: boundaries depend on the embedding model",
                    "Can be hard to debug when it produces unexpected results",
                    "The similarity threshold for splitting requires calibration",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Compare chunk_size 200 vs 800",
                "description": (
                    "Change the chunk size and observe how it affects the number "
                    "of chunks generated, their content, and the quality of "
                    "retrieval. This is the most revealing experiment for "
                    "understanding the impact of chunk size."
                ),
                "steps": [
                    "Set chunk_size to 200 and process your document",
                    "Note how many chunks were generated and review their content",
                    "Change chunk_size to 800 and reprocess the same document",
                    "Compare: how many chunks are there now? Are the chunks more coherent?",
                    "Ask the same question with both configurations and compare the results",
                ],
            },
            {
                "title": "Test overlap of 0 vs significant overlap",
                "description": (
                    "Removing the overlap reveals the problem of information "
                    "being cut at the edges. This experiment will help you "
                    "understand why overlap exists."
                ),
                "steps": [
                    "Set overlap to 0 and chunk_size to 300",
                    "Search for an idea that you know is in the document",
                    "If you cannot find it, check the edges of the chunks: is it split across them?",
                    "Now set overlap to 50 and reprocess",
                    "Repeat the search and observe whether it is found now",
                ],
            },
            {
                "title": "Paragraph-based vs heading-based chunking",
                "description": (
                    "Use a document with clear structure (headings and subheadings) "
                    "and compare how each strategy divides the content."
                ),
                "steps": [
                    "Upload a document with clear sections and subsections",
                    "Apply paragraph-based chunking and review the chunks",
                    "Apply heading-based chunking to the same document",
                    "Compare: does heading-based chunking respect the thematic sections better?",
                    "Ask a specific question about a section and compare which strategy retrieves it best",
                ],
            },
            {
                "title": "Try semantic chunking",
                "description": (
                    "Semantic chunking automatically detects topic shifts. "
                    "Compare the boundaries the model selects with the natural "
                    "boundaries you would identify as a reader."
                ),
                "steps": [
                    "Upload a document that mixes several topics in continuous text",
                    "Apply semantic chunking",
                    "Review the chunks: do the boundaries align with the actual topic changes?",
                    "Compare with fixed-size chunking on the same text",
                    "Observe whether semantic chunking produces more thematically coherent chunks",
                ],
            },
        ],
        "what_to_observe": [
            "Number of chunks: how it changes when you modify the size and strategy",
            "Size distribution: are all chunks similar in length, or is there a lot of variation?",
            "Internal coherence: does each chunk address a single topic or mix several?",
            "Information at the edges: are there ideas split across two consecutive chunks?",
            "Impact on retrieval: do the retrieved chunks actually contain the answer?",
            "Redundancy: with high overlap, how much information is repeated between chunks?",
        ],
    },
    # ------------------------------------------------------------------
    # METADATA
    # ------------------------------------------------------------------
    "metadata": {
        "stage": "metadata",
        "title": "Metadata Enrichment",
        "description": (
            "Metadata is additional information associated with each chunk "
            "to improve retrieval and organization. It can include the "
            "section title, document name, date, topic tags, or sensitivity "
            "classification. Good metadata enables precise filtering and "
            "prioritization of results."
        ),
        "key_concepts": [
            {
                "title": "What metadata is and why it matters",
                "explanation": (
                    "Metadata is 'data about data'. In a RAG system, each "
                    "chunk has its textual content (what is searched semantically) "
                    "and its metadata (what allows filtering, sorting, and "
                    "contextualizing). Without metadata, the only way to search "
                    "is by text similarity. With metadata, you can narrow the "
                    "search: 'only in chapter 3', 'only documents from 2024', "
                    "'only public content'."
                ),
            },
            {
                "title": "Automatic vs. manual metadata",
                "explanation": (
                    "Automatic metadata is generated without human intervention: "
                    "file name, creation date, page number, chunk size. Manual "
                    "metadata is added by a user: topic tags, sensitivity "
                    "classification, notes. Automatic metadata is scalable but "
                    "generic; manual metadata is precise but costly to maintain."
                ),
            },
            {
                "title": "Metadata filtering during retrieval",
                "explanation": (
                    "During search, metadata allows pre-filters to be applied "
                    "before the semantic search. For example, if a user only "
                    "has access to public documents, you can filter by "
                    "sensitivity before searching. This improves both the "
                    "precision and the security of the system."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Rich metadata (heavy)",
                "pros": [
                    "More filtering and faceting options",
                    "Better retrieval precision",
                    "Facilitates access control and governance",
                    "Enables analytics on the indexed content",
                ],
                "cons": [
                    "Higher maintenance and update cost",
                    "Risk of outdated or incorrect metadata",
                    "Increases the complexity of the ingestion pipeline",
                    "Can slow down indexing if there are too many fields",
                ],
            },
            {
                "option": "Minimal metadata",
                "pros": [
                    "Simple to implement and maintain",
                    "Fewer points of failure",
                    "Faster ingestion pipeline",
                    "Lower storage cost",
                ],
                "cons": [
                    "Limited filtering options",
                    "Does not allow granular access control",
                    "Hard to implement faceted search",
                    "Lower retrieval precision",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Filter by document section",
                "description": (
                    "Assign section metadata to the chunks and then filter "
                    "the search by section. Observe how precision changes."
                ),
                "steps": [
                    "Process a document with heading-based chunking to generate section metadata",
                    "Run a search without filters and observe the results",
                    "Repeat the same search filtering by a specific section",
                    "Compare precision: did the filter remove irrelevant results?",
                ],
            },
            {
                "title": "Add custom tags",
                "description": (
                    "Add manual topic tags to some chunks and use those "
                    "tags to filter results."
                ),
                "steps": [
                    "Select some chunks and assign topic tags to them",
                    "Run a search filtering by a tag",
                    "Observe whether the results are more relevant than without the filter",
                    "Try combining metadata filters with semantic search",
                ],
            },
            {
                "title": "Test sensitivity classification",
                "description": (
                    "Classify chunks by sensitivity level and simulate "
                    "access restrictions during retrieval."
                ),
                "steps": [
                    "Classify some chunks as 'confidential' or 'restricted'",
                    "Run a search as a user with full access and note the results",
                    "Repeat the search simulating a user with limited access",
                    "Verify that restricted chunks do not appear in the second search",
                ],
            },
        ],
        "what_to_observe": [
            "Filtering precision: do metadata filters remove noise without losing relevant results?",
            "Metadata coverage: do all chunks have useful metadata, or are there gaps?",
            "Consistency: is the automatic metadata coherent across chunks from the same document?",
            "Retrieval impact: how much does precision improve when using metadata filters?",
        ],
    },
    # ------------------------------------------------------------------
    # INDEXING
    # ------------------------------------------------------------------
    "indexing": {
        "stage": "indexing",
        "title": "Indexing and Embeddings",
        "description": (
            "Indexing converts text chunks into numerical representations "
            "(embeddings) and stores them in a vector store that enables "
            "similarity-based search. This is the step that transforms "
            "human-readable text into machine-comparable vectors."
        ),
        "key_concepts": [
            {
                "title": "Embeddings: from text to numbers",
                "explanation": (
                    "An embedding is a vector of numbers (for example, 768 or "
                    "1536 dimensions) that represents the meaning of a text. "
                    "Texts with similar meanings produce vectors that are close "
                    "together in vector space. This makes it possible to search "
                    "by meaning rather than by exact word matching. The sentence "
                    "'the cat sleeps' will be close to 'the feline rests' even "
                    "though they share no words."
                ),
            },
            {
                "title": "Vector stores and similarity search",
                "explanation": (
                    "A vector store is a database optimized for finding the "
                    "vectors closest to a query vector. It uses algorithms like "
                    "HNSW or IVF to perform this search efficiently without "
                    "comparing against every vector. The most common metric is "
                    "cosine similarity, which measures the angle between two "
                    "vectors while ignoring their magnitude."
                ),
            },
            {
                "title": "TF-IDF vs. neural embeddings",
                "explanation": (
                    "TF-IDF is a classic method that represents texts as sparse "
                    "vectors based on word frequency. It is fast and does not "
                    "require a GPU, but it cannot capture synonyms or meaning. "
                    "Neural embeddings (such as those from OpenAI or Sentence "
                    "Transformers) produce dense vectors that capture semantic "
                    "meaning, but they are more expensive to compute."
                ),
            },
            {
                "title": "2D embedding visualization",
                "explanation": (
                    "2D visualizations (using t-SNE or UMAP) project the "
                    "high-dimensional vectors into 2 dimensions so you can "
                    "view them on a plot. This is useful for identifying clusters "
                    "and patterns, BUT it has an important limitation: the "
                    "projection loses information. Two points that appear close "
                    "in 2D might not actually be close in the original space, "
                    "and vice versa. Use the visualization for general intuitions, "
                    "not for precise conclusions about distances."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Neural embeddings (semantic)",
                "pros": [
                    "Capture meaning: synonyms and paraphrases work",
                    "Handle natural language queries well",
                    "Work across languages with multilingual models",
                    "Represent nuance and context",
                ],
                "cons": [
                    "Require more computational resources (GPU ideal)",
                    "Have a token limit per text (e.g. 512 tokens)",
                    "Are a 'black box': hard to understand why two texts are similar",
                    "May carry biases from the training corpus",
                ],
            },
            {
                "option": "TF-IDF (frequency-based)",
                "pros": [
                    "Fast and lightweight: no GPU or heavy models required",
                    "Transparent: you can see exactly which words contribute to the score",
                    "Excellent for exact matching of technical terms",
                    "No text length limit",
                ],
                "cons": [
                    "Does not capture synonyms: 'car' and 'automobile' are different words",
                    "Does not understand context or word order",
                    "Vectors are very large (dimension = vocabulary size)",
                    "Does not work well with natural language queries",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Index and visualize embeddings",
                "description": (
                    "Index your document and look at the 2D visualization. "
                    "Search for patterns: chunks on the same topic should "
                    "appear together."
                ),
                "steps": [
                    "Process a complete document through the indexing stage",
                    "Examine the 2D embedding visualization",
                    "Identify clusters: do they correspond to topics in the document?",
                    "Look for outliers: are there chunks that are far from all others?",
                    "Remember: 2D distance is approximate, not exact",
                ],
            },
            {
                "title": "Compare TF-IDF vs semantic embeddings",
                "description": (
                    "If both are available, index with each method and "
                    "compare how they respond to the same query."
                ),
                "steps": [
                    "Index the document with semantic embeddings",
                    "Run a search with a natural phrase: 'how does the process work'",
                    "Index the same document with TF-IDF",
                    "Repeat the same search and compare the results",
                    "Try a search with exact terms and compare again",
                ],
            },
        ],
        "what_to_observe": [
            "Clusters in the visualization: do thematically related chunks group together?",
            "Outliers: are there isolated chunks? This may indicate atypical content or noise",
            "Dimensionality: remember you are viewing a 2D projection of hundreds of dimensions",
            "TF-IDF vs semantic differences: which type of query works better with each method?",
            "Indexing time: how long does it take with different embedding models?",
        ],
    },
    # ------------------------------------------------------------------
    # RETRIEVAL
    # ------------------------------------------------------------------
    "retrieval": {
        "stage": "retrieval",
        "title": "Information Retrieval",
        "description": (
            "Retrieval is the moment when the system searches for the most "
            "relevant chunks to answer a question. The retrieval strategy, "
            "the number of results (top_k), and the filters applied determine "
            "what information reaches the generative model and, therefore, "
            "the quality of the final answer."
        ),
        "key_concepts": [
            {
                "title": "Retrieval strategies",
                "explanation": (
                    "There are several strategies: vector search (semantic) "
                    "finds chunks by meaning similarity; BM25 searches by "
                    "keyword matching; hybrid search combines both; and "
                    "filtered search applies metadata constraints before or "
                    "after the semantic search. Each has distinct strengths."
                ),
            },
            {
                "title": "Similarity scores",
                "explanation": (
                    "Each retrieved chunk has a score indicating how relevant "
                    "it is to the query. In vector search, this is usually "
                    "cosine similarity (0 to 1, where 1 is identical). A "
                    "high score does not guarantee that the chunk contains "
                    "the answer -- it only indicates semantic similarity to "
                    "the question. It is important to review the chunks, not "
                    "just trust the scores."
                ),
            },
            {
                "title": "The top_k parameter",
                "explanation": (
                    "top_k determines how many chunks are retrieved. A low "
                    "top_k (3-5) is more precise but may miss relevant "
                    "information. A high top_k (10-20) retrieves more context "
                    "but includes less relevant chunks that can confuse the "
                    "generative model. Also, more chunks means more tokens, "
                    "which increases cost and may exceed the LLM's context "
                    "window."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Vector search (semantic)",
                "pros": [
                    "Finds semantically relevant results even when they share no words",
                    "Works well with natural language questions",
                    "Handles synonyms and paraphrases automatically",
                ],
                "cons": [
                    "May miss exact matches of technical terms",
                    "Scores can be misleading: high similarity does not imply relevance",
                    "Depends on the quality of the embedding model",
                ],
            },
            {
                "option": "BM25 (keyword search)",
                "pros": [
                    "Excellent for technical terms, codes, and proper names",
                    "Transparent: you can see which words contribute to the score",
                    "Fast and does not require embedding models",
                ],
                "cons": [
                    "Does not understand synonyms: 'car' and 'vehicle' are different",
                    "Does not handle natural language questions well",
                    "Sensitive to the exact vocabulary of the document",
                ],
            },
            {
                "option": "Hybrid search (vector + BM25)",
                "pros": [
                    "Combines the best of both worlds",
                    "Captures both semantic similarity and exact matching",
                    "More robust across different types of queries",
                ],
                "cons": [
                    "Requires calibrating the relative weight of each component",
                    "Greater implementation complexity",
                    "Can be slower than a single strategy",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Compare vector search vs BM25",
                "description": (
                    "Ask the same question with both strategies and compare "
                    "the retrieved chunks and their scores."
                ),
                "steps": [
                    "Choose a question that combines technical terms with natural language",
                    "Run the search with the vector strategy",
                    "Run the same search with BM25",
                    "Compare the results: are they the same chunks? In the same order?",
                    "Identify which strategy found the most relevant information",
                ],
            },
            {
                "title": "Add metadata filters",
                "description": (
                    "Add metadata filters to the search and observe how "
                    "the precision of the results changes."
                ),
                "steps": [
                    "Run a broad search without filters and note the results",
                    "Add a metadata filter (e.g., section, date, type)",
                    "Repeat the same search with the filter enabled",
                    "Compare: did the filter remove noise without losing relevant results?",
                ],
            },
            {
                "title": "Vary top_k and observe the relevance drop-off",
                "description": (
                    "Gradually increase top_k and observe how the relevance "
                    "of the results decreases as you move further from the "
                    "best chunks."
                ),
                "steps": [
                    "Set top_k to 3 and run a search",
                    "Check the relevance of each chunk: are they all useful?",
                    "Increase top_k to 5, then to 10",
                    "Note at which position the chunks stop being relevant",
                    "Observe how the scores drop: is there a natural 'cutoff' in relevance?",
                ],
            },
        ],
        "what_to_observe": [
            "Score distribution: is there a clear cutoff between relevant and irrelevant chunks?",
            "Actual relevance vs score: does a high score always correspond to a useful chunk?",
            "False positives: chunks with a high score but content irrelevant to the question",
            "Coverage: is the complete answer contained in the retrieved chunks, or is information missing?",
            "Effect of top_k: beyond what value do additional results become just noise?",
        ],
    },
    # ------------------------------------------------------------------
    # GENERATION
    # ------------------------------------------------------------------
    "generation": {
        "stage": "generation",
        "title": "Answer Generation",
        "description": (
            "Generation is the final stage of the RAG pipeline: the "
            "retrieved chunks are taken, a prompt is built with the context "
            "and the user's question, and it is sent to a large language "
            "model (LLM) to generate an answer grounded in the retrieved "
            "content."
        ),
        "key_concepts": [
            {
                "title": "The full RAG process: context + question = answer",
                "explanation": (
                    "The generative model receives a prompt that includes: "
                    "(1) the retrieved chunks as context, (2) the user's "
                    "question, and (3) instructions on how to respond. The "
                    "model uses the context to ground its answer, reducing "
                    "hallucinations compared to answering without context."
                ),
            },
            {
                "title": "Grounding and hallucinations",
                "explanation": (
                    "Grounding means that the answer is based on the "
                    "information provided in the context, not on the model's "
                    "general knowledge. A hallucination occurs when the model "
                    "generates information that is not in the context and that "
                    "may be incorrect. Prompt design and the quality of the "
                    "retrieved chunks are the main factors for minimizing "
                    "hallucinations."
                ),
            },
            {
                "title": "Prompt engineering for RAG",
                "explanation": (
                    "The prompt that wraps the context and the question is "
                    "crucial. A good prompt instructs the model to: answer "
                    "only with information from the context, indicate when it "
                    "does not have enough information, cite sources, and "
                    "maintain an appropriate tone. Small changes in the prompt "
                    "can produce large differences in the quality of the "
                    "answers."
                ),
            },
            {
                "title": "Impact of chunk selection",
                "explanation": (
                    "The quality of the answer depends directly on the "
                    "selected chunks. If the chunks do not contain the "
                    "answer, the model cannot invent it correctly (or if it "
                    "does, it will be a hallucination). If the chunks contain "
                    "too much irrelevant information, the answer can become "
                    "diffuse or lose focus. The entire preceding pipeline "
                    "culminates here."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Broad context (many chunks)",
                "pros": [
                    "Higher chance of including all the necessary information",
                    "The model can synthesize information from multiple sources",
                    "Reduces the risk of missing important details",
                ],
                "cons": [
                    "Higher cost due to token consumption",
                    "The model may lose focus amid too much information",
                    "May exceed the LLM's context window",
                    "Irrelevant chunks can introduce noise into the answer",
                ],
            },
            {
                "option": "Narrow context (few selected chunks)",
                "pros": [
                    "More focused and concise answers",
                    "Lower cost due to fewer tokens",
                    "Less risk of the model being distracted by irrelevant information",
                ],
                "cons": [
                    "Risk of losing relevant information that was not retrieved",
                    "The model may not have enough context to answer completely",
                    "Answers may be incomplete if the information is spread across chunks",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Compare answers with different retrieval strategies",
                "description": (
                    "Use the same question but change the retrieval strategy "
                    "to see how it affects the generated answer."
                ),
                "steps": [
                    "Choose a question that requires specific information from the document",
                    "Generate an answer using vector search with top_k=3",
                    "Generate another answer using BM25 with top_k=3",
                    "Generate a third one using hybrid search",
                    "Compare the three answers: which is the most accurate? Which hallucinates the most?",
                ],
            },
            {
                "title": "Detect hallucinations",
                "description": (
                    "Ask a question whose answer is NOT in the document "
                    "and observe whether the model hallucinates or "
                    "acknowledges that it does not have the information."
                ),
                "steps": [
                    "Formulate a question about a topic that does not appear in your document",
                    "Generate the answer and review it carefully",
                    "Check: did the model indicate that it does not have the information?",
                    "Or did it invent a plausible but incorrect answer?",
                    "Try different prompts to see which one handles this situation best",
                ],
            },
        ],
        "what_to_observe": [
            "Source attribution: does the answer indicate where the information came from?",
            "Factual accuracy: is the answer consistent with the content of the chunks?",
            "Hallucinations: is there information in the answer that is not in any chunk?",
            "Completeness: does the answer address all aspects of the question?",
            "Prompt effect: how does the answer change when you modify the prompt instructions?",
        ],
    },
    # ------------------------------------------------------------------
    # SENSITIVITY
    # ------------------------------------------------------------------
    "sensitivity": {
        "stage": "sensitivity",
        "title": "Sensitivity Classification",
        "description": (
            "Sensitivity classification assigns a confidentiality level "
            "to each chunk of content. This enables access control during "
            "retrieval, ensuring that users only see information they are "
            "authorized to access."
        ),
        "key_concepts": [
            {
                "title": "What sensitivity classification is",
                "explanation": (
                    "It is the process of labeling each text fragment with "
                    "a confidentiality level. This can be done manually "
                    "(a human reviews and classifies) or automatically (a "
                    "model detects patterns such as identification numbers, "
                    "financial data, or personal information)."
                ),
            },
            {
                "title": "Sensitivity levels",
                "explanation": (
                    "Typical levels are: Public (anyone can see it), Internal "
                    "(employees only), Confidential (restricted access), "
                    "Restricted (authorized individuals only), and PII "
                    "(personally identifiable information requiring legal "
                    "protection). Each organization can define its own levels "
                    "according to its security policies."
                ),
            },
            {
                "title": "Sensitivity and retrieval filtering",
                "explanation": (
                    "During retrieval, the system can filter chunks based on "
                    "the user's access level. A user with 'internal' access "
                    "should not see chunks classified as 'confidential' or "
                    "'restricted'. This filtering is applied BEFORE the "
                    "semantic search to prevent information leaks, even at "
                    "the score level."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Strict classification (conservative)",
                "pros": [
                    "Minimizes the risk of sensitive information leaks",
                    "Complies with privacy regulations (GDPR, etc.)",
                    "Builds trust in the system",
                ],
                "cons": [
                    "May over-classify and unnecessarily restrict content",
                    "Reduces the amount of information available for retrieval",
                    "Higher operational burden to manage classifications",
                ],
            },
            {
                "option": "Permissive classification",
                "pros": [
                    "More content available for retrieval",
                    "Lower operational burden",
                    "More complete answers thanks to access to more information",
                ],
                "cons": [
                    "Higher risk of exposing sensitive information",
                    "May violate privacy regulations",
                    "Hard to justify in security audits",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Classify and filter by sensitivity",
                "description": (
                    "Classify some chunks as confidential and observe how "
                    "the system handles them during retrieval."
                ),
                "steps": [
                    "Select chunks that contain sensitive information (names, data, etc.)",
                    "Classify those chunks as 'confidential' or 'restricted'",
                    "Run a search as a user with full access and note the results",
                    "Repeat as a user with limited access (e.g., 'public' only)",
                    "Verify that confidential chunks do not appear in the second search",
                ],
            },
            {
                "title": "Detect PII automatically",
                "description": (
                    "Test automatic detection of personally identifiable "
                    "information and verify its accuracy."
                ),
                "steps": [
                    "Upload a document containing names, emails, or phone numbers",
                    "Run the automatic PII classification",
                    "Review which chunks were flagged and whether the detection was correct",
                    "Look for false positives (chunks flagged that do not contain PII)",
                    "Look for false negatives (PII that was not detected)",
                ],
            },
        ],
        "what_to_observe": [
            "Filtered chunks: are restricted chunks correctly excluded based on the user's access level?",
            "Access control simulation: does the system behave differently depending on the user profile?",
            "Automatic classification accuracy: how many false positives and negatives are there?",
            "Coverage impact: how much information is lost when sensitivity filters are applied?",
            "Consistency: do similar chunks receive the same classification?",
        ],
    },
}


def get_educational_content(stage: str) -> dict:
    """Return the educational content for a pipeline stage.

    Args:
        stage: Stage identifier. Valid values:
            extraction, preprocessing, chunking, metadata,
            indexing, retrieval, generation, sensitivity.

    Returns:
        Dictionary with the structured educational content.
        If the stage does not exist, returns a dict with basic
        information indicating that the content is not available.
    """
    content = EN_CONTENT.get(stage)
    if content is not None:
        return content

    return {
        "stage": stage,
        "title": f"Stage: {stage}",
        "description": (
            f"The educational content for stage '{stage}' is not yet "
            "available. The available stages are: "
            + ", ".join(sorted(EN_CONTENT.keys()))
            + "."
        ),
        "key_concepts": [],
        "pros_cons": [],
        "experiments": [],
        "what_to_observe": [],
    }


def get_all_stages() -> list[str]:
    """Return the list of all available stages in logical order."""
    return [
        "extraction",
        "preprocessing",
        "chunking",
        "metadata",
        "indexing",
        "retrieval",
        "generation",
        "sensitivity",
    ]


def get_all_educational_content() -> dict[str, dict]:
    """Return all educational content indexed by stage."""
    return {stage: get_educational_content(stage) for stage in get_all_stages()}
