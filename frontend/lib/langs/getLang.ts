import { baseFetchAPI } from '@/lib/utils/fetchAPI';
import { Lang } from '@/types/languages';

export async function getLang(code: string): Promise<Lang> {
  const fetchedData = await baseFetchAPI(`/languages/${code}/`, {
    cache: 'no-store',
  });

  return fetchedData;
}
