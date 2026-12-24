'use server';

import { revalidatePath } from 'next/cache';
import { fetchAPI } from '@/lib/utils/fetchAPI';
import { Result } from '@/lib/utils/try-catch';

export async function deleteDefinition(
  wordLang: string,
  word: string,
  id: number
): Promise<Result<unknown, any>> {
  const result = await fetchAPI(`/dictionary/definitions/${id}/`, {
    method: 'DELETE',
    authorized: true,
  });

  if (result.error) {
    return result;
  }

  revalidatePath(`/dictionary/${wordLang}/${word}/`);

  return result;
}
