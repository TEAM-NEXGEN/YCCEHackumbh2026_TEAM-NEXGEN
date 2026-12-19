/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        void: '#030712',
        navy: '#060d1f',
        panel: 'rgba(10, 18, 38, 0.72)',
        cyanGlow: '#00f0ff',
        electricBlue: '#3b82f6',
        bioPurple: '#a855f7',
        bioGreen: '#10b981',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      boxShadow: {
        glowCyan: '0 0 24px rgba(0, 240, 255, 0.18)',
        glowPurple: '0 0 24px rgba(168, 85, 247, 0.18)',
      },
    },
  },
  plugins: [],
};
