import { useState, useMemo } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Scissors,
  Play,
  ArrowLeft,
  ArrowRight,
  FileText,
  ChevronRight,
  ChevronDown,
  AlertCircle,
  Hash,
  List,
  Layers,
  BarChart3,
  Eye,
} from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import { Card, CardHeader, CardTitle } from '../components/ui/Card';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import Toggle from '../components/ui/Toggle';
import Select from '../components/ui/Select';
import Slider from '../components/ui/Slider';
import Tabs from '../components/ui/Tabs';
import { LoadingState } from '../components/ui/Spinner';
import InfoPanel from '../components/educational/InfoPanel';
import { useTranslation } from '../i18n';
import { documentsApi } from '../api/documents';
import { pipelineApi } from '../api/pipeline';
import type { ChunkingOptions, ChunkingResponse, ChunkData } from '../types';

const STRATEGY_I18N_MAP: Record<string, string> = {
  fixed_size: 'fixedSize',
  paragraph: 'paragraph',
  heading: 'heading',
  semantic: 'semantic',
};

const STRATEGY_VALUES = ['fixed_size', 'paragraph', 'heading', 'semantic'] as const;

const CHUNK_COLORS = [
  'bg-blue-100 border-blue-300',
  'bg-amber-100 border-amber-300',
  'bg-emerald-100 border-emerald-300',
  'bg-violet-100 border-violet-300',
  'bg-rose-100 border-rose-300',
  'bg-cyan-100 border-cyan-300',
  'bg-orange-100 border-orange-300',
  'bg-teal-100 border-teal-300',
];

const OVERLAY_BG_CLASSES = [
  'bg-blue-100',
  'bg-amber-100',
  'bg-emerald-100',
  'bg-violet-100',
  'bg-rose-100',
  'bg-cyan-100',
  'bg-orange-100',
  'bg-teal-100',
];

