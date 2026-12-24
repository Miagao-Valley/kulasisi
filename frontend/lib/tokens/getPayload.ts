'use server';

import 'server-only';

import { decrypt } from './decrypt';
import { getToken } from './getToken';
import { Payload } from '@/types/users';

/**
 * Returns the payload of the access token, or null if it's missing or expired.
 * Expired tokens are refreshed beforehand, in the middleware.
 */
export async function getPayload(): Promise<Payload | null> {
  return decrypt(await getToken());
}
