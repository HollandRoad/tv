interface Props {
  status: string;
}

const styles: Record<string, string> = {
  open: "bg-red-100 text-red-700 border border-red-200",
  acknowledged: "bg-amber-100 text-amber-700 border border-amber-200",
  resolved: "bg-green-100 text-green-700 border border-green-200",
};

export default function StatusPill({ status }: Props) {
  const cls = styles[status] ?? "bg-gray-100 text-gray-600 border border-gray-200";
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${cls}`}>
      {status.charAt(0).toUpperCase() + status.slice(1)}
    </span>
  );
}
