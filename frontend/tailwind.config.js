/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          50: "#eef2f7",
          100: "#d8e1ec",
          200: "#b3c4d9",
          300: "#839fbd",
          400: "#52779c",
          500: "#2f5a80",
          600: "#1f4565",
          700: "#16344e",
          800: "#11253b",
          900: "#0d1c2e",
          950: "#081220",
        },
        khaki: {
          50: "#f5f6f1",
          100: "#e8eadc",
          200: "#d2d6bb",
          300: "#b7bd94",
          400: "#9ba36f",
          500: "#828a54",
          600: "#666d43",
          700: "#515536",
          800: "#43462f",
          900: "#3a3c2a",
        },
        canvas: "#f4f5f7",
      },
      fontFamily: {
        sans: ["Inter", "Segoe UI", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
