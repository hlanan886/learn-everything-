// hooks/useLoading.ts - Global loading state management

import { useState, useCallback } from "react";

const useLoading = () => {
  const [loading, setLoading] = useState(false);
  const [isLoadingMap, setIsLoadingMap] = useState<Record<string, boolean>>({});

  const startLoading = useCallback((key: string) => {
    setIsLoadingMap(prev => ({ ...prev, [key]: true }));
    setLoading(true);
  }, []);

  const stopLoading = useCallback((key: string) => {
    setIsLoadingMap(prev => {
      const newMap = { ...prev };
      delete newMap[key];
      const hasAnyLoading = Object.values(newMap).some(v => v);
      setLoading(hasAnyLoading);
      return newMap;
    });
  }, []);

  const isLoading = (key: string) => !!isLoadingMap[key];

  return { loading, isLoading, startLoading, stopLoading };
};

export default useLoading;
