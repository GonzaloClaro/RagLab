import { useState, useMemo } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from '../i18n';
import {
  Wand2,
  Play,
  ArrowLeft,
  ArrowRight,
  FileText,
  ChevronRight,
  AlertCircle,
  Hash,
  TrendingDown,
  TrendingUp,
} from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import { Card, CardHeader, CardTitle } from '../components/ui/Card';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import Toggle from '../components/ui/Toggle';
import TextArea from '../components/ui/TextArea';
import { LoadingState } from '../components/ui/Spinner';
import InfoPanel from '../components/educational/InfoPanel';
import { documentsApi } from '../api/documents';
import { pipelineApi } from '../api/pipeline';
import type { PreprocessingOptions, PreprocessingResponse } from '../types';

const DEFAULT_OPTIONS: PreprocessingOptions = {
  lowercase: false,
  normalize_spaces: true,
  remove_empty_lines: true,
  remove_duplicate_lines: false,
  clean_special_chars: true,
  preserve_headings: true,
  segment_sections: false,
  detect_tables: false,
  expand_bullets: false,
};

const OPTION_KEYS: (keyof PreprocessingOptions)[] = [
  'lowercase',
  'normalize_spaces',
  'remove_empty_lines',
  'remove_duplicate_lines',
  'clean_special_chars',
  'preserve_headings',
  'segment_sections',
  'detect_tables',
  'expand_bullets',
];

const OPTION_I18N_MAP: Record<keyof PreprocessingOptions, string> = {
  lowercase: 'lowercase',
  normalize_spaces: 'normalizeSpaces',
  remove_empty_lines: 'removeEmptyLines',
  remove_duplicate_lines: 'removeDuplicateLines',
  clean_special_chars: 'cleanSpecialChars',
  preserve_headings: 'preserveHeadings',
  segment_sections: 'segmentSections',
  detect_tables: 'detectTables',
  expand_bullets: 'expandBullets',
};

