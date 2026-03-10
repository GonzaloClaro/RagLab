import { useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  LayoutDashboard,
  FileText,
  FileSearch,
  Wand2,
  Scissors,
  Tags,
  Database,
  Search,
  MessageSquare,
  ChevronRight,
  ArrowRight,
  CheckCircle2,
  XCircle,
  Server,
} from 'lucide-react';
import PageHeader from '../components/layout/PageHeader';
import { Card, CardHeader, CardTitle } from '../components/ui/Card';
import Badge from '../components/ui/Badge';
import { LoadingState } from '../components/ui/Spinner';
import { documentsApi } from '../api/documents';
import { retrievalApi } from '../api/retrieval';
import { useTranslation } from '../i18n';
import type { ProviderConfig } from '../types';

const PIPELINE_STAGE_KEYS = [
  { key: 'document', icon: FileText, color: 'text-blue-600', bg: 'bg-blue-50', link: '/documents' },
  { key: 'extraction', icon: FileSearch, color: 'text-emerald-600', bg: 'bg-emerald-50', link: '/extraction/_select' },
  { key: 'preprocessing', icon: Wand2, color: 'text-violet-600', bg: 'bg-violet-50', link: '/preprocessing/_select' },
  { key: 'chunking', icon: Scissors, color: 'text-amber-600', bg: 'bg-amber-50', link: '/chunking/_select' },
  { key: 'metadata', icon: Tags, color: 'text-pink-600', bg: 'bg-pink-50', link: '/metadata/_select' },
  { key: 'indexing', icon: Database, color: 'text-orange-600', bg: 'bg-orange-50', link: '/indexing/_select' },
  { key: 'retrieval', icon: Search, color: 'text-cyan-600', bg: 'bg-cyan-50', link: '/retrieval' },
  { key: 'generation', icon: MessageSquare, color: 'text-rose-600', bg: 'bg-rose-50', link: '/chat' },
] as const;

