# Pratibha Foundation website — SESSION HANDOFF

**Updated:** 4 December 2026 (IST)  
**Purpose:** authoritative continuation checkpoint for any future ChatGPT session or developer. Read this first; earlier README entries and historical notes record decisions that may have been superseded. Do not restart design or revert to older form architecture.

## Migration checkpoint — 4 December 2026

The active repository is now `pratibhafoundation/pratibhafoundation.github.io`. The owner pushed `main` from `byte-weavers/pratibha`; both heads matched `c91c68102144a0989b889eb65562d9eedfcc3131` before repository-specific changes. This preserves the main commit ancestry and committed tree. Other refs were not mirrored or verified. Keep the old repository as a rollback backup; do not edit both. Enable GitHub Pages (GitHub Actions) in the new repository and authorize Pages CMS for it. The new preview URL is https://pratibhafoundation.github.io/; deployment and authenticated CMS edit are not verified yet. Workflow history is not transferred. Source deployment evidence below is historical, not proof of the new deployment. The forms backend now targets the new preview origin and the existing apex/www domains; redeploy Apps Script if already deployed. The website form endpoint remains unconfigured at the migration checkpoint. Do not change DNS or delete old hosting until launch gates pass.

## Deployment optimisation — 4 December 2026

The full browser suite (four themes, three viewports, all 17 pages, plus functional interactions) now runs as three isolated parallel workers on one GitHub-hosted runner; fast CMS edits use two workers (active-theme layout and functional interactions). No coverage is removed. Each worker uses its own browser, local HTTP port and screenshot directory under test-results. The build fails if any worker fails; deployment remains gated on all tests. The previous full run, 47307219452, completed in 140 seconds overall with 59 seconds in browser tests. Compare actual subsequent runs before claiming any speedup. The original sequential test entry point remains available with python scripts/test_browser.py.

## Further deployment optimisation — 4 December 2026

The latest measured full deployment (47308273704) passed in 89 seconds, compared with 140 seconds before parallelisation. Its layout workers took 55.3 and 51.9 seconds; functional interactions took 13.1 seconds. Full-page visual review capture now deduplicates the same page URL (including theme) within each viewport and uses full-resolution JPEG quality 85 for photo-heavy review artifacts. A manifest maps all former screenshot names to the retained file. Cropped footer evidence and failure PNGs remain unchanged. All page/layout and interaction assertions remain mandatory. Verify actual speed and artifact size on the next successful run.

## Rollback of additional unit-test parallelisation — 4 December 2026

User approved reverting only db6f6cba64b4bb5dce6cde4c9035ddd58dccdbf7. Full deployment 47309163479 passed but took 99 seconds (48 seconds combined validation), versus 90 seconds (31 seconds browser + approximately 3 seconds separate checks) for 47308872861. One comparison does not isolate CPU contention from runner variability. Restore separate sequential Python structural/CMS and Node form backend checks before browser setup; retain three parallel browser workers for full mode, two for CMS fast mode, caching, deduplicated JPEG review artifacts, PNG failure screenshots, and all mandatory gates. No website source, CMS content, slider fixes, or prior optimisations reverted. Measure the next deployment before drawing further performance conclusions.

## Full-bleed carousel refinement — 4 December 2026

User rejected the blank cream side margins from contained photography. The shared carousel now has edge-to-edge object-fit: cover, no image padding, a compact fixed-ratio card (max 470px Editorial/Master and 620px Roots/Hope), and a separate caption. Photos may crop intentionally. CMS programme slides and event entries include optional image_focus (center/upper/top/lower/left/right); SKY and COAT default to upper, other slides to center. Smooth decoded-image crossfade and reduced-motion behavior are unchanged. Updated layout regression checks require zero padding, edge-to-edge media coverage, valid focal alignment, no caption overlap and stable frame height on every eligible slide. No original photos altered. Review actual crop choices after deployment.

## Carousel Play/Pause correction — 4 December 2026

