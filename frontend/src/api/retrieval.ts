import { api } from './client';
import type {
  SearchRequest,
  SearchResponse,
  GenerationRequest,
  GenerationResponse,
  ProviderConfig,
} from '../types';

export const retrievalApi = {
  search: (request: SearchRequest) =>
    api.post<SearchResponse>('/retrieval/search', request),

  generateAnswer: (request: GenerationRequest) =>
    api.post<GenerationResponse>('/generation/answer', request),

  getProviders: () =>
    api.get<ProviderConfig>('/config/providers'),

  healthCheck: () =>
    api.get<{ status: string }>('/health'),
};
