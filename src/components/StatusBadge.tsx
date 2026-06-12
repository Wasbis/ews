import { LEVEL_COLORS, LEVEL_LABELS } from "@/lib/api";
import type { AlertLevel } from "@/lib/types";

export default function StatusBadge({ level }: { level: AlertLevel }) {
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium text-white"
      style={{ backgroundColor: LEVEL_COLORS[level] }}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-white/80" />
      {LEVEL_LABELS[level]}
    </span>
  );
}
