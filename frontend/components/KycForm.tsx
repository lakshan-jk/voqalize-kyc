import { DETAIL_FIELDS, FIELD_LABELS, ID_FIELDS, type FieldKey } from "@/lib/actions";
import type { KycState } from "@/lib/useKycActions";

function Field({ fieldKey, state }: { fieldKey: FieldKey; state: KycState }) {
  const value = state.values[fieldKey] ?? "";
  const status = state.statuses[fieldKey];
  const focused = state.focused === fieldKey;

  const borderClass = focused
    ? "border-brand ring-2 ring-brand/30"
    : status?.state === "invalid"
    ? "border-red-400"
    : status?.state === "valid"
    ? "border-emerald-400"
    : "border-slate-200";

  return (
    <div className="flex flex-col gap-1">
      <label className="text-xs font-medium uppercase tracking-wide text-slate-500">
        {FIELD_LABELS[fieldKey]}
      </label>
      <div
        className={`flex min-h-[46px] items-center rounded-lg border bg-white px-3 py-2 text-sm transition-all ${borderClass}`}
        aria-live="polite"
      >
        <span className={value ? "text-ink" : "text-slate-300"}>
          {value || (focused ? "Listening…" : "—")}
        </span>
        {status?.state === "valid" && value && <span className="ml-auto text-emerald-500">✓</span>}
        {status?.state === "invalid" && <span className="ml-auto text-red-500">!</span>}
      </div>
      {status?.state === "invalid" && status.message && (
        <p className="text-xs text-red-500">{status.message}</p>
      )}
    </div>
  );
}

export function KycForm({ state }: { state: KycState }) {
  return (
    <div className="space-y-6">
      <section>
        <h3 className="mb-3 text-sm font-semibold text-slate-600">Personal details</h3>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          {DETAIL_FIELDS.map((f) => (
            <Field key={f} fieldKey={f} state={state} />
          ))}
        </div>
      </section>

      <section>
        <h3 className="mb-3 text-sm font-semibold text-slate-600">Identity document</h3>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          {ID_FIELDS.map((f) => (
            <Field key={f} fieldKey={f} state={state} />
          ))}
        </div>
      </section>
    </div>
  );
}
