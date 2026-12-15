export default {
  async rewrites() {
    return [{ source: "/api/:path*", destination: "http://api:8000/:path*" }];
  },
  experimental: { cpus: 2, proxyTimeout: 360000 },
};
