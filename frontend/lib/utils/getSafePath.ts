const BASE = 'http://localhost';

/**
 * Returns the path if it's within this site, or `/` otherwise.
 * Use it for paths from the URL, which could point to another site.
 */
export function getSafePath(path: string | null): string {
  if (!path?.startsWith('/')) {
    return '/';
  }

  try {
    // Parse it like a browser would, e.g. `/\` is the same as `//`
    const url = new URL(path, BASE);
    const safePath = url.pathname + url.search + url.hash;
    // A path like `/.//example.com` becomes `//example.com`
    return url.origin === BASE && !safePath.startsWith('//') ? safePath : '/';
  } catch {
    return '/';
  }
}