The Play button previously changed its label but could leave the scheduler blocked by pointer hover and keyboard focus anywhere inside the carousel, including its controls. Hover/focus protection now applies only to the slide content grid. Explicit Play resumes with pointer/focus still on the button; Pause cancels queued automatic image handoffs. Manual selection updates the button immediately, mobile and reduced-motion visitors still start paused. Browser regression coverage exercises mouse and keyboard Play/Pause without moving away, content hover/focus, and explicit mobile playback. No image styling or transition timing changed.

## Carousel timer follow-up — 4 December 2026

Run 47365544387 failed at the assertion that moving focus from slide content back to controls resumes rotation; layout workers and the image handoff checks passed. The scheduler previously restarted its timeout on every event eligibility refresh (including the 60-second check), which can postpone rotation. The follow-up preserves an existing timer until a real pause, clears it when the callback fires, and clears pending automatic selection when its event becomes ineligible. The original focus/hover/Play/Pause regression remains intact, with an added check for event refresh during the countdown. Verify all gates on the new run before declaring the issue resolved.

## Explicit carousel playback UX — 4 December 2026

Run 47366072744 passed all gates and deployed, but user still reported Play/Pause not working. Previous Play merely armed a 12-second timer, and mouse hover could pause it again. Explicit Play now immediately advances to the next eligible decoded image and continues at the configured interval despite mouse hover; default autoplay still pauses on hover, and keyboard focus on slide links and hidden-tab protection remain. Pause and manual navigation stop the timer and cancel pending automatic image handoffs. Updated desktop/mobile/keyboard tests require an immediate visible change and continued rotation, and an additional real-time browser check (without the fake clock during playback) validates the visitor experience. No layout, CMS content or fade timing altered. New deployment must pass before claiming resolution.

## Five-second carousel interval — 4 December 2026

User requested five-second rotation. Set homepage slider_seconds to 5, align generator, JavaScript and CMS limits to 5–20 seconds, default/fallback to 5 seconds, and update structural/browser expectations. Explicit Play still advances immediately; fade duration and mobile/reduced-motion defaults unchanged. The previous explicit Play/Pause deployment 47366830786 passed. Verify the next deployment before reporting live five-second rotation.

## 1. Resume here — highest priority

The approved website redesign, CMS, events system and four native website forms have been implemented in the new organization repository. The previous repository had a successful deployment; the new repository deployment must be verified. The remaining immediate task is to activate and test the **native website forms → one private Google Sheets workbook** integration from the foundation's own Google account.

**Stop point:** the user agreed that forms must be integrated into the new website's own design, not redirect to the original WordPress website or to a Google Forms UI. The replacement backend is ready in `scripts/website-form-backend.gs`. The owner has not confirmed running it, creating the private workbook or deploying the endpoint. The CMS setting `website_form_endpoint` is absent/blank. Native form submit buttons remain disabled until activation. Owner approved one submission button per form; secondary Email the foundation buttons removed. Direct email/phone remain on Contact Us. The intended workflow is to save each response, notify the foundation and confirm receipt; the owner confirmed foundation.pratibha@gmail.com. Account lock and automatic minimal notification code are implemented; actual authorization and delivery remain pending.

Resume by checking current repository HEAD and latest Actions status, then determine whether the owner has run the new script. If not, guide the owner through Section 5. If already run, request only the public Apps Script /exec URL, configure it and proceed with signed-out dummy submission verification. Do not ask the owner to repeat setup steps already completed.

## 2. Repository, hosting and links

