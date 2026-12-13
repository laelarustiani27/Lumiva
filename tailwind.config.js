/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./apps/**/*.py",
    "./static/js/**/*.js",
  ],
  theme: {
    extend: {
      colors: {
        lavender: {
          25: "#FBFAFF",
          50: "#F5F2FF",
          100: "#ECE7FF",
          200: "#DED6FF",
          300: "#C9BCFC",
          400: "#AC9BF9",
          500: "#8B7CF6",
          600: "#7563E8",
          700: "#5F4FCC",
          800: "#4A3DA0",
        },
        sky: {
          50: "#F0F9FF",
          100: "#E1F3FE",
          200: "#C6E8FD",
          300: "#97D7FC",
          400: "#55B8F5",
          500: "#2EA2E8",
          600: "#1C86C9",
          700: "#196BA1",
        },
        ink: "#25304A",
        slate: "#78849A",
        canvas: "#F8FAFF",
        line: "#E8ECF4",
        mist: "#F2F6FD",
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "Inter", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      boxShadow: {
        card: "0 1px 2px rgba(37,48,74,0.03), 0 14px 40px -24px rgba(37,48,74,0.16)",
        lift: "0 2px 4px rgba(37,48,74,0.04), 0 24px 55px -24px rgba(95,79,204,0.28)",
        glow: "0 18px 45px -18px rgba(139,124,246,0.55)",
        float: "0 30px 70px -30px rgba(37,48,74,0.35)",
        nav: "0 10px 35px -18px rgba(37,48,74,0.18)",
      },
      borderRadius: {
        "4xl": "2rem",
        "5xl": "2.5rem",
        "6xl": "3rem",
      },
      maxWidth: {
        "8xl": "88rem",
      },
      keyframes: {
        float: {
          "0%, 100%": { transform: "translateY(0px)" },
          "50%": { transform: "translateY(-12px)" },
        },
        floatSlow: {
          "0%, 100%": { transform: "translateY(0px) rotate(0deg)" },
          "50%": { transform: "translateY(-18px) rotate(2deg)" },
        },
        marquee: {
          from: { transform: "translateX(0)" },
          to: { transform: "translateX(-50%)" },
        },
        shimmer: {
          "100%": { transform: "translateX(100%)" },
        },
        pulseSoft: {
          "0%, 100%": { opacity: "0.55", transform: "scale(1)" },
          "50%": { opacity: "0.85", transform: "scale(1.04)" },
        },
        fadeUp: {
          from: { opacity: "0", transform: "translateY(18px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        typing: {
          "0%, 60%, 100%": { transform: "translateY(0)", opacity: "0.45" },
          "30%": { transform: "translateY(-4px)", opacity: "1" },
        },
      },
      animation: {
        float: "float 7s ease-in-out infinite",
        "float-slow": "floatSlow 11s ease-in-out infinite",
        marquee: "marquee 42s linear infinite",
        shimmer: "shimmer 2.2s infinite",
        "pulse-soft": "pulseSoft 9s ease-in-out infinite",
        "fade-up": "fadeUp 0.7s ease-out both",
        typing: "typing 1.2s infinite",
      },
      transitionTimingFunction: {
        smooth: "cubic-bezier(0.22, 1, 0.36, 1)",
      },
    },
  },
  plugins: [],
};
