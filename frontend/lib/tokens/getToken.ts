'use server';

import 'server-only';

import { cookies } from 'next/headers';
import { tokenName, tokenRefreshName } from './tokenCookies';

export async function getToken(
  type: string = 'access'
): Promise<string | undefined> {
  const cookieStore = await cookies();
  const cookieName = type === 'refresh' ? tokenRefreshName : tokenName;
  return cookieStore.get(cookieName)?.value;
}
