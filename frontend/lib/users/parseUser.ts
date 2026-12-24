import { User } from '@/types/users';

/**
 * Converts the dates of a user from the API.
 */
export function parseUser(data: any): User {
  for (const field of ['date_joined', 'last_login', 'date_of_birth']) {
    if (data[field]) {
      data[field] = new Date(data[field]);
    }
  }
  return data;
}
