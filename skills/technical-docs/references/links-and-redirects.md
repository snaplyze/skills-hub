# Links, Anchors, and Redirects

Use this reference from `technical-docs` when reorganizing pages, renaming headings, or auditing links.

## URL and anchor permanence

Published doc URLs and `#heading-anchor` fragments are part of your public API: bookmarks, issues, error messages, and downstream READMEs depend on them.

- **Prefer stable slugs** over dates or version numbers in evergreen page URLs.
- **Keep headings stable:** renaming a heading silently breaks every inbound `#anchor` link. When a heading must change on a published site, add an explicit anchor alias or redirect entry.
- **Avoid redirect chains and loops:** update existing redirects to point directly to the latest canonical destination (`A -> C`, never `A -> B -> C`).

## Redirect manifest checklist

When retiring or moving a published page or section:

1. Add a redirect entry mapping the old path (and `#anchor` where supported) to the closest surviving replacement page.
2. Update all internal links across the repository to point directly to the new canonical target so internal traffic does not depend on redirects.
3. For intentionally retired features with no replacement, keep a short archived landing note explaining what replaced it (or why it was removed) instead of returning a silent 404.

## External links

- Link to canonical primary sources (official docs, versioned specs, release pages) rather than ephemeral blog posts.
- Verify every newly added external URL in the current session; never fabricate links or heading fragments.
