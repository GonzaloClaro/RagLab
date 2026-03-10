import { useState, useMemo } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from '../i18n';
import {
  FileSearch,
  Play,
  ArrowRight,
  FileText,
  ChevronRight,
  AlertCircle,
  Hash,
  AlignLeft,
  Type,
} from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import { Card, CardHeader, CardTitle } from '../components/ui/Card';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import Toggle from '../components/ui/Toggle';
import Tabs from '../components/ui/Tabs';
import TextArea from '../components/ui/TextArea';
import { LoadingState } from '../components/ui/Spinner';
import InfoPanel from '../components/educational/InfoPanel';
import { documentsApi } from '../api/documents';
import { pipelineApi } from '../api/pipeline';
import type { ExtractionOptions, ExtractionResponse } from '../types';

const DEFAULT_OPTIONS: ExtractionOptions = {
  clean_line_breaks: true,
  remove_headers_footers: true,
  normalize_spaces: true,
  merge_broken_paragraphs: true,
  detect_headings: true,
};

const OPTION_KEYS: (keyof ExtractionOptions)[] = [
  'clean_line_breaks',
  'remove_headers_footers',
  'normalize_spaces',
  'merge_broken_paragraphs',
  'detect_headings',
];

const OPTION_I18N_MAP: Record<keyof ExtractionOptions, string> = {
  clean_line_breaks: 'cleanLineBreaks',
  remove_headers_footers: 'removeHeadersFooters',
  normalize_spaces: 'normalizeSpaces',
  merge_broken_paragraphs: 'mergeBrokenParagraphs',
  detect_headings: 'detectHeadings',
};

export default function Extraction() {
  const { docId } = useParams<{ docId: string }>();
  const navigate = useNavigate();

  if (docId === '_select') {
    return <DocumentSelector stage="extraction" />;
  }

  return <ExtractionInterface docId={docId!} />;
}

// ── Document Selector ──

