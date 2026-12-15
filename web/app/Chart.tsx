import {
  AreaChart,
  Area,
  ResponsiveContainer,
  XAxis,
  YAxis,
  Tooltip,
} from "recharts";
export default function Chart({ curve }: any) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <AreaChart data={curve}>
        <XAxis dataKey="n" />
        <YAxis />
        <Tooltip contentStyle={{ background: "#151c26" }} />
        <Area dataKey="saldo" stroke="#4ad9ab" fill="#193d39" />
      </AreaChart>
    </ResponsiveContainer>
  );
}
