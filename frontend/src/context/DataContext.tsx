
import { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { api } from '@/api/api';

interface DataContextType {
  data: any | null;
  loading: boolean;
  error: string | null;
  refreshData: () => Promise<void>;
}

const DataContext = createContext<DataContextType | undefined>(undefined);

export const DataProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchOverview = async () => {
    try {
      setLoading(true);
      setError(null);
      const result = await api.getDashboardOverview();
      setData(result);
    } catch (err: any) {
      if (err.response && err.response.status === 404) {
        // No data uploaded yet
        setData(null);
      } else {
        setError(err.message || 'Failed to connect to the backend.');
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchOverview();
  }, []);

  return (
    <DataContext.Provider value={{ data, loading, error, refreshData: fetchOverview }}>
      {children}
    </DataContext.Provider>
  );
};

export const useData = () => {
  const context = useContext(DataContext);
  if (context === undefined) {
    throw new Error('useData must be used within a DataProvider');
  }
  return context;
};
