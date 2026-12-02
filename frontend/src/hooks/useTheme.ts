import { useCallback, useState } from "react";
import { writePref } from "@/lib/storage";

export type Theme = "light" | "dark";

/** index.html applies the saved theme before paint; this keeps React in step with it. */
export function useTheme() {
  const [theme, setTheme] = useState<Theme>(() =>
    document.documentElement.classList.contains("dark") ? "dark" : "light",
  );

  const toggle = useCallback(() => {
    setTheme((current) => {
      const next: Theme = current === "dark" ? "light" : "dark";
      document.documentElement.classList.toggle("dark", next === "dark");
      writePref("sca.theme", next);
      return next;
    });
  }, []);

  return { theme, toggle };
}
