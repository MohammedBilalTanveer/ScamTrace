import { useEffect, useState } from 'react';
import {
  englishLearningContent,
  loadLearningContent,
  type LearningContent,
} from '../data/localized';
import { useUiLanguage } from '../i18n/useLocale';

/**
 * Learning content in the current UI language. While a translation chunk loads, `loading` is
 * true and the previous content stays on screen; a late result for a language the user has
 * already switched away from is ignored, so stale content never replaces fresh content.
 */
export function useLearningContent(): { content: LearningContent; loading: boolean } {
  const lng = useUiLanguage();
  const [content, setContent] = useState<LearningContent>(englishLearningContent);
  const [loading, setLoading] = useState(lng !== 'en');

  useEffect(() => {
    let active = true;
    if (lng === 'en') {
      setContent(englishLearningContent);
      setLoading(false);
      return;
    }
    setLoading(true);
    void loadLearningContent(lng).then((c) => {
      if (!active) return;
      setContent(c);
      setLoading(false);
    });
    return () => {
      active = false;
    };
  }, [lng]);

  return { content, loading };
}