| Resource | Current location |
|---|---|
| Active GitHub repository | https://github.com/pratibhafoundation/pratibhafoundation.github.io |
| Migration source / rollback | https://github.com/byte-weavers/pratibha |
| Active branch | main |
| Preview website | https://pratibhafoundation.github.io/ |
| Build/deployment status | https://github.com/pratibhafoundation/pratibhafoundation.github.io/actions |
| GitHub Pages settings | https://github.com/pratibhafoundation/pratibhafoundation.github.io/settings/pages |
| CMS entry point | https://app.pagescms.org/ |
| CMS homepage | https://app.pagescms.org/github/pratibhafoundation/pratibhafoundation.github.io/main/file/home |
| CMS settings | https://app.pagescms.org/github/pratibhafoundation/pratibhafoundation.github.io/main/file/settings |
| CMS events | https://app.pagescms.org/github/pratibhafoundation/pratibhafoundation.github.io/main/file/events |
| CMS gallery | https://app.pagescms.org/github/pratibhafoundation/pratibhafoundation.github.io/main/file/gallery |
| CMS team | https://app.pagescms.org/github/pratibhafoundation/pratibhafoundation.github.io/main/file/team |
| Original production site | https://pratibhafoundation.org/ |
| Old backup repository | https://github.com/arpanp1986/prathibha |
| Owner activation guide | [Native forms](native-forms-activation.md) |
| New Apps Script (raw) | https://raw.githubusercontent.com/pratibhafoundation/pratibhafoundation.github.io/main/scripts/website-form-backend.gs |

Migration from the personal repository to the organization preserved the pinned source commit `0e492a1756cc26f687b9ae6cfff2774c1c733f67`, its main history and all 144 source file hashes before repository-specific URL updates. Keep old repository as rollback backup; no further edits there. Old workflow run history and historical review branch stayed in old repository. A new repository's Pages CMS GitHub App authorization is separate; authenticated CMS edit round trip in the organization repo still needs verification if not already done by owner.

**Cost decision:** static public GitHub Pages and standard GitHub-hosted Actions, Pages CMS, HTTPS, and Apps Script/Sheets within current free service limits. No paid application server, PHP, WordPress backend or database. Domain renewal remains a cost, and optional email/payment/provider fees or quota changes may apply. The production domain and DNS remain unchanged; do not cancel old hosting until cutover gates pass. Confirm DNS can be managed independently of hosting.

## 3. Verified checkpoint

At the start of this handoff, active main HEAD was `4c5a0082ec4855e7ae5af12e6bcd2e62869b89f0`.

