/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["\"Plus Jakarta Sans\"", "system-ui", "sans-serif"],
      },
      colors: {
        brand: {
          50: "#ecfeff",
          100: "#cffafe",
          200: "#a5f3fc",
          500: "#0891b2",
          600: "#0e7490",
          700: "#155e75",
          900: "#164e63",
        },
        ink: {
          900: "#14213d",
          700: "#27364f",
          500: "#596579",
        },
        accent: {
          100: "#fef3c7",
          500: "#f59e0b",
          700: "#b45309",
        },
      },
      boxShadow: {
        card: "0 1px 2px rgba(20, 33, 61, 0.06), 0 10px 30px rgba(20, 33, 61, 0.08)",
      },
    },
  },
  plugins: [],
};
