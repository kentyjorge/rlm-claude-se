# rc-10-self-org-oauth: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

### Common errors
| Symptom | Cause / Fix |
|---|---|
| `redirect_uri_mismatch` | Auth provider uses login.salesforce.com or callback URL doesn't match `/services/authcallback/RevCloud` on My Domain |
| `invalid_client_id` | Connected app not propagated yet (wait) or wrong consumer key in auth provider |
| `invalid_client` / auth fails after login | Wrong consumer secret — re-enter in Auth Provider |
| Callout: "We couldn't access the credential(s)" / no principal access | The running user lacks a permission set that grants `SelfOrgOAuthEC-default` (the shipped `SelfOrg_OAuth_Callout_Access`, or the org's own, e.g. `SelfOrgAuth`). Use Step 7.2 to find it, then assign it |
| Callout 401 / principal "Not Configured" | Named principal not authenticated (Step 8) or refresh token revoked — re-authenticate |
| NamedCredential deploy: External Credential doesn't exist | Deploy EC first in a separate deploy |
| Metadata retrieve shows `Placeholder_Value` for secret | Normal — secrets are never returned; validate via test callout |

## Optional hardening
- Consider `ipRelaxation` = `BYPASS` (Relax IP restrictions) if refresh calls fail from Salesforce servers.
- Disable client credentials flow if no run-as user is intended.

## Field note (the source demo org, Dec 14, 2026)
- The admin had created and assigned their own permission set, **`SelfOrgAuth`**. It grants the `SelfOrgOAuthEC` principal (and the RevCloud connected app). The shipped `SelfOrg_OAuth_Callout_Access` was not needed.
- The principal `default` was already `Configured`, so Step 8 was skipped.
- The test callout as a holder of `SelfOrgAuth` returned **STATUS=200**. RC-31's ramp builder then worked live.
