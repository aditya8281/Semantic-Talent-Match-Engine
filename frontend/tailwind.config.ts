import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        ink: {
          50: "oklch(0.93 0.01 260)",
          100: "oklch(0.85 0.015 260)",
          200: "oklch(0.7 0.02 260)",
          300: "oklch(0.55 0.025 260)",
          400: "oklch(0.4 0.02 260)",
          500: "oklch(0.3 0.015 260)",
          600: "oklch(0.22 0.02 260)",
          700: "oklch(0.18 0.015 260)",
          800: "oklch(0.15 0.012 260)",
          900: "oklch(0.12 0.01 260)",
          950: "oklch(0.09 0.008 260)",
        },
        silk: {
          50: "oklch(0.9 0.06 25)",
          100: "oklch(0.82 0.1 25)",
          200: "oklch(0.72 0.15 25)",
          300: "oklch(0.62 0.2 25)",
          400: "oklch(0.55 0.22 25)",
          500: "oklch(0.48 0.23 25)",
          600: "oklch(0.4 0.22 25)",
          700: "oklch(0.33 0.2 25)",
          800: "oklch(0.26 0.18 25)",
          900: "oklch(0.2 0.15 25)",
          950: "oklch(0.14 0.1 25)",
        },
        surface: {
          dark: "oklch(0.13 0.01 260)",
          card: "oklch(0.18 0.015 260)",
          hover: "oklch(0.22 0.02 260)",
          border: "oklch(0.25 0.015 260)",
        },
      },
      animation: {
        "fade-in": "fadeIn 0.4s ease-out",
        "slide-up": "slideUp 0.3s ease-out",
        shimmer: "skeletonShimmer 1.5s ease-in-out infinite",
        "spin-slow": "spin 2s linear infinite",
      },
      keyframes: {
        fadeIn: {
          from: { opacity: "0", transform: "translateY(8px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        slideUp: {
          from: { opacity: "0", transform: "translateY(12px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        skeletonShimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
      },
    },
  },
  plugins: [],
};

export default config;
