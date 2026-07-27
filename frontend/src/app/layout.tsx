import Tabs from '@/components/Tabs'
import '@/styles/globals.css'

export const metadata = {
  title: '学习引擎',
  description: 'Next.js 学习管理系统',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode,
}) {
  return (
    <html lang="zh-CN">
      <body className="font-sans antialiased bg-gray-50 text-[#111827]">
        <Tabs />
        {children}
      </body>
    </html>
  )
}