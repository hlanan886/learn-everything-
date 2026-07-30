/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        // 设置默认字体族为等宽字体，营造写代码的感觉
        sans: ['JetBrains Mono', 'Fira Code', 'Courier New', 'monospace'],
        mono: ['JetBrains Mono', 'Fira Code', 'Courier New', 'monospace'],
      },
      // 圆角设置为锐角风格（2px 或 0）
      borderRadius: {
        lg: '2px',
        xl: '4px',
        '2xl': '6px',
        none: '0',
      },
    },
  },
  plugins: [],
}
