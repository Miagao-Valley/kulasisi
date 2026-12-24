'use server';

import { fetchAPI } from '@/lib/utils/fetchAPI';
import { User } from '@/types/users';
import { parseUser } from './parseUser';

export async function getUser(username: string): Promise<User> {
  const { data: fetchedData } = await fetchAPI(`/users/${username}/`, {
    authorized: true,
    cache: 'no-store',
  });

  return parseUser(fetchedData);
}
