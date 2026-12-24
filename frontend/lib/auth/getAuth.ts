'use server';

import { AuthType } from '@/types/users';
import { baseFetchAPI } from '@/lib/utils/fetchAPI';
import { FetchError } from '@/lib/utils/fetchError';
import { parseUser } from '@/lib/users/parseUser';
import { deleteTokens } from '../tokens/deleteToken';
import { getPayload } from '../tokens/getPayload';

const signedOut: AuthType = { isAuthenticated: false, user: null };

/**
 * Checks the session with the API and returns its user. If the API rejects the
 * session, e.g. after a password change on another device, it is ended here too.
 *
 * The user is null if they couldn't be loaded but the session may still be valid.
 */
export async function getAuth(): Promise<AuthType> {
  const payload = await getPayload();
  if (!payload) {
    return signedOut;
  }

  try {
    const user = await baseFetchAPI(`/users/${payload.username}/`, {
      authorized: true,
      anonymousFallback: false,
      cache: 'no-store',
    });
    return { isAuthenticated: true, user: parseUser(user) };
  } catch (error) {
    if (error instanceof FetchError && error.status === 401) {
      await deleteTokens();
      return signedOut;
    }
    console.error('Error loading the signed in user:', error);
    return { isAuthenticated: true, user: null };
  }
}
