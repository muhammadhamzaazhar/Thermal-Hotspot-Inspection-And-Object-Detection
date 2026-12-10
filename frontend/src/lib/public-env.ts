export const publicEnv = {
  appName: process.env.NEXT_PUBLIC_APP_NAME ?? "",
  appDescription: process.env.NEXT_PUBLIC_APP_DESCRIPTION ?? "",
  healthPollMs: Number(process.env.NEXT_PUBLIC_HEALTH_POLL_MS ?? 15000),
};
