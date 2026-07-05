/**
 * Feature-based permission checks.
 * Features are loaded from the user's login response and stored in AuthContext.
 */

let _features: Set<string> = new Set()

export function setUserFeatures(features: string[]) {
  _features = new Set(features)
}

export function clearUserFeatures() {
  _features = new Set()
}

export function hasFeature(feature: string): boolean {
  return _features.has(feature)
}

export function hasAnyFeature(...features: string[]): boolean {
  return features.some(f => _features.has(f))
}

export function getUserFeatures(): string[] {
  return Array.from(_features)
}
