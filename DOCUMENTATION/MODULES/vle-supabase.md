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
| `vle/vle-admin.js` | admin: pending VLE approve, form widget switch | careful |
| `supabase/vle_schema.sql` | VLE tables (`vle_profiles`, `vle_posts`, `admin_users`) | haath se Supabase me ek baar |
| `supabase/vle_signup_approval_migration.sql` | signup approval | ek baar |
| `supabase/vle_add_state_migration.sql` | state column | ek baar |
| `supabase/vle_add_slot_migration.sql` | slot column | ek baar |
| `supabase/job_form_requests.sql` | `job_form_requests` table (leads) | ek baar |
| `supabase/site_settings_migration.sql` | `site_settings` (widget switch) | ek baar |

## Key functions

| naam | file | purpose | params -> return | logic | calls / called-by | side effects | errors | safe | tests |
|---|---|---|---|---|---|---|---|---|---|
| `requireVleAuth()` | `vle/vle-auth.js` | login nahi to login page | () -> session | `getSession()` | / dashboard | redirect | - | careful | browser |
| `handleSubmit()` | `vle/vle-dashboard.js` | post save | event -> None | compress, upload, insert | `compressToWebp()`, `uploadToCloudinary()` / form | network, Supabase | showMsg | careful | browser |
| `deletePost()` | `vle/vle-dashboard.js` | post + media mitana | id -> None | Supabase delete, phir media API | / UI | **data mitata hai** | showMsg | careful | - |
| `renderFeed()` | `vle/vle-district.js` | public posts dikhana | posts -> None | `postCard()` | / `init()` | DOM | - | careful | - |
| `loadPending()` | `vle/vle-admin.js` | approval queue | () -> None | Supabase select | `renderPending()` / boot | network | - | careful | - |
