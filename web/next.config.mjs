/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  eslint: {
    // nao bloquear o build de producao por avisos de lint
    ignoreDuringBuilds: true,
  },
  experimental: {
    // uploads de arte no passo "Arte" chegam via Server Action
    serverActions: { bodySizeLimit: "12mb" },
  },
};

export default nextConfig;
