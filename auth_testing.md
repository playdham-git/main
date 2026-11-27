# Auth testing (Emergent-managed Clerk)
- Sign-in UI: /sign-in, /sign-up (Clerk components). Old /login, /admin/login, /forgot-password redirect to /sign-in.
- Backend: get_current_user (backend/auth.py) verifies the Clerk session token (Bearer) and links/creates the Playdham user (users.clerk_user_id).
- Token for API tests: `python3 /app/backend/tests/clerk_token.py <email+clerk_test@example.com>` prints a 10-min session JWT.
- UI sign-in: create ticket via Clerk API /sign_in_tokens and open /sign-in?__clerk_ticket=<ticket>. +clerk_test emails use code 424242.
- ADMIN_EMAIL (backend/.env) emails become super_admin on first verified sign-in.
- New users must complete the finalize modal (DOB, terms, mobile OTP via Twilio Verify) before playing.
