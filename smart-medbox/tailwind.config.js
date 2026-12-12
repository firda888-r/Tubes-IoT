/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary:    'var(--color-primary)',
        secondary:  'var(--color-secondary)',
        accent:     'var(--color-accent)',
        background: 'var(--color-background)',
        sidebar:    'var(--color-sidebar)',
        card:       'var(--color-card)',
        borderline: 'var(--color-borderline)',
        textmain:   'var(--color-text-main)',
        textmuted:  'var(--color-text-muted)',
        success: {
          bg:   'var(--color-success-bg)',
          text: 'var(--color-success-text)',
        },
        error: {
          bg:   'var(--color-error-bg)',
          text: 'var(--color-error-text)',
        },
        warning: {
          bg:   'var(--color-warning-bg)',
          text: 'var(--color-warning-text)',
        },
      },
      animation: {
        'pulse-fast': 'pulse 1s cubic-bezier(0.4, 0, 0.6, 1) infinite',
      }
    }
  },
  plugins: [],
}
