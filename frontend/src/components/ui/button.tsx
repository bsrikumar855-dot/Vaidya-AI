import type { ComponentProps } from "react";

const STYLES = {
  primary: "border-primary bg-primary text-on-primary",
  secondary: "border-control bg-surface text-ink",
} as const;

type ButtonProps = ComponentProps<"button"> & { variant?: keyof typeof STYLES };

export function Button({ variant = "primary", type = "button", className = "", ...props }: ButtonProps) {
  return (
    <button
      {...props}
      type={type}
      className={`min-h-10 rounded-md border px-4 py-2 font-medium enabled:cursor-pointer enabled:hover:underline disabled:opacity-60 ${STYLES[variant]} ${className}`}
    />
  );
}
