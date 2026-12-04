/** @type {import('tailwindcss').Config} */

// Colors are CSS variables (see App.css) so the dark/light theme switch
// applies to every Tailwind class without touching the components.
const themed = (name) => `rgb(var(--${name}) / <alpha-value>)`;

module.exports = {
  content: ["./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        "app-black": themed("app-black"),
        "app-dark": themed("app-dark"),
        "app-lighter-dark": themed("app-lighter-dark"),
        "app-lighter-lighter-dark": themed("app-lighter-lighter-dark"),
        "app-gray": themed("app-gray"),
        "app-yellow": themed("app-yellow"),
        "app-red": themed("app-red"),
        "app-white": themed("app-white"),
        "app-green": themed("app-green"),
        "status-free": themed("status-free"),
        "status-busy": themed("status-busy"),
        "status-offline": themed("status-offline"),
        "status-unknown": themed("status-unknown"),
        "status-broken": themed("status-broken"),
        "status-external": themed("status-external"),
        "status-quarantined": themed("status-quarantined"),
      },
      fontFamily: {
        montserrat: ["Montserrat", "sans-serif"],
      },
    },
  },
  plugins: [],
};
