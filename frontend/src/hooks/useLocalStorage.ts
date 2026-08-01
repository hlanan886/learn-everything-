import React, { useState, useEffect, useCallback } from 'react';

/**
 * useLocalStorage — 带类型的 localStorage 同步 hook
 * @template T 存储值的类型
 */
export function useLocalStorage<T>(key: string, initialValue: T): [T, (value: T | ((prev: T) => T)) => void] {
  const [storedValue, setStoredValue] = useState<T>(initialValue);

  useEffect(() => {
    try {
      if (typeof window !== 'undefined') {
        const item = window.localStorage.getItem(key);
        if (item) setStoredValue(JSON.parse(item) as T);
      }
    } catch (error) {
      console.error('useLocalStorage error:', error);
    }
  }, [key]);

  const setValue = useCallback((value: T | ((prev: T) => T)) => {
    setStoredValue((prev: T) => {
      const valueToStore = value instanceof Function ? value(prev) : value;
      try {
        if (typeof window !== 'undefined') {
          window.localStorage.setItem(key, JSON.stringify(valueToStore));
        }
      } catch (error) {
        console.error('useLocalStorage write error:', error);
      }
      return valueToStore;
    });
  }, [key]);

  return [storedValue, setValue];
}
