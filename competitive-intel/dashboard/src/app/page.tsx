import { getAllData } from "@/lib/data";
import { Dashboard } from "@/components/dashboard";

export const dynamic = "force-dynamic";

export default function Page() {
  const data = getAllData();
  return <Dashboard data={data} />;
}
