import { AlertTriangle, CheckCircle2, ScanLine, XCircle } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

import { cn } from "@/lib/cn";

export type ScanStatus = "idle" | "accepted" | "duplicate" | "invalid";

interface ScanResultBannerProps {
  status: ScanStatus;
  message: string;
  detail?: string;
  scanKey: string;
}

const PALETTE: Record<ScanStatus, string> = {
  idle: "bg-muted text-muted-foreground",
  accepted: "bg-emerald-600 text-white",
  duplicate: "bg-amber-600 text-white",
  invalid: "bg-destructive text-destructive-foreground",
};

const ICONS: Record<ScanStatus, typeof ScanLine> = {
  idle: ScanLine,
  accepted: CheckCircle2,
  duplicate: AlertTriangle,
  invalid: XCircle,
};

export function ScanResultBanner({ status, message, detail, scanKey }: ScanResultBannerProps) {
  const Icon = ICONS[status];

  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={scanKey}
        initial={{ opacity: 0, scale: 0.97 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.15 }}
        className={cn(
          "flex min-h-40 flex-col items-center justify-center gap-2 rounded-md p-8 text-center",
          PALETTE[status],
        )}
      >
        <Icon className="size-14" aria-hidden="true" />
        <p className="font-display text-2xl font-bold leading-tight">{message}</p>
        {detail && <p className="text-sm opacity-90">{detail}</p>}
      </motion.div>
    </AnimatePresence>
  );
}
