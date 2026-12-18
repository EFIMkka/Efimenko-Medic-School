const publicSiteUrl = (
  import.meta.env.VITE_PUBLIC_SITE_URL ?? 'https://efimenko-wp-2026-efimkka.msk1.amvera.tech'
).replace(/\/+$/, '')

function updateMeta(selector, attribute, value, create) {
  let element = document.head.querySelector(selector)
  if (!element && create) {
    element = document.createElement('meta')
    if (create.name) element.setAttribute('name', create.name)
    if (create.property) element.setAttribute('property', create.property)
    document.head.append(element)
  }
  if (element) element.setAttribute(attribute, value)
}

export function setPageMetadata({
  title,
  description,
  path,
  robots = 'index, follow',
  type = 'website',
}) {
  const canonicalUrl = `${publicSiteUrl}${path}`
  const imageUrl = `${publicSiteUrl}/og-image.png`

  document.title = title
  updateMeta('meta[name="description"]', 'content', description, { name: 'description' })
  updateMeta('meta[name="robots"]', 'content', robots, { name: 'robots' })
  updateMeta('meta[property="og:type"]', 'content', type, { property: 'og:type' })
  updateMeta('meta[property="og:title"]', 'content', title, { property: 'og:title' })
  updateMeta('meta[property="og:description"]', 'content', description, {
    property: 'og:description',
  })
  updateMeta('meta[property="og:url"]', 'content', canonicalUrl, { property: 'og:url' })
  updateMeta('meta[property="og:image"]', 'content', imageUrl, { property: 'og:image' })
  updateMeta('meta[name="twitter:title"]', 'content', title, { name: 'twitter:title' })
  updateMeta('meta[name="twitter:description"]', 'content', description, {
    name: 'twitter:description',
  })
  updateMeta('meta[name="twitter:image"]', 'content', imageUrl, { name: 'twitter:image' })

  let canonical = document.head.querySelector('link[rel="canonical"]')
  if (!canonical) {
    canonical = document.createElement('link')
    canonical.setAttribute('rel', 'canonical')
    document.head.append(canonical)
  }
  canonical.setAttribute('href', canonicalUrl)
}
