/** @type {import('next').NextConfig} */
const nextConfig = {
  /**
   * API 代理重写规则 - 开发模式下将 /api/* 请求转发到后端
   * 这消除了对 CORS 跨域中间件的依赖，实现真正的"同源"开发体验
   */
  async rewrites() {
    // 仅在非生产环境启用代理（生产环境由 Nginx/反向代理处理）
    if (process.env.NODE_ENV !== 'production') {
      return [
        {
          source: '/api/:path*',
          destination: 'http://localhost:8000/api/:path*',
        },
      ];
    }
    return [];
  },

  // Next.js 14 实验特性支持（如 server actions）
  experimental: {
    serverActions: true,
  },
};

module.exports = nextConfig;
