'use client';

import {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  ReactNode,
} from 'react';
import { User } from '@/types/users';
import { getAuth } from '@/lib/auth/getAuth';
import { getUser } from '@/lib/users/getUser';

export interface AuthContextType {
  isAuthenticated: boolean;
  user: User | null;
  updateAuth: () => void;
  isLoading: boolean;
}

const AUTH_DATA_KEY = 'auth-data';

const AuthContext = createContext<AuthContextType | null>(null);

/**
 * Provider that manages and provides authentication context.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(false);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  /**
   * Fetches the authentication data from the server and updates the context.
   */
  const updateAuth = useCallback(async () => {
    const authData = await getAuth();
    if (typeof authData?.isAuthenticated === 'boolean' && authData?.username) {
      const userData = await getUser(authData.username).catch(() => null);
      // If the user can't be loaded, keep the current state. The session is valid.
      if (userData) {
        setIsAuthenticated(true);
        setUser(userData);
      }
      return;
    }

    setIsAuthenticated(false);
    setUser(null);
  }, []);

  // Show the auth state from localStorage if available, then check it with the server
  useEffect(() => {
    const storedAuth = localStorage.getItem(AUTH_DATA_KEY);
    if (storedAuth) {
      try {
        const parsedAuth = JSON.parse(storedAuth);
        if (parsedAuth.isAuthenticated) {
          setIsAuthenticated(parsedAuth.isAuthenticated);
          setUser(parsedAuth.user);
          setIsLoading(false);
        }
      } catch (error) {
        console.error('Error parsing stored auth data:', error);
      }
    }

    updateAuth()
      .catch((error) => console.error('Error updating auth data:', error))
      .finally(() => setIsLoading(false));
  }, [updateAuth]);

  // Persist the auth state to localStorage whenever it changes
  useEffect(() => {
    localStorage.setItem(
      AUTH_DATA_KEY,
      JSON.stringify({ isAuthenticated, user })
    );
  }, [isAuthenticated, user]);

  return (
    <AuthContext.Provider
      value={{
        isAuthenticated,
        user,
        updateAuth,
        isLoading,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

/**
 * Custom hook to access authentication context.
 */
export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }

  return context;
}
