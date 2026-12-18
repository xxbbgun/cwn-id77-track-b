export default function StatusBadge({ s }: { s: string }) {
  return <span className={`badge s-${s}`}>{s}</span>;
}
