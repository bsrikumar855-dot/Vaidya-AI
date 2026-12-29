import type { ReactNode } from "react";

const STYLES = {
  empty: "border-control",
  loading: "border-accent",
  unavailable: "border-control",
  error: "border-error-mark",
  ready: "border-success",
} as const;

export function StatePanel({
  state,
  title,
  description,
  children,
}: {
  state: keyof typeof STYLES;
  title: string;
  description?: ReactNode;
  children?: ReactNode;
}) {
  return (
    <div className={`border-l-4 bg-surface px-5 py-4 ${STYLES[state]}`}>
      <div role={state === "error" ? "alert" : "status"}>
        <p className="font-semibold">{title}</p>
        {description && <p className="mt-1 max-w-prose text-muted">{description}</p>}
      </div>
      {children}
    </div>
  );
}
