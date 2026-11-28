import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api } from "../api/client";
import type { SimulationState } from "../types";

interface SimulationContextValue {
  state: SimulationState | null;
  refresh: () => Promise<void>;
  advance: (days: number) => Promise<void>;
  togglePause: () => Promise<void>;
  setSpeed: (speed: number) => Promise<void>;
  setAutoPromotion: (value: boolean) => Promise<void>;
}

const SimulationContext = createContext<SimulationContextValue>({
  state: null,
  refresh: async () => {},
  advance: async () => {},
  togglePause: async () => {},
  setSpeed: async () => {},
  setAutoPromotion: async () => {},
});

export const useSimulation = () => useContext(SimulationContext);

export const SimulationProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [state, setState] = useState<SimulationState | null>(null);
  const timer = useRef<number | null>(null);

  const refresh = useCallback(async () => {
    setState(await api.get<SimulationState>("/simulation"));
  }, []);

  const advance = useCallback(async (days: number) => {
    setState(await api.post<SimulationState>("/simulation/advance", { days }));
  }, []);

  const togglePause = useCallback(async () => {
    setState(await api.put<SimulationState>("/simulation", { paused: !state?.paused }));
  }, [state?.paused]);

  const setSpeed = useCallback(async (speed: number) => {
    setState(await api.put<SimulationState>("/simulation", { speed }));
  }, []);

  const setAutoPromotion = useCallback(async (value: boolean) => {
    setState(await api.put<SimulationState>("/simulation", { auto_promotion: value }));
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  useEffect(() => {
    if (timer.current) window.clearInterval(timer.current);
    if (state && !state.paused) {
      timer.current = window.setInterval(() => {
        advance(state.speed).catch(() => {});
      }, 2000);
    }
    return () => {
      if (timer.current) window.clearInterval(timer.current);
    };
  }, [state?.paused, state?.speed, advance]);

  return (
    <SimulationContext.Provider
      value={{ state, refresh, advance, togglePause, setSpeed, setAutoPromotion }}
    >
      {children}
    </SimulationContext.Provider>
  );
};
