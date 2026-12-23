import { AlertTriangle, Info, ShieldAlert } from "lucide-react";
import { cn } from "@/lib/utils";

const CONFIG = {
  critical: {
    label: "Critical",
    icon: ShieldAlert,
    cls: "bg-red-50 text-red-700 ring-red-600/20 dark:bg-red-950/50 dark:text-red-400",
  },
  warning: {
    label: "Warning",
    icon: AlertTriangle,
    cls: "bg-amber-50 text-amber-700 ring-amber-600/20 dark:bg-amber-950/50 dark:text-amber-400",
  },
  info: {
    label: "Info",
    icon: Info,
    cls: "bg-blue-50 text-blue-700 ring-blue-600/20 dark:bg-blue-950/50 dark:text-blue-400",
  },
} as const;

export function SeverityBadge({
  severity,
  className,
}: {
  severity: string;
  className?: string;
}) {
  const config = CONFIG[severity as keyof typeof CONFIG] ?? CONFIG.info;
  const Icon = config.icon;
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset",
        config.cls,
        className
      )}
    >
      <Icon className="h-3 w-3" />
      {config.label}
    </span>
  );
}
