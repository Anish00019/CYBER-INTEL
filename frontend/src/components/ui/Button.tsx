import { ButtonHTMLAttributes, PropsWithChildren } from "react";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "danger" | "ghost";
  fullWidth?: boolean;
}

const variants = {
  primary:
    "border-cyan-400/70 bg-cyan-400 text-slate-950 hover:bg-cyan-300 focus:ring-cyan-300 disabled:bg-cyan-400/40",
  secondary:
    "border-slate-700 bg-slate-800 text-slate-100 hover:bg-slate-700 focus:ring-slate-500 disabled:bg-slate-800/60",
  danger:
    "border-rose-400/70 bg-rose-500 text-white hover:bg-rose-400 focus:ring-rose-300 disabled:bg-rose-500/40",
  ghost:
    "border-transparent bg-transparent text-slate-300 hover:bg-slate-800 hover:text-white focus:ring-slate-500 disabled:text-slate-600",
};

export function Button({
  children,
  className = "",
  variant = "primary",
  fullWidth = false,
  ...props
}: PropsWithChildren<ButtonProps>) {
  return (
    <button
      className={`inline-flex items-center justify-center rounded-xl border px-4 py-2 text-sm font-semibold transition focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-slate-950 disabled:cursor-not-allowed ${
        variants[variant]
      } ${fullWidth ? "w-full" : ""} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
