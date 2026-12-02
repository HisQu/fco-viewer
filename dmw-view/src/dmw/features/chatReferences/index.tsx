// Stand-in for DMW frontend/src/features/chatReferences/index.ts. DMW turns a selection into a question to its agent; the
// package has no agent. A statement's correction request stays: its host provides
// StatementCorrectionContext (RegestView's `onCorrectionRequest`), as DMW's review does.
import { createContext, useContext, type ReactNode } from "react";

export interface ChatReference {
  readonly reference: string;
  readonly name: string;
  readonly quote?: string;
}

/** The attribute that marks an element whose selection DMW offers to the chat. */
export const CHAT_SELECTION_ITEM = "data-chat-selection-item";

export function SelectionToChat({ children }: { readonly projectId: string; readonly subject: Omit<ChatReference, "quote">; readonly children: ReactNode }) {
  return <>{children}</>;
}

export function AskInChatButton(_props: { readonly projectId: string; readonly subject: Omit<ChatReference, "quote"> }) {
  return null;
}

/** Where a chosen statement's action asks for its correction (DMW: the agent that made it). */
export interface StatementCorrection {
  /** `about`: the request's opening, naming the statement by its words. */
  readonly correct: (about: string) => void;
}

export const StatementCorrectionContext = createContext<StatementCorrection | null>(null);

export function useStatementCorrection(): StatementCorrection | null {
  return useContext(StatementCorrectionContext);
}
