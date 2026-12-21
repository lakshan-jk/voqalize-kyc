// Adapter around the Voqalize browser client + a dependency-free dev simulator.
//
// Real path: `@voqalize/client-transport` fetches connection params, opens a WebRTC
// session, renders the visual agent, and delivers the brain's dispatched actions on a
// data channel. We expose one small surface so the rest of the app never imports the
// SDK directly: `connect({ onAction, onState })` → returns a handle with `disconnect()`.
//
// Simulator path (NEXT_PUBLIC_USE_SIMULATOR=true): runs a scripted KYC conversation
// that emits the exact same KycAction objects, so the screen behaviour is fully
// buildable and demoable with NO Voqalize account. Flip the env var to go live.

import type { KycAction } from "./actions";

export type AgentState = "idle" | "connecting" | "listening" | "speaking" | "ended";

export interface ConnectOptions {
  onAction: (action: KycAction) => void;
  onState: (state: AgentState) => void;
  onTranscript?: (role: "user" | "agent", text: string) => void;
}

export interface AgentHandle {
  disconnect: () => void;
}

const USE_SIMULATOR = process.env.NEXT_PUBLIC_USE_SIMULATOR !== "false";

export async function connect(opts: ConnectOptions): Promise<AgentHandle> {
  return USE_SIMULATOR ? connectSimulator(opts) : connectVoqalize(opts);
}

// ─── Real Voqalize wiring ──────────────────────────────────────────────────────
// Fill this in once your agent exists. Pseudocode kept close to the documented API:
//
//   import { VoqalizeClient } from "@voqalize/client-transport";
//   const client = new VoqalizeClient({
//     connectUrl: process.env.NEXT_PUBLIC_VOQALIZE_CONNECT_URL!,
//     agentId: process.env.NEXT_PUBLIC_VOQALIZE_AGENT_ID!,
//     mountTo: "#voqalize-agent",         // the avatar renders here
//   });
//   client.on("action", (a) => opts.onAction(a as KycAction));
//   client.on("state",  (s) => opts.onState(s as AgentState));
//   await client.connect();
//   return { disconnect: () => client.disconnect() };
async function connectVoqalize(_opts: ConnectOptions): Promise<AgentHandle> {
  throw new Error(
    "Real Voqalize client not wired yet. Set NEXT_PUBLIC_USE_SIMULATOR=true for now, " +
      "or implement connectVoqalize() with @voqalize/client-transport once your agent is created."
  );
}

// ─── Dev simulator ───────────────────────────────────────────────────────────────
// A scripted flow that mirrors what KYCBrain would dispatch. Each entry is a spoken
// agent line plus the actions that accompany it. Timed so a demo reads naturally.
type Beat = { say?: string; actions: KycAction[]; delay: number };

const SCRIPT: Beat[] = [
  { say: "Hi, I'm Ava — I'll help you finish your KYC just by talking.", actions: [{ kind: "set_step", step: "greet" }], delay: 600 },
  { say: "Great. What's your full name?", actions: [{ kind: "set_step", step: "details" }, { kind: "focus_field", field: "fullName" }], delay: 1600 },
  { say: "Thanks, Lakshan. And your date of birth?", actions: [{ kind: "fill_field", field: "fullName", value: "Lakshan Kumar" }, { kind: "focus_field", field: "dob" }], delay: 1600 },
  { say: "Got it. What's your address?", actions: [{ kind: "fill_field", field: "dob", value: "1996-03-03" }, { kind: "focus_field", field: "addressLine" }], delay: 1600 },
  { say: "And which city and state?", actions: [{ kind: "fill_field", field: "addressLine", value: "12 MG Road" }, { kind: "focus_field", field: "city" }], delay: 1600 },
  { say: "Pincode?", actions: [{ kind: "fill_field", field: "city", value: "Bengaluru" }, { kind: "fill_field", field: "state", value: "Karnataka" }, { kind: "focus_field", field: "pincode" }], delay: 1400 },
  { say: "Your email and phone number?", actions: [{ kind: "fill_field", field: "pincode", value: "560001" }, { kind: "focus_field", field: "email" }], delay: 1600 },
  { say: "Now your ID — PAN or Aadhaar, and the number.", actions: [{ kind: "fill_field", field: "email", value: "user@example.com" }, { kind: "fill_field", field: "phone", value: "9876543210" }, { kind: "set_step", step: "id" }, { kind: "focus_field", field: "idType" }], delay: 1800 },
  // Error-recovery beat: a bad PAN is rejected and re-asked.
  { say: "Hmm, that PAN doesn't look right — five letters, four digits, then a letter. Could you read it again?", actions: [{ kind: "fill_field", field: "idType", value: "PAN" }, { kind: "set_status", target: "idNumber", state: "invalid", message: "Invalid PAN format" }, { kind: "focus_field", field: "idNumber" }], delay: 2000 },
  { say: "Perfect, that checks out. Let me verify everything.", actions: [{ kind: "fill_field", field: "idNumber", value: "ABCDE1234F" }, { kind: "set_status", target: "idNumber", state: "valid" }, { kind: "set_step", step: "verify" }, { kind: "set_status", target: "verification", state: "pending", message: "Verifying…" }], delay: 1800 },
  { say: "All done — your KYC is verified. Your reference is KYC-DA388AD3.", actions: [{ kind: "set_status", target: "verification", state: "valid" }, { kind: "set_step", step: "done" }, { kind: "complete", success: true, reference_id: "KYC-DA388AD3" }], delay: 1200 },
];

function connectSimulator(opts: ConnectOptions): AgentHandle {
  let cancelled = false;
  const timers: ReturnType<typeof setTimeout>[] = [];

  opts.onState("connecting");
  let t = 400;
  timers.push(setTimeout(() => !cancelled && opts.onState("listening"), t));

  for (const beat of SCRIPT) {
    t += beat.delay;
    timers.push(
      setTimeout(() => {
        if (cancelled) return;
        if (beat.say) {
          opts.onState("speaking");
          opts.onTranscript?.("agent", beat.say);
        }
        beat.actions.forEach((a) => opts.onAction(a));
        opts.onState("listening");
      }, t)
    );
  }
  timers.push(setTimeout(() => !cancelled && opts.onState("ended"), t + 1500));

  return {
    disconnect: () => {
      cancelled = true;
      timers.forEach(clearTimeout);
      opts.onState("idle");
    },
  };
}
