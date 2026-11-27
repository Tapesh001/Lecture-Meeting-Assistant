import Markdown from "react-markdown";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";

export function NoteText({ text }: { text: string }) {
  return <Markdown skipHtml remarkPlugins={[remarkMath]} rehypePlugins={[[rehypeKatex, { trust: false, maxExpand: 300 }]]}
    disallowedElements={["img", "a"]} unwrapDisallowed>{text}</Markdown>;
}
