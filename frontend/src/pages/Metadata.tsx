import { useState, useMemo } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from '../i18n';
import {
  Tags,
  ArrowLeft,
  ArrowRight,
  FileText,
  ChevronRight,
  ChevronDown,
  AlertCircle,
  Save,
  Shield,
  Layers,
} from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import { Card, CardHeader, CardTitle } from '../components/ui/Card';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import { SensitivityBadge } from '../components/ui/Badge';
import Select from '../components/ui/Select';
import { LoadingState } from '../components/ui/Spinner';
import InfoPanel from '../components/educational/InfoPanel';
import { documentsApi } from '../api/documents';
import { pipelineApi } from '../api/pipeline';
import type { ChunkData, MetadataUpdate } from '../types';

const SENSITIVITY_VALUES = ['public', 'internal', 'confidential', 'restricted'] as const;

export default function Metadata() {
  const { docId } = useParams<{ docId: string }>();

  if (docId === '_select') {
    return <DocumentSelector />;
  }

  return <MetadataInterface docId={docId!} />;
}

// ── Document Selector ──

function DocumentSelector() {
  const { t } = useTranslation();
  const { data: documents, isLoading } = useQuery({
    queryKey: ['documents'],
    queryFn: documentsApi.list,
  });

  if (isLoading) return <LoadingState message={t('common.loading')} />;

  return (
    <div>
      <PageHeader
        title={t('metadata.selectDocument.title')}
        description={t('metadata.selectDocument.description')}
        icon={<Tags className="w-6 h-6" />}
      />

      {!documents || documents.length === 0 ? (
        <Card>
          <div className="flex flex-col items-center py-10 text-gray-400">
            <FileText className="w-10 h-10 mb-2" />
            <p className="text-sm font-medium">{t('common.noDocuments')}</p>
            <Link to="/documents" className="text-sm text-primary-600 hover:underline mt-2">
              {t('common.uploadDocument')}
            </Link>
          </div>
        </Card>
      ) : (
        <div className="space-y-2">
          {documents.map((doc) => (
            <Link key={doc.id} to={`/metadata/${doc.id}`}>
              <Card className="hover:shadow-md transition-shadow cursor-pointer">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <FileText className="w-5 h-5 text-gray-400" />
                    <div>
                      <p className="text-sm font-semibold text-gray-800">{doc.filename}</p>
                      <p className="text-xs text-gray-500">
                        {doc.file_type.toUpperCase()} &middot;{' '}
                        {doc.has_chunks ? t('metadata.selectDocument.hasChunks') : t('metadata.selectDocument.noChunks')}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {doc.has_chunks && <Badge variant="purple">Chunks</Badge>}
                    <ChevronRight className="w-4 h-4 text-gray-400" />
                  </div>
                </div>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

// ── Metadata Interface ──

function MetadataInterface({ docId }: { docId: string }) {
  const { t, lang } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data: chunks, isLoading, error } = useQuery({
    queryKey: ['chunks', docId],
    queryFn: () => pipelineApi.getChunks(docId),
  });

  const { data: educational, isLoading: eduLoading } = useQuery({
    queryKey: ['educational', 'metadata', lang],
    queryFn: () => pipelineApi.getEducational('metadata', lang),
  });

  const classifyMutation = useMutation({
    mutationFn: () => pipelineApi.classifySensitivity(docId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chunks', docId] });
    },
  });

  if (isLoading) return <LoadingState message={t('metadata.interface.loadingChunks')} />;

  if (error) {
    return (
      <div>
        <PageHeader title={t('common.error')} icon={<AlertCircle className="w-6 h-6" />} />
        <Card>
          <p className="text-sm text-red-600">
            {t('metadata.interface.errorLoadingChunks', { message: (error as Error).message })}
          </p>
        </Card>
      </div>
    );
  }

  if (!chunks || chunks.length === 0) {
    return (
      <div>
        <PageHeader
          title={t('metadata.interface.title')}
          description={t('metadata.interface.descriptionManage')}
          icon={<Tags className="w-6 h-6" />}
        />
        <Card>
          <div className="flex flex-col items-center py-10 text-gray-400">
            <Layers className="w-10 h-10 mb-2 text-amber-400" />
            <p className="text-sm font-medium text-gray-700">
              {t('metadata.interface.noChunks.title')}
            </p>
            <p className="text-xs mt-1">
              {t('metadata.interface.noChunks.description')}
            </p>
            <Button
              variant="primary"
              size="sm"
              className="mt-4"
              icon={<ArrowLeft className="w-4 h-4" />}
              onClick={() => navigate(`/chunking/${docId}`)}
            >
              {t('metadata.interface.noChunks.goToChunking')}
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        title={t('metadata.interface.title')}
        description={t('metadata.interface.descriptionEdit')}
        icon={<Tags className="w-6 h-6" />}
        actions={
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              icon={<ArrowLeft className="w-4 h-4" />}
              onClick={() => navigate(`/chunking/${docId}`)}
            >
              {t('metadata.navigation.chunking')}
            </Button>
            <Button
              variant="outline"
              size="sm"
              icon={<ArrowRight className="w-4 h-4" />}
              onClick={() => navigate(`/indexing/${docId}`)}
            >
              {t('metadata.navigation.indexing')}
            </Button>
          </div>
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Actions + Educational */}
        <div className="lg:col-span-1 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>{t('metadata.actions.title')}</CardTitle>
            </CardHeader>
            <div className="space-y-3">
              <Button
                variant="primary"
                icon={<Shield className="w-4 h-4" />}
                onClick={() => classifyMutation.mutate()}
                loading={classifyMutation.isPending}
                className="w-full"
              >
                {t('metadata.actions.classifySensitivity')}
              </Button>
              {classifyMutation.isError && (
                <div className="flex items-center gap-2 text-sm text-red-600">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  {(classifyMutation.error as Error).message}
                </div>
              )}
              {classifyMutation.isSuccess && (
                <p className="text-xs text-green-600">
                  {t('metadata.actions.classificationSuccess')}
                </p>
              )}
            </div>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>{t('metadata.summary.title')}</CardTitle>
            </CardHeader>
            <div className="grid grid-cols-2 gap-3">
              <MiniStat label={t('metadata.summary.totalChunks')} value={chunks.length} />
              <MiniStat
                label={t('metadata.summary.withCategory')}
                value={chunks.filter((c) => c.category).length}
              />
              <MiniStat
                label={t('metadata.summary.withTags')}
                value={chunks.filter((c) => c.tags && c.tags.length > 0).length}
              />
              <MiniStat
                label={t('metadata.summary.sensitivityDefined')}
                value={chunks.filter((c) => c.sensitivity && c.sensitivity !== 'public').length}
              />
            </div>
          </Card>

          <InfoPanel content={educational ?? null} loading={eduLoading} />
        </div>

        {/* Right: Chunks Table */}
        <div className="lg:col-span-2">
          <Card padding="none">
            <div className="p-5">
              <h3 className="text-sm font-semibold text-gray-800 mb-4">
                {t('metadata.chunksTable.title', { count: chunks.length })}
              </h3>
              <div className="space-y-2 max-h-[700px] overflow-y-auto pr-1">
                {chunks.map((chunk) => (
                  <ChunkMetadataRow
                    key={chunk.id}
                    chunk={chunk}
                    docId={docId}
                  />
                ))}
              </div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}

// ── Chunk Metadata Row ──

function ChunkMetadataRow({ chunk, docId }: { chunk: ChunkData; docId: string }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [isExpanded, setIsExpanded] = useState(false);
  const [category, setCategory] = useState(chunk.category || '');
  const [tags, setTags] = useState((chunk.tags || []).join(', '));
  const [sensitivity, setSensitivity] = useState(chunk.sensitivity || 'public');

  const sensitivityOptions = useMemo(
    () =>
      SENSITIVITY_VALUES.map((value) => ({
        value,
        label: t(`metadata.sensitivityOptions.${value}`),
      })),
    [t]
  );

  const updateMutation = useMutation({
    mutationFn: (updates: MetadataUpdate) =>
      pipelineApi.updateChunkMetadata(chunk.id, updates),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chunks', docId] });
    },
  });

  const handleSave = () => {
    const updates: MetadataUpdate = {
      category: category || undefined,
      tags: tags
        .split(',')
        .map((t) => t.trim())
        .filter(Boolean),
      sensitivity,
    };
    updateMutation.mutate(updates);
  };

  return (
    <div className="border border-gray-200 rounded-lg overflow-hidden">
      {/* Header row */}
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full flex items-center gap-3 px-3 py-2.5 text-left hover:bg-gray-50 transition-colors"
      >
        <span className="shrink-0 w-7 h-7 rounded-full bg-gray-100 flex items-center justify-center text-xs font-bold text-gray-700">
          {chunk.chunk_index + 1}
        </span>
        <div className="flex-1 min-w-0">
          <p className="text-xs text-gray-700 truncate">
            {chunk.content.slice(0, 100)}
            {chunk.content.length > 100 ? '...' : ''}
          </p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          {chunk.heading && (
            <Badge variant="info" size="sm">
              {chunk.heading.length > 15
                ? chunk.heading.slice(0, 15) + '...'
                : chunk.heading}
            </Badge>
          )}
          {chunk.section && (
            <Badge variant="purple" size="sm">
              {chunk.section.length > 15
                ? chunk.section.slice(0, 15) + '...'
                : chunk.section}
            </Badge>
          )}
          <SensitivityBadge level={chunk.sensitivity} />
          {chunk.category && (
            <Badge variant="default" size="sm">{chunk.category}</Badge>
          )}
          {chunk.tags && chunk.tags.length > 0 && (
            <span className="text-[10px] text-gray-400">
              {chunk.tags.length > 1
                ? t('metadata.chunkRow.tagsPlural', { count: chunk.tags.length })
                : t('metadata.chunkRow.tags', { count: chunk.tags.length })}
            </span>
          )}
          {isExpanded ? (
            <ChevronDown className="w-4 h-4 text-gray-400" />
          ) : (
            <ChevronRight className="w-4 h-4 text-gray-400" />
          )}
        </div>
      </button>

      {/* Expanded edit form */}
      {isExpanded && (
        <div className="px-4 pb-4 border-t border-gray-100 bg-gray-50">
          {/* Current metadata */}
          <div className="flex flex-wrap gap-2 mt-3 mb-4">
            <Badge variant="default">
              {t('metadata.chunkRow.index', { index: chunk.chunk_index })}
            </Badge>
            <Badge variant="default">
              {t('metadata.chunkRow.length', { length: chunk.chunk_length })}
            </Badge>
            {chunk.heading && <Badge variant="info">{t('metadata.chunkRow.heading', { heading: chunk.heading })}</Badge>}
            {chunk.section && <Badge variant="purple">{t('metadata.chunkRow.section', { section: chunk.section })}</Badge>}
            {chunk.page_number !== null && (
              <Badge variant="default">{t('metadata.chunkRow.page', { number: chunk.page_number })}</Badge>
            )}
          </div>

          {/* Full content preview */}
          <div className="bg-white rounded-lg p-3 mb-4 border border-gray-200">
            <p className="text-xs font-mono text-gray-800 whitespace-pre-wrap leading-relaxed max-h-40 overflow-y-auto">
              {chunk.content}
            </p>
          </div>

          {/* Edit form */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                {t('metadata.editForm.category')}
              </label>
              <input
                type="text"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                placeholder={t('metadata.editForm.categoryPlaceholder')}
                className="block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:ring-1 focus:ring-primary-500 focus:outline-none"
              />
            </div>
            <div>
              <Select
                label={t('metadata.editForm.sensitivity')}
                value={sensitivity}
                onChange={setSensitivity}
                options={sensitivityOptions}
              />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                {t('metadata.editForm.tagsLabel')}
              </label>
              <textarea
                value={tags}
                onChange={(e) => setTags(e.target.value)}
                placeholder={t('metadata.editForm.tagsPlaceholder')}
                rows={2}
                className="block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:ring-1 focus:ring-primary-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="flex items-center gap-3 mt-4">
            <Button
              variant="primary"
              size="sm"
              icon={<Save className="w-4 h-4" />}
              onClick={handleSave}
              loading={updateMutation.isPending}
            >
              {t('metadata.editForm.save')}
            </Button>
            {updateMutation.isSuccess && (
              <span className="text-xs text-green-600">{t('metadata.editForm.savedSuccess')}</span>
            )}
            {updateMutation.isError && (
              <span className="text-xs text-red-600">
                {t('metadata.editForm.errorSaving', { message: (updateMutation.error as Error).message })}
              </span>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

// ── Small helpers ──

function MiniStat({ label, value }: { label: string; value: number }) {
  return (
    <div className="bg-gray-50 rounded-lg p-2.5 text-center">
      <p className="text-base font-bold text-gray-900">{value}</p>
      <p className="text-[10px] text-gray-500 mt-0.5">{label}</p>
    </div>
  );
}
