import { notFound } from 'next/navigation';
import { FetchError } from './fetchError';

/**
 * Waits for the data of a page, and shows the 404 page if the API doesn't have it.
 * Other errors are thrown, so that the error page is shown.
 */
export async function orNotFound<T>(promise: Promise<T>): Promise<T> {
  try {
    return await promise;
  } catch (error) {
    if (error instanceof FetchError && error.status === 404) {
      notFound();
    }
    throw error;
  }
}
