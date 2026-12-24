import 'server-only';

import { Payload } from '@/types/users';

export const tokenName = 'auth-token';
export const tokenRefreshName = 'auth-refresh-token';

/**
 * Returns the cookie options for a token. The cookie expires with the token.
 */
export function getTokenCookieOptions(payload: Payload) {
  const expiresAt = payload.exp
    ? new Date(payload.exp * 1000)
    : new Date(Date.now() + 60 * 60 * 1000);

  return {
    httpOnly: true,
    sameSite: 'strict',
    secure: process.env.NODE_ENV !== 'development',
    expires: expiresAt,
    path: '/',
  } as const;
}