function DocumentSelector({ stage }: { stage: string }) {
  const { t } = useTranslation();
  const { data: documents, isLoading } = useQuery({
    queryKey: ['documents'],
    queryFn: documentsApi.list,
  });

  if (isLoading) return <LoadingState message={t('common.loading')} />;

  return (
    <div>
      <PageHeader
        title={t('extraction.selectDocument.title')}
        description={t('extraction.selectDocument.description', { stage })}
        icon={<FileSearch className="w-6 h-6" />}
      />

      {!documents || documents.length === 0 ? (
        <Card>
          <div className="flex flex-col items-center py-10 text-gray-400">
            <FileText className="w-10 h-10 mb-2" />
            <p className="text-sm font-medium">{t('extraction.selectDocument.noDocuments')}</p>
            <Link to="/documents" className="text-sm text-primary-600 hover:underline mt-2">
              {t('extraction.selectDocument.uploadLink')}
            </Link>
          </div>
        </Card>
      ) : (
        <div className="space-y-2">
          {documents.map((doc) => (
            <Link key={doc.id} to={`/${stage}/${doc.id}`}>
              <Card className="hover:shadow-md transition-shadow cursor-pointer">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <FileText className="w-5 h-5 text-gray-400" />
                    <div>
                      <p className="text-sm font-semibold text-gray-800">{doc.filename}</p>
                      <p className="text-xs text-gray-500">
                        {doc.file_type.toUpperCase()} &middot;{' '}
                        {doc.text_length ? `${doc.text_length.toLocaleString()} ${t('extraction.selectDocument.characters')}` : t('extraction.selectDocument.noText')}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {doc.has_raw_text && <Badge variant="success">{t('extraction.selectDocument.extracted')}</Badge>}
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

// ── Extraction Interface ──

function ExtractionInterface({ docId }: { docId: string }) {
  const { t, lang } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [options, setOptions] = useState<ExtractionOptions>(DEFAULT_OPTIONS);
  const [result, setResult] = useState<ExtractionResponse | null>(null);
  const [activeTab, setActiveTab] = useState('raw');

  const { data: doc, isLoading: docLoading, error: docError } = useQuery({
    queryKey: ['document', docId],
    queryFn: () => documentsApi.get(docId),
  });

  const { data: educational, isLoading: eduLoading } = useQuery({
    queryKey: ['educational', 'extraction', lang],
    queryFn: () => pipelineApi.getEducational('extraction', lang),
  });

  const extractMutation = useMutation({
    mutationFn: () => pipelineApi.extract(docId, options),
    onSuccess: (data) => {
      setResult(data);
      queryClient.invalidateQueries({ queryKey: ['document', docId] });
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });

  const statLabelMap: Record<string, string> = useMemo(() => ({
    char_count: t('extraction.stats.charCount'),
    word_count: t('extraction.stats.wordCount'),
    line_count: t('extraction.stats.lineCount'),
    paragraph_count: t('extraction.stats.paragraphCount'),
    page_count: t('extraction.stats.pageCount'),
    heading_count: t('extraction.stats.headingCount'),
    chars_removed: t('extraction.stats.charsRemoved'),
    lines_merged: t('extraction.stats.linesMerged'),
  }), [t]);

  if (docLoading) return <LoadingState message={t('extraction.interface.loadingDocument')} />;

  if (docError) {
    return (
      <div>
        <PageHeader title={t('common.error')} icon={<AlertCircle className="w-6 h-6" />} />
        <Card>
          <p className="text-sm text-red-600">
            {t('extraction.interface.errorLoadingDocument', { message: (docError as Error).message })}
          </p>
        </Card>
      </div>
    );
  }

  const toggleOption = (key: keyof ExtractionOptions) => {
    setOptions((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const tabs = [
    { id: 'raw', label: t('extraction.results.rawTextTab'), icon: <AlignLeft className="w-3.5 h-3.5" /> },
    { id: 'clean', label: t('extraction.results.cleanTextTab'), icon: <Type className="w-3.5 h-3.5" /> },
  ];

  return (
    <div>
      <PageHeader
        title={t('extraction.interface.title')}
        description={t('extraction.interface.description', { filename: doc?.filename ?? '' })}
        icon={<FileSearch className="w-6 h-6" />}
        actions={
          <Button
            variant="outline"
            size="sm"
            icon={<ArrowRight className="w-4 h-4" />}
            onClick={() => navigate(`/preprocessing/${docId}`)}
          >
            {t('extraction.interface.continueToPreprocessing')}
          </Button>
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left panel: Options */}
        <div className="lg:col-span-1 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>{t('extraction.options.title')}</CardTitle>
            </CardHeader>
            <div className="space-y-4">
              {OPTION_KEYS.map((key) => (
                <Toggle
                  key={key}
                  enabled={options[key]}
                  onChange={() => toggleOption(key)}
                  label={t(`extraction.options.${OPTION_I18N_MAP[key]}.label`)}
                  description={t(`extraction.options.${OPTION_I18N_MAP[key]}.description`)}
                />
              ))}
            </div>
            <div className="mt-5">
              <Button
                variant="primary"
                icon={<Play className="w-4 h-4" />}
                onClick={() => extractMutation.mutate()}
                loading={extractMutation.isPending}
                className="w-full"
              >
                {t('extraction.actions.extract')}
              </Button>
            </div>
            {extractMutation.isError && (
              <div className="flex items-center gap-2 mt-3 text-sm text-red-600">
                <AlertCircle className="w-4 h-4 shrink-0" />
                {(extractMutation.error as Error).message}
              </div>
            )}
          </Card>

          {/* Educational Panel */}
          <InfoPanel content={educational ?? null} loading={eduLoading} />
        </div>

        {/* Right panel: Results */}
        <div className="lg:col-span-2 space-y-4">
          {/* Stats */}
          {result && (
            <Card>
              <CardHeader>
                <CardTitle>{t('extraction.results.statsTitle')}</CardTitle>
              </CardHeader>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {Object.entries(result.stats).map(([key, value]) => (
                  <div key={key} className="bg-gray-50 rounded-lg p-3 text-center">
                    <p className="text-lg font-bold text-gray-900">
                      {typeof value === 'number' ? value.toLocaleString() : value}
                    </p>
                    <p className="text-[11px] text-gray-500 mt-0.5">
                      {statLabelMap[key] || key.replace(/_/g, ' ')}
                    </p>
                  </div>
                ))}
              </div>
            </Card>
          )}

          {/* Text output */}
          <Card>
            {result ? (
              <Tabs tabs={tabs} activeTab={activeTab} onChange={setActiveTab}>
                {activeTab === 'raw' && (
                  <TextArea
                    value={result.raw_text}
                    readOnly
                    mono
                    rows={20}
                    label={t('extraction.results.rawTextLabel', { count: result.raw_text.length.toLocaleString() })}
                  />
                )}
                {activeTab === 'clean' && (
                  <TextArea
                    value={result.cleaned_text}
                    readOnly
                    mono
                    rows={20}
                    label={t('extraction.results.cleanTextLabel', { count: result.cleaned_text.length.toLocaleString() })}
                  />
                )}
              </Tabs>
            ) : doc?.raw_text ? (
              <div>
                <div className="flex items-center gap-2 mb-3">
                  <Badge variant="success">{t('extraction.results.previouslyExtracted')}</Badge>
                  <span className="text-xs text-gray-400">
                    {t('extraction.results.previousCharacters', { count: doc.raw_text.length.toLocaleString() })}
                  </span>
                </div>
                <TextArea
                  value={doc.raw_text}
                  readOnly
                  mono
                  rows={16}
                  label={t('extraction.results.previousTextLabel')}
                />
              </div>
            ) : (
              <div className="flex flex-col items-center py-12 text-gray-400">
                <Hash className="w-10 h-10 mb-2" />
                <p className="text-sm font-medium">{t('extraction.results.emptyTitle')}</p>
                <p className="text-xs mt-1">
                  {t('extraction.results.emptyDescription')}
                </p>
              </div>
            )}
          </Card>

          {/* Navigation */}
          {(result || doc?.has_raw_text) && (
            <div className="flex justify-end">
              <Button
                variant="primary"
                icon={<ArrowRight className="w-4 h-4" />}
                onClick={() => navigate(`/preprocessing/${docId}`)}
              >
                {t('extraction.interface.continueToPreprocessing')}
              </Button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

