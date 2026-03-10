import { api } from './client';
import type { DocumentInfo, DocumentDetail } from '../types';

export const documentsApi = {
  list: () => api.get<DocumentInfo[]>('/documents/'),

  get: (id: string) => api.get<DocumentDetail>(`/documents/${id}`),

  upload: (file: File) => api.upload<DocumentInfo>('/documents/upload', file),

  delete: (id: string) => api.delete(`/documents/${id}`),
};
