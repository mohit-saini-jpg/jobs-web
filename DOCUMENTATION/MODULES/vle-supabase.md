# Module: vle-supabase (district notice board + database)

VLE/CSC centre wale login karke apne district page par post daalte hain. Data Supabase me.
`vle/` ke static pages khali shell hain (`generate_all.py` banata hai); data browser me Supabase se aata hai.
Media Cloudinary par (`api/vle-upload-signature.js`, `api/vle-delete-media.js`).
Table detail: `DOCUMENTATION/DATABASE_DOCUMENTATION.md`.

## Files

| File | Kaam | Safe to modify |
|---|---|---|
| `vle/vle-auth.js` | Supabase login helper | careful |
| `vle/vle-signup.js` | profile fields form (state/district/centre) | careful |
| `vle/vle-dashboard.js` | post banana/badalna/mitana, image compress, upload | careful |
| `vle/vle-district.js` | public district page par ek VLE ka profile + posts | careful |
| `vle/vle-admin.js` | admin: pending VLE approve, form widget switch, homepage sections, "Password bhool gaye?" | careful |
| `vle/vle-reset.js` + `vle/reset-password/index.html` | recovery mail link se naya password (`updateUser`), phir sab sessions logout | careful |
| `supabase/vle_schema.sql` | VLE tables (`vle_profiles`, `vle_posts`, `admin_users`) | haath se Supabase me ek baar |
| `supabase/vle_signup_approval_migration.sql` | signup approval | ek baar |
| `supabase/vle_add_state_migration.sql` | state column | ek baar |
| `supabase/vle_add_slot_migration.sql` | slot column | ek baar |
| `supabase/job_form_requests.sql` | `job_form_requests` table (leads) | ek baar |
| `supabase/site_settings_migration.sql` | `site_settings` (widget switch) | ek baar |
| `supabase/daily_updates_migration.sql` | `daily_updates` (homepage manual sections) | ek baar |
| `daily-updates-live.js` | homepage: 4 manual cards Supabase REST (anon) + `dailyupdates.json` se dobara banata hai; fail = static card | careful |
| `scripts/sync_daily_updates.py` | pipeline: `daily_updates` -> `dailyupdates.json` (naya item upar, inactive = `hidden: true`; kuch mitata nahi) | careful |

## Key functions

| naam | file | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|---|
| `requireVleAuth()` | `vle/vle-auth.js` | login nahi to login page | () -> session | `getSession()` | / dashboard | redirect | - | careful | browser |
| `handleSubmit()` | `vle/vle-dashboard.js` | post save | event -> None | compress, upload, insert | `compressToWebp()`, `uploadToCloudinary()` / form | network, Supabase | showMsg | careful | browser |
| `deletePost()` | `vle/vle-dashboard.js` | post + media mitana | id -> None | Supabase delete, phir media API | / UI | **data mitata hai** | showMsg | careful | - |
| `renderFeed()` | `vle/vle-district.js` | public posts dikhana | posts -> None | `postCard()` | / `init()` | DOM | - | careful | - |
| `loadPending()` | `vle/vle-admin.js` | approval queue | () -> None | Supabase select | `renderPending()` / boot | network | - | careful | - |

## Homepage manual sections (2026-12-18)

Sections: "Govt Scheme & Yojna", "ImportantCSC PDF", "ImportantCSC link", "Today Updates".
Owner `/vle/admin/` -> "Homepage Sections" card me naam + link jodta ya "hatao" dabata hai.
- Row = `dailyupdates.json` par override. Key: section + url (lowercase, aakhri `/` bina). JS aur Python dono same.
- Active row (JSON me nahi) -> homepage card me sabse upar (NEW, bahar ka link). Inactive -> item chhupta hai.
- "Hatao" row delete nahi karta (`is_active=false`), warna JSON me aa chuka item wapas dikh jata.
- Agle auto-update me `scripts/sync_daily_updates.py` item ko JSON me jodta hai -> `/jobs/<slug>/` page banta hai.
  Hidden item: `"hidden": true`; generate_all homepage card + `/section/...` list se skip karta hai, page URL zinda.
- Admin banne ka SQL: `supabase/daily_updates_migration.sql` ke upar comment.

## Password reset (2026-12-18)

Supabase Auth -> URL Configuration: Site URL `https://www.topsarkarijobs.com`, Redirect URLs `https://www.topsarkarijobs.com/**`.
Admin login par "Password bhool gaye?" -> `resetPasswordForEmail(redirectTo /vle/reset-password/)` -> mail link -> naya password.
Dashboard ka "Send password recovery" bhi Site URL par aata hai; us link me `#access_token` hota hai, kisi ko mat bhejo.
