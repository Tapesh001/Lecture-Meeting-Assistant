import type { ComponentProps } from "react";
import { cva } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-800 disabled:opacity-60"
);

export function Button({ className, ...props }: ComponentProps<"button">) {
  return <button type="button" className={cn(buttonVariants(), className)} {...props} />;
}