export default function Preprocessing() {
  const { docId } = useParams<{ docId: string }>();

  if (docId === '_select') {
    return <DocumentSelector />;
  }

  return <PreprocessingInterface docId={docId!} />;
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
        title={t('preprocessing.selectDocument.title')}
        description={t('preprocessing.selectDocument.description')}
        icon={<Wand2 className="w-6 h-6" />}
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
            <Link key={doc.id} to={`/preprocessing/${doc.id}`}>
              <Card className="hover:shadow-md transition-shadow cursor-pointer">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <FileText className="w-5 h-5 text-gray-400" />
                    <div>
                      <p className="text-sm font-semibold text-gray-800">{doc.filename}</p>
                      <p className="text-xs text-gray-500">
                        {doc.file_type.toUpperCase()} &middot;{' '}
                        {doc.has_raw_text ? t('preprocessing.selectDocument.textAvailable') : t('preprocessing.selectDocument.noText')}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {doc.has_raw_text && <Badge variant="success">{t('preprocessing.selectDocument.textReady')}</Badge>}
                    {doc.has_processed_text && <Badge variant="info">{t('preprocessing.selectDocument.processed')}</Badge>}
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

// ── Preprocessing Interface ──

function PreprocessingInterface({ docId }: { docId: string }) {
  const { t, lang } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [options, setOptions] = useState<PreprocessingOptions>(DEFAULT_OPTIONS);
  const [result, setResult] = useState<PreprocessingResponse | null>(null);

  const { data: doc, isLoading: docLoading, error: docError } = useQuery({
    queryKey: ['document', docId],
    queryFn: () => documentsApi.get(docId),
  });

  const { data: educational, isLoading: eduLoading } = useQuery({
    queryKey: ['educational', 'preprocessing', lang],
    queryFn: () => pipelineApi.getEducational('preprocessing', lang),
  });

  const preprocessMutation = useMutation({
    mutationFn: () => pipelineApi.preprocess(docId, options),
    onSuccess: (data) => {
      setResult(data);
      queryClient.invalidateQueries({ queryKey: ['document', docId] });
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });

  if (docLoading) return <LoadingState message={t('preprocessing.interface.loadingDocument')} />;

  if (docError) {
    return (
      <div>
        <PageHeader title={t('common.error')} icon={<AlertCircle className="w-6 h-6" />} />
        <Card>
          <p className="text-sm text-red-600">
            {t('preprocessing.interface.errorLoadingDocument', { message: (docError as Error).message })}
          </p>
        </Card>
      </div>
    );
  }

  // Check if document has raw text
  if (!doc?.has_raw_text) {
    return (
      <div>
        <PageHeader
          title={t('preprocessing.interface.title')}
          description={t('preprocessing.interface.documentLabel', { filename: doc?.filename ?? '' })}
          icon={<Wand2 className="w-6 h-6" />}
        />
        <Card>
          <div className="flex flex-col items-center py-10 text-gray-400">
            <AlertCircle className="w-10 h-10 mb-2 text-amber-400" />
            <p className="text-sm font-medium text-gray-700">
              {t('preprocessing.interface.noTextExtracted.title')}
            </p>
            <p className="text-xs mt-1">
              {t('preprocessing.interface.noTextExtracted.description')}
            </p>
            <Button
              variant="primary"
              size="sm"
              className="mt-4"
              icon={<ArrowLeft className="w-4 h-4" />}
              onClick={() => navigate(`/extraction/${docId}`)}
            >
              {t('preprocessing.interface.noTextExtracted.goToExtraction')}
            </Button>
          </div>
        </Card>
      </div>
    );
  }

  const toggleOption = (key: keyof PreprocessingOptions) => {
    setOptions((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const charDiff = result
    ? result.processed_text.length - result.original_text.length
    : null;

  return (
    <div>
      <PageHeader
        title={t('preprocessing.interface.title')}
        description={t('preprocessing.interface.description', { filename: doc?.filename })}
        icon={<Wand2 className="w-6 h-6" />}
        actions={
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              icon={<ArrowLeft className="w-4 h-4" />}
              onClick={() => navigate(`/extraction/${docId}`)}
            >
              {t('preprocessing.navigation.extraction')}
            </Button>
            <Button
              variant="outline"
              size="sm"
              icon={<ArrowRight className="w-4 h-4" />}
              onClick={() => navigate(`/chunking/${docId}`)}
            >
              {t('preprocessing.navigation.chunking')}
            </Button>
          </div>
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Options */}
        <div className="lg:col-span-1 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>{t('preprocessing.options.title')}</CardTitle>
            </CardHeader>
            <div className="space-y-4">
              {OPTION_KEYS.map((key) => (
                <Toggle
                  key={key}
                  enabled={options[key]}
                  onChange={() => toggleOption(key)}
                  label={t(`preprocessing.options.${OPTION_I18N_MAP[key]}.label`)}
                  description={t(`preprocessing.options.${OPTION_I18N_MAP[key]}.description`)}
                />
              ))}
            </div>
            <div className="mt-5">
              <Button
                variant="primary"
                icon={<Play className="w-4 h-4" />}
                onClick={() => preprocessMutation.mutate()}
                loading={preprocessMutation.isPending}
                className="w-full"
              >
                {t('preprocessing.actions.apply')}
              </Button>
            </div>
            {preprocessMutation.isError && (
              <div className="flex items-center gap-2 mt-3 text-sm text-red-600">
                <AlertCircle className="w-4 h-4 shrink-0" />
                {(preprocessMutation.error as Error).message}
              </div>
            )}
          </Card>

          <InfoPanel content={educational ?? null} loading={eduLoading} />
        </div>

        {/* Right: Results */}
        <div className="lg:col-span-2 space-y-4">
          {/* Change stats */}
          {result && (
            <Card>
              <CardHeader>
                <CardTitle>{t('preprocessing.results.title')}</CardTitle>
              </CardHeader>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <StatBox
                  label={t('preprocessing.results.charsBefore')}
                  value={result.original_text.length.toLocaleString()}
                />
                <StatBox
                  label={t('preprocessing.results.charsAfter')}
                  value={result.processed_text.length.toLocaleString()}
                />
                <StatBox
                  label={t('preprocessing.results.difference')}
                  value={`${charDiff !== null && charDiff >= 0 ? '+' : ''}${charDiff?.toLocaleString()}`}
                  icon={
                    charDiff !== null && charDiff < 0 ? (
                      <TrendingDown className="w-4 h-4 text-green-500" />
                    ) : (
                      <TrendingUp className="w-4 h-4 text-amber-500" />
                    )
                  }
                />
                <StatBox
                  label={t('preprocessing.results.reduction')}
                  value={
                    result.original_text.length > 0
                      ? `${(((result.original_text.length - result.processed_text.length) / result.original_text.length) * 100).toFixed(1)}%`
                      : '0%'
                  }
                />
              </div>

              {/* Additional stats from API */}
              {Object.keys(result.stats).length > 0 && (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-3">
                  {Object.entries(result.stats).map(([key, value]) => (
                    <StatBox
                      key={key}
                      label={key.replace(/_/g, ' ')}
                      value={typeof value === 'number' ? value.toLocaleString() : String(value)}
                    />
                  ))}
                </div>
              )}
            </Card>
          )}

          {/* Before/After comparison */}
          {result ? (
            <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
              <Card>
                <div className="flex items-center gap-2 mb-2">
                  <Badge variant="warning">{t('common.before')}</Badge>
                  <span className="text-xs text-gray-400">
                    {t('preprocessing.results.characters', { count: result.original_text.length.toLocaleString() })}
                  </span>
                </div>
                <TextArea
                  value={result.original_text}
                  readOnly
                  mono
                  rows={18}
                />
              </Card>
              <Card>
                <div className="flex items-center gap-2 mb-2">
                  <Badge variant="success">{t('common.after')}</Badge>
                  <span className="text-xs text-gray-400">
                    {t('preprocessing.results.characters', { count: result.processed_text.length.toLocaleString() })}
                  </span>
                </div>
                <TextArea
                  value={result.processed_text}
                  readOnly
                  mono
                  rows={18}
                />
              </Card>
            </div>
          ) : doc?.processed_text ? (
            <Card>
              <div className="flex items-center gap-2 mb-3">
                <Badge variant="info">{t('preprocessing.results.previouslyProcessed')}</Badge>
                <span className="text-xs text-gray-400">
                  {t('preprocessing.results.characters', { count: doc.processed_text.length.toLocaleString() })}
                </span>
              </div>
              <TextArea
                value={doc.processed_text}
                readOnly
                mono
                rows={16}
              />
            </Card>
          ) : (
            <Card>
              <div className="flex flex-col items-center py-12 text-gray-400">
                <Hash className="w-10 h-10 mb-2" />
                <p className="text-sm font-medium">{t('preprocessing.results.emptyTitle')}</p>
                <p className="text-xs mt-1">
                  {t('preprocessing.results.emptyDescription')}
                </p>
              </div>
            </Card>
          )}

          {/* Navigation */}
          {(result || doc?.has_processed_text) && (
            <div className="flex justify-between">
              <Button
                variant="ghost"
                icon={<ArrowLeft className="w-4 h-4" />}
                onClick={() => navigate(`/extraction/${docId}`)}
              >
                {t('preprocessing.navigation.extraction')}
              </Button>
              <Button
                variant="primary"
                icon={<ArrowRight className="w-4 h-4" />}
                onClick={() => navigate(`/chunking/${docId}`)}
              >
                {t('preprocessing.navigation.chunking')}
              </Button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function StatBox({
  label,
  value,
  icon,
}: {
  label: string;
  value: string;
  icon?: React.ReactNode;
}) {
  return (
    <div className="bg-gray-50 rounded-lg p-3 text-center">
      <div className="flex items-center justify-center gap-1">
        {icon}
        <p className="text-lg font-bold text-gray-900">{value}</p>
      </div>
      <p className="text-[11px] text-gray-500 mt-0.5 capitalize">{label}</p>
    </div>
  );
}
