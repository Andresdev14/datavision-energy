import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import type { DatasetRecord, LoginPayload, RegisterPayload, UserProfile } from "../interfaces";
import { getStoredToken, setStoredToken } from "../services/apiClient";
import { authService } from "../services/authService";
import { datasetService } from "../services/datasetService";

const ACTIVE_DATASET_KEY = "datavision_active_dataset_id";

interface AppContextValue {
  user: UserProfile | null;
  isAuthLoading: boolean;
  datasets: DatasetRecord[];
  activeDataset: DatasetRecord | null;
  activeDatasetId: number | null;
  isDatasetsLoading: boolean;
  login: (payload: LoginPayload) => Promise<void>;
  register: (payload: RegisterPayload) => Promise<void>;
  logout: () => void;
  setActiveDatasetId: (datasetId: number | null) => void;
  refreshDatasets: (preferredId?: number) => Promise<DatasetRecord[]>;
}

const AppContext = createContext<AppContextValue | undefined>(undefined);

function readInitialDatasetId(): number | null {
  try {
    const raw = localStorage.getItem(ACTIVE_DATASET_KEY);
    if (!raw) return null;
    const parsed = Number(raw);
    return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
  } catch {
    return null;
  }
}

export function AppProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [isAuthLoading, setIsAuthLoading] = useState<boolean>(true);
  const [datasets, setDatasets] = useState<DatasetRecord[]>([]);
  const [activeDatasetId, setActiveDatasetIdState] = useState<number | null>(readInitialDatasetId);
  const [isDatasetsLoading, setIsDatasetsLoading] = useState<boolean>(false);

  const setActiveDatasetId = useCallback((datasetId: number | null) => {
    setActiveDatasetIdState(datasetId);
    try {
      if (datasetId !== null) {
        localStorage.setItem(ACTIVE_DATASET_KEY, String(datasetId));
      } else {
        localStorage.removeItem(ACTIVE_DATASET_KEY);
      }
    } catch {
      // Ignorar fallo de almacenamiento
    }
  }, []);

  const refreshDatasets = useCallback(
    async (preferredId?: number): Promise<DatasetRecord[]> => {
      setIsDatasetsLoading(true);
      try {
        const list = await datasetService.list();
        setDatasets(list);

        if (list.length === 0) {
          setActiveDatasetId(null);
          return list;
        }

        const candidateId = preferredId ?? activeDatasetId;
        const exists = candidateId !== null && list.some((d) => d.id === candidateId);
        if (exists && candidateId !== null) {
          setActiveDatasetId(candidateId);
        } else {
          setActiveDatasetId(list[0]?.id ?? null);
        }
        return list;
      } catch {
        setDatasets([]);
        return [];
      } finally {
        setIsDatasetsLoading(false);
      }
    },
    [activeDatasetId, setActiveDatasetId]
  );

  useEffect(() => {
    let active = true;

    async function bootstrapSession() {
      const token = getStoredToken();
      if (!token) {
        if (active) setIsAuthLoading(false);
        return;
      }
      try {
        const profile = await authService.me();
        if (!active) return;
        setUser(profile);
        await refreshDatasets();
      } catch {
        if (!active) return;
        setStoredToken(null);
        setUser(null);
        setDatasets([]);
      } finally {
        if (active) setIsAuthLoading(false);
      }
    }

    void bootstrapSession();
    return () => {
      active = false;
    };
  }, [refreshDatasets]);

  const login = useCallback(
    async (payload: LoginPayload) => {
      const response = await authService.login(payload);
      setStoredToken(response.access_token);
      setUser(response.user);
      await refreshDatasets();
    },
    [refreshDatasets]
  );

  const register = useCallback(
    async (payload: RegisterPayload) => {
      const response = await authService.register(payload);
      setStoredToken(response.access_token);
      setUser(response.user);
      await refreshDatasets();
    },
    [refreshDatasets]
  );

  const logout = useCallback(() => {
    setStoredToken(null);
    setUser(null);
    setDatasets([]);
    setActiveDatasetId(null);
  }, [setActiveDatasetId]);

  const activeDataset = useMemo(
    () => datasets.find((d) => d.id === activeDatasetId) ?? datasets[0] ?? null,
    [datasets, activeDatasetId]
  );

  const value = useMemo<AppContextValue>(
    () => ({
      user,
      isAuthLoading,
      datasets,
      activeDataset,
      activeDatasetId: activeDataset?.id ?? null,
      isDatasetsLoading,
      login,
      register,
      logout,
      setActiveDatasetId,
      refreshDatasets,
    }),
    [
      user,
      isAuthLoading,
      datasets,
      activeDataset,
      isDatasetsLoading,
      login,
      register,
      logout,
      setActiveDatasetId,
      refreshDatasets,
    ]
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useAppContext(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) {
    throw new Error("useAppContext debe usarse dentro de AppProvider.");
  }
  return ctx;
}
