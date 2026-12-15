import "./style.css";
export const metadata = {
  title: "NTSL Studio • Profit Pro",
  description: "Laboratório local de estratégias NTSL",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
