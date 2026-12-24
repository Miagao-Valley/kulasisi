'use server';

import { baseFetchAPI } from '@/lib/utils/fetchAPI';
import { User } from '@/types/users';
import { parseUser } from './parseUser';

export async function getUser(username: string): Promise<User> {
  const fetchedData = await baseFetchAPI(`/users/${username}/`, {
    authorized: true,
    cache: 'no-store',
  });

  return parseUser(fetchedData);
}
