'use server';

import { revalidatePath } from 'next/cache';
import { fetchAPI } from '@/lib/utils/fetchAPI';
import { Result } from '@/lib/utils/try-catch';

export async function deleteTranslation(
  phraseId: number,
  id: number
): Promise<Result<unknown, any>> {
  const result = await fetchAPI(`/phrases/translations/${id}/`, {
    method: 'DELETE',
    authorized: true,
  });

  if (result.error) {
    return result;
  }

  revalidatePath(`/phrases/${phraseId}/`);

  return result;
}
