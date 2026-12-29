"use client";

import { useId, type ComponentProps } from "react";

type TextFieldProps = Omit<ComponentProps<"input">, "type" | "aria-label" | "aria-labelledby"> & {
  label: string;
  type?: "text" | "email" | "search" | "url" | "tel";
  hint?: string;
  error?: string;
};

export function TextField({
  id,
  type = "text",
  label,
  hint,
  error,
  className = "",
  "aria-describedby": description,
  "aria-invalid": invalid,
  ...props
}: TextFieldProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const hintId = `${inputId}-hint`;
  const errorId = `${inputId}-error`;
  const descriptions = [error && errorId, hint && hintId, description].filter(Boolean).join(" ");

  return (
    <div className={`grid gap-1.5 ${className}`}>
      <label htmlFor={inputId} className="font-medium">
        {label}
        {props.required && <span className="font-normal text-sm text-muted"> (required)</span>}
      </label>
      {hint && <p id={hintId} className="text-sm text-muted">{hint}</p>}
      <input
        {...props}
        id={inputId}
        type={type}
        aria-describedby={descriptions || undefined}
        aria-invalid={error ? true : invalid}
        className="min-h-10 w-full min-w-0 rounded-md border border-control bg-surface px-3 py-2 text-ink placeholder:text-muted aria-invalid:border-error-mark disabled:opacity-60"
      />
      {error && <p id={errorId} className="text-sm text-error">{error}</p>}
    </div>
  );
}
