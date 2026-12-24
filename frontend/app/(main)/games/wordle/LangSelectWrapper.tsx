'use client';

import { useAuth } from '@/components/providers/AuthProvider';
import { useSearchParams, useRouter } from 'next/navigation';
import { cn } from '@/lib/utils';
import { toast } from 'sonner';
import { LangSelect } from '@/components/forms/LangSelect';
import { DEFAULT_LANG } from './WordleContext';

interface LangSelectWrapperProps {
  currentSelectedLang: string;
  className?: string;
}

export function LangSelectWrapper({
  currentSelectedLang,
  className,
}: LangSelectWrapperProps) {
  const { isAuthenticated } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();

  const handleChange = (lang: string) => {
    const params = new URLSearchParams(searchParams);
    if (lang) {
      params.set('lang', lang);
    } else {
      params.delete('lang');
    }
    router.push(`?${params.toString()}`);
  };

  return (
    <LangSelect
      selectedLang={isAuthenticated ? currentSelectedLang : DEFAULT_LANG}
      setSelectedLang={handleChange}
      className={cn(className)}
      disabled={!isAuthenticated}
      onClick={() => {
        if (!isAuthenticated) {
          toast.error('Sign in to change the word length.');
        }
      }}
    />
  );
}
