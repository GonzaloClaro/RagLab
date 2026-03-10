import { useCallback, useRef, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from '../i18n';
import {
  FileText,
  Upload,
  Trash2,
  Play,
  FileType2,
  Clock,
  HardDrive,
  AlertCircle,
  FolderOpen,
} from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import { Card } from '../components/ui/Card';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import { LoadingState } from '../components/ui/Spinner';
import { documentsApi } from '../api/documents';
import type { DocumentInfo } from '../types';

const ACCEPTED_TYPES = '.pdf,.txt,.md,.docx';
const ACCEPTED_MIME = [
  'application/pdf',
  'text/plain',
  'text/markdown',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
];

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDate(iso: string, locale: string): string {
  return new Date(iso).toLocaleDateString(locale, {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function fileTypeBadgeVariant(type: string): 'info' | 'success' | 'purple' | 'warning' {
  const map: Record<string, 'info' | 'success' | 'purple' | 'warning'> = {
    pdf: 'info',
    txt: 'success',
    md: 'purple',
    docx: 'warning',
  };
  return map[type] || 'info';
}

export default function Documents() {
  const { t, locale } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const { data: documents, isLoading, error } = useQuery({
    queryKey: ['documents'],
    queryFn: documentsApi.list,
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => documentsApi.upload(file),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] });
      setUploadError(null);
    },
    onError: (err: Error) => {
      setUploadError(err.message);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => documentsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });

  const handleFiles = useCallback(
    (files: FileList | null) => {
      if (!files || files.length === 0) return;
      setUploadError(null);
      Array.from(files).forEach((file) => {
        uploadMutation.mutate(file);
      });
    },
    [uploadMutation]
  );

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      handleFiles(e.dataTransfer.files);
    },
    [handleFiles]
  );

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
  }, []);

  if (isLoading) {
    return <LoadingState message={t('documents.loading')} />;
  }

  return (
    <div>
      <PageHeader
        title={t('documents.title')}
        description={t('documents.description')}
        icon={<FileText className="w-6 h-6" />}
      />

      {/* Upload Area */}
      <Card className="mb-6">
        <div
          onDrop={handleDrop}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onClick={() => fileInputRef.current?.click()}
          className={`
            flex flex-col items-center justify-center py-10 px-6 border-2 border-dashed rounded-xl cursor-pointer transition-colors
            ${
              dragOver
                ? 'border-primary-500 bg-primary-50'
                : 'border-gray-300 hover:border-primary-400 hover:bg-gray-50'
            }
          `}
        >
          <div className="p-3 bg-primary-50 rounded-full mb-3">
            <Upload className="w-7 h-7 text-primary-600" />
          </div>
          <p className="text-sm font-semibold text-gray-700">
            {t('documents.upload.dragOrClick')}
          </p>
          <p className="text-xs text-gray-400 mt-1">
            {t('documents.upload.acceptedFormats')}
          </p>
          {uploadMutation.isPending && (
            <p className="text-xs text-primary-600 mt-2 animate-pulse">
              {t('documents.upload.uploading')}
            </p>
          )}
          <input
            ref={fileInputRef}
            type="file"
            accept={ACCEPTED_TYPES}
            multiple
            className="hidden"
            onChange={(e) => handleFiles(e.target.files)}
          />
        </div>
        {uploadError && (
          <div className="flex items-center gap-2 mt-3 text-sm text-red-600">
            <AlertCircle className="w-4 h-4 shrink-0" />
            {uploadError}
          </div>
        )}
      </Card>

      {/* Error State */}
      {error && (
        <Card className="mb-6">
          <div className="flex items-center gap-3 text-red-600">
            <AlertCircle className="w-5 h-5 shrink-0" />
            <p className="text-sm">{t('documents.errorLoading', { message: (error as Error).message })}</p>
          </div>
        </Card>
      )}

      {/* Document List */}
      {!documents || documents.length === 0 ? (
        <Card>
          <div className="flex flex-col items-center justify-center py-12 text-gray-400">
            <FolderOpen className="w-12 h-12 mb-3" />
            <p className="text-sm font-medium">{t('documents.emptyState.title')}</p>
            <p className="text-xs mt-1">{t('documents.emptyState.description')}</p>
          </div>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {documents.map((doc) => (
            <DocumentCard
              key={doc.id}
              doc={doc}
              locale={locale}
              onProcess={() => navigate(`/extraction/${doc.id}`)}
              onDelete={() => deleteMutation.mutate(doc.id)}
              deleting={deleteMutation.isPending}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function DocumentCard({
  doc,
  locale,
  onProcess,
  onDelete,
  deleting,
}: {
  doc: DocumentInfo;
  locale: string;
  onProcess: () => void;
  onDelete: () => void;
  deleting: boolean;
}) {
  const { t } = useTranslation();
  return (
    <Card className="flex flex-col">
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2 min-w-0">
          <FileType2 className="w-5 h-5 text-gray-400 shrink-0" />
          <h3 className="text-sm font-semibold text-gray-800 truncate">
            {doc.filename}
          </h3>
        </div>
        <Badge variant={fileTypeBadgeVariant(doc.file_type)}>
          {doc.file_type.toUpperCase()}
        </Badge>
      </div>

      <div className="space-y-1.5 text-xs text-gray-500 flex-1">
        <div className="flex items-center gap-1.5">
          <HardDrive className="w-3.5 h-3.5" />
          <span>{formatFileSize(doc.file_size)}</span>
        </div>
        <div className="flex items-center gap-1.5">
          <Clock className="w-3.5 h-3.5" />
          <span>{formatDate(doc.uploaded_at, locale)}</span>
        </div>
        {doc.text_length !== null && (
          <div className="flex items-center gap-1.5">
            <FileText className="w-3.5 h-3.5" />
            <span>{doc.text_length.toLocaleString()} {t('documents.card.characters')}</span>
          </div>
        )}
      </div>

      {/* Status badges */}
      <div className="flex flex-wrap gap-1.5 mt-3">
        {doc.has_raw_text && <Badge variant="success">{t('documents.card.statusText')}</Badge>}
        {doc.has_processed_text && <Badge variant="info">{t('documents.card.statusProcessed')}</Badge>}
        {doc.has_chunks && <Badge variant="purple">{t('documents.card.statusChunks')}</Badge>}
      </div>

      {/* Actions */}
      <div className="flex items-center gap-2 mt-4 pt-3 border-t border-gray-100">
        <Button
          variant="primary"
          size="sm"
          icon={<Play className="w-3.5 h-3.5" />}
          onClick={onProcess}
          className="flex-1"
        >
          {t('documents.card.process')}
        </Button>
        <Button
          variant="danger"
          size="sm"
          icon={<Trash2 className="w-3.5 h-3.5" />}
          onClick={onDelete}
          loading={deleting}
        >
          {t('documents.card.delete')}
        </Button>
      </div>
    </Card>
  );
}
