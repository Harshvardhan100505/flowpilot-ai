import * as React from "react";
import { cn, statusBadgeTone } from "@/lib/utils";

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  status?: string | null;
}

export const Badge: React.FC<BadgeProps> = ({ className, status, children, ...props }) => {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-medium capitalize tracking-tight",
        status ? statusBadgeTone(status) : "bg-slate-100 text-slate-700 border-slate-200",
        className
      )}
      {...props}
    >
      {children}
    </span>
  );
};
