import ReviewEditor from "@/components/ReviewEditor";
import { DEMO } from "@/lib/demo";

// Static demo: one placeholder page (it shows the "needs a server" notice).
export async function generateStaticParams() {
  return DEMO ? [{ id: "0" }] : [];
}

export default function ReviewPage() {
  return <ReviewEditor />;
}
