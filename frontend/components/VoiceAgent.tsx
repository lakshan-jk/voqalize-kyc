"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { connect, type AgentHandle, type AgentState } from "@/lib/voqalizeClient";
import type { KycAction } from "@/lib/actions";

interface Props {
  onAction: (action: KycAction) => void;
  onStart: () => void;
}

const STATE_LABEL: Record<AgentState, string> = {
  idle: "Tap to talk",
  connecting: "Connecting…",
  listening: "Listening…",
  speaking: "Speaking…",
  ended: "Session ended",
};

export function VoiceAgent({ onAction, onStart }: Props) {
  const [state, setState] = useState<AgentState>("idle");
  const [lastLine, setLastLine] = useState<string>("");
  const handleRef = useRef<AgentHandle | null>(null);

  useEffect(() => () => handleRef.current?.disconnect(), []);

  const start = useCallback(async () => {
    if (state !== "idle" && state !== "ended") return;
    onStart();
    setLastLine("");
    handleRef.current = await connect({
      onAction,
      onState: setState,
      onTranscript: (role, text) => role === "agent" && setLastLine(text),
    });
  }, [state, onAction, onStart]);

  const active = state === "listening" || state === "speaking";

  return (
    <div className="flex flex-col items-center gap-5 rounded-2xl bg-ink p-6 text-white">
      {/* Avatar slot — the real Voqalize client renders the visual agent into #voqalize-agent */}
      <div id="voqalize-agent" className="relative flex h-32 w-32 items-center justify-center">
        <div
          className={`absolute inset-0 rounded-full bg-brand/30 transition-transform ${
            state === "speaking" ? "animate-ping" : active ? "animate-pulse" : ""
          }`}
        />
        <div className="relative flex h-24 w-24 items-center justify-center rounded-full bg-brand text-3xl">
          🎙️
        </div>
      </div>

      <div className="text-center">
        <p className="text-sm font-medium text-brand-soft">{STATE_LABEL[state]}</p>
        {lastLine && <p className="mt-1 max-w-xs text-sm text-slate-300">“{lastLine}”</p>}
      </div>

      <button
        onClick={start}
        disabled={active || state === "connecting"}
        className="rounded-full bg-brand px-6 py-2.5 text-sm font-semibold text-white shadow-lg transition hover:bg-brand/90 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {state === "idle"
          ? "Start KYC by voice"
          : state === "ended"
          ? "Start over"
          : STATE_LABEL[state]}
      </button>
    </div>
  );
}
