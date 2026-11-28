import { AccountGate } from "@/components/account";
import { Library } from "@/components/library";

export default function LibraryPage() {
  return <main className="shell library-page"><AccountGate><Library/></AccountGate></main>;
}
