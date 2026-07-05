import { Link } from 'react-router'
import { ArrowLeft, Lock, Mail } from 'lucide-react'

import { Button } from '@/components/ui/Button.tsx'
import { useAuth } from '@/contexts/AuthContext.tsx'

interface FeatureLockedPageProps {
  /** Human-friendly name of the feature being gated. */
  featureLabel?: string
  /** Optional one-line description of what the feature does. */
  featureDescription?: string
}

/**
 * Friendly "you don't have access to this" page rendered by ``FeatureGate``
 * when the current user lacks the required feature flag.
 *
 * Goals:
 *   - Be unambiguous: tell the user *exactly* what is missing and why.
 *   - Don't blame the user — their group was just configured this way.
 *   - Give them a clear next action: contact support, or go back.
 */
export function FeatureLockedPage({
  featureLabel = 'this section',
  featureDescription,
}: FeatureLockedPageProps) {
  const { user } = useAuth()
  const groupName = user?.user_group?.name || 'your current plan'

  return (
    <div className="page-container max-w-2xl">
      <div className="rounded-2xl border border-gray-200 bg-white p-8 text-center shadow-sm">
        <div className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-amber-50 text-amber-600">
          <Lock className="h-8 w-8" />
        </div>

        <h1 className="mb-2 text-2xl font-bold text-gray-900">
          {featureLabel} isn't included in {groupName}
        </h1>

        <p className="mx-auto mb-1 max-w-md text-sm text-gray-600">
          {featureDescription
            ? featureDescription
            : `Your account doesn't currently have access to ${featureLabel}.`}
        </p>
        <p className="mx-auto mb-6 max-w-md text-sm text-gray-500">
          If you believe this is a mistake, contact your administrator and ask them to
          add the feature to your user group.
        </p>

        <div className="flex flex-col-reverse items-stretch justify-center gap-2 sm:flex-row">
          <Link to="/dashboard" className="block">
            <Button variant="outline" className="w-full sm:w-auto">
              <ArrowLeft className="mr-1.5 h-4 w-4" />
              Back to dashboard
            </Button>
          </Link>
          <a href="mailto:support@zynxtech.in" className="block">
            <Button className="w-full sm:w-auto">
              <Mail className="mr-1.5 h-4 w-4" />
              Contact support
            </Button>
          </a>
        </div>

        <div className="mt-6 rounded-lg bg-gray-50 p-3 text-xs text-gray-500">
          <span className="font-medium text-gray-700">Signed in as:</span>{' '}
          {user?.email}
          <span className="mx-2 text-gray-300">·</span>
          <span className="font-medium text-gray-700">Group:</span>{' '}
          {groupName}
        </div>
      </div>
    </div>
  )
}
