interface Props {
  type: string;
}

const labels: Record<string, string> = {
  unauthorized_channel: "Wrong Channel",
  unauthorized_platform_type: "Wrong Platform",
  max_diffusions_exceeded: "Limit Exceeded",
  outside_contract_window: "Outside Window",
  unauthorized_country: "Wrong Country",
};

const styles: Record<string, string> = {
  unauthorized_channel: "bg-rose-100 text-rose-700",
  unauthorized_platform_type: "bg-purple-100 text-purple-700",
  max_diffusions_exceeded: "bg-orange-100 text-orange-700",
  outside_contract_window: "bg-blue-100 text-blue-700",
  unauthorized_country: "bg-teal-100 text-teal-700",
};

export default function ViolationBadge({ type }: Props) {
  const label = labels[type] ?? type;
  const cls = styles[type] ?? "bg-gray-100 text-gray-700";
  return (
    <span className={`inline-flex items-center rounded px-2 py-0.5 text-xs font-medium ${cls}`}>{label}</span>
  );
}
