import { getAlerts, getSites } from "@/lib/api";
import AlertFeedClient from "./AlertFeedClient";

export default async function AlertsPage() {
  const [alerts, sites] = await Promise.all([
    getAlerts({ limit: 100 }).catch(() => []),
    getSites().catch(() => []),
  ]);

  return <AlertFeedClient initialAlerts={alerts} sites={sites} />;
}
