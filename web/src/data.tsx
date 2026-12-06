import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import type { SiteData } from "./types";

const DataContext = createContext<SiteData | null>(null);
const ErrorContext = createContext("");

export function DataProvider({ children }: { children: ReactNode }) {
  const [data, setData] = useState<SiteData | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let gone = false;
    fetch("/data/tasks.json")
      .then((response) => {
        if (!response.ok) throw new Error(`task data ${response.status}`);
        return response.json() as Promise<SiteData>;
      })
      .then((site) => {
        if (!gone) setData(site);
      })
      .catch((reason: unknown) => {
        if (!gone) setError(reason instanceof Error ? reason.message : "Could not load task data");
      });
    return () => {
      gone = true;
    };
  }, []);

  return (
    <ErrorContext.Provider value={error}>
      <DataContext.Provider value={data}>{children}</DataContext.Provider>
    </ErrorContext.Provider>
  );
}

export function useSite() {
  const data = useContext(DataContext);
  if (!data) throw new Error("site data missing");
  return data;
}

export function useSiteState() {
  return { data: useContext(DataContext), error: useContext(ErrorContext) };
}
