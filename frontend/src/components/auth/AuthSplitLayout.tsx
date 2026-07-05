import { useEffect, useState, type ReactNode } from 'react'
import {
  TrendingUp,
  Target,
  PieChart,
  Calculator,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'

interface FeatureSlide {
  icon: typeof TrendingUp
  title: string
  body: string
  /** Tailwind colour token for the icon background */
  accent: string
}

const SLIDES: FeatureSlide[] = [
  {
    icon: TrendingUp,
    title: 'Track every rupee',
    body:
      'Record your accounts, transactions, investments, and EMIs in one place — manually entered, fully under your control. No bank logins, no surprises.',
    accent: 'bg-emerald-500/20 text-emerald-200',
  },
  {
    icon: PieChart,
    title: 'See your wealth take shape',
    body:
      'Live net-worth snapshots, asset allocation, cashflow visualisations, and trend lines that show you where the money is actually going.',
    accent: 'bg-sky-500/20 text-sky-200',
  },
  {
    icon: Target,
    title: 'Reach your goals faster',
    body:
      'Set savings goals for retirement, a house, or education, link them to specific accounts, and watch the progress meter fill up over time.',
    accent: 'bg-violet-500/20 text-violet-200',
  },
  {
    icon: Calculator,
    title: 'Run the numbers your way',
    body:
      'SIP, lumpsum, EMI, tax, retirement, goal-seek — all the calculators a planner needs, none of the bloat. Built for Indian instruments first.',
    accent: 'bg-amber-500/20 text-amber-200',
  },
  {
    icon: ShieldCheck,
    title: 'Private and secure by design',
    body:
      'TLS in transit, hashed passwords and OTPs at rest, audit logging, brute-force protection, and device-bound sessions. Your data never leaves our infrastructure.',
    accent: 'bg-rose-500/20 text-rose-200',
  },
]

const SLIDE_INTERVAL_MS = 5000

interface AuthSplitLayoutProps {
  /** Form / right-hand panel content. */
  children: ReactNode
}

/**
 * Marketing-style split layout used for the unauthenticated screens.
 *
 * Layout:
 *   ┌──────────────────────┬──────────────────────┐
 *   │  Animated brand       │  Sign-in form         │
 *   │  panel (slideshow)    │  (form children)      │
 *   │  Hidden on mobile     │  Centered card        │
 *   └──────────────────────┴──────────────────────┘
 *
 * The slideshow is a CSS-only fade transition between feature
 * cards on a 5-second interval. No external animation libraries.
 */
export function AuthSplitLayout({ children }: AuthSplitLayoutProps) {
  const [activeSlide, setActiveSlide] = useState(0)

  useEffect(() => {
    const id = window.setInterval(() => {
      setActiveSlide((s) => (s + 1) % SLIDES.length)
    }, SLIDE_INTERVAL_MS)
    return () => window.clearInterval(id)
  }, [])

  return (
    <div className="grid min-h-screen grid-cols-1 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
      {/* ─────────────── Left: animated marketing panel ─────────────── */}
      {/* No ``hidden`` here — the panel renders on mobile too, and
          the grid above stacks it ABOVE the form column at <lg. */}
      <aside className="relative flex flex-col overflow-hidden bg-gradient-to-br from-[#0b1220] via-[#0f172a] to-[#111c34] text-white">
        {/* Decorative blobs — smaller on mobile so they don't dominate. */}
        <div className="pointer-events-none absolute -left-24 -top-24 h-64 w-64 rounded-full bg-primary-500/20 blur-3xl lg:-left-32 lg:-top-32 lg:h-96 lg:w-96" />
        <div className="pointer-events-none absolute -bottom-24 -right-16 h-64 w-64 rounded-full bg-emerald-400/15 blur-3xl lg:-bottom-32 lg:-right-24 lg:h-96 lg:w-96" />

        <div className="relative z-10 flex flex-1 flex-col p-6 sm:p-8 lg:p-12">
          {/* Inner wrapper centers the promo content horizontally
              inside the (potentially wide) left column on desktop
              while still allowing it to stretch on mobile. */}
          <div className="mx-auto flex w-full max-w-lg flex-1 flex-col">
            {/* Brand */}
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-accent-500 text-2xl font-bold text-white shadow-lg shadow-accent-500/30">
                F
              </div>
              <div className="leading-tight">
                <div className="text-2xl font-bold">Finventory</div>
                <div className="text-xs uppercase tracking-[0.18em] text-slate-400">
                  by ZynxTech
                </div>
              </div>
            </div>

            {/* Tagline */}
            <div className="mt-8 lg:mt-12">
              <h1 className="text-3xl font-bold leading-tight text-white sm:text-4xl">
                Your finances,
                <br />
                <span className="bg-gradient-to-r from-emerald-300 to-sky-300 bg-clip-text text-transparent">
                  clearly inventoried.
                </span>
              </h1>
              <p className="mt-4 max-w-md text-sm leading-relaxed text-slate-300 sm:text-base">
                The personal finance tracker built for serious planners. Manual entry,
                honest numbers, and the calculators you actually need.
              </p>
            </div>

            {/* Slideshow */}
            <div className="relative mt-8 flex-1 lg:mt-12">
              <div className="relative h-48 max-w-md lg:h-64">
                {SLIDES.map((slide, i) => {
                  const Icon = slide.icon
                  return (
                    <div
                      key={i}
                      className={
                        'absolute inset-0 transition-all duration-700 ease-out ' +
                        (i === activeSlide
                          ? 'translate-y-0 opacity-100'
                          : 'pointer-events-none translate-y-2 opacity-0')
                      }
                    >
                      <div
                        className={
                          'mb-4 inline-flex h-12 w-12 items-center justify-center rounded-2xl ' +
                          slide.accent
                        }
                      >
                        <Icon className="h-6 w-6" />
                      </div>
                      <h3 className="text-lg font-semibold text-white sm:text-xl">{slide.title}</h3>
                      <p className="mt-2 text-sm leading-relaxed text-slate-300">{slide.body}</p>
                    </div>
                  )
                })}
              </div>

              {/* Slide indicators */}
              <div className="mt-6 flex items-center gap-2">
                {SLIDES.map((_, i) => (
                  <button
                    key={i}
                    type="button"
                    onClick={() => setActiveSlide(i)}
                    className={
                      'h-1.5 rounded-full transition-all ' +
                      (i === activeSlide
                        ? 'w-8 bg-white'
                        : 'w-1.5 bg-white/30 hover:bg-white/50')
                    }
                    aria-label={`Slide ${i + 1}`}
                  />
                ))}
              </div>
            </div>

            {/* Footer credit — desktop only; on mobile this would
                just push the form further down the scroll. */}
            <div className="relative z-10 mt-8 hidden items-center gap-2 text-xs text-slate-500 lg:flex">
              <Sparkles className="h-3.5 w-3.5" />
              Designed and built in India — for the world.
            </div>
          </div>
        </div>
      </aside>

      {/* ─────────────── Right: form area ─────────────── */}
      <main className="flex items-center justify-center bg-gray-50 p-4 sm:p-8 lg:p-12">
        <div className="w-full max-w-md">{children}</div>
      </main>
    </div>
  )
}
