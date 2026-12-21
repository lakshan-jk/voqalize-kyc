import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        ink: "#0b1020",
        brand: { DEFAULT: "#6d5efc", soft: "#eceafe" },
      },
    },
  },
  plugins: [],
};
export default config;
