"use client";

import { KycForm } from "@/components/KycForm";
import { Stepper } from "@/components/Stepper";
import { VoiceAgent } from "@/components/VoiceAgent";
import { useKycActions } from "@/lib/useKycActions";

export default function Home() {
  const { state, apply, reset } = useKycActions();

  return (
    <main className="mx-auto max-w-5xl px-4 py-10">
      <header className="mb-8 flex flex-col gap-1">
        <p className="text-xs font-semibold uppercase tracking-widest text-brand">
          Voice KYC · powered by Voqalize
        </p>
        <h1 className="text-2xl font-bold text-ink sm:text-3xl">
          Finish your KYC just by talking
        </h1>
        <p className="text-sm text-slate-500">
          No typing. The voice agent greets you, asks for your details, fills the form, and
          verifies — in any language you like.
        </p>
      </header>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-[320px_1fr]">
        <aside className="lg:sticky lg:top-10 lg:self-start">
          <VoiceAgent onAction={apply} onStart={reset} />
        </aside>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-6 overflow-x-auto">
            <Stepper current={state.step} />
          </div>

          {state.completed ? (
            <div className="flex flex-col items-center gap-3 rounded-xl bg-emerald-50 py-12 text-center">
              <div className="flex h-14 w-14 items-center justify-center rounded-full bg-emerald-500 text-2xl text-white">
                ✓
              </div>
              <h2 className="text-lg font-semibold text-emerald-900">KYC verified</h2>
              <p className="text-sm text-emerald-700">
                Reference number:{" "}
                <span className="font-mono font-semibold">{state.referenceId}</span>
              </p>
            </div>
          ) : (
            <>
              {state.statuses.verification?.state === "pending" && (
                <div className="mb-4 rounded-lg bg-amber-50 px-4 py-2 text-sm text-amber-700">
                  {state.statuses.verification.message || "Verifying…"}
                </div>
              )}
              {state.statuses.verification?.state === "invalid" && (
                <div className="mb-4 rounded-lg bg-red-50 px-4 py-2 text-sm text-red-700">
                  {state.statuses.verification.message}
                </div>
              )}
              <KycForm state={state} />
            </>
          )}
        </section>
      </div>

      <footer className="mt-10 text-center text-xs text-slate-400">
        Built on Voqalize — the brain decides what to say and show; the voice runtime does the rest.
      </footer>
    </main>
  );
}
