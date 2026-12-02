// Stand-in for DMW frontend/src/ui/buttons/LockedButton.tsx: never reached, as requirementOf blocks nothing here; a plain button.
import type React from "react";
import type { Decision } from "../../api/access/decisions";

interface LockedButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  decision: Decision;
  reason: string;
}

export default function LockedButton({ decision: _decision, reason, ...props }: LockedButtonProps) {
  return <button type="button" title={reason} {...props} />;
}
