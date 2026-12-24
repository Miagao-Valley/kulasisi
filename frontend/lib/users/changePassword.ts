'use server';

import { revalidatePath } from 'next/cache';
import { fetchAPI } from '@/lib/utils/fetchAPI';
import { setToken } from '../tokens/setToken';
import { ChangePasswordSchema } from '../schemas/users';
import { Result } from '@/lib/utils/try-catch';

export async function changePassword(
  username: string,
  data: ChangePasswordSchema
): Promise<Result<{ detail: string }, any>> {
  const result = await fetchAPI(`/users/${username}/change-password/`, {
    method: 'POST',
    body: JSON.stringify(data),
    authorized: true,
  });

  if (result.error) {
    return result;
  }

  // Tokens from before the change stop working, so replace this session's tokens
  const { access, refresh, ...rest } = result.data;
  await setToken(access);
  await setToken(refresh, 'refresh');

  revalidatePath(`/users/${username}/`);

  return { data: rest, error: null };
}
