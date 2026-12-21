// TypeScript mirror of the backend screen-action contract (backend/app/actions.py).
// Keep these two files in lockstep — the brain dispatches these, the UI renders them.

export type Step = "greet" | "details" | "id" | "verify" | "done";

export type FieldKey =
  | "fullName"
  | "dob"
  | "addressLine"
  | "city"
  | "state"
  | "pincode"
  | "email"
  | "phone"
  | "idType"
  | "idNumber";

export type StatusTarget = FieldKey | "verification";
export type StatusState = "pending" | "valid" | "invalid";

export type KycAction =
  | { kind: "fill_field"; field: FieldKey; value: string }
  | { kind: "focus_field"; field: FieldKey }
  | { kind: "set_step"; step: Step }
  | { kind: "set_status"; target: StatusTarget; state: StatusState; message?: string }
  | { kind: "complete"; success: boolean; reference_id?: string };

export const STEP_ORDER: Step[] = ["greet", "details", "id", "verify", "done"];

export const FIELD_LABELS: Record<FieldKey, string> = {
  fullName: "Full name",
  dob: "Date of birth",
  addressLine: "Address",
  city: "City",
  state: "State",
  pincode: "Pincode",
  email: "Email",
  phone: "Phone",
  idType: "ID type",
  idNumber: "ID number",
};

export const DETAIL_FIELDS: FieldKey[] = [
  "fullName",
  "dob",
  "addressLine",
  "city",
  "state",
  "pincode",
  "email",
  "phone",
];

export const ID_FIELDS: FieldKey[] = ["idType", "idNumber"];
