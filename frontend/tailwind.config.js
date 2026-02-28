/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                background: "#0a0a0a",
                foreground: "#ededed",
                card: "#141414",
                "card-foreground": "#ffffff",
                border: "#262626",
                accent: "#3b82f6",
                success: "#22c55e",
                error: "#ef4444",
                warning: "#f59e0b",
            },
        },
    },
    plugins: [],
}
