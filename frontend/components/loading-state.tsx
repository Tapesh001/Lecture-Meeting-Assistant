export function LoadingState({ label }: { label: string }) {
  return <div className="loading-state" role="status"><span>{label}</span><i/><i/><i/></div>;
}
