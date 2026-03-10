import { api } from './client';
import type {
  ExtractionOptions,
  ExtractionResponse,
  PreprocessingOptions,
  PreprocessingResponse,
  ChunkingOptions,
  ChunkingResponse,
  ChunkData,
  MetadataUpdate,
  IndexingResponse,
  IndexStatus,
  EmbeddingPoint,
  EducationalContent,
} from '../types';

export const pipelineApi = {
  // Extraction
  extract: (docId: string, options: ExtractionOptions) =>
    api.post<ExtractionResponse>(`/extraction/${docId}`, options),

  // Preprocessing
  preprocess: (docId: string, options: PreprocessingOptions) =>
    api.post<PreprocessingResponse>(`/preprocessing/${docId}`, options),

  // Chunking
  chunk: (docId: string, options: ChunkingOptions) =>
    api.post<ChunkingResponse>(`/chunking/${docId}`, options),

  getChunks: (docId: string) =>
    api.get<ChunkData[]>(`/chunking/${docId}`),

  // Metadata
  updateChunkMetadata: (chunkId: string, updates: MetadataUpdate) =>
    api.put<ChunkData>(`/metadata/chunks/${chunkId}`, updates),

  classifySensitivity: (docId: string, rules?: Record<string, unknown>) =>
    api.post<ChunkData[]>(`/metadata/sensitivity/${docId}`, { rules: rules || {} }),

  // Indexing
  indexDocument: (docId: string) =>
    api.post<IndexingResponse>(`/indexing/${docId}`),

  getIndexStatus: (docId: string) =>
    api.get<IndexStatus>(`/indexing/${docId}/status`),

  getEmbeddings2D: (docId: string) =>
    api.get<{ points: EmbeddingPoint[]; total_chunks: number }>(`/indexing/${docId}/embeddings-2d`),

  reindex: (docId: string) =>
    api.post<IndexingResponse>(`/indexing/${docId}/reindex`),

  // Educational
  getEducational: (stage: string, lang: string = 'es') =>
    api.get<EducationalContent>(`/educational/${stage}?lang=${lang}`),
};
