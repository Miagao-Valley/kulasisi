import { NextRequest, NextResponse } from 'next/server';
import { refreshSession } from './lib/tokens/refreshSession';

const protectedRoutes: string[] = ['/settings'];
const restrictedRoutes: string[] = ['/login', '/register'];

export default async function middleware(req: NextRequest) {
  const path =
    req.nextUrl.pathname.endsWith('/') && req.nextUrl.pathname !== '/'
      ? req.nextUrl.pathname.slice(0, -1)
      : req.nextUrl.pathname;

  const isProtectedRoute = protectedRoutes.includes(path);
  const isRestrictedRoute = restrictedRoutes.includes(path);

  const { isAuthenticated, saveSession } = await refreshSession(req);

  if (isProtectedRoute && !isAuthenticated) {
    return saveSession(
      NextResponse.redirect(new URL(`/register/`, req.nextUrl))
    );
  }

  if (isRestrictedRoute && isAuthenticated) {
    return saveSession(NextResponse.redirect(new URL(`/`, req.nextUrl)));
  }

  return saveSession(NextResponse.next({ request: { headers: req.headers } }));
}

export const config = {
  // Skip static files, which don't need a session
  matcher: ['/((?!_next/static|_next/image|.*\\.[a-z0-9]+$).*)'],
};
