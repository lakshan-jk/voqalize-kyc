import { STEP_ORDER, type Step } from "@/lib/actions";

const LABELS: Record<Step, string> = {
  greet: "Welcome",
  details: "Your details",
  id: "Identity",
  verify: "Verify",
  done: "Done",
};

export function Stepper({ current }: { current: Step }) {
  const currentIdx = STEP_ORDER.indexOf(current);
  return (
    <ol className="flex items-center gap-2 text-sm">
      {STEP_ORDER.map((step, i) => {
        const done = i < currentIdx;
        const active = i === currentIdx;
        return (
          <li key={step} className="flex items-center gap-2">
            <span
              className={[
                "flex h-7 w-7 items-center justify-center rounded-full border text-xs font-semibold transition-colors",
                active
                  ? "border-brand bg-brand text-white"
                  : done
                  ? "border-brand bg-brand-soft text-brand"
                  : "border-slate-300 bg-white text-slate-400",
              ].join(" ")}
            >
              {done ? "✓" : i + 1}
            </span>
            <span className={active ? "font-semibold text-ink" : "text-slate-400"}>
              {LABELS[step]}
            </span>
            {i < STEP_ORDER.length - 1 && <span className="mx-1 h-px w-6 bg-slate-200" />}
          </li>
        );
      })}
    </ol>
  );
}
