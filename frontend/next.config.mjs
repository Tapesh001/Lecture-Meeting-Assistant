/** The same-origin proxy lets the browser check FastAPI without opening CORS. */
export default {
  devIndicators: false,
  async rewrites() {
    return [{ source: "/health", destination: "http://127.0.0.1:8000/health" }];
  },
};