export default function Dashboard() {
  const { t } = useTranslation();
  const { data: documents, isLoading: docsLoading } = useQuery({
    queryKey: ['documents'],
    queryFn: documentsApi.list,
  });

  const { data: providers, isLoading: providersLoading } = useQuery({
    queryKey: ['providers'],
    queryFn: retrievalApi.getProviders,
  });

  const pipelineStages = useMemo(() =>
    PIPELINE_STAGE_KEYS.map((stage) => ({
      ...stage,
      label: t(`dashboard.pipeline.stages.${stage.key}.label`),
      description: t(`dashboard.pipeline.stages.${stage.key}.description`),
    })),
    [t]
  );

  const totalChunks = documents?.reduce((acc, doc) => {
    return acc + (doc.has_chunks ? 1 : 0);
  }, 0) ?? 0;

  const docsWithText = documents?.filter((d) => d.has_raw_text).length ?? 0;

  if (docsLoading && providersLoading) {
    return <LoadingState message={t('dashboard.loading')} />;
  }

  return (
    <div>
      <PageHeader
        title={t('dashboard.title')}
        description={t('dashboard.description')}
        icon={<LayoutDashboard className="w-6 h-6" />}
      />

      {/* Quick Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard
          label={t('dashboard.stats.documents')}
          value={documents?.length ?? 0}
          icon={<FileText className="w-5 h-5 text-blue-600" />}
          bg="bg-blue-50"
        />
        <StatCard
          label={t('dashboard.stats.withExtractedText')}
          value={docsWithText}
          icon={<FileSearch className="w-5 h-5 text-emerald-600" />}
          bg="bg-emerald-50"
        />
        <StatCard
          label={t('dashboard.stats.withChunks')}
          value={totalChunks}
          icon={<Scissors className="w-5 h-5 text-amber-600" />}
          bg="bg-amber-50"
        />
        <StatCard
          label={t('dashboard.stats.activeProviders')}
          value={providers ? countActiveProviders(providers) : 0}
          icon={<Server className="w-5 h-5 text-violet-600" />}
          bg="bg-violet-50"
        />
      </div>

      {/* Provider Status */}
      {providers && (
        <Card className="mb-8">
          <CardHeader>
            <CardTitle>{t('dashboard.providers.title')}</CardTitle>
          </CardHeader>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <ProviderItem
              label={t('dashboard.providers.embeddings')}
              provider={providers.embedding_provider}
              model={providers.embedding_model}
            />
            <ProviderItem
              label={t('dashboard.providers.llm')}
              provider={providers.llm_provider}
              model={providers.llm_model}
            />
            <ProviderItem
              label={t('dashboard.providers.vectorStore')}
              provider={providers.vector_store_provider}
              model={null}
            />
          </div>
        </Card>
      )}

      {/* Pipeline Diagram */}
      <Card className="mb-8">
        <CardHeader>
          <CardTitle>{t('dashboard.pipeline.title')}</CardTitle>
        </CardHeader>
        <p className="text-sm text-gray-500 mb-6">
          {t('dashboard.pipeline.description')}
        </p>

        {/* Desktop: horizontal flow */}
        <div className="hidden lg:flex items-start justify-between gap-1">
          {pipelineStages.map((stage, i) => {
            const Icon = stage.icon;
            return (
              <div key={stage.key} className="flex items-start">
                <Link
                  to={stage.link}
                  className="flex flex-col items-center text-center group w-24"
                >
                  <div
                    className={`${stage.bg} ${stage.color} p-3 rounded-xl group-hover:shadow-md transition-shadow`}
                  >
                    <Icon className="w-6 h-6" />
                  </div>
                  <span className="mt-2 text-xs font-semibold text-gray-700 group-hover:text-gray-900 leading-tight">
                    {stage.label}
                  </span>
                  <span className="mt-0.5 text-[10px] text-gray-400 leading-tight hidden xl:block">
                    {stage.description}
                  </span>
                </Link>
                {i < pipelineStages.length - 1 && (
                  <div className="flex items-center pt-3 px-1">
                    <ArrowRight className="w-4 h-4 text-gray-300" />
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {/* Mobile / Tablet: vertical list */}
        <div className="lg:hidden space-y-2">
          {pipelineStages.map((stage, i) => {
            const Icon = stage.icon;
            return (
              <div key={stage.key}>
                <Link
                  to={stage.link}
                  className="flex items-center gap-3 p-3 rounded-lg hover:bg-gray-50 transition-colors group"
                >
                  <div className={`${stage.bg} ${stage.color} p-2.5 rounded-lg`}>
                    <Icon className="w-5 h-5" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <span className="text-sm font-semibold text-gray-800">
                      {stage.label}
                    </span>
                    <p className="text-xs text-gray-500 mt-0.5">{stage.description}</p>
                  </div>
                  <ChevronRight className="w-4 h-4 text-gray-400 group-hover:text-gray-600" />
                </Link>
                {i < pipelineStages.length - 1 && (
                  <div className="flex justify-center py-1">
                    <div className="w-px h-4 bg-gray-200" />
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </Card>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <QuickLink
          to="/documents"
          title={t('dashboard.quickActions.uploadDocument.title')}
          description={t('dashboard.quickActions.uploadDocument.description')}
          icon={<FileText className="w-5 h-5" />}
          color="text-blue-600"
          bg="bg-blue-50"
        />
        <QuickLink
          to="/retrieval"
          title={t('dashboard.quickActions.searchDocuments.title')}
          description={t('dashboard.quickActions.searchDocuments.description')}
          icon={<Search className="w-5 h-5" />}
          color="text-cyan-600"
          bg="bg-cyan-50"
        />
        <QuickLink
          to="/chat"
          title={t('dashboard.quickActions.chatRAG.title')}
          description={t('dashboard.quickActions.chatRAG.description')}
          icon={<MessageSquare className="w-5 h-5" />}
          color="text-rose-600"
          bg="bg-rose-50"
        />
      </div>
    </div>
  );
}

// ── Helper components ──

function StatCard({
  label,
  value,
  icon,
  bg,
}: {
  label: string;
  value: number;
  icon: React.ReactNode;
  bg: string;
}) {
  return (
    <Card>
      <div className="flex items-center gap-3">
        <div className={`${bg} p-2.5 rounded-lg`}>{icon}</div>
        <div>
          <p className="text-2xl font-bold text-gray-900">{value}</p>
          <p className="text-xs text-gray-500">{label}</p>
        </div>
      </div>
    </Card>
  );
}

function ProviderItem({
  label,
  provider,
  model,
}: {
  label: string;
  provider: string;
  model: string | null;
}) {
  const { t } = useTranslation();
  const isConfigured = provider && provider !== 'none';
  return (
    <div className="flex items-center gap-3 p-3 rounded-lg bg-gray-50">
      {isConfigured ? (
        <CheckCircle2 className="w-5 h-5 text-green-500 shrink-0" />
      ) : (
        <XCircle className="w-5 h-5 text-gray-300 shrink-0" />
      )}
      <div className="min-w-0">
        <p className="text-sm font-medium text-gray-700">{label}</p>
        <div className="flex items-center gap-1.5 mt-0.5">
          <Badge variant={isConfigured ? 'success' : 'default'}>
            {provider || t('common.notConfigured')}
          </Badge>
          {model && (
            <span className="text-xs text-gray-400 truncate">{model}</span>
          )}
        </div>
      </div>
    </div>
  );
}

function QuickLink({
  to,
  title,
  description,
  icon,
  color,
  bg,
}: {
  to: string;
  title: string;
  description: string;
  icon: React.ReactNode;
  color: string;
  bg: string;
}) {
  return (
    <Link to={to}>
      <Card className="hover:shadow-md transition-shadow cursor-pointer h-full">
        <div className="flex items-start gap-3">
          <div className={`${bg} ${color} p-2.5 rounded-lg`}>{icon}</div>
          <div>
            <h3 className="text-sm font-semibold text-gray-800">{title}</h3>
            <p className="text-xs text-gray-500 mt-1">{description}</p>
          </div>
        </div>
      </Card>
    </Link>
  );
}

function countActiveProviders(p: ProviderConfig): number {
  let count = 0;
  if (p.embedding_provider && p.embedding_provider !== 'none') count++;
  if (p.llm_provider && p.llm_provider !== 'none') count++;
  if (p.vector_store_provider && p.vector_store_provider !== 'none') count++;
  return count;
}
