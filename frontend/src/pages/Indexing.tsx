import { useState, useMemo } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from '../i18n';
import {
  Database,
  ArrowLeft,
  ArrowRight,
  FileText,
  ChevronRight,
  AlertCircle,
  Play,
  RefreshCw,
  CheckCircle,
  XCircle,
  Clock,
  Box,
  Cpu,
} from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import { Card, CardHeader, CardTitle } from '../components/ui/Card';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import { SensitivityBadge } from '../components/ui/Badge';
import { LoadingState } from '../components/ui/Spinner';
import InfoPanel from '../components/educational/InfoPanel';
import { documentsApi } from '../api/documents';
import { pipelineApi } from '../api/pipeline';
import type { IndexingResponse, EmbeddingPoint } from '../types';

export default function Indexing() {
  const { docId } = useParams<{ docId: string }>();

  if (docId === '_select') {
    return <DocumentSelector />;
  }

  return <IndexingInterface docId={docId!} />;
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
        title={t('indexing.selectDocument.title')}
        description={t('indexing.selectDocument.description')}
        icon={<Database className="w-6 h-6" />}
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
            <Link key={doc.id} to={`/indexing/${doc.id}`}>
              <Card className="hover:shadow-md transition-shadow cursor-pointer">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <FileText className="w-5 h-5 text-gray-400" />
                    <div>
                      <p className="text-sm font-semibold text-gray-800">{doc.filename}</p>
                      <p className="text-xs text-gray-500">
                        {doc.file_type.toUpperCase()} &middot;{' '}
                        {doc.has_chunks ? t('indexing.selectDocument.hasChunks') : t('indexing.selectDocument.noChunks')}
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

// ── Indexing Interface ──

function IndexingInterface({ docId }: { docId: string }) {
  const { t, lang, locale } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [lastResult, setLastResult] = useState<IndexingResponse | null>(null);

  const { data: indexStatus, isLoading: statusLoading, error: statusError } = useQuery({
    queryKey: ['indexStatus', docId],
    queryFn: () => pipelineApi.getIndexStatus(docId),
  });

  const { data: educational, isLoading: eduLoading } = useQuery({
    queryKey: ['educational', 'indexing', lang],
    queryFn: () => pipelineApi.getEducational('indexing', lang),
  });

  const { data: embeddingsData, isLoading: embeddingsLoading } = useQuery({
    queryKey: ['embeddings2d', docId],
    queryFn: () => pipelineApi.getEmbeddings2D(docId),
    enabled: !!indexStatus?.is_indexed,
  });

  const indexMutation = useMutation({
    mutationFn: () => pipelineApi.indexDocument(docId),
    onSuccess: (data) => {
      setLastResult(data);
      queryClient.invalidateQueries({ queryKey: ['indexStatus', docId] });
      queryClient.invalidateQueries({ queryKey: ['embeddings2d', docId] });
    },
  });

  const reindexMutation = useMutation({
    mutationFn: () => pipelineApi.reindex(docId),
    onSuccess: (data) => {
      setLastResult(data);
      queryClient.invalidateQueries({ queryKey: ['indexStatus', docId] });
      queryClient.invalidateQueries({ queryKey: ['embeddings2d', docId] });
    },
  });

  if (statusLoading) return <LoadingState message={t('indexing.interface.loadingStatus')} />;

  if (statusError) {
    return (
      <div>
        <PageHeader title={t('common.error')} icon={<AlertCircle className="w-6 h-6" />} />
        <Card>
          <p className="text-sm text-red-600">
            {t('indexing.interface.errorLoadingStatus', { message: (statusError as Error).message })}
          </p>
        </Card>
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        title={t('indexing.interface.title')}
        description={t('indexing.interface.description')}
        icon={<Database className="w-6 h-6" />}
        actions={
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              icon={<ArrowLeft className="w-4 h-4" />}
              onClick={() => navigate(`/metadata/${docId}`)}
            >
              {t('indexing.navigation.metadata')}
            </Button>
            <Button
              variant="outline"
              size="sm"
              icon={<ArrowRight className="w-4 h-4" />}
              onClick={() => navigate('/retrieval')}
            >
              {t('indexing.navigation.retrievalLab')}
            </Button>
          </div>
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Controls + Status */}
        <div className="lg:col-span-1 space-y-4">
          {/* Index Status */}
          <Card>
            <CardHeader>
              <CardTitle>{t('indexing.status.title')}</CardTitle>
            </CardHeader>
            <div className="space-y-3">
              <div className="flex items-center gap-2">
                {indexStatus?.is_indexed ? (
                  <CheckCircle className="w-5 h-5 text-green-500" />
                ) : (
                  <XCircle className="w-5 h-5 text-gray-400" />
                )}
                <span className="text-sm font-medium text-gray-700">
                  {indexStatus?.is_indexed ? t('indexing.status.indexed') : t('indexing.status.notIndexed')}
                </span>
              </div>

              {indexStatus?.is_indexed && (
                <div className="grid grid-cols-2 gap-3">
                  <StatCell
                    icon={<Box className="w-4 h-4" />}
                    label={t('indexing.status.chunksIndexed')}
                    value={String(indexStatus.chunks_indexed)}
                  />
                  <StatCell
                    icon={<Database className="w-4 h-4" />}
                    label={t('indexing.status.dimensions')}
                    value={indexStatus.embedding_dimensions ? String(indexStatus.embedding_dimensions) : '-'}
                  />
                  <StatCell
                    icon={<Cpu className="w-4 h-4" />}
                    label={t('indexing.status.provider')}
                    value={indexStatus.embedding_provider || '-'}
                  />
                  <StatCell
                    icon={<Clock className="w-4 h-4" />}
                    label={t('indexing.status.lastIndexed')}
                    value={
                      indexStatus.updated_at
                        ? new Date(indexStatus.updated_at).toLocaleDateString(locale, {
                            day: '2-digit',
                            month: 'short',
                            hour: '2-digit',
                            minute: '2-digit',
                          })
                        : '-'
                    }
                  />
                </div>
              )}
            </div>
          </Card>

          {/* Actions */}
          <Card>
            <CardHeader>
              <CardTitle>{t('indexing.actions.title')}</CardTitle>
            </CardHeader>
            <div className="space-y-3">
              <Button
                variant="primary"
                icon={<Play className="w-4 h-4" />}
                onClick={() => indexMutation.mutate()}
                loading={indexMutation.isPending}
                className="w-full"
              >
                {t('indexing.actions.index')}
              </Button>
              {indexStatus?.is_indexed && (
                <Button
                  variant="outline"
                  icon={<RefreshCw className="w-4 h-4" />}
                  onClick={() => reindexMutation.mutate()}
                  loading={reindexMutation.isPending}
                  className="w-full"
                >
                  {t('indexing.actions.reindex')}
                </Button>
              )}
              {(indexMutation.isError || reindexMutation.isError) && (
                <div className="flex items-center gap-2 text-sm text-red-600">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  {((indexMutation.error || reindexMutation.error) as Error).message}
                </div>
              )}
              {lastResult && (
                <div className="bg-green-50 rounded-lg p-3 space-y-1">
                  <p className="text-xs font-medium text-green-700">
                    {t('indexing.actions.completed')}
                  </p>
                  <p className="text-xs text-green-600">
                    {t('indexing.actions.completedDetail', { count: lastResult.chunks_indexed, time: lastResult.indexing_time_ms })}
                  </p>
                  <p className="text-xs text-green-600">
                    {t('indexing.actions.completedDimensions', { dimensions: lastResult.embedding_dimensions, provider: lastResult.embedding_provider })}
                  </p>
                </div>
              )}
            </div>
          </Card>

          <InfoPanel content={educational ?? null} loading={eduLoading} />
        </div>

        {/* Right: Embeddings Visualization */}
        <div className="lg:col-span-2">
          <Card>
            <CardHeader>
              <CardTitle>{t('indexing.visualization.title')}</CardTitle>
            </CardHeader>

            {!indexStatus?.is_indexed ? (
              <div className="flex flex-col items-center py-16 text-gray-400">
                <Database className="w-12 h-12 mb-3" />
                <p className="text-sm font-medium">{t('indexing.visualization.noEmbeddings.title')}</p>
                <p className="text-xs mt-1">
                  {t('indexing.visualization.noEmbeddings.description')}
                </p>
              </div>
            ) : embeddingsLoading ? (
              <LoadingState message={t('indexing.visualization.loading')} />
            ) : embeddingsData && embeddingsData.points.length > 0 ? (
              <div>
                <EmbeddingScatterPlot points={embeddingsData.points} />
                <div className="mt-4 bg-blue-50 rounded-lg p-3">
                  <p className="text-xs text-blue-700">
                    {t('indexing.visualization.pcaNote')}
                  </p>
                </div>
              </div>
            ) : (
              <div className="flex flex-col items-center py-16 text-gray-400">
                <Database className="w-12 h-12 mb-3" />
                <p className="text-sm font-medium">{t('indexing.visualization.noData.title')}</p>
                <p className="text-xs mt-1">
                  {t('indexing.visualization.noData.description')}
                </p>
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}

// ── Embedding Scatter Plot (SVG) ──

const SENSITIVITY_COLORS: Record<string, string> = {
  public: '#22c55e',
  internal: '#3b82f6',
  confidential: '#f59e0b',
  restricted: '#ef4444',
  pii: '#ef4444',
};

function EmbeddingScatterPlot({ points }: { points: EmbeddingPoint[] }) {
  const { t } = useTranslation();
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  const { scaledPoints, width, height, padding } = useMemo(() => {
    const w = 600;
    const h = 400;
    const pad = 40;

    if (points.length === 0) {
      return { scaledPoints: [], width: w, height: h, padding: pad };
    }

    const xs = points.map((p) => p.x);
    const ys = points.map((p) => p.y);
    const minX = Math.min(...xs);
    const maxX = Math.max(...xs);
    const minY = Math.min(...ys);
    const maxY = Math.max(...ys);
    const rangeX = maxX - minX || 1;
    const rangeY = maxY - minY || 1;

    const scaled = points.map((p) => ({
      ...p,
      cx: pad + ((p.x - minX) / rangeX) * (w - 2 * pad),
      cy: pad + ((p.y - minY) / rangeY) * (h - 2 * pad),
    }));

    return { scaledPoints: scaled, width: w, height: h, padding: pad };
  }, [points]);

  // Build legend from unique sensitivities
  const sensitivities = useMemo(
    () => [...new Set(points.map((p) => p.sensitivity))],
    [points]
  );

  const hoveredPoint = useMemo(
    () => scaledPoints.find((p) => p.chunk_id === hoveredId),
    [scaledPoints, hoveredId]
  );

  return (
    <div>
      {/* Legend */}
      <div className="flex flex-wrap gap-3 mb-3">
        {sensitivities.map((s) => (
          <div key={s} className="flex items-center gap-1.5">
            <span
              className="w-3 h-3 rounded-full"
              style={{ backgroundColor: SENSITIVITY_COLORS[s] || '#9ca3af' }}
            />
            <span className="text-xs text-gray-600 capitalize">{s}</span>
          </div>
        ))}
      </div>

      {/* SVG Chart */}
      <div className="relative">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="w-full border border-gray-200 rounded-lg bg-white"
          style={{ maxHeight: 420 }}
        >
          {/* Grid lines */}
          {[0.25, 0.5, 0.75].map((frac) => (
            <g key={frac}>
              <line
                x1={padding}
                y1={padding + frac * (height - 2 * padding)}
                x2={width - padding}
                y2={padding + frac * (height - 2 * padding)}
                stroke="#f3f4f6"
                strokeWidth={1}
              />
              <line
                x1={padding + frac * (width - 2 * padding)}
                y1={padding}
                x2={padding + frac * (width - 2 * padding)}
                y2={height - padding}
                stroke="#f3f4f6"
                strokeWidth={1}
              />
            </g>
          ))}

          {/* Points */}
          {scaledPoints.map((p) => (
            <circle
              key={p.chunk_id}
              cx={p.cx}
              cy={p.cy}
              r={hoveredId === p.chunk_id ? 8 : 5}
              fill={SENSITIVITY_COLORS[p.sensitivity] || '#9ca3af'}
              opacity={hoveredId && hoveredId !== p.chunk_id ? 0.3 : 0.8}
              stroke={hoveredId === p.chunk_id ? '#1f2937' : 'white'}
              strokeWidth={hoveredId === p.chunk_id ? 2 : 1}
              className="cursor-pointer transition-all duration-150"
              onMouseEnter={() => setHoveredId(p.chunk_id)}
              onMouseLeave={() => setHoveredId(null)}
            />
          ))}
        </svg>

        {/* Tooltip */}
        {hoveredPoint && (
          <div
            className="absolute bg-gray-800 text-white text-xs px-3 py-2 rounded-lg shadow-lg pointer-events-none z-10 max-w-[200px]"
            style={{
              left: `${(hoveredPoint.cx / width) * 100}%`,
              top: `${(hoveredPoint.cy / height) * 100 - 8}%`,
              transform: 'translate(-50%, -100%)',
            }}
          >
            <p className="font-medium">{hoveredPoint.label}</p>
            {hoveredPoint.heading && (
              <p className="text-gray-300 mt-0.5">{hoveredPoint.heading}</p>
            )}
            <div className="flex items-center gap-1 mt-1">
              <SensitivityBadge level={hoveredPoint.sensitivity} />
            </div>
          </div>
        )}
      </div>

      <p className="text-[10px] text-gray-400 mt-2 text-center">
        {t('indexing.visualization.pointsRepresented', { count: points.length })}
      </p>
    </div>
  );
}

// ── Helper components ──

function StatCell({
  icon,
  label,
  value,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
}) {
  return (
    <div className="bg-gray-50 rounded-lg p-2.5">
      <div className="flex items-center gap-1.5 mb-1 text-gray-400">{icon}</div>
      <p className="text-sm font-bold text-gray-900 truncate">{value}</p>
      <p className="text-[10px] text-gray-500">{label}</p>
    </div>
  );
}
