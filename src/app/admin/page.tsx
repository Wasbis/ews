import { getPipelineRuns, getSites } from "@/lib/api";
import AdminClient from "./AdminClient";

export default async function AdminPage() {
  const [sites, runs] = await Promise.all([
    getSites().catch(() => []),
    getPipelineRuns().catch(() => []),
  ]);

  return <AdminClient initialSites={sites} initialRuns={runs} />;
}
