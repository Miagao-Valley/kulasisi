'use server';

import 'server-only';

import { cookies } from 'next/headers';
import { decrypt } from './decrypt';
import {
  getTokenCookieOptions,
  tokenName,
  tokenRefreshName,
} from './tokenCookies';
import { ResponseCookies } from 'next/dist/compiled/@edge-runtime/cookies';

export async function setToken(
  authToken?: string,
  type: string = 'access'
): Promise<ResponseCookies | null> {
  if (!authToken) {
    return null;
  }

  const payload = await decrypt(authToken);
  if (!payload) {
    return null;
  }

  const cookieStore = await cookies();
  const cookieName = type === 'refresh' ? tokenRefreshName : tokenName;

  return cookieStore.set(cookieName, authToken, getTokenCookieOptions(payload));
}
