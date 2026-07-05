import { Outlet } from 'react-router'
import { useAuth } from '@/contexts/AuthContext.tsx'
import { FeatureLockedPage } from '@/pages/misc/FeatureLockedPage.tsx'

interface FeatureGateProps {
  /** The feature code that the current user must possess to render
   *  the wrapped routes (e.g. ``"investments"``, ``"goal_seek"``). */
  feature: string
  /** Human-friendly name shown on the locked page (e.g. "Investments"). */
  label: string
  /** Optional one-line description shown on the locked page. */
  description?: string
}

/**
 * Route guard that checks the authenticated user has a specific
 * feature flag before rendering its child routes via ``<Outlet />``.
 *
 * If the feature is missing, ``FeatureLockedPage`` is rendered instead
 * of the child routes — same URL, friendly message, no broken page.
 *
 * Admins (``role === 'admin'`` or ``user_group.slug === 'admin'``)
 * always pass the gate. The backend ``get_user_features`` already
 * grants superusers every feature, so this is just a UI safety net
 * for edge cases like a stale features list.
 */
export function FeatureGate({ feature, label, description }: FeatureGateProps) {
  const { user } = useAuth()

  const isAdmin =
    user?.role === 'admin' || user?.user_group?.slug === 'admin'

  // Read features off the user record so this gate stays reactive —
  // when AuthContext refreshes the user, this component re-renders.
  const features = new Set(user?.features ?? [])

  if (isAdmin || features.has(feature)) {
    return <Outlet />
  }

  return <FeatureLockedPage featureLabel={label} featureDescription={description} />
}
