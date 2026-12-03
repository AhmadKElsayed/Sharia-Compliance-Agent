import { useEffect, useState } from "react";

/**
 * Two pages do not justify a routing library: the landing page lives at "/"
 * and the assessment tool at "/app". FastAPI serves the same index.html for
 * both, and Vite's dev server falls back to it for any path.
 */
export type Route = "landing" | "app";

export const APP_PATH = "/app";

export function routeFor(pathname: string): Route {
  const path = pathname.replace(/\/+$/, "");
  return path === APP_PATH ? "app" : "landing";
}

const listeners = new Set<() => void>();

export function navigate(path: string) {
  if (window.location.pathname !== path) window.history.pushState(null, "", path);
  window.scrollTo({ top: 0 });
  listeners.forEach((l) => l());
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(() => routeFor(window.location.pathname));

  useEffect(() => {
    const update = () => setRoute(routeFor(window.location.pathname));
    listeners.add(update);
    window.addEventListener("popstate", update);
    return () => {
      listeners.delete(update);
      window.removeEventListener("popstate", update);
    };
  }, []);

  return route;
}
