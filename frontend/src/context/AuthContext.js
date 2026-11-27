import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { useAuth as useClerkAuth, useClerk } from '@clerk/react';
import { authAPI, setTokenGetter } from '../lib/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const { isLoaded, isSignedIn, getToken } = useClerkAuth();
  const { signOut } = useClerk();
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  setTokenGetter(isSignedIn ? getToken : null);

  const refresh = useCallback(async () => {
    if (!isSignedIn) { setUser(null); setLoading(false); return; }
    try {
      setUser(await authAPI.me());
    } catch (err) {
      if (err?.response?.status && err.response.status !== 401 && process.env.NODE_ENV !== 'production') {
        console.error('[auth] refresh failed:', err);
      }
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [isSignedIn]);

  useEffect(() => { if (isLoaded) { setLoading(true); refresh(); } }, [isLoaded, refresh]);

  const logout = useCallback(async () => {
    try {
      localStorage.removeItem('prizeleague_cart');
      localStorage.removeItem('gamezoo_cart');
      sessionStorage.removeItem('gz_meera_history');
      sessionStorage.removeItem('gz_meera_sid');
    } catch (err) { if (process.env.NODE_ENV !== 'production') console.warn('[auth] storage unavailable during logout:', err); }
    setUser(null);
    await signOut();
  }, [signOut]);

  const setGoogleUser = useCallback((u) => { setUser(u); if (u) refresh(); }, [refresh]);

  const value = useMemo(
    () => ({ user, loading: loading || !isLoaded, logout, refresh, setGoogleUser }),
    [user, loading, isLoaded, logout, refresh, setGoogleUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() { return useContext(AuthContext); }
