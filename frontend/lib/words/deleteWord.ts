'use server';

import { revalidatePath } from 'next/cache';
import { fetchAPI } from '@/lib/utils/fetchAPI';
import { Result } from '@/lib/utils/try-catch';

export async function deleteWord(
  lang: string,
  word: string
): Promise<Result<unknown, any>> {
  const result = await fetchAPI(`/dictionary/${lang}/${word}/`, {
    method: 'DELETE',
    authorized: true,
  });

  if (result.error) {
    return result;
  }

  revalidatePath(`/dictionary/`);

  return result;
}
