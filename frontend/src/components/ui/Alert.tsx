import { PropsWithChildren } from "react";

interface AlertProps {
  variant?: "info" | "success" | "warning" | "error";
  title?: string;
}

const styles = {
  info: "border-cyan-400/30 bg-cyan-400/10 text-cyan-100",
  success: "border-emerald-400/30 bg-emerald-400/10 text-emerald-100",
  warning: "border-amber-400/30 bg-amber-400/10 text-amber-100",
  error: "border-rose-400/30 bg-rose-400/10 text-rose-100",
};

export function Alert({ children, title, variant = "info" }: PropsWithChildren<AlertProps>) {
  return (
    <div className={`rounded-2xl border p-4 text-sm ${styles[variant]}`} role={variant === "error" ? "alert" : "status"}>
      {title ? <p className="mb-1 font-semibold text-white">{title}</p> : null}
      <div>{children}</div>
    </div>
  );
}
