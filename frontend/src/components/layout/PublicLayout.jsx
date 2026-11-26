import { Outlet, useLocation } from 'react-router-dom';
import Header from './Header';
import Footer from './Footer';
import QuickNav from './QuickNav';
import SupportResources from '../SupportResources';

export default function PublicLayout() {
  const { pathname } = useLocation();
  const showFooter = pathname === '/';
  const showQuickNav = !['/world', '/login', '/forgot-password'].includes(pathname);
  return (
    <div className="min-h-screen flex flex-col bg-white">
      <Header />
      {showQuickNav && <QuickNav />}
      <main className="flex-1">
        <Outlet />
      </main>
      <SupportResources />
      {showFooter && <Footer />}
    </div>
  );
}
