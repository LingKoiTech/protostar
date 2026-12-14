export const SERVER_URL =
  process.env.NEXT_PUBLIC_SERVER_URL ??
  (typeof window === 'undefined'
    ? `${process.env.PROTOSTAR_BACKEND_ORIGIN ?? 'http://127.0.0.1:8000'}/api/v1`
    : '/api/v1');
