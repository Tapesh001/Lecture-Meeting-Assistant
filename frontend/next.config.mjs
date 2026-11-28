/** The same-origin proxy lets the browser check FastAPI without opening CORS. */
export default {
  devIndicators: false,
  async rewrites() {
    const backend = (process.env.BACKEND_ORIGIN || "http://127.0.0.1:8000").replace(/\/$/, "");
    if (process.env.NEXT_PUBLIC_HOSTED_DEMO === "true" && !backend.startsWith("https://"))
      throw new Error("Set BACKEND_ORIGIN to the HTTPS URL of your Render service.");
    return { afterFiles: [
      { source: "/health", destination: backend + "/health" },
      ...(process.env.NEXT_PUBLIC_HOSTED_DEMO === "true" ? [{ source: "/api/:path*", destination: backend + "/api/:path*" }] : [])
    ] };
  },
};
