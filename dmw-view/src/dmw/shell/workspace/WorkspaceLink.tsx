// Stand-in for DMW frontend/src/shell/workspace/WorkspaceLink.tsx: a link that hands its route to the host
// (RegestView's `onOpen`); without one, its words stay plain text.
import { createContext, useContext, type ReactNode } from "react";
import type { ViewRoute } from "../../shared/routing/appPaths";

export const ViewRouteContext = createContext<((route: ViewRoute) => void) | null>(null);

interface WorkspaceLinkProps {
  readonly route: ViewRoute;
  readonly placement?: string;
  readonly className?: string;
  readonly title?: string;
  readonly children: ReactNode;
}

export default function WorkspaceLink({ route, className, title, children }: WorkspaceLinkProps) {
  const open = useContext(ViewRouteContext);
  if (open === null) return <span title={title}>{children}</span>;
  return (
    <a href="#" className={className} title={title} onClick={(event) => { event.preventDefault(); open(route); }}>
      {children}
    </a>
  );
}