export default function Chunking() {
  const { docId } = useParams<{ docId: string }>();

  if (docId === '_select') {
    return <DocumentSelector />;
  }

  return <ChunkingInterface docId={docId!} />;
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
        title={t('chunking.selectDocument.title')}
        description={t('chunking.selectDocument.description')}
        icon={<Scissors className="w-6 h-6" />}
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
            <Link key={doc.id} to={`/chunking/${doc.id}`}>
              <Card className="hover:shadow-md transition-shadow cursor-pointer">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <FileText className="w-5 h-5 text-gray-400" />
                    <div>
                      <p className="text-sm font-semibold text-gray-800">{doc.filename}</p>
                      <p className="text-xs text-gray-500">
                        {doc.file_type.toUpperCase()} &middot;{' '}
                        {doc.has_raw_text ? t('chunking.selectDocument.textAvailable') : t('chunking.selectDocument.noText')}
                        {doc.has_chunks && ` | ${t('chunking.selectDocument.hasChunks')}`}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {doc.has_raw_text && <Badge variant="success">{t('documents.card.statusText')}</Badge>}
                    {doc.has_chunks && <Badge variant="purple">{t('documents.card.statusChunks')}</Badge>}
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

// ── Chunking Interface ──

function ChunkingInterface({ docId }: { docId: string }) {
  const { t, lang } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [strategy, setStrategy] = useState<ChunkingOptions['strategy']>('fixed_size');
  const [chunkSize, setChunkSize] = useState(500);
  const [overlap, setOverlap] = useState(50);
  const [preserveHeadings, setPreserveHeadings] = useState(true);
  const [result, setResult] = useState<ChunkingResponse | null>(null);
  const [activeTab, setActiveTab] = useState('list');

  const { data: doc, isLoading: docLoading, error: docError } = useQuery({
    queryKey: ['document', docId],
    queryFn: () => documentsApi.get(docId),
  });

  const { data: educational, isLoading: eduLoading } = useQuery({
    queryKey: ['educational', 'chunking', lang],
    queryFn: () => pipelineApi.getEducational('chunking', lang),
  });

  const chunkMutation = useMutation({
    mutationFn: () => {
      const options: ChunkingOptions = {
        strategy,
        chunk_size: chunkSize,
        overlap,
        separators: [],
        preserve_headings: preserveHeadings,
        size_unit: 'characters',
      };
      return pipelineApi.chunk(docId, options);
    },
    onSuccess: (data) => {
      setResult(data);
      setActiveTab('list');
      queryClient.invalidateQueries({ queryKey: ['document', docId] });
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });

  if (docLoading) return <LoadingState message={t('chunking.interface.loadingDocument')} />;

  if (docError) {
    return (
      <div>
        <PageHeader title={t('common.error')} icon={<AlertCircle className="w-6 h-6" />} />
        <Card>
          <p className="text-sm text-red-600">
            {t('chunking.interface.errorLoadingDocument', { message: (docError as Error).message })}
          </p>
        </Card>
      </div>
    );
  }

  if (!doc?.has_raw_text) {
    return (
      <div>
        <PageHeader
          title={t('chunking.interface.title')}
          description={t('chunking.interface.documentLabel', { filename: doc?.filename ?? '' })}
          icon={<Scissors className="w-6 h-6" />}
        />
        <Card>
          <div className="flex flex-col items-center py-10 text-gray-400">
            <AlertCircle className="w-10 h-10 mb-2 text-amber-400" />
            <p className="text-sm font-medium text-gray-700">
              {t('chunking.interface.noTextExtracted.title')}
            </p>
            <p className="text-xs mt-1">
              {t('chunking.interface.noTextExtracted.description')}
            </p>
            <Button
              variant="primary"
              size="sm"
              className="mt-4"
              icon={<ArrowLeft className="w-4 h-4" />}
              onClick={() => navigate(`/extraction/${docId}`)}
            >
              {t('chunking.interface.noTextExtracted.goToExtraction')}
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  const strategyOptions = STRATEGY_VALUES.map((value) => ({
    value,
    label: t(`chunking.config.strategies.${STRATEGY_I18N_MAP[value]}`),
  }));

  const tabs = [
    { id: 'list', label: t('chunking.tabs.list'), icon: <List className="w-3.5 h-3.5" /> },
    { id: 'overlay', label: t('chunking.tabs.overlay'), icon: <Eye className="w-3.5 h-3.5" /> },
    { id: 'stats', label: t('chunking.tabs.stats'), icon: <BarChart3 className="w-3.5 h-3.5" /> },
  ];

  return (
    <div>
      <PageHeader
        title={t('chunking.interface.title')}
        description={t('chunking.interface.description', { filename: doc?.filename })}
        icon={<Scissors className="w-6 h-6" />}
        actions={
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              icon={<ArrowLeft className="w-4 h-4" />}
              onClick={() => navigate(`/preprocessing/${docId}`)}
            >
              {t('chunking.navigation.preprocessing')}
            </Button>
            <Button
              variant="outline"
              size="sm"
              icon={<ArrowRight className="w-4 h-4" />}
              onClick={() => navigate(`/metadata/${docId}`)}
            >
              {t('chunking.navigation.metadata')}
            </Button>
          </div>
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Controls */}
        <div className="lg:col-span-1 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>{t('chunking.config.title')}</CardTitle>
            </CardHeader>

            {/* Strategy */}
            <div className="space-y-5">
              <Select
                label={t('chunking.config.strategyLabel')}
                value={strategy}
                onChange={(val) => setStrategy(val as ChunkingOptions['strategy'])}
                options={strategyOptions}
              />

              {/* Strategy description */}
              <div className="bg-gray-50 rounded-lg p-3">
                <p className="text-xs text-gray-600">
                  {t(`chunking.config.strategyDescriptions.${STRATEGY_I18N_MAP[strategy]}`)}
                </p>
              </div>

              {/* Parameters */}
              <Slider
                label={t('chunking.config.chunkSize')}
                value={chunkSize}
                onChange={setChunkSize}
                min={100}
                max={2000}
                step={50}
                showValue
                unit=" chars"
              />

              <Slider
                label={t('chunking.config.overlap')}
                value={overlap}
                onChange={setOverlap}
                min={0}
                max={500}
                step={10}
                showValue
                unit=" chars"
              />

              <Toggle
                enabled={preserveHeadings}
                onChange={setPreserveHeadings}
                label={t('chunking.config.preserveHeadings.label')}
                description={t('chunking.config.preserveHeadings.description')}
              />
            </div>

            <div className="mt-5">
              <Button
                variant="primary"
                icon={<Play className="w-4 h-4" />}
                onClick={() => chunkMutation.mutate()}
                loading={chunkMutation.isPending}
                className="w-full"
              >
                {t('chunking.actions.generate')}
              </Button>
            </div>
            {chunkMutation.isError && (
              <div className="flex items-center gap-2 mt-3 text-sm text-red-600">
                <AlertCircle className="w-4 h-4 shrink-0" />
                {(chunkMutation.error as Error).message}
              </div>
            )}
          </Card>

          {/* Stats summary */}
          {result && (
            <Card>
              <CardHeader>
                <CardTitle>{t('chunking.summary.title')}</CardTitle>
              </CardHeader>
              <div className="grid grid-cols-2 gap-3">
                <MiniStat label={t('chunking.summary.totalChunks')} value={result.stats.total_chunks} />
                <MiniStat label={t('chunking.summary.avgSize')} value={Math.round(result.stats.avg_size)} unit=" chars" />
                <MiniStat label={t('chunking.summary.min')} value={result.stats.min_size} unit=" chars" />
                <MiniStat label={t('chunking.summary.max')} value={result.stats.max_size} unit=" chars" />
              </div>
            </Card>
          )}

          <InfoPanel content={educational ?? null} loading={eduLoading} />
        </div>

        {/* Right: Results */}
        <div className="lg:col-span-2">
          {result ? (
            <Card padding="none">
              <div className="p-5 pb-0">
                <Tabs tabs={tabs} activeTab={activeTab} onChange={setActiveTab}>
                  <div className="min-h-[400px]">
                    {activeTab === 'list' && (
                      <ChunkList chunks={result.chunks} />
                    )}
                    {activeTab === 'overlay' && (
                      <ChunkOverlay
                        chunks={result.chunks}
                        sourceText={doc?.processed_text || doc?.raw_text || ''}
                      />
                    )}
                    {activeTab === 'stats' && (
                      <ChunkStats response={result} />
                    )}
                  </div>
                </Tabs>
              </div>
              <div className="px-5 pb-5" />
            </Card>
          ) : (
            <Card>
              <div className="flex flex-col items-center py-16 text-gray-400">
                <Layers className="w-12 h-12 mb-3" />
                <p className="text-sm font-medium">{t('chunking.emptyState.title')}</p>
                <p className="text-xs mt-1">
                  {t('chunking.emptyState.description')}
                </p>
              </div>
            </Card>
          )}

          {/* Navigation */}
          {result && (
            <div className="flex justify-between mt-4">
              <Button
                variant="ghost"
                icon={<ArrowLeft className="w-4 h-4" />}
                onClick={() => navigate(`/preprocessing/${docId}`)}
              >
                {t('chunking.navigation.preprocessing')}
              </Button>
              <Button
                variant="primary"
                icon={<ArrowRight className="w-4 h-4" />}
                onClick={() => navigate(`/metadata/${docId}`)}
              >
                {t('chunking.navigation.metadata')}
              </Button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ── Tab: Chunk List ──

function ChunkList({ chunks }: { chunks: ChunkData[] }) {
  const { t } = useTranslation();
  const [expandedId, setExpandedId] = useState<string | null>(null);

  return (
    <div className="space-y-2 max-h-[600px] overflow-y-auto pr-1">
      {chunks.map((chunk, i) => {
        const isExpanded = expandedId === chunk.id;
        const colorClass = CHUNK_COLORS[i % CHUNK_COLORS.length];

        return (
          <div
            key={chunk.id}
            className={`border rounded-lg overflow-hidden transition-colors ${colorClass}`}
          >
            {/* Header row - always visible */}
            <button
              onClick={() => setExpandedId(isExpanded ? null : chunk.id)}
              className="w-full flex items-center gap-3 px-3 py-2.5 text-left hover:bg-white/30 transition-colors"
            >
              <span className="shrink-0 w-7 h-7 rounded-full bg-white/80 flex items-center justify-center text-xs font-bold text-gray-700">
                {chunk.chunk_index + 1}
              </span>
              <div className="flex-1 min-w-0">
                <p className="text-xs text-gray-700 truncate">
                  {chunk.content.slice(0, 120)}
                  {chunk.content.length > 120 ? '...' : ''}
                </p>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                {chunk.heading && (
                  <Badge variant="info" size="sm">
                    {chunk.heading.length > 20
                      ? chunk.heading.slice(0, 20) + '...'
                      : chunk.heading}
                  </Badge>
                )}
                <span className="text-[10px] text-gray-500 font-mono w-14 text-right">
                  {chunk.chunk_length} ch
                </span>
                {isExpanded ? (
                  <ChevronDown className="w-4 h-4 text-gray-400" />
                ) : (
                  <ChevronRight className="w-4 h-4 text-gray-400" />
                )}
              </div>
            </button>

            {/* Expanded content */}
            {isExpanded && (
              <div className="px-3 pb-3 border-t border-white/50">
                <div className="flex flex-wrap gap-2 mt-2 mb-2">
                  <Badge variant="default">
                    {t('chunking.chunkList.position', { start: chunk.start_char, end: chunk.end_char })}
                  </Badge>
                  {chunk.heading && (
                    <Badge variant="info">{chunk.heading}</Badge>
                  )}
                  {chunk.section && (
                    <Badge variant="purple">{chunk.section}</Badge>
                  )}
                  {chunk.page_number !== null && (
                    <Badge variant="default">{t('chunking.chunkList.page', { number: chunk.page_number })}</Badge>
                  )}
                  <Badge variant="default">{chunk.sensitivity}</Badge>
                </div>
                <div className="bg-white/70 rounded-lg p-3 mt-2">
                  <p className="text-xs font-mono text-gray-800 whitespace-pre-wrap leading-relaxed">
                    {chunk.content}
                  </p>
                </div>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

// ── Tab: Chunk Overlay ──

function ChunkOverlay({
  chunks,
  sourceText,
}: {
  chunks: ChunkData[];
  sourceText: string;
}) {
  const { t } = useTranslation();
  const segments = useMemo(() => {
    if (!sourceText || chunks.length === 0) return [];

    // Sort chunks by start_char
    const sorted = [...chunks].sort((a, b) => a.start_char - b.start_char);
    const result: { text: string; chunkIndex: number | null }[] = [];
    let cursor = 0;

    for (const chunk of sorted) {
      // If there is a gap before this chunk, add unmarked text
      if (chunk.start_char > cursor) {
        const gapText = sourceText.slice(cursor, chunk.start_char);
        if (gapText.length > 0) {
          result.push({ text: gapText, chunkIndex: null });
        }
      }

      // Add the chunk text
      const chunkText = sourceText.slice(
        chunk.start_char,
        Math.min(chunk.end_char, sourceText.length)
      );
      if (chunkText.length > 0) {
        result.push({ text: chunkText, chunkIndex: chunk.chunk_index });
      }

      cursor = Math.max(cursor, chunk.end_char);
    }

    // Remaining text after last chunk
    if (cursor < sourceText.length) {
      result.push({ text: sourceText.slice(cursor), chunkIndex: null });
    }

    return result;
  }, [chunks, sourceText]);

  if (segments.length === 0) {
    return (
      <div className="flex flex-col items-center py-10 text-gray-400">
        <Eye className="w-8 h-8 mb-2" />
        <p className="text-xs">{t('chunking.overlay.cannotGenerate')}</p>
      </div>
    );
  }

  return (
    <div className="max-h-[600px] overflow-y-auto pr-1">
      {/* Legend */}
      <div className="flex flex-wrap gap-2 mb-3 pb-3 border-b border-gray-100">
        <span className="text-[10px] text-gray-500 font-medium uppercase tracking-wide mr-1">
          {t('chunking.overlay.chunksLabel')}
        </span>
        {chunks.slice(0, 8).map((chunk, i) => (
          <span
            key={chunk.id}
            className={`inline-flex items-center gap-1 px-1.5 py-0.5 text-[10px] font-medium rounded ${OVERLAY_BG_CLASSES[i % OVERLAY_BG_CLASSES.length]} text-gray-700`}
          >
            #{chunk.chunk_index + 1}
          </span>
        ))}
        {chunks.length > 8 && (
          <span className="text-[10px] text-gray-400">{t('chunking.overlay.moreChunks', { count: chunks.length - 8 })}</span>
        )}
      </div>

      {/* Highlighted text */}
      <div className="text-xs font-mono leading-relaxed whitespace-pre-wrap">
        {segments.map((seg, i) => {
          if (seg.chunkIndex === null) {
            return (
              <span key={i} className="text-gray-400">
                {seg.text}
              </span>
            );
          }
          const bgClass = OVERLAY_BG_CLASSES[seg.chunkIndex % OVERLAY_BG_CLASSES.length];
          return (
            <span
              key={i}
              className={`${bgClass} rounded-sm px-0.5 relative group`}
              title={t('chunking.overlay.tooltip', { index: seg.chunkIndex + 1, length: seg.text.length })}
            >
              <span className="absolute -top-4 left-0 hidden group-hover:block bg-gray-800 text-white text-[9px] px-1.5 py-0.5 rounded whitespace-nowrap z-10">
                {t('chunking.overlay.tooltip', { index: seg.chunkIndex + 1, length: seg.text.length })}
              </span>
              {seg.text}
            </span>
          );
        })}
      </div>
    </div>
  );
}

// ── Tab: Statistics ──

function ChunkStats({ response }: { response: ChunkingResponse }) {
  const { t } = useTranslation();
  const { stats, chunks } = response;

  // Build size distribution for bar chart
  const sizeDistribution = useMemo(() => {
    if (chunks.length === 0) return [];

    const bucketCount = Math.min(20, Math.max(5, Math.ceil(chunks.length / 3)));
    const minSize = stats.min_size;
    const maxSize = stats.max_size;
    const range = maxSize - minSize || 1;
    const bucketWidth = range / bucketCount;

    const buckets: { label: string; count: number; from: number; to: number }[] = [];
    for (let i = 0; i < bucketCount; i++) {
      const from = Math.round(minSize + i * bucketWidth);
      const to = Math.round(minSize + (i + 1) * bucketWidth);
      buckets.push({
        label: `${from}-${to}`,
        count: 0,
        from,
        to,
      });
    }

    for (const chunk of chunks) {
      const idx = Math.min(
        Math.floor((chunk.chunk_length - minSize) / bucketWidth),
        bucketCount - 1
      );
      if (idx >= 0 && idx < buckets.length) {
        buckets[idx].count++;
      }
    }

    return buckets;
  }, [chunks, stats]);

  const maxBucketCount = Math.max(...sizeDistribution.map((b) => b.count), 1);

  return (
    <div className="space-y-6">
      {/* Summary grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        <StatCell label={t('chunking.stats.totalChunks')} value={stats.total_chunks} />
        <StatCell label={t('chunking.stats.avgSize')} value={Math.round(stats.avg_size)} unit=" ch" />
        <StatCell label={t('chunking.stats.median')} value={Math.round(stats.median_size)} unit=" ch" />
        <StatCell label={t('chunking.stats.min')} value={stats.min_size} unit=" ch" />
        <StatCell label={t('chunking.stats.max')} value={stats.max_size} unit=" ch" />
        <StatCell label={t('chunking.stats.stdDev')} value={Math.round(stats.std_size)} unit=" ch" />
      </div>

      {/* Bar chart of chunk sizes */}
      <div>
        <h4 className="text-sm font-semibold text-gray-700 mb-3">
          {t('chunking.stats.sizeDistribution')}
        </h4>
        <div className="flex items-end gap-1 h-40">
          {sizeDistribution.map((bucket, i) => {
            const heightPct = (bucket.count / maxBucketCount) * 100;
            return (
              <div
                key={i}
                className="flex-1 flex flex-col items-center justify-end group relative"
              >
                {/* Tooltip */}
                <div className="hidden group-hover:block absolute -top-8 bg-gray-800 text-white text-[9px] px-2 py-1 rounded whitespace-nowrap z-10">
                  {bucket.label} chars: {bucket.count} chunks
                </div>
                {/* Bar */}
                <div
                  className="w-full bg-primary-500 rounded-t-sm transition-all hover:bg-primary-600 min-h-[2px]"
                  style={{ height: `${Math.max(heightPct, bucket.count > 0 ? 3 : 0)}%` }}
                />
              </div>
            );
          })}
        </div>
        {/* X-axis labels (show first, middle, last) */}
        <div className="flex justify-between mt-1">
          <span className="text-[9px] text-gray-400">
            {sizeDistribution[0]?.from ?? 0}
          </span>
          <span className="text-[9px] text-gray-400">
            {t('chunking.stats.sizeLabel')}
          </span>
          <span className="text-[9px] text-gray-400">
            {sizeDistribution[sizeDistribution.length - 1]?.to ?? 0}
          </span>
        </div>
      </div>

      {/* Individual chunk sizes as bars */}
      <div>
        <h4 className="text-sm font-semibold text-gray-700 mb-3">
          {t('chunking.stats.eachChunkSize')}
        </h4>
        <div className="space-y-1 max-h-[300px] overflow-y-auto pr-1">
          {chunks.map((chunk, i) => {
            const widthPct = stats.max_size > 0
              ? (chunk.chunk_length / stats.max_size) * 100
              : 0;
            const colorClass = OVERLAY_BG_CLASSES[i % OVERLAY_BG_CLASSES.length];

            return (
              <div key={chunk.id} className="flex items-center gap-2">
                <span className="text-[10px] text-gray-500 font-mono w-6 text-right shrink-0">
                  #{i + 1}
                </span>
                <div className="flex-1 bg-gray-100 rounded-full h-4 overflow-hidden">
                  <div
                    className={`h-full ${colorClass} rounded-full transition-all flex items-center`}
                    style={{ width: `${Math.max(widthPct, 2)}%` }}
                  >
                    <span className="text-[9px] font-medium text-gray-700 pl-2 whitespace-nowrap">
                      {chunk.chunk_length}
                    </span>
                  </div>
                </div>
                {chunk.heading && (
                  <span className="text-[9px] text-gray-400 truncate max-w-[100px] shrink-0">
                    {chunk.heading}
                  </span>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

// ── Small helper components ──

function MiniStat({ label, value, unit = '' }: { label: string; value: number; unit?: string }) {
  return (
    <div className="bg-gray-50 rounded-lg p-2.5 text-center">
      <p className="text-base font-bold text-gray-900">
        {value.toLocaleString()}{unit}
      </p>
      <p className="text-[10px] text-gray-500 mt-0.5">{label}</p>
    </div>
  );
}

function StatCell({ label, value, unit = '' }: { label: string; value: number; unit?: string }) {
  return (
    <div className="bg-gray-50 rounded-lg p-3 text-center">
      <p className="text-lg font-bold text-gray-900">
        {value.toLocaleString()}{unit}
      </p>
      <p className="text-[10px] text-gray-500 mt-0.5">{label}</p>
    </div>
  );
}
