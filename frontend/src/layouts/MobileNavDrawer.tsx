import * as Dialog from '@radix-ui/react-dialog'
import { X } from 'lucide-react'
import type { ReactNode } from 'react'

interface MobileNavDrawerProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  children: ReactNode
}

/**
 * Full-height drawer that slides in from the left, used on mobile
 * and tablet breakpoints to host the navigation sidebar. Gated by
 * ``lg:hidden`` at both the overlay and content level so it can
 * never appear on desktop even if the ``open`` state gets stuck.
 *
 * Built on Radix Dialog so we inherit focus trap, ESC to close,
 * click-outside-to-close, and the same animation system already
 * used by Modal and SlideOver — no new deps required.
 *
 * The close button in the top-right is positioned absolutely so
 * that children (e.g. the Sidebar component) can render their full
 * content edge-to-edge without needing to account for it.
 */
export function MobileNavDrawer({ open, onOpenChange, children }: MobileNavDrawerProps) {
  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay
          className="fixed inset-0 z-50 bg-black/50 lg:hidden data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=open]:fade-in-0"
        />
        <Dialog.Content
          className="fixed inset-y-0 left-0 z-50 flex w-64 flex-col lg:hidden data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:slide-out-to-left data-[state=open]:slide-in-from-left"
          aria-describedby={undefined}
        >
          {/* The Dialog.Title is required for a11y but visually
              hidden because the Sidebar itself already shows a
              branded header. */}
          <Dialog.Title className="sr-only">Navigation menu</Dialog.Title>

          <Dialog.Close
            className="absolute right-2 top-3 z-10 rounded-lg p-2 text-white/70 transition-colors hover:bg-white/10 hover:text-white"
            aria-label="Close menu"
          >
            <X className="h-5 w-5" />
          </Dialog.Close>

          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
