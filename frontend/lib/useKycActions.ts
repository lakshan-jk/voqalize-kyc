// The single place the brain's dispatched actions become React state.
// `apply(action)` switches on `kind` and updates the form — this is the frontend
// half of the screen-action contract.

import { useCallback, useState } from "react";
import type { FieldKey, KycAction, Step, StatusState, StatusTarget } from "./actions";

export interface FieldStatus {
  state: StatusState;
  message?: string;
}

export interface KycState {
  step: Step;
  values: Partial<Record<FieldKey, string>>;
  focused: FieldKey | null;
  statuses: Partial<Record<StatusTarget, FieldStatus>>;
  referenceId: string | null;
  completed: boolean;
}

const initialState: KycState = {
  step: "greet",
  values: {},
  focused: null,
  statuses: {},
  referenceId: null,
  completed: false,
};

export function useKycActions() {
  const [state, setState] = useState<KycState>(initialState);

  const apply = useCallback((action: KycAction) => {
    setState((prev) => {
      switch (action.kind) {
        case "fill_field":
          return {
            ...prev,
            values: { ...prev.values, [action.field]: action.value },
            // Filling a field clears any prior invalid status on it.
            statuses: { ...prev.statuses, [action.field]: { state: "valid" } },
            focused: prev.focused === action.field ? null : prev.focused,
          };
        case "focus_field":
          return { ...prev, focused: action.field };
        case "set_step":
          return { ...prev, step: action.step };
        case "set_status":
          return {
            ...prev,
            statuses: {
              ...prev.statuses,
              [action.target]: { state: action.state, message: action.message },
            },
          };
        case "complete":
          return {
            ...prev,
            completed: action.success,
            referenceId: action.reference_id ?? null,
            step: "done",
          };
        default:
          return prev;
      }
    });
  }, []);

  const reset = useCallback(() => setState(initialState), []);

  return { state, apply, reset };
}
