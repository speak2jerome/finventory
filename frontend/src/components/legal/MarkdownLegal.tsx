import { type ReactNode } from 'react'

/**
 * Minimal markdown renderer for legal documents.
 *
 * Supports the subset of markdown actually used by our TOS:
 *   - `# H1` / `## H2` / `### H3`
 *   - paragraphs (separated by blank lines)
 *   - `**bold**` inline emphasis
 *   - `> blockquote` (single-line)
 *   - `- bullet items` and `* bullet items`
 *   - horizontal rules (`---` on its own line)
 *
 * Deliberately NOT a general-purpose markdown library:
 *   - no nested lists, no tables, no code, no inline links, no images
 *   - the legal text is hand-written and reviewed against this subset
 *   - rendering is pure JSX (no `dangerouslySetInnerHTML`), so the
 *     output is XSS-safe even if the upstream text is mutated
 */

interface MarkdownLegalProps {
  source: string
}

type Block =
  | { type: 'h1'; text: string }
  | { type: 'h2'; text: string }
  | { type: 'h3'; text: string }
  | { type: 'p'; text: string }
  | { type: 'blockquote'; text: string }
  | { type: 'list'; items: string[] }
  | { type: 'hr' }

function parseBlocks(source: string): Block[] {
  const lines = source.replace(/\r\n/g, '\n').split('\n')
  const blocks: Block[] = []
  let i = 0

  while (i < lines.length) {
    const line = lines[i]

    if (line.trim() === '') {
      i++
      continue
    }

    if (line.trim() === '---') {
      blocks.push({ type: 'hr' })
      i++
      continue
    }

    if (line.startsWith('### ')) {
      blocks.push({ type: 'h3', text: line.slice(4).trim() })
      i++
      continue
    }
    if (line.startsWith('## ')) {
      blocks.push({ type: 'h2', text: line.slice(3).trim() })
      i++
      continue
    }
    if (line.startsWith('# ')) {
      blocks.push({ type: 'h1', text: line.slice(2).trim() })
      i++
      continue
    }

    if (line.startsWith('> ')) {
      blocks.push({ type: 'blockquote', text: line.slice(2).trim() })
      i++
      continue
    }

    if (line.startsWith('- ') || line.startsWith('* ')) {
      const items: string[] = []
      while (i < lines.length && (lines[i].startsWith('- ') || lines[i].startsWith('* '))) {
        items.push(lines[i].slice(2).trim())
        i++
      }
      blocks.push({ type: 'list', items })
      continue
    }

    // Paragraph: gather contiguous non-blank, non-block lines
    const para: string[] = [line]
    i++
    while (
      i < lines.length &&
      lines[i].trim() !== '' &&
      !lines[i].startsWith('#') &&
      !lines[i].startsWith('> ') &&
      !lines[i].startsWith('- ') &&
      !lines[i].startsWith('* ') &&
      lines[i].trim() !== '---'
    ) {
      para.push(lines[i])
      i++
    }
    blocks.push({ type: 'p', text: para.join(' ') })
  }

  return blocks
}

/** Render `**bold**` inline emphasis as <strong> JSX nodes. */
function renderInline(text: string): ReactNode[] {
  const parts: ReactNode[] = []
  const re = /\*\*([^*]+)\*\*/g
  let last = 0
  let match: RegExpExecArray | null
  let key = 0
  while ((match = re.exec(text)) !== null) {
    if (match.index > last) {
      parts.push(text.slice(last, match.index))
    }
    parts.push(<strong key={key++}>{match[1]}</strong>)
    last = match.index + match[0].length
  }
  if (last < text.length) parts.push(text.slice(last))
  return parts
}

export function MarkdownLegal({ source }: MarkdownLegalProps) {
  const blocks = parseBlocks(source)
  return (
    <div className="space-y-4 text-sm leading-relaxed text-gray-700">
      {blocks.map((block, idx) => {
        switch (block.type) {
          case 'h1':
            return (
              <h1 key={idx} className="mt-2 text-2xl font-bold text-gray-900">
                {renderInline(block.text)}
              </h1>
            )
          case 'h2':
            return (
              <h2 key={idx} className="mt-6 text-xl font-semibold text-gray-900">
                {renderInline(block.text)}
              </h2>
            )
          case 'h3':
            return (
              <h3 key={idx} className="mt-4 text-base font-semibold text-gray-900">
                {renderInline(block.text)}
              </h3>
            )
          case 'p':
            return (
              <p key={idx} className="text-sm leading-relaxed text-gray-700">
                {renderInline(block.text)}
              </p>
            )
          case 'blockquote':
            return (
              <blockquote
                key={idx}
                className="border-l-4 border-amber-400 bg-amber-50 px-4 py-3 text-sm text-amber-900"
              >
                {renderInline(block.text)}
              </blockquote>
            )
          case 'list':
            return (
              <ul key={idx} className="ml-5 list-disc space-y-1 text-sm text-gray-700">
                {block.items.map((item, j) => (
                  <li key={j}>{renderInline(item)}</li>
                ))}
              </ul>
            )
          case 'hr':
            return <hr key={idx} className="my-4 border-gray-200" />
          default:
            return null
        }
      })}
    </div>
  )
}