- [Workflow 46929202678](https://github.com/byte-weavers/pratibha/actions/runs/46929202678) completed successfully, both build and deploy. GitHub reported updated at 2026-12-02 16:52:24 UTC (22:22:24 IST).
- Build: 17 pages, structural links/assets/headings/IDs/alt attributes and CMS schema.
- Full browser suite: 153 page-layout combinations (17 pages × 3 themes × 3 viewport widths).
- Passed: carousel navigation, pause/play, CMS default theme, search, gallery filters, actual CMS event classification with/without JS, event IST date boundaries, archive, popup dismissal and mobile layout.
- Passed: native form fields, removal of old redirects, unconfigured disabled state, frontend/backend schema parity, routing allow-list, required fields/consent, spam trap and formula protection.
- Passed: simulated Google acknowledgement and in-page form submission.
- **Not verified:** real Apps Script deployment, real Google response storage, actual acknowledgement in signed-out Chrome/Safari/mobile, email alerts, or production-domain operation. Simulated tests do not establish external service success.

This checkpoint precedes the documentation-only handoff commit. Recheck CI whenever resuming; do not rely on the pinned green run if a later commit exists.

## 4. Approved product and implementation decisions

### Website and CMS

- NGO-first Editorial theme is the published default (navy #132C40, marigold #F6BF4D, ivory #F8F5EE, restrained terracotta). User rejected a photography-led theme. Retain Roots and Hope only as optional CMS/QA layouts; no public theme comparison toolbar.
- Maintain legible typography, proper page margins, compact headings, mobile-friendly 44px controls, no horizontal overflow. Major programme headings appear in attractive panels; their activity subtopics are grouped as ordered lists, not standalone oversized cards. No unwanted vertical connector line.
- Home hybrid carousel: three permanent programme messages for SKY (education), SWWA (women's empowerment), COAT (community development). Optional fourth event slide. Default rotation 12 seconds desktop, manual mobile/reduced motion, hover/focus pauses, manual selection pauses, keyboard/swipe, lazy subsequent photos. Approved design and content should not be changed casually.
- Global top-right Donate now button and footer donate/volunteer invitation. Donation URL is the original public Razorpay link https://rzp.io/l/t3OSu3Qa8; merchant identity, live checkout and receipt process are not verified.
- Four impact counts as currently configured: 33,500+ children; 750+ women; 35+ villages; 850+ volunteers. Seven supporter logos in settings: SBI, Sahiyar, Trent Limited, Prakash Chemicals International, Inorbit, Centre Square, The Pollination Project. Owner to verify latest numbers/logo labels.
- 15 gallery albums, 82 original gallery photographs. 102 original public media downloads were validated and localized, plus archived test SVGs and other uploads. Photos no longer require old WordPress host. Team portraits restored from the seven named original team-page image associations, using local migrated assets; optional CMS uploads remain supported. Confirm publication consent, especially child images, and remove private/unapproved assets if needed.
- CMS uses `.pages.yml` and JSON in `content/`; uploads stored under `uploads/`. Gallery supports multiple image upload/selection, programme image arrays use first valid image, team photo optional. Never store submissions, credentials, payment records or private images in public repo. Draft CMS entries are hidden from generated site, not confidential.
- Source pages include original 11 main routes plus events, stories, partnerships, donate, admin and search. Original content has been edited for clarity; not a complete verbatim WordPress export. Direct manual parity and consent review remain launch gates.

### Events and promotions

One event entry in `content/events.json` controls the Events page, dedicated homepage feature (default on for published eligible events), fourth slide (opt in; one earliest eligible event with photo), announcement bar (opt in; one visible at a time) and modal (opt in; homepage after 2.5s if no competing interaction, once per event per browser session). Start/end/deadline dates are inclusive IST dates; promotion defaults immediately until event date. Time field is display only. Runtime refresh at least once/minute and on tab visibility. Past event status forces archival; Draft/Cancelled excluded. Registration button disappears after deadline, but external provider must also close registration. Initial HTML uses build-date IST; JS keeps it current without new deployment. Without JS the build-date status stays until next build and registration is inactive.

**Current actual CMS data needs correction before launch:** entry ID `pratibha-2025-painting` is Published with date 2026-12-25, deadline 2026-12-24, all four promotion flags true, no registration URL. Title “Pratibha ’25 – प्रकृति के रंग” and description still refer to 25 December 2025. Treat as the owner's test configuration, not a confirmed 2026 announcement. Ask owner to restore genuine historical event and/or supply real new event details before launch; don't silently change current CMS edits. Historical event payment link must not be reused for new event. Free native event forms are future extension (event-specific fields, minors/guardian consent). Paid event registration can use verified event-specific Razorpay link.

## 5. Native forms — exact next steps

**Approved replacement architecture:** one set of native HTML forms in the website, one Apps Script web app, one private Google Sheets workbook. Do NOT run older `scripts/create-foundation-forms.gs` for these permanent forms; that earlier approach created Google Forms and is superseded. If the owner already ran it, preserve its data and agree on migration rather than overwrite or create duplicate workbooks.

### Form mapping

| Page / form_kind | Private sheet tab | Fields |
|---|---|---|
| /volunteer/ — volunteer | Volunteer Applications | Full name, optional address, phone, qualification, optional current organisation, available weekdays, skills/interests |
| /internship-program/ — internship-program | Internship Applications | Full name, optional address, phone, qualification, university/institution, duration, preferred starting date |
| /contact/ — contact | Contact Enquiries | Full name, email, optional phone, enquiry message |
| /partnerships/ — partnerships | Partnership Enquiries | Organisation, contact person, optional designation, email, phone, required partnership category, proposal |

All require consent. Each response row includes IST received timestamp, unique submission reference, fields and consent. One master workbook is titled **Pratibha Foundation — Response Manager**. The exact schema is `scripts/website-form-fields.json` and `WEBSITE_FORMS` in `scripts/website-form-backend.gs`; Node test verifies schema parity. No Google Form title or Google Form ID is used now.

### Owner activation checklist

- [ ] Use the owner-confirmed account `foundation.pratibha@gmail.com` (confirmed 2 December 2026). The reversed address is incorrect.
- [ ] Open https://script.google.com/ under that account; use one new or unused Apps Script project. Paste the latest raw `website-form-backend.gs` into Code.gs. If the earlier project has data, do not replace it without reviewing existing records.
- [ ] Run `setupWebsiteForms` in Apps Script editor; authorize Sheets, Drive ownership/sharing inspection, account identity and MailApp send access. Verify the four tabs in one private workbook, only authorized staff have access. Saved properties `website_response_manager_id` and `website_response_tab_<form_kind>` preserve stable workbook/tab IDs. Script refuses existing mismatched headers/native Forms tabs.
- [ ] Deploy → New deployment → Web app; Execute as Me; access Anyone (including signed-out users if allowed by account). Copy only public URL ending /exec, not /dev. Do not share editor/private workbook links, secrets or applicant details in chat/CMS/GitHub.
- [ ] Configure Pages CMS website settings field `website_form_endpoint` with exact public HTTPS `https://script.google.com/macros/s/.../exec`; save and verify Actions build/deploy.
- [ ] Signed-out test all four website pages using dummy data. Confirm each new row lands only in intended tab, one row per reference, acknowledgement appears only after actual receipt, no redirect to old website or Google Forms. Test mobile, Safari, Chrome, offline/timeout/retry, invalid values, consent, optional fields, weekday selection, duplicate requests, malicious/formula-leading input.
- [ ] If real Google iframe response fails, diagnose response origin/sandbox/privacy restrictions; do not report success from iframe load or opaque response alone. Keep form disabled until end-to-end is reliable. Remove dummy data.
- [ ] Test the implemented owner-only email notification to foundation.pratibha@gmail.com; confirm Email notification column and inbox. Review quotas and spam control, privacy notice, retention and access. All tabs share workbook access permissions, not independent private staff groups.
- [ ] For future free event, design an event-specific native form and approved field schema plus event-specific response tab; paid event provider separately verified. This feature is not yet implemented.

### Technical details and known limitations

`scripts/build.py` renders native forms; `assets/forms.css` and `assets/forms.js` style and manage them. Form posts to hidden iframe; server validates `form_kind` against allow-list, UUID, origin field, expected field set, max lengths, email, phone, date and weekdays, consent and honeypot. Apps Script uses lock, reference deduplication, sheet ID routing and safe literal cell values. Client waits for matching UUID acknowledgement from approved Google origin; 30-second timeout preserves entries. Approved origins: https://pratibhafoundation.github.io, https://pratibhafoundation.org, https://www.pratibhafoundation.org. Origin field is not authentication. The public endpoint is inherently exposed; coarse 20/minute global rate guard and honeypot are basic protections, not a robust CAPTCHA. Review stronger spam control before production/high-volume campaigns. Minimal owner-only email notification is implemented; live delivery is unverified. No event-specific native form yet. Do not log personal details. No secrets in GitHub. Actual Google web app response behaviour still needs owner testing.

### Single-action UX — owner approved 2 December 2026

Volunteer and Internship each display only **Submit application**; Contact displays only **Send enquiry**; Partnerships displays only **Submit partnership enquiry**. No secondary mailto button inside any of the four forms. Direct email and phone remain on the Contact Us page. Unconfigured and error messages point users to Contact Us without suggesting a second submission route. This is a presentation-only change; no new email delivery or backend activation is implied. Regression tests assert one submit action and no form-level mailto links.

### Account ownership and notifications — confirmed 2 December 2026

The fixed backend constant `FOUNDATION_EMAIL = 'foundation.pratibha@gmail.com'` is the single approved executing account and email recipient. Owner setup requires matching active/effective accounts; submission execution also checks effective account plus actual workbook owner and restricted Drive sharing. The workbook ID remains stored in private script properties. Never configure the endpoint from a personal account. MailApp sends only category, reference and private tab link after the row is saved. The Email notification column tracks Sent, Not sent — quota, Not sent — error, or Pending. Mail failures never discard accepted rows; deduplication prevents repeated alerts; no auto-retry trigger. Review pending/error rows and quota. If earlier native setup was run, rerun setup to add the new column only when the old schema matches exactly. Redeploy a new web app version after updating Code.gs. Real owner account execution, signed-out submission and inbox verification remain launch blockers.

### Partnership enquiry — owner approved 2 December 2026

Retain Partner with us as an institutional/CSR engagement route. The page now includes a dedicated native partnership form, not a redirect to Contact Us. Required dropdown choices: Corporate CSR, Programme sponsorship, Employee volunteering, Institutional collaboration, In-kind support, Other. Backend validates the exact choices, routes to Partnership Enquiries in the same workbook and sends a minimal alert to the confirmed foundation email. Rerun setupWebsiteForms to add the fourth tab to an existing workbook; use one project and redeploy latest version if required. No separate Google Form, no separate spreadsheet. The old supporter-section self-link is removed on the Partnerships page only. Owner account activation and actual submissions still pending.

## 6. Engineering and deployment workflow

- Python 3.12 static generator using standard library, no build-time network requests. GitHub Actions workflow `.github/workflows/deploy.yml` runs structural tests, Node backend validation and Playwright Chromium browser tests, uploads dist and publishes Pages. `dist/` is generated; edit source, not generated pages.
- Local checks from repo root: `python scripts/build.py`; `python scripts/test_site.py`; `node scripts/test_website_forms.js`; install pinned Playwright via `python -m pip install -r requirements-ci.txt` and `python -m playwright install chromium`; `python scripts/test_browser.py`. Preview: `python -m http.server 8000 --directory dist`. Node is for tests only, not a website runtime.
- Deployment profile compares cumulative diff against last successful deploy. Pure content JSON and image edits with unchanged theme take fast profile (34 page-layout cases); code/CMS/theme/manual/no safe baseline takes full (153). Interaction tests always run. Browser cache and pip cache minimize latency. Full screenshot artifact retained 14 days. Ordinary navigation tests simulate already-dismissed real CMS popups, while dedicated fixtures test actual opening/dismissal; do not disable production popup or remove coverage.
- First check latest Actions run and job logs. Fix underlying bug, not just weaken assertions. Avoid deploying unverified claims. After a commit, report build vs deploy individually; verify both before saying deployment is green.
- GitHub CMS may edit concurrently. Fetch latest main HEAD and tree before writing; use optimistic expected SHA on ref updates or normal conflict-safe Git. Preserve concurrent owner content edits, do not overwrite full JSON from stale snapshots. Keep changes scoped to `pratibhafoundation/pratibhafoundation.github.io`. Record decisions and update this handoff as work advances. Do not delete backup repository or change DNS without explicit authorization.

## 7. Remaining launch gates (not complete)

| Priority | Task | State |
|---|---|---|
| P0 | Activate private response workbook and public Apps Script endpoint | Pending owner action |
| P0 | Signed-out actual submissions and mobile/Safari acknowledgement | Pending |
| P0 | Verify actual notification delivery to confirmed foundation.pratibha@gmail.com | Account confirmed; delivery pending |
| P0 | Replace/archive event test entry; confirm any real upcoming event | Pending owner confirmation |
| P0 | Verify donation recipient, checkout, receipt/refund process | Pending; no payment attempted |
| P0 | Privacy/terms/refund notices, retention, staff access, photo/child consent | Pending |
| P0 | Export/backup original WP content/media/form records privately | Pending |
| P0 | Domain registrar, DNS ownership/hosting independence, email/MX verification | Pending |
| P1 | New organization CMS authorization and authenticated edit/save/deploy round trip | Confirm owner status |
| P1 | Original site content parity, social account URLs, manual accessibility and Safari review | Pending |
| P1 | Free event native registration workflow and provider cutoff | Future event-specific work |

DNS must remain untouched until approved final cutover. When authorized, configure custom domain in GitHub Pages, verify domain ownership, check existing records and preserve mail/TXT records, set apex A records and www CNAME according to current official GitHub documentation, enable HTTPS, test both hostnames and forms/payment, verify noindex removal only upon production launch, and have rollback plan before cancelling old hosting. Do not assume registrar or email settings; inspect them. Existing Gmail mailbox is independent of site hosting if confirmed.

## 8. Source of truth and continuation prompt

- This handoff is the latest consolidated decision/status checkpoint.
- [Native forms activation](native-forms-activation.md) is the current detailed setup guide.
- [Events CMS](events-cms.md) describes runtime event rules.
- [Original site parity](original-site-parity.md) records remaining launch checks and historical migration context.
- README includes historical decisions; do not treat older superseded entries as current.
- `scripts/create-foundation-forms.gs` and [old form activation guide](forms-activation.md) are retained as historical alternative, not current permanent form flow.

**Copy this into a new chat:**

> Continue the Pratibha Foundation website from https://github.com/pratibhafoundation/pratibhafoundation.github.io/blob/main/docs/SESSION_HANDOFF.md. Read the handoff and latest repository state, check GitHub Actions, and resume native website form activation using one Apps Script backend and one private Google Sheets workbook with separate response tabs. Preserve the approved Editorial theme, current CMS content and event lifecycle. Do not run the old Google Forms creation script or change DNS. Continue from the first incomplete step, verify actual outcomes and update the handoff when progress is made.


## 3 December 2026 — navigation, social icons and team testimonies
Owner requested removal of Search and Volunteer from the global main nav; keep six links Home, About us, Our work, Gallery, Events, Contact and prominent Donate now. Preserve volunteer routes, homepage and footer CTAs; search page remains reachable by URL but is not in main nav. Add accessible inline social icons to top contact strip and footer using CMS settings.social_links, no third-party script. Exact anchors recovered from original homepage and Contact page via isolated read-only audit run 47165420645: https://facebook.com/pratibhafoundation, https://www.instagram.com/pratibhango/, https://www.linkedin.com/company/pratibha-foundation---india/, https://x.com/NgoPratibha. All four now in CMS settings.social_links. Exact original hrefs verified, platform account access/current ownership not independently verified. No other social destinations found on audited homepage/contact. Team CMS members now have optional testimony text, rendered below photo/name/role only when supplied. No invented statements; preserve current CMS portrait and names. Approved testimonies must be collected from team members; blank text hides section. All prior backend/domain decisions remain unchanged.

## 3 December 2026 — compact site spacing and editable Our reach
User requested tidier site-wide vertical rhythm: shared final assets/spacing.css reduces large section/header/footer padding, repeated card gaps, programme, event and form spacing; donor page has a compact explanatory panel and clear existing actions. Desktop section budget 26–44px per side, mobile 26px; retain comfortable horizontal gutters, readable text and touch targets. Our reach uses the existing settings.impact list (no data migration), now explicitly labelled Our reach — impact numbers in CMS settings. Edit values/categories, add/reorder/remove rows; original numbers preserved. Remove decorative sequence indices, tighten cards and support larger/longer values. Tests cover all page widths/themes and a CMS changed-value fixture. Separate request: world map only behind homepage hero, mockup required before implementing; no map asset/CSS changes in this commit. Prior forms, CMS data, social profiles, navigation and DNS preserved.

## 3 December 2026 — approved hero world-map watermark
Owner approved the static mockup of a low-contrast world map beneath the navy hero on the homepage. Implemented only on Editorial .hybrid-hero as a CSS background image (no markup/layout changes, no effect on Our reach or other themes). Local asset assets/world-map-overlay.svg uses Natural Earth public-domain 1:110m land geometry, v5.1.2, source blob 04811d72fff2701ec67587e30ad8942675b511e3; land only, no political borders, Antarctica omitted, 10.5% pale-blue fill. Responsive background sizing/positioning and existing slideshow, photos, heading, CTA, CMS and spacing preserved. Added asset/scope and browser decode/visibility tests, desktop/tablet/mobile screenshots in visual-review. The generated mockup is a concept, not the photo used on the website. No new external runtime requests or hosting changes. Verify latest CI and deploy before asserting live status.

## 3 December 2026 — restore original team portraits
Owner requested all original team images. Restored all 7 members using the original named widget → source URL → local WebP migration inventory, with each asset checked against current repository tree and recorded byte size. See docs/team-portrait-mapping.json for provenance and SHA-256. Corrected the previous Sachin CMS assignment, which was the source image associated with Yatin. Removed only the exact CMS help-text accidentally entered as Sachin's testimony (removed); all actual testimony fields, names, roles and other CMS data remain unchanged. All photographs remain CMS-editable and are served locally. Original page names are used to establish the image associations, not visual face identification. Confirm publication consent and current team membership before production cutover.

## 3 December 2026 — Simple fourth theme
Owner requested a simpler, less visually noisy effective design. Added CMS Website Settings → Published website theme → Simple (value simple), with white canvas, restrained forest-green accent, smaller headings, quiet impact cards and programme photos, minimal ornament, pale footer and neutral panels. Editorial (including approved map) remains default unless changed in CMS. Same content, navigation, donation link, responsive carousel, native forms, social links, events, reach values and seven team portraits; no duplicated site, content changes or DNS changes. Preview https://pratibhafoundation.github.io/?theme=simple (individual page only); select Simple in CMS for persistent site-wide publishing. Full matrix expands from 153 to 204 page layouts (17 × 4 themes × 3 widths); fast remains 34. Tests verify Simple static CMS publishing, preview isolation, neutral styling, navigation and form functionality; visual-review screenshots for every Simple page and width. Confirm appearance with owner before selecting as default.

## 3 December 2026 — consistent heading and content alignment
Owner flagged detached left-aligned titles above centrally positioned forms. All four native forms now sit in an explicit .form-section with a centred 850px content column; outer heading is left-aligned to the form card's border, not the wider page gutter. Contact details remain full-width and aligned under Reach our team, with a separate Get in touch form section. Form title is a subordinate size. Full-row placement for unpaired volunteer full name/organisation, internship full name/start date and contact phone removes stranded half-empty rows without changing field order or schema. Partnership pairs preserved. Programme navigation and panels align to the same global page gutter as the overview and heading while retaining a readable 1060px content cap; gallery/search and admin spacing tightened. Browser assertions compare actual left edges and form row geometry across all 17 pages, four themes and three widths. No change to CMS data, endpoint, validation, submission behavior, payment, images or DNS. Real submissions remain blocked until owner activates the backend.

## 3 December 2026 — typography and footer wrapping
Owner flagged the isolated final word “someone” in the global footer call to action. Removed the old 34ch heading cap, reduced the slogan size to 16–20px on desktop, kept buttons intact at 44px minimum touch height, and require a single line at viewport widths >=1100px. At narrower widths the actions stack below the heading; the slogan wraps into balanced lines without reducing text below 16px. Applied balanced wrapping to h1–h3 across all themes and pretty wrapping to page/section/hero/programme introductory paragraphs, expanded restrictive page-title cap to 42ch. Automated browser checks measure actual rendered word positions, footer line count, button overlap and heading style across 204 layouts; residual one-word lines are reported in visual-review/heading-wrap-audit.json for further review rather than forcing small text or clipping. No CMS content, wording, links, forms or DNS changes. Prior form alignment fix passed run 47171795732.

## 3 December 2026 — Master replaces Simple
Owner rejected Simple, requested best flagship mockups, then requested deployment as a new option. Implemented Master (provisional name) as the fourth selectable design, replacing Simple; removed assets/simple.css, old option and preview support. Master draws on the ivory/indigo/terracotta concept mockups with serif headline typography, original photographs, warm split hero, slim reach strip, quieter photo cards, dark indigo participation/footer and teal programme CTA. No fictional people, mockup contact details, invented impact claims or mockup navigation changes were copied. Editorial default and approved map remain unchanged. Master available at https://pratibhafoundation.github.io/?theme=master and CMS Website Settings → Published website theme → Master. Full 204 responsive layout checks retained, including form alignment and typography. No backend, data, donation link or DNS changes. Verify latest CI/deploy before claiming live.
