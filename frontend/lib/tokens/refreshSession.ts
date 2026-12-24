import 'server-only';

import { NextRequest, NextResponse } from 'next/server';
import { baseFetchAPI } from '@/lib/utils/fetchAPI';
import { FetchError } from '@/lib/utils/fetchError';
import { decrypt } from './decrypt';
import {
  getTokenCookieOptions,
  tokenName,
  tokenRefreshName,
} from './tokenCookies';

const REFRESH_TIMEOUT = 10_000;

type SaveSession = (res: NextResponse) => NextResponse;

/**
 * Gets a new access token if the current one is missing or expired.
 *
 * This runs in the middleware because cookies can't be set while rendering. The
 * request's cookies are updated so that the page sees the new token, and the
 * returned `saveSession` stores it in the browser.
 */
export async function refreshSession(
  req: NextRequest
): Promise<{ isAuthenticated: boolean; saveSession: SaveSession }> {
  const unchanged: SaveSession = (res) => res;

  if (await decrypt(req.cookies.get(tokenName)?.value)) {
    return { isAuthenticated: true, saveSession: unchanged };
  }

  const refreshToken = req.cookies.get(tokenRefreshName)?.value;
  if (!refreshToken) {
    return { isAuthenticated: false, saveSession: unchanged };
  }

  try {
    const { access } = await baseFetchAPI(`/token/refresh/`, {
      method: 'POST',
      body: JSON.stringify({ refresh: refreshToken }),
      signal: AbortSignal.timeout(REFRESH_TIMEOUT),
    });
    const payload = await decrypt(access);
    if (!payload) {
      return { isAuthenticated: false, saveSession: unchanged };
    }

    req.cookies.set(tokenName, access);
    return {
      isAuthenticated: true,
      saveSession: (res) => {
        res.cookies.set(tokenName, access, getTokenCookieOptions(payload));
        return res;
      },
    };
  } catch (error) {
    // Only drop the refresh token if it was rejected, not if the API is down.
    if (error instanceof FetchError && error.status === 401) {
      req.cookies.delete(tokenRefreshName);
      return {
        isAuthenticated: false,
        saveSession: (res) => {
          res.cookies.delete(tokenRefreshName);
          return res;
        },
      };
    }

    console.error('Error refreshing the session:', error);
    return { isAuthenticated: false, saveSession: unchanged };
  }
}
