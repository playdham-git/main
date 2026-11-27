import { Navigate, useLocation } from 'react-router-dom';
import { SignIn, SignUp } from '@clerk/react';

const Shell = ({ testId, children }) => (
  <section data-testid={testId} className="min-h-[70vh] flex items-center justify-center px-4 py-12">
    {children}
  </section>
);

export function SignInPage() {
  return (
    <Shell testId="clerk-sign-in-page">
      <SignIn routing="path" path="/sign-in" signUpUrl="/sign-up" withSignUp />
    </Shell>
  );
}

export function SignUpPage() {
  return (
    <Shell testId="clerk-sign-up-page">
      <SignUp routing="path" path="/sign-up" signInUrl="/sign-in" />
    </Shell>
  );
}

// Old /login, /admin/login and /forgot-password links now open Clerk's pages.
export function LegacyAuthRedirect() {
  const { search } = useLocation();
  const params = new URLSearchParams(search);
  return <Navigate to={params.get('tab') === 'signup' ? '/sign-up' : '/sign-in'} replace />;
}
