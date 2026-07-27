import Link from 'next/link'

export default function Home() {
  return (
    <div className="min-h-screen flex items-center justify-center">
      <Link href="/workbench" className="text-[#4F46E5] font-medium">
        正在跳转到学习工作台...
      </Link>
    </div>
  )
}