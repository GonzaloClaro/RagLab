import { NavLink, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  FileText,
  ScanText,
  Wand2,
  Scissors,
  Tags,
  Database,
  Search,
  MessageSquare,
  BookOpen,
  Globe,
} from 'lucide-react';
import { useTranslation, type Language } from '../../i18n';

const LANG_OPTIONS: { code: Language; flag: string; label: string }[] = [
  { code: 'es', flag: '\u{1F1EA}\u{1F1F8}', label: 'ES' },
  { code: 'en', flag: '\u{1F1FA}\u{1F1F8}', label: 'EN' },
  { code: 'pt', flag: '\u{1F1E7}\u{1F1F7}', label: 'PT' },
];

function getNavItems(t: (key: string) => string) {
  return [
    { to: '/', icon: LayoutDashboard, label: t('sidebar.nav.dashboard') },
    { to: '/documents', icon: FileText, label: t('sidebar.nav.documents') },
    { type: 'divider' as const, label: t('sidebar.dividers.pipelineRAG') },
    { to: '/extraction/_select', icon: ScanText, label: t('sidebar.nav.extraction') },
    { to: '/preprocessing/_select', icon: Wand2, label: t('sidebar.nav.preprocessing') },
    { to: '/chunking/_select', icon: Scissors, label: t('sidebar.nav.chunking') },
    { to: '/metadata/_select', icon: Tags, label: t('sidebar.nav.metadata') },
    { to: '/indexing/_select', icon: Database, label: t('sidebar.nav.indexing') },
    { type: 'divider' as const, label: t('sidebar.dividers.query') },
    { to: '/retrieval', icon: Search, label: t('sidebar.nav.retrievalLab') },
    { to: '/chat', icon: MessageSquare, label: t('sidebar.nav.chatQA') },
  ];
}

export default function Sidebar() {
  const location = useLocation();
  const { t, lang, setLang } = useTranslation();
  const navItems = getNavItems(t);

  return (
    <aside className="w-56 bg-white border-r border-gray-200 flex flex-col h-screen shrink-0">
      {/* Logo */}
      <div className="px-4 py-5 border-b border-gray-100">
        <div className="flex items-center gap-2">
          <BookOpen className="w-6 h-6 text-primary-600" />
          <div>
            <h1 className="text-base font-bold text-gray-900">{t('sidebar.title')}</h1>
            <p className="text-[10px] text-gray-400 leading-tight">{t('sidebar.subtitle')}</p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-3 space-y-0.5 overflow-y-auto">
        {navItems.map((item, i) => {
          if ('type' in item && item.type === 'divider') {
            return (
              <div key={i} className="pt-4 pb-1 px-2">
                <span className="text-[10px] font-semibold uppercase tracking-wider text-gray-400">
                  {item.label}
                </span>
              </div>
            );
          }

          const navItem = item as { to: string; icon: React.ComponentType<{ className?: string }>; label: string };
          const Icon = navItem.icon;
          const isActive =
            navItem.to === '/'
              ? location.pathname === '/'
              : location.pathname.startsWith(navItem.to.replace('/_select', ''));

          return (
            <NavLink
              key={navItem.to}
              to={navItem.to}
              className={`flex items-center gap-2.5 px-2.5 py-2 rounded-md text-sm transition-colors ${
                isActive
                  ? 'bg-primary-50 text-primary-700 font-medium'
                  : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
              }`}
            >
              <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-primary-600' : 'text-gray-400'}`} />
              {navItem.label}
            </NavLink>
          );
        })}
      </nav>

      {/* Language Selector + Footer */}
      <div className="px-3 py-3 border-t border-gray-100 space-y-2">
        <div className="flex items-center justify-center gap-1">
          <Globe className="w-3 h-3 text-gray-400 mr-1" />
          {LANG_OPTIONS.map((opt) => (
            <button
              key={opt.code}
              onClick={() => setLang(opt.code)}
              className={`px-2 py-1 text-[11px] font-medium rounded transition-colors ${
                lang === opt.code
                  ? 'bg-primary-100 text-primary-700'
                  : 'text-gray-400 hover:text-gray-600 hover:bg-gray-50'
              }`}
            >
              {opt.flag} {opt.label}
            </button>
          ))}
        </div>
        <p className="text-[10px] text-gray-400 text-center">{t('sidebar.footer')}</p>
      </div>
    </aside>
  );
}
