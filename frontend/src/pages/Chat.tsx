import { useState, useMemo } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { useTranslation } from '../i18n';
import {
  MessageSquare, Send, Eye, Code, AlertTriangle,
  Clock, Cpu, FileText, ChevronDown, ChevronRight,
} from 'lucide-react';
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
import type { GenerationRequest, GenerationResponse } from '../types';

export default function Chat() {
  const { t, lang } = useTranslation();
  const [query, setQuery] = useState('');
  const [strategy, setStrategy] = useState('naive');
  const [topK, setTopK] = useState(5);
  const [selectedDoc, setSelectedDoc] = useState('all');
  const [viewMode, setViewMode] = useState<'simple' | 'detailed'>('detailed');
  const [showPrompt, setShowPrompt] = useState(false);

  const strategyOptions = useMemo(() => [
    { value: 'naive', label: t('chat.strategies.vectorSearch') },
    { value: 'bm25', label: t('chat.strategies.bm25') },
    { value: 'hybrid', label: t('chat.strategies.hybrid') },
  ], [t]);

  const { data: docs } = useQuery({
    queryKey: ['documents'],
    queryFn: documentsApi.list,
  });

  const { data: eduContent, isLoading: eduLoading } = useQuery({
    queryKey: ['educational', 'generation', lang],
    queryFn: () => pipelineApi.getEducational('generation', lang),
  });

  const generateMutation = useMutation({
    mutationFn: (req: GenerationRequest) => retrievalApi.generateAnswer(req),
  });

  const handleGenerate = () => {
    if (!query.trim()) return;
    const request: GenerationRequest = {
      query: query.trim(),
      retrieval_strategy: strategy,
      top_k: topK,
      show_prompt: true,
      view_mode: viewMode,
    };
    if (selectedDoc !== 'all') {
      request.document_ids = [selectedDoc];
    }
    generateMutation.mutate(request);
  };

  const result: GenerationResponse | undefined = generateMutation.data;

  return (
    <div>
      <PageHeader
        title={t('chat.title')}
        description={t('chat.description')}
        icon={<MessageSquare className="w-5 h-5" />}
      />

      <InfoPanel content={eduContent ?? null} loading={eduLoading} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mt-6">
        {/* Left: Query config */}
        <div className="space-y-4">
          <Card>
            <CardHeader><CardTitle>{t('chat.config.title')}</CardTitle></CardHeader>

            <TextArea
              value={query}
              onChange={setQuery}
              placeholder={t('chat.config.placeholder')}
              rows={4}
            />

            <div className="mt-4">
              <Select
                value={selectedDoc}
                onChange={setSelectedDoc}
                label={t('chat.config.documentLabel')}
                options={[
                  { value: 'all', label: t('chat.config.allDocuments') },
                  ...(docs?.map(d => ({ value: d.id, label: d.filename })) || []),
                ]}
              />
            </div>

            <div className="mt-4">
              <Select
                value={strategy}
                onChange={setStrategy}
                label={t('chat.config.strategyLabel')}
                options={strategyOptions}
              />
            </div>

            <div className="mt-4">
              <Slider
                value={topK}
                onChange={setTopK}
                min={1}
                max={15}
                label={t('chat.config.topK')}
              />
            </div>

            <div className="mt-4 flex gap-2">
              <button
                onClick={() => setViewMode('simple')}
                className={`flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-sm font-medium transition-colors ${
                  viewMode === 'simple'
                    ? 'bg-primary-100 text-primary-700 border border-primary-300'
                    : 'bg-gray-50 text-gray-600 border border-gray-200 hover:bg-gray-100'
                }`}
              >
                <Eye className="w-3.5 h-3.5" /> {t('chat.config.viewModeSimple')}
              </button>
              <button
                onClick={() => setViewMode('detailed')}
                className={`flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-sm font-medium transition-colors ${
                  viewMode === 'detailed'
                    ? 'bg-primary-100 text-primary-700 border border-primary-300'
                    : 'bg-gray-50 text-gray-600 border border-gray-200 hover:bg-gray-100'
                }`}
              >
                <Code className="w-3.5 h-3.5" /> {t('chat.config.viewModeDetailed')}
              </button>
            </div>

            <Button
              onClick={handleGenerate}
              loading={generateMutation.isPending}
              disabled={!query.trim()}
              className="w-full mt-5"
              icon={<Send className="w-4 h-4" />}
            >
              {t('chat.config.generateButton')}
            </Button>
          </Card>
        </div>

        {/* Right: Results */}
        <div className="lg:col-span-2 space-y-4">
          {generateMutation.isPending && (
            <LoadingState message={t('chat.results.loading')} />
          )}

          {generateMutation.isError && (
            <Card>
              <div className="text-red-600 text-sm">
                {t('chat.results.error', { message: (generateMutation.error as Error).message })}
              </div>
            </Card>
          )}

          {!result && !generateMutation.isPending && !generateMutation.isError && (
            <Card>
              <div className="text-center py-16 text-gray-400">
                <MessageSquare className="w-12 h-12 mx-auto mb-3 opacity-50" />
                <p className="text-sm">{t('chat.results.emptyState')}</p>
                <p className="text-xs mt-2 max-w-md mx-auto">
                  {t('chat.results.emptyStateDetail')}
                </p>
              </div>
            </Card>
          )}

          {result && (
            <>
              {/* Warnings */}
              {result.warnings.length > 0 && (
                <div className="space-y-2">
                  {result.warnings.map((w, i) => (
                    <div key={i} className="flex items-start gap-2 bg-amber-50 border border-amber-200 rounded-lg px-4 py-3">
                      <AlertTriangle className="w-4 h-4 text-amber-500 mt-0.5 shrink-0" />
                      <span className="text-sm text-amber-800">{w}</span>
                    </div>
                  ))}
                </div>
              )}

              {/* Simple view */}
              {viewMode === 'simple' && (
                <Card>
                  <CardHeader><CardTitle>{t('chat.simpleView.title')}</CardTitle></CardHeader>
                  <div className="prose prose-sm max-w-none text-gray-700 whitespace-pre-wrap">
                    {result.answer}
                  </div>
                  <div className="mt-4 pt-3 border-t border-gray-100 flex items-center gap-4 text-xs text-gray-400">
                    <span>{t('chat.simpleView.chunksUsed', { count: result.retrieved_chunks.length })}</span>
                    <span>{result.generation_time_ms.toFixed(0)}ms</span>
                    <span>{result.llm_provider}</span>
                  </div>
                </Card>
              )}

              {/* Detailed view */}
              {viewMode === 'detailed' && (
                <>
                  {/* Question */}
                  <Card padding="sm">
                    <div className="flex items-start gap-2">
                      <div className="p-1.5 bg-primary-100 rounded-lg">
                        <MessageSquare className="w-4 h-4 text-primary-600" />
                      </div>
                      <div>
                        <span className="text-xs font-semibold text-gray-500 uppercase">{t('chat.detailedView.question')}</span>
                        <p className="text-sm text-gray-900 mt-0.5">{result.query}</p>
                      </div>
                    </div>
                  </Card>

                  {/* Retrieved Chunks */}
                  <Card>
                    <CardHeader>
                      <CardTitle>
                        {t('chat.detailedView.retrievedChunks', { count: result.retrieved_chunks.length })}
                      </CardTitle>
                    </CardHeader>
                    {result.retrieved_chunks.length === 0 ? (
                      <p className="text-sm text-gray-500">{t('chat.detailedView.noChunksRetrieved')}</p>
                    ) : (
                      <div className="space-y-3">
                        {result.retrieved_chunks.map((chunk, i) => (
                          <div
                            key={chunk.chunk_id}
                            className="border border-gray-100 rounded-lg p-3 bg-gray-50/50"
                          >
                            <div className="flex items-center gap-2 mb-1">
                              <span className="text-xs font-bold text-gray-500">#{i + 1}</span>
                              <span className="text-xs text-gray-400">{chunk.filename}</span>
                              {chunk.heading && (
                                <Badge variant="info">{chunk.heading}</Badge>
                              )}
                              <SensitivityBadge level={chunk.sensitivity} />
                              <span className="text-xs font-mono text-gray-400 ml-auto">
                                score: {chunk.score.toFixed(4)}
                              </span>
                            </div>
                            <p className="text-xs text-gray-600 leading-relaxed whitespace-pre-wrap line-clamp-3">
                              {chunk.content}
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </Card>

                  {/* Prompt */}
                  {result.prompt_used && (
                    <Card padding="sm">
                      <button
                        onClick={() => setShowPrompt(!showPrompt)}
                        className="w-full flex items-center justify-between text-left"
                      >
                        <div className="flex items-center gap-2">
                          <Code className="w-4 h-4 text-gray-400" />
                          <span className="text-sm font-semibold text-gray-700">{t('chat.detailedView.promptBuilt')}</span>
                        </div>
                        {showPrompt ? (
                          <ChevronDown className="w-4 h-4 text-gray-400" />
                        ) : (
                          <ChevronRight className="w-4 h-4 text-gray-400" />
                        )}
                      </button>
                      {showPrompt && (
                        <div className="mt-3">
                          <TextArea
                            value={result.prompt_used}
                            readOnly
                            mono
                            rows={15}
                          />
                        </div>
                      )}
                    </Card>
                  )}

                  {/* Answer */}
                  <Card>
                    <CardHeader>
                      <div className="flex items-center gap-2">
                        <FileText className="w-4 h-4 text-green-600" />
                        <CardTitle>{t('chat.detailedView.generatedAnswer')}</CardTitle>
                      </div>
                    </CardHeader>
                    <div className="prose prose-sm max-w-none text-gray-700 whitespace-pre-wrap">
                      {result.answer}
                    </div>
                  </Card>

                  {/* Technical info */}
                  <Card padding="sm">
                    <div className="flex items-center gap-2 mb-2">
                      <Cpu className="w-4 h-4 text-gray-400" />
                      <span className="text-xs font-semibold text-gray-500 uppercase">
                        {t('chat.detailedView.technicalInfo')}
                      </span>
                    </div>
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                      {[
                        { label: t('chat.detailedView.techLabels.llmProvider'), value: result.llm_provider },
                        { label: t('chat.detailedView.techLabels.strategy'), value: result.retrieval_strategy },
                        { label: t('chat.detailedView.techLabels.totalTime'), value: `${result.generation_time_ms.toFixed(0)}ms` },
                        { label: t('chat.detailedView.techLabels.chunksUsed'), value: String(result.retrieved_chunks.length) },
                      ].map((item) => (
                        <div key={item.label} className="bg-gray-50 rounded-lg p-2">
                          <span className="text-[10px] text-gray-400 uppercase">{item.label}</span>
                          <p className="text-sm font-medium text-gray-900 mt-0.5">{item.value}</p>
                        </div>
                      ))}
                    </div>
                  </Card>
                </>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
