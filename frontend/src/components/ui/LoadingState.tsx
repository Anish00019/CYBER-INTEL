interface LoadingStateProps {
  message?: string;
}

export function LoadingState({ message = "Loading..." }: LoadingStateProps) {
  return (
    <div className="flex min-h-[320px] items-center justify-center text-slate-300">
      <div className="flex items-center gap-3 rounded-2xl border border-slate-800 bg-slate-900/80 px-5 py-4">
        <span className="h-3 w-3 animate-ping rounded-full bg-cyan-400" />
        <span>{message}</span>
      </div>
    </div>
  );
}
