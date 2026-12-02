import { useEffect, useState } from "react";
import { health } from "@/api/client";

export type ServiceStatus = "checking" | "waking" | "online" | "degraded" | "offline";

/**
 * Pings /health once on load. Besides reporting status this wakes a sleeping
 * free-tier instance while the user is still typing, so their first assessment
 * does not also pay the cold start. A check that is still running after a few
 * seconds is reported as "waking".
 */
export function useHealth(): ServiceStatus {
  const [status, setStatus] = useState<ServiceStatus>("checking");

  useEffect(() => {
    const controller = new AbortController();
    let unmounted = false;
    const slow = setTimeout(() => setStatus((s) => (s === "checking" ? "waking" : s)), 3000);
    const giveUp = setTimeout(() => controller.abort(), 90_000);

    health(controller.signal)
      .then(({ ok }) => {
        if (!unmounted) setStatus(ok ? "online" : "degraded");
      })
      .catch(() => {
        // Network failure or the 90s give-up; not reported after unmount.
        if (!unmounted) setStatus("offline");
      })
      .finally(() => {
        clearTimeout(slow);
        clearTimeout(giveUp);
      });

    return () => {
      unmounted = true;
      clearTimeout(slow);
      clearTimeout(giveUp);
      controller.abort();
    };
  }, []);

  return status;
}
