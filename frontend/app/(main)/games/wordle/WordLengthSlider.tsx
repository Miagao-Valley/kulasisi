'use client';

import { useState } from 'react';
import { useAuth } from '@/components/providers/AuthProvider';
import { useRouter, useSearchParams } from 'next/navigation';
import { useDebouncedCallback } from 'use-debounce';
import { cn } from '@/lib/utils';
import { toast } from 'sonner';
import { Slider } from '@/components/ui/slider';
import { DEFAULT_WORD_LENGTH } from './WordleContext';

interface WordLengthSliderProps {
  currentLength: number;
  className?: string;
}

export function WordLengthSlider({
  currentLength,
  className,
}: WordLengthSliderProps) {
  const { isAuthenticated } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();

  const [selectedLength, setSelectedLength] = useState(currentLength);
  const length = isAuthenticated ? selectedLength : DEFAULT_WORD_LENGTH;

  const updateUrl = useDebouncedCallback((value: number) => {
    const params = new URLSearchParams(searchParams);
    params.set('len', value.toString());
    router.push(`?${params.toString()}`);
  }, 300);

  const handleChange = ([value]: number[]) => {
    setSelectedLength(value);
    updateUrl(value);
  };

  return (
    <div
      className={`flex items-center gap-1 px-3 py-1 rounded-full border ${
        !isAuthenticated && 'text-muted-foreground'
      }`}
    >
      <span className="text-xs">{length} letters</span>
      <Slider
        value={[length]}
        onValueChange={handleChange}
        max={7}
        min={3}
        step={1}
        className={cn('w-16', className)}
        disabled={!isAuthenticated}
        onClick={() => {
          if (!isAuthenticated) {
            toast.error('Sign in to change the word length.');
          }
        }}
      />
    </div>
  );
}
