import { useState } from 'react';
import { ChevronDown, ChevronRight, BookOpen, Lightbulb } from 'lucide-react';
import type { EducationalContent } from '../../types';
import { useTranslation } from '../../i18n';

interface InfoPanelProps {
  content: EducationalContent | null;
  loading?: boolean;
}

export default function InfoPanel({ content, loading }: InfoPanelProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [activeSection, setActiveSection] = useState<'concepts' | 'experiments' | 'observe'>('concepts');
  const { t } = useTranslation();

  if (loading) return <div className="info-panel animate-pulse h-16" />;
  if (!content) return null;

  return (
    <div className="bg-blue-50 border border-blue-200 rounded-xl overflow-hidden">
      {/* Header - always visible */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-4 py-3 text-left hover:bg-blue-100/50 transition-colors"
      >
        <div className="flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-blue-600" />
          <span className="text-sm font-semibold text-blue-900">
            📚 {content.title} — {t('infoPanel.educationalGuide')}
          </span>
        </div>
        {isOpen ? (
          <ChevronDown className="w-4 h-4 text-blue-500" />
        ) : (
          <ChevronRight className="w-4 h-4 text-blue-500" />
        )}
      </button>

      {/* Expandable content */}
      {isOpen && (
        <div className="px-4 pb-4 border-t border-blue-200">
          <p className="text-sm text-blue-800 mt-3 mb-4">{content.description}</p>

          {/* Section tabs */}
          <div className="flex gap-1 mb-3">
            {[
              { id: 'concepts' as const, label: t('infoPanel.tabs.concepts') },
              ...(content.experiments?.length ? [{ id: 'experiments' as const, label: t('infoPanel.tabs.experiments') }] : []),
              ...(content.what_to_observe?.length ? [{ id: 'observe' as const, label: t('infoPanel.tabs.observe') }] : []),
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveSection(tab.id)}
                className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
                  activeSection === tab.id
                    ? 'bg-blue-600 text-white'
                    : 'bg-blue-100 text-blue-700 hover:bg-blue-200'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {/* Concepts */}
          {activeSection === 'concepts' && (
            <div className="space-y-3">
              {content.key_concepts.map((concept, i) => (
                <div key={i} className="bg-white/60 rounded-lg p-3">
                  <h4 className="text-sm font-semibold text-blue-900">{concept.title}</h4>
                  <p className="text-xs text-blue-800 mt-1 leading-relaxed">{concept.explanation}</p>
                </div>
              ))}
            </div>
          )}

          {/* Experiments */}
          {activeSection === 'experiments' && content.experiments && (
            <div className="space-y-3">
              {content.experiments.map((exp, i) => (
                <div key={i} className="bg-white/60 rounded-lg p-3">
                  <div className="flex items-start gap-2">
                    <Lightbulb className="w-4 h-4 text-amber-500 mt-0.5 shrink-0" />
                    <div>
                      <h4 className="text-sm font-semibold text-blue-900">{exp.title}</h4>
                      <p className="text-xs text-blue-800 mt-1">{exp.description}</p>
                      {exp.steps?.length > 0 && (
                        <ol className="mt-2 space-y-1">
                          {exp.steps.map((step, j) => (
                            <li key={j} className="text-xs text-blue-700 flex gap-2">
                              <span className="font-semibold text-blue-500">{j + 1}.</span>
                              {step}
                            </li>
                          ))}
                        </ol>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* What to observe */}
          {activeSection === 'observe' && content.what_to_observe && (
            <ul className="space-y-2">
              {content.what_to_observe.map((item, i) => (
                <li key={i} className="flex items-start gap-2 text-xs text-blue-800">
                  <span className="text-blue-500 mt-0.5">👁️</span>
                  {item}
                </li>
              ))}
            </ul>
          )}

          {/* Pros/Cons if available */}
          {content.pros_cons && content.pros_cons.length > 0 && (
            <div className="mt-4 pt-3 border-t border-blue-200">
              <h4 className="text-xs font-semibold text-blue-900 mb-2 uppercase tracking-wide">
                {t('infoPanel.prosConsTitle')}
              </h4>
              <div className="grid gap-2">
                {content.pros_cons.map((item, i) => (
                  <div key={i} className="bg-white/60 rounded-lg p-3">
                    <span className="text-xs font-bold text-blue-900">{item.option}</span>
                    <div className="flex gap-4 mt-1.5">
                      <div className="flex-1">
                        <span className="text-[10px] font-semibold text-green-600 uppercase">{t('infoPanel.pros')}</span>
                        <ul className="mt-0.5 space-y-0.5">
                          {item.pros.map((pro, j) => (
                            <li key={j} className="text-[11px] text-gray-700 flex gap-1">
                              <span className="text-green-500">+</span> {pro}
                            </li>
                          ))}
                        </ul>
                      </div>
                      <div className="flex-1">
                        <span className="text-[10px] font-semibold text-red-600 uppercase">{t('infoPanel.cons')}</span>
                        <ul className="mt-0.5 space-y-0.5">
                          {item.cons.map((con, j) => (
                            <li key={j} className="text-[11px] text-gray-700 flex gap-1">
                              <span className="text-red-500">−</span> {con}
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
