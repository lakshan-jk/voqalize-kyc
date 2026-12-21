import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Voice KYC — powered by Voqalize",
  description: "Finish your KYC just by talking. An in-app voice agent fills the form for you.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
