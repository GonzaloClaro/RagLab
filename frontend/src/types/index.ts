// ── Document types ──

export interface DocumentInfo {
  id: string;
  filename: string;
  file_type: string;
  file_size: number;
  uploaded_at: string;
  page_count: number | null;
  text_length: number | null;
  sensitivity: string;
  has_raw_text: boolean;
  has_processed_text: boolean;
  has_chunks: boolean;
}

export interface DocumentDetail extends DocumentInfo {
  raw_text: string | null;
  processed_text: string | null;
  extraction_options: Record<string, unknown> | null;
  preprocessing_options: Record<string, unknown> | null;
}

// ── Extraction types ──

export interface ExtractionOptions {
  clean_line_breaks: boolean;
  remove_headers_footers: boolean;
  normalize_spaces: boolean;
  merge_broken_paragraphs: boolean;
  detect_headings: boolean;
}

export interface ExtractionResponse {
  raw_text: string;
  cleaned_text: string;
  stats: Record<string, number>;
  options_used: Record<string, boolean>;
}

// ── Preprocessing types ──

export interface PreprocessingOptions {
  lowercase: boolean;
  normalize_spaces: boolean;
  remove_empty_lines: boolean;
  remove_duplicate_lines: boolean;
  clean_special_chars: boolean;
  preserve_headings: boolean;
  segment_sections: boolean;
  detect_tables: boolean;
  expand_bullets: boolean;
}

export interface PreprocessingResponse {
  original_text: string;
  processed_text: string;
  stats: Record<string, number>;
  options_used: Record<string, boolean>;
}

// ── Chunking types ──

export interface ChunkingOptions {
  strategy: 'fixed_size' | 'paragraph' | 'heading' | 'semantic';
  chunk_size: number;
  overlap: number;
  separators: string[];
  preserve_headings: boolean;
  size_unit: 'characters' | 'tokens_approx';
}

export interface ChunkData {
  id: string;
  chunk_index: number;
  content: string;
  start_char: number;
  end_char: number;
  chunk_length: number;
  heading: string | null;
  section: string | null;
  page_number: number | null;
  sensitivity: string;
  category: string | null;
  tags: string[] | null;
  custom_metadata: Record<string, unknown> | null;
}

export interface ChunkingResponse {
  chunks: ChunkData[];
  stats: {
    total_chunks: number;
    avg_size: number;
    min_size: number;
    max_size: number;
    median_size: number;
    std_size: number;
  };
  options_used: Record<string, unknown>;
}

// ── Metadata types ──

export interface MetadataUpdate {
  heading?: string;
  section?: string;
  category?: string;
  tags?: string[];
  sensitivity?: string;
  custom_metadata?: Record<string, unknown>;
}

// ── Indexing types ──

export interface IndexingResponse {
  document_id: string;
  chunks_indexed: number;
  embedding_dimensions: number;
  embedding_provider: string;
  indexing_time_ms: number;
}

export interface IndexStatus {
  document_id: string;
  is_indexed: boolean;
  chunks_indexed: number;
  embedding_dimensions: number | null;
  embedding_provider: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface EmbeddingPoint {
  chunk_id: string;
  x: number;
  y: number;
  label: string;
  heading: string | null;
  sensitivity: string;
}

// ── Retrieval types ──

export interface SearchRequest {
  query: string;
  document_ids?: string[];
  strategy: 'naive' | 'filtered' | 'bm25' | 'hybrid';
  top_k: number;
  metadata_filters?: Record<string, unknown>;
  sensitivity_filter?: string[];
  hybrid_alpha: number;
}

export interface SearchResult {
  chunk_id: string;
  chunk_index: number;
  content: string;
  score: number;
  document_id: string;
  filename: string;
  heading: string | null;
  section: string | null;
  sensitivity: string;
  match_type: string;
}

export interface SearchResponse {
  results: SearchResult[];
  query: string;
  strategy: string;
  total_chunks_searched: number;
  search_time_ms: number;
}

// ── Generation types ──

export interface GenerationRequest {
  query: string;
  document_ids?: string[];
  retrieval_strategy: string;
  top_k: number;
  metadata_filters?: Record<string, unknown>;
  sensitivity_filter?: string[];
  show_prompt: boolean;
  view_mode: 'simple' | 'detailed';
}

export interface GenerationResponse {
  answer: string;
  query: string;
  retrieved_chunks: SearchResult[];
  prompt_used: string | null;
  retrieval_strategy: string;
  llm_provider: string;
  generation_time_ms: number;
  warnings: string[];
}

// ── Educational types ──

export interface EducationalContent {
  stage: string;
  title: string;
  description: string;
  key_concepts: { title: string; explanation: string }[];
  pros_cons: { option: string; pros: string[]; cons: string[] }[] | null;
  experiments: { title: string; description: string; steps: string[] }[] | null;
  what_to_observe: string[] | null;
}

// ── Provider config ──

export interface ProviderConfig {
  embedding_provider: string;
  embedding_model: string;
  llm_provider: string;
  llm_model: string;
  vector_store_provider: string;
}

// ── Pipeline stage enum ──

export type PipelineStage =
  | 'extraction'
  | 'preprocessing'
  | 'chunking'
  | 'metadata'
  | 'indexing'
  | 'retrieval'
  | 'generation';
