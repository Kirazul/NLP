// The frame around every page: menu on the left, page in the middle, one complaint on the right.
import { ClipboardCheck, FileText, Gauge, Layers, ScanText } from "lucide-react";
import { useEffect } from "react";
import { NavLink, Outlet, useLocation, useSearchParams } from "react-router";

import { Detail } from "./Detail";

const PAGES = [
  { to: "/", name: "Overview", icon: Gauge },
  { to: "/problems", name: "Problems", icon: Layers },
  { to: "/complaints", name: "Complaints", icon: FileText },
  { to: "/analyze", name: "Analyze", icon: ScanText },
  { to: "/evaluation", name: "Evaluation", icon: ClipboardCheck },
];

export function Shell() {
  const { pathname } = useLocation();
  const [params] = useSearchParams();
  const open = params.get("open"); // the complaint shown on the right is part of the address
  useEffect(() => { window.scrollTo(0, 0); }, [pathname]);

  return (
    <div className="app">
      <a className="skip" href="#main">Skip to content</a>
      <header className="menu">
        <NavLink to="/" className="brand"><img src="/icon.svg" alt="" width={26} height={26} />ComplaintLens</NavLink>
        <nav aria-label="Pages">
          {PAGES.map(({ to, name, icon: Icon }) => (
            <NavLink key={to} to={to} end={to === "/"}><Icon size={19} aria-hidden /><span>{name}</span></NavLink>
          ))}
        </nav>
        <p>Runs on this computer. No text leaves it.</p>
      </header>
      <main id="main" tabIndex={-1}><Outlet /></main>
      {open && <Detail key={open} id={open} />}
    </div>
  );
}
