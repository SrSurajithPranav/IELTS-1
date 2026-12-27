import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { authAPI } from '../services/api';
import { setupAutoRefresh } from '../utils';

const AuthContext = createContext(null);

function normalizeUser(usr) {
  if (!usr || !usr.id) return null;
  return {
    id: usr.id,
    name: usr.name,
    email: usr.email,
    role: usr.role,
    streak: usr.streak || 0,
    score: usr.score || 0,
    created_at: usr.created_at || null,
    listening_band: usr.listening_band ?? null,
    reading_band: usr.reading_band ?? null,
    writing_band: usr.writing_band ?? null,
    speaking_band: usr.speaking_band ?? null,
    zoom_link: usr.zoom_link || '',
    weak_areas: usr.weak_areas || '',
  };
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // Restore session on mount
  useEffect(() => {
    const token = localStorage.getItem('jwt_token');
    const refreshToken = localStorage.getItem('refresh_token');
    if (!token && !refreshToken) {
      setLoading(false);
      return;
    }
    authAPI.getProfile()
      .then((res) => {
        const usr = normalizeUser(res?.user || res);
        if (usr) {
          setUser(usr);
        } else {
          localStorage.removeItem('jwt_token');
          localStorage.removeItem('refresh_token');
        }
      })
      .catch(() => {
        // Keep credentials on network/server errors. Definitively rejected refresh
        // credentials are cleared by refreshAccessToken in the API layer.
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => setupAutoRefresh(), []);

  useEffect(() => {
    const handleExpired = () => setUser(null);
    window.addEventListener('ielts:auth-expired', handleExpired);
    return () => window.removeEventListener('ielts:auth-expired', handleExpired);
  }, []);

  const login = useCallback(async (email, password) => {
    const res = await authAPI.login(email, password);
    if (!res || !(res.token || res.access_token)) {
      throw new Error('Invalid response from server');
    }
    const token = res.token || res.access_token;
    localStorage.setItem('jwt_token', token);
    if (res.refresh_token) {
      localStorage.setItem('refresh_token', res.refresh_token);
    }
    const u = normalizeUser(res.user);
    if (!u) throw new Error('Invalid user profile in login response');
    setUser(u);
    return u;
  }, []);

  const logout = useCallback(async () => {
    try {
      if (localStorage.getItem('jwt_token')) {
        await authAPI.logout();
      }
    } catch {
      // Best-effort server revocation; always clear local credentials.
    } finally {
      localStorage.removeItem('jwt_token');
      localStorage.removeItem('refresh_token');
      setUser(null);
    }
  }, []);

  const updateUser = useCallback((updates) => {
    setUser((prev) => (prev ? { ...prev, ...updates } : prev));
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, updateUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
};
