import { useState, useMemo } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { Search, Zap, Filter, Blend, Type } from 'lucide-react';
import { useTranslation } from '../i18n';
import PageHeader from '../components/layout/PageHeader';
import { Card, CardHeader, CardTitle } from '../components/ui/Card';
import Button from '../components/ui/Button';
import Select from '../components/ui/Select';
import Slider from '../components/ui/Slider';
import TextArea from '../components/ui/TextArea';
import Badge, { SensitivityBadge } from '../components/ui/Badge';
import { LoadingState } from '../components/ui/Spinner';
import InfoPanel from '../components/educational/InfoPanel';
import { documentsApi } from '../api/documents';
import { retrievalApi } from '../api/retrieval';
import { pipelineApi } from '../api/pipeline';
import type { SearchRequest, SearchResponse } from '../types';

const STRATEGY_KEYS = ['naive', 'filtered', 'bm25', 'hybrid'] as const;
const SENSITIVITY_KEYS = ['all', 'public', 'publicInternal', 'upToConfidential'] as const;
const SENSITIVITY_VALUES: Record<string, string> = {
  all: 'all',
  public: 'public',
  publicInternal: 'public,internal',
  upToConfidential: 'public,internal,confidential',
};

export default function RetrievalLab() {
  const { t, lang } = useTranslation();
  const [query, setQuery] = useState('');
  const [strategy, setStrategy] = useState('naive');
  const [topK, setTopK] = useState(5);
  const [hybridAlpha, setHybridAlpha] = useState(0.5);
  const [selectedDoc, setSelectedDoc] = useState('all');
  const [sensitivityFilter, setSensitivityFilter] = useState('all');

  const strategies = useMemo(() =>
    STRATEGY_KEYS.map((k) => ({ value: k, label: t(`retrieval.strategies.${k}`) })),
    [t],
  );

  const sensitivityOptions = useMemo(() =>
    SENSITIVITY_KEYS.map((k) => ({ value: SENSITIVITY_VALUES[k], label: t(`retrieval.sensitivityOptions.${k}`) })),
    [t],
  );

  const strategyPanelItems = useMemo(() => [
    { icon: Zap, name: t('retrieval.strategiesPanel.naive.name'), desc: t('retrieval.strategiesPanel.naive.desc') },
    { icon: Filter, name: t('retrieval.strategiesPanel.filtered.name'), desc: t('retrieval.strategiesPanel.filtered.desc') },
    { icon: Type, name: t('retrieval.strategiesPanel.bm25.name'), desc: t('retrieval.strategiesPanel.bm25.desc') },
    { icon: Blend, name: t('retrieval.strategiesPanel.hybrid.name'), desc: t('retrieval.strategiesPanel.hybrid.desc') },
  ], [t]);

  const { data: docs } = useQuery({
    queryKey: ['documents'],
    queryFn: documentsApi.list,
  });

  const { data: eduContent, isLoading: eduLoading } = useQuery({
    queryKey: ['educational', 'retrieval', lang],
    queryFn: () => pipelineApi.getEducational('retrieval', lang),
  });

  const searchMutation = useMutation({
    mutationFn: (req: SearchRequest) => retrievalApi.search(req),
  });

  const handleSearch = () => {
    if (!query.trim()) return;
    const request: SearchRequest = {
      query: query.trim(),
      strategy: strategy as SearchRequest['strategy'],
      top_k: topK,
      hybrid_alpha: hybridAlpha,
    };
    if (selectedDoc !== 'all') {
      request.document_ids = [selectedDoc];
    }
    if (sensitivityFilter !== 'all') {
      request.sensitivity_filter = sensitivityFilter.split(',');
    }
    searchMutation.mutate(request);
  };

  const results: SearchResponse | undefined = searchMutation.data;

  const scoreColor = (score: number) => {
    if (score >= 0.7) return 'bg-green-500';
    if (score >= 0.4) return 'bg-amber-500';
    return 'bg-red-400';
  };

  const matchTypeBadge = (type: string) => {
    const variants: Record<string, 'info' | 'purple' | 'success'> = {
      vector: 'info',
      bm25: 'purple',
      hybrid: 'success',
    };
    return <Badge variant={variants[type] || 'default'}>{type}</Badge>;
  };

  return (
    <div>
      <PageHeader
        title={t('retrieval.title')}
        description={t('retrieval.description')}
        icon={<Search className="w-5 h-5" />}
      />

      <InfoPanel content={eduContent ?? null} loading={eduLoading} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mt-6">
        {/* Configuration Panel */}
        <div className="space-y-4">
          <Card>
            <CardHeader><CardTitle>{t('retrieval.config.title')}</CardTitle></CardHeader>

            <TextArea
              value={query}
              onChange={setQuery}
              label={t('retrieval.config.queryLabel')}
              placeholder={t('retrieval.config.queryPlaceholder')}
              rows={3}
            />

            <div className="mt-4">
              <Select
                value={selectedDoc}
                onChange={setSelectedDoc}
                label={t('retrieval.config.documentLabel')}
                options={[
                  { value: 'all', label: t('retrieval.config.allDocuments') },
                  ...(docs?.map(d => ({ value: d.id, label: d.filename })) || []),
                ]}
              />
            </div>

            <div className="mt-4">
              <Select
                value={strategy}
                onChange={setStrategy}
                label={t('retrieval.config.strategyLabel')}
                options={strategies}
              />
              <p className="text-xs text-gray-500 mt-1">
                {t(`retrieval.strategyDescriptions.${strategy}`)}
              </p>
            </div>

            <div className="mt-4">
              <Slider
                value={topK}
                onChange={setTopK}
                min={1}
                max={20}
                label={t('retrieval.config.topK')}
              />
            </div>

            {strategy === 'hybrid' && (
              <div className="mt-4">
                <Slider
                  value={hybridAlpha}
                  onChange={setHybridAlpha}
                  min={0}
                  max={1}
                  step={0.1}
                  label={t('retrieval.config.alphaLabel')}
                />
                <p className="text-xs text-gray-400 mt-1">
                  {t('retrieval.config.alphaDescription')}
                </p>
              </div>
            )}

            {(strategy === 'filtered' || strategy === 'hybrid') && (
              <div className="mt-4">
                <Select
                  value={sensitivityFilter}
                  onChange={setSensitivityFilter}
                  label={t('retrieval.config.sensitivityFilter')}
                  options={sensitivityOptions}
                />
              </div>
            )}

            <Button
              onClick={handleSearch}
              loading={searchMutation.isPending}
              disabled={!query.trim()}
              className="w-full mt-5"
              icon={<Search className="w-4 h-4" />}
            >
              {t('retrieval.config.searchButton')}
            </Button>
          </Card>

          {/* Strategy descriptions */}
          <Card padding="sm">
            <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
              {t('retrieval.strategiesPanel.title')}
            </h4>
            <div className="space-y-2">
              {strategyPanelItems.map(s => (
                <div key={s.name} className="flex items-start gap-2 text-xs">
                  <s.icon className="w-3.5 h-3.5 text-gray-400 mt-0.5 shrink-0" />
                  <div>
                    <span className="font-medium text-gray-700">{s.name}:</span>{' '}
                    <span className="text-gray-500">{s.desc}</span>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>

        {/* Results Panel */}
        <div className="lg:col-span-2">
          {searchMutation.isPending && <LoadingState message={t('retrieval.results.searching')} />}

          {searchMutation.isError && (
            <Card>
              <div className="text-red-600 text-sm">
                {t('retrieval.results.error', { message: (searchMutation.error as Error).message })}
              </div>
            </Card>
          )}

          {!results && !searchMutation.isPending && !searchMutation.isError && (
            <Card>
              <div className="text-center py-12 text-gray-400">
                <Search className="w-12 h-12 mx-auto mb-3 opacity-50" />
                <p className="text-sm">{t('retrieval.results.emptyState')}</p>
                <p className="text-xs mt-1">{t('retrieval.results.emptyStateHint')}</p>
              </div>
            </Card>
          )}

          {results && (
            <div className="space-y-4">
              {/* Search stats */}
              <Card padding="sm">
                <div className="flex items-center justify-between text-sm">
                  <div className="flex items-center gap-4">
                    <span className="font-medium text-gray-900">
                      {t('retrieval.results.count', { count: results.results.length })}
                    </span>
                    <span className="text-gray-500">
                      {t('retrieval.results.searchInfo', {
                        total: results.total_chunks_searched,
                        time: results.search_time_ms.toFixed(0),
                      })}
                    </span>
                  </div>
                  <Badge variant="info">{results.strategy}</Badge>
                </div>
              </Card>

              {/* Result cards */}
              {results.results.length === 0 ? (
                <Card>
                  <div className="text-center py-8 text-gray-500 text-sm">
                    {t('retrieval.results.noResults')}
                  </div>
                </Card>
              ) : (
                results.results.map((result, i) => (
                  <Card key={result.chunk_id} padding="sm">
                    <div className="flex items-start gap-3">
                      <div className="shrink-0 w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center text-sm font-bold text-gray-600">
                        {i + 1}
                      </div>

                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 flex-wrap mb-1">
                          {result.heading && (
                            <span className="text-xs font-semibold text-gray-700">{result.heading}</span>
                          )}
                          <span className="text-xs text-gray-400">{result.filename}</span>
                          {matchTypeBadge(result.match_type)}
                          <SensitivityBadge level={result.sensitivity} />
                          {result.section && <Badge>{result.section}</Badge>}
                        </div>

                        <p className="text-sm text-gray-700 leading-relaxed mt-1 whitespace-pre-wrap line-clamp-4">
                          {result.content}
                        </p>

                        <div className="flex items-center gap-2 mt-2">
                          <span className="text-xs text-gray-500 w-12">{t('common.score')}</span>
                          <div className="flex-1 bg-gray-100 rounded-full h-2 max-w-[200px]">
                            <div
                              className={`h-2 rounded-full ${scoreColor(result.score)} transition-all`}
                              style={{ width: `${Math.max(result.score * 100, 3)}%` }}
                            />
                          </div>
                          <span className="text-xs font-mono text-gray-600">
                            {result.score.toFixed(4)}
                          </span>
                        </div>
                      </div>
                    </div>
                  </Card>
                ))
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
