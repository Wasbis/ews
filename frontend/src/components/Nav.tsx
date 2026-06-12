"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { getAlerts, LEVEL_LABELS } from "@/lib/api";
import type { Alert } from "@/lib/types";

const LINKS = [
  { href: "/", label: "Peta Overview" },
  { href: "/alerts", label: "Alert Feed" },
  { href: "/admin", label: "Admin" },
];

const POLL_INTERVAL_MS = 15000;

export default function Nav() {
  const pathname = usePathname();
  const [unread, setUnread] = useState(0);
  const [toast, setToast] = useState<Alert | null>(null);
  const lastSeenRef = useRef<string>(new Date().toISOString());
  const knownIdsRef = useRef<Set<number>>(new Set());

  useEffect(() => {
    let cancelled = false;

    async function poll() {
      try {
        const alerts = await getAlerts({ limit: 20 });
        if (cancelled) return;

        const fresh = alerts.filter(
          (a) =>
            (a.level === "CRITICAL" || a.level === "WARNING") &&
            new Date(a.detected_at) > new Date(lastSeenRef.current) &&
            !knownIdsRef.current.has(a.id)
        );

        if (fresh.length > 0) {
          fresh.forEach((a) => knownIdsRef.current.add(a.id));
          setUnread((u) => u + fresh.length);
          setToast(fresh[0]);
          setTimeout(() => setToast(null), 6000);
        }
      } catch {
        // backend not reachable yet - ignore for the mockup
      }
    }

    // seed known ids on first load without alerting
    getAlerts({ limit: 20 })
      .then((alerts) => alerts.forEach((a) => knownIdsRef.current.add(a.id)))
      .catch(() => {});

    const interval = setInterval(poll, POLL_INTERVAL_MS);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, []);

  return (
    <header className="border-b border-gray-200 bg-white">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
        <Link href="/" className="text-lg font-semibold text-gray-900">
          EWS HSSE Satelit <span className="text-sm font-normal text-gray-400">— mockup</span>
        </Link>
        <nav className="flex gap-1">
          {LINKS.map((link) => {
            const active = pathname === link.href;
            const showBadge = link.href === "/alerts" && unread > 0;
            return (
              <Link
                key={link.href}
                href={link.href}
                onClick={() => {
                  if (link.href === "/alerts") {
                    setUnread(0);
                    lastSeenRef.current = new Date().toISOString();
                  }
                }}
                className={`relative rounded-md px-3 py-2 text-sm font-medium ${
                  active ? "bg-gray-900 text-white" : "text-gray-600 hover:bg-gray-100"
                }`}
              >
                {link.label}
                {showBadge && (
                  <span className="absolute -right-1 -top-1 flex h-5 w-5 items-center justify-center rounded-full bg-red-600 text-[10px] font-bold text-white">
                    {unread > 9 ? "9+" : unread}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>
      </div>

      {toast && (
        <div className="fixed right-4 top-4 z-50 w-80 rounded-lg border border-gray-200 bg-white p-4 shadow-lg">
          <p className="text-sm font-semibold text-gray-900">
            Alert {LEVEL_LABELS[toast.level]} — {toast.site_name}
          </p>
          <p className="mt-1 text-sm text-gray-600">{toast.message}</p>
        </div>
      )}
    </header>
  );
}
