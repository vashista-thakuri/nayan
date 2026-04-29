import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface MarkdownProps {
  content: string;
}

export function Markdown({ content }: MarkdownProps) {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        // Paragraphs
        p: ({ children }) => (
          <p className="mb-3 last:mb-0 leading-relaxed">{children}</p>
        ),

        // Headings
        h1: ({ children }) => (
          <h1 className="text-base font-semibold text-text-primary mb-3 mt-4 first:mt-0">{children}</h1>
        ),
        h2: ({ children }) => (
          <h2 className="text-sm font-semibold text-text-primary mb-2 mt-3 first:mt-0">{children}</h2>
        ),
        h3: ({ children }) => (
          <h3 className="text-sm font-medium text-text-primary mb-2 mt-3 first:mt-0">{children}</h3>
        ),

        // Lists
        ul: ({ children }) => (
          <ul className="mb-3 last:mb-0 space-y-1.5 pl-4">{children}</ul>
        ),
        ol: ({ children }) => (
          <ol className="mb-3 last:mb-0 space-y-1.5 pl-4 list-decimal">{children}</ol>
        ),
        li: ({ children }) => (
          <li className="relative pl-2 before:content-['•'] before:absolute before:-left-2 before:text-text-tertiary">
            {children}
          </li>
        ),

        // Code blocks
        code: ({ className, children, ...props }) => {
          const isInline = !className;
          if (isInline) {
            return (
              <code className="rounded bg-surface-4 px-1.5 py-0.5 text-[13px] font-mono text-text-primary" {...props}>
                {children}
              </code>
            );
          }
          return (
            <code className="block text-[13px] font-mono text-text-primary" {...props}>
              {children}
            </code>
          );
        },
        pre: ({ children }) => (
          <pre className="mb-3 last:mb-0 overflow-x-auto rounded-lg border border-border bg-surface-1 p-3 text-[13px]">
            {children}
          </pre>
        ),

        // Inline formatting
        strong: ({ children }) => (
          <strong className="font-semibold text-text-primary">{children}</strong>
        ),
        em: ({ children }) => (
          <em className="italic text-text-secondary">{children}</em>
        ),

        // Links
        a: ({ href, children }) => (
          <a
            href={href}
            target="_blank"
            rel="noopener noreferrer"
            className="text-blue-400 hover:text-blue-300 underline underline-offset-2"
          >
            {children}
          </a>
        ),

        // Blockquotes
        blockquote: ({ children }) => (
          <blockquote className="mb-3 last:mb-0 border-l-2 border-border-hover pl-3 text-text-secondary italic">
            {children}
          </blockquote>
        ),

        // Tables
        table: ({ children }) => (
          <div className="mb-3 last:mb-0 overflow-x-auto rounded-lg border border-border">
            <table className="w-full text-sm">{children}</table>
          </div>
        ),
        thead: ({ children }) => (
          <thead className="border-b border-border bg-surface-3">{children}</thead>
        ),
        tbody: ({ children }) => <tbody>{children}</tbody>,
        tr: ({ children }) => (
          <tr className="border-b border-border last:border-0">{children}</tr>
        ),
        th: ({ children }) => (
          <th className="px-3 py-2 text-left text-xs font-medium text-text-secondary">{children}</th>
        ),
        td: ({ children }) => (
          <td className="px-3 py-2 text-text-primary">{children}</td>
        ),

        // Horizontal rule
        hr: () => <hr className="my-4 border-border" />,
      }}
    >
      {content}
    </ReactMarkdown>
  );
}
